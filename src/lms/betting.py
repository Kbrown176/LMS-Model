"""Would betting on the model have made money?

Bets are chosen by the raw walk-forward model only. The blended and market-adjusted forecasts
have already seen the odds, so an "edge" from them would be circular.

A bet is struck at the average pre-match price when model probability x price > 1 + threshold,
at most one per match (the biggest edge). The main measure is closing line value:

    CLV = price taken x closing probability - 1

the expected profit per unit staked if the closing odds, with the margin removed, are right.
It has far less noise than profit, because it doesn't depend on who won. `move` is the same
thing with the margin taken out of the price taken as well: how far the market moved towards
the bet after it was struck. A bettor who knows nothing gets a move close to 0 and a CLV of
roughly minus the margin.

Matches in a week share a model fit and a news cycle, so the 95% intervals resample whole
matchweeks (Tuesday to Monday, as in calibration.py) rather than single bets.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lms import breakdown
from lms.calibration import _md_table, score, walk_forward, walk_forward_weeks
from lms.market import devig
from lms.model import FitConfig

THRESHOLDS = (0.0, 0.02, 0.05, 0.10)
KELLY_FRACTION = 0.25
BANKROLL = 100.0
N_BOOT = 10_000

PRE = ["pre_home", "pre_draw", "pre_away"]
MAX = ["max_home", "max_draw", "max_away"]
CLOSE = ["odds_home", "odds_draw", "odds_away"]
DIVISIONS = {"E0": "Premier League", "E1": "Championship"}
CONTROL_NAMES = {
    "model": "raw model",
    "shuffled": "no skill (shuffled)",
    "foresight": "closing odds (a real edge)",
}


def choose_bets(preds: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """One row per bet. `preds` is a `walk_forward` frame (raw model p_*, closing m_*)."""
    games = preds.dropna(subset=[*PRE, *MAX, *CLOSE])
    p = games[["p_home", "p_draw", "p_away"]].to_numpy()
    price = games[PRE].to_numpy()
    edge = p * price - 1
    pick = edge.argmax(axis=1)
    row = np.arange(len(games))
    p_close = games[["m_home", "m_draw", "m_away"]].to_numpy()[row, pick]
    p_pre = np.column_stack(devig(*(games[c] for c in PRE)))[row, pick]
    taken = price[row, pick]
    best = games[MAX].to_numpy()[row, pick]
    won = games.result.map({"H": 0, "D": 1, "A": 2}).to_numpy() == pick
    bets = pd.DataFrame(
        {
            "week": walk_forward_weeks(games.date).to_numpy(),
            "home_id": games.home_id.to_numpy(),
            "away_id": games.away_id.to_numpy(),
            "pick": pick,
            "p_model": p[row, pick],
            "price": taken,
            "edge": edge[row, pick],
            "won": won,
            "profit": np.where(won, taken - 1, -1.0),
            "clv": taken * p_close - 1,
            "move": p_close / p_pre - 1,
            "best_profit": np.where(won, best - 1, -1.0),
            "best_clv": best * p_close - 1,
        }
    )
    return bets[bets.edge > threshold].reset_index(drop=True)


def kelly_fraction(p, price):
    """Quarter-Kelly stake as a share of bankroll: a quarter of (p x price - 1) / (price - 1)."""
    return KELLY_FRACTION * (p * price - 1) / (price - 1)


def weekly_totals(bets: pd.DataFrame, weeks: np.ndarray) -> pd.DataFrame:
    """Sum the bets by matchweek, keeping weeks without any. k_* are shares of bankroll.

    Kelly stakes are all set from the bankroll at the start of the week, so a week's result is
    a fixed percentage of it. If they add up to more than the bankroll they are scaled down.
    """
    f = kelly_fraction(bets.p_model, bets.price)
    f = f / f.groupby(bets.week).transform("sum").clip(lower=1)
    cols = {
        "n": 1.0,
        "profit": bets.profit,
        "clv": bets.clv,
        "move": bets.move,
        "best_profit": bets.best_profit,
        "best_clv": bets.best_clv,
        "k_stake": f,
        "k_profit": f * bets.profit,
        "k_clv": f * bets.clv,
    }
    return pd.DataFrame(cols, index=bets.index).groupby(bets.week).sum().reindex(weeks).fillna(0.0)


def performance(weekly: pd.DataFrame, order: np.ndarray) -> dict[str, np.ndarray]:
    """Betting results for each row of `order`, a sequence of week positions to play through."""
    w = {c: weekly[c].to_numpy()[order] for c in weekly}
    with np.errstate(invalid="ignore", divide="ignore"):
        n = w["n"].sum(axis=1)
        profit = np.cumsum(w["profit"], axis=1)
        peak = np.maximum(np.maximum.accumulate(profit, axis=1), 0)
        bank = BANKROLL * np.cumprod(1 + w["k_profit"], axis=1)
        start = np.hstack([np.full((len(bank), 1), BANKROLL), bank[:, :-1]])
        bank_peak = np.maximum(np.maximum.accumulate(bank, axis=1), BANKROLL)
        staked = (start * w["k_stake"]).sum(axis=1)
        return {
            "bets": n,
            "clv": w["clv"].sum(axis=1) / n,
            "move": w["move"].sum(axis=1) / n,
            "yield": profit[:, -1] / n,
            "drawdown": (peak - profit).max(axis=1),
            "best_clv": w["best_clv"].sum(axis=1) / n,
            "best_yield": w["best_profit"].sum(axis=1) / n,
            "k_clv": (start * w["k_clv"]).sum(axis=1) / staked,
            "k_yield": (bank[:, -1] - BANKROLL) / staked,
            "k_drawdown": (1 - bank / bank_peak).max(axis=1),
            "k_bank": bank[:, -1],
        }


def resample(n_weeks: int, n_boot: int = N_BOOT, seed: int = 0) -> np.ndarray:
    """Week positions drawn with replacement, one row per bootstrap sample."""
    return np.random.default_rng(seed).integers(n_weeks, size=(n_boot, n_weeks))


def evaluate_bets(preds: pd.DataFrame, threshold: float, n_boot: int = N_BOOT) -> dict:
    """{measure: (value, 2.5% bound, 97.5% bound)} for one threshold."""
    weeks = np.sort(walk_forward_weeks(preds.date).unique())
    weekly = weekly_totals(choose_bets(preds, threshold), weeks)
    point = performance(weekly, np.arange(len(weeks))[None, :])
    boot = performance(weekly, resample(len(weeks), n_boot))
    return {k: (float(point[k][0]), *np.nanquantile(boot[k], [0.025, 0.975])) for k in point}


def log_loss_gaps(preds: pd.DataFrame, n_boot: int = N_BOOT) -> dict:
    """Model log-loss minus the market's, at the pre-match and the closing prices."""
    games = preds.dropna(subset=[*PRE, *CLOSE])
    row = np.arange(len(games))
    y = games.result.map({"H": 0, "D": 1, "A": 2}).to_numpy()

    def loss(p):
        return -np.log(np.clip(p[row, y], 1e-12, 1))

    model = loss(games[["p_home", "p_draw", "p_away"]].to_numpy())
    pre = loss(np.column_stack(devig(*(games[c] for c in PRE))))
    close = loss(games[["m_home", "m_draw", "m_away"]].to_numpy())
    out = {"n": len(games), "model": model.mean(), "pre": pre.mean(), "close": close.mean()}
    week = walk_forward_weeks(games.date).to_numpy()
    for name, d in (("gap_pre", model - pre), ("gap_close", model - close)):
        g = pd.DataFrame({"d": d, "n": 1.0}).groupby(week).sum().to_numpy()
        s = g[resample(len(g), n_boot)].sum(axis=1)
        out[name] = (d.mean(), *np.quantile(s[:, 0] / s[:, 1], [0.025, 0.975]))
    return out


def controls(preds: pd.DataFrame, n_shuffles: int = 200) -> dict[str, dict]:
    """The same bets made by two stand-ins for the model, to check the test itself.

    `shuffled` keeps the size of the model's disagreements with the market but moves them to
    random matches, so it has no skill. `foresight` uses the closing odds as its forecast, so
    it has a real edge that the test should find.
    """
    games = preds.dropna(subset=[*PRE, *MAX, *CLOSE])
    cols = ["p_home", "p_draw", "p_away"]
    pre = np.column_stack(devig(*(games[c] for c in PRE)))
    ratio = games[cols].to_numpy() / pre
    rng = np.random.default_rng(0)
    runs = []
    for _ in range(n_shuffles):
        p = pre * ratio[rng.permutation(len(games))]
        fake = games.assign(**dict(zip(cols, (p / p.sum(axis=1, keepdims=True)).T, strict=True)))
        bets = choose_bets(fake, 0.0)
        runs.append({"bets": len(bets), "clv": bets.clv.mean(), "move": bets.move.mean()})
    runs = pd.DataFrame(runs)
    close = games[["m_home", "m_draw", "m_away"]].to_numpy()
    return {
        "model": evaluate_bets(games, 0.0),
        "shuffled": {k: (runs[k].mean(), *runs[k].quantile([0.025, 0.975])) for k in runs},
        "foresight": evaluate_bets(games.assign(**dict(zip(cols, close.T, strict=True))), 0.0),
    }


# ------------------------------------------------------------------------ report

# `lms market` rewrites everything below this line and keeps what is written above it.
MARKER = "<!-- Everything below is generated by `lms market`. Text above this line is kept. -->"


def merge(existing: str, generated: str) -> str:
    """Put freshly generated tables under the hand-written findings already in the report."""
    top = existing.split(MARKER)[0] if MARKER in existing else "# Model against the market\n\n"
    return f"{top}{MARKER}\n\n{generated}"


def periods(seasons: list[str]) -> dict[str, list[str]]:
    """The model was tuned on the three seasons before the current one, so keep them apart."""
    *early, a, b, c, current = seasons
    label = "20{0}/{1}".format
    out = {label(s[:2], s[2:]): [s] for s in early}
    out[f"{label(a[:2], a[2:])} to {label(c[:2], c[2:])} (tuned on)"] = [a, b, c]
    out[f"{label(current[:2], current[2:])} so far"] = [current]
    return out


def coverage(matches: pd.DataFrame, seasons: list[str]) -> pd.DataFrame:
    m = matches[matches.season.isin(seasons)]
    return pd.DataFrame(
        [
            {
                "division": DIVISIONS[d],
                "season": f"20{s[:2]}/{s[2:]}",
                "matches": len(g),
                "pre-match average": int(g[PRE].notna().all(axis=1).sum()),
                "pre-match best": int(g[MAX].notna().all(axis=1).sum()),
                "closing average": int(g[CLOSE].notna().all(axis=1).sum()),
            }
            for (d, s), g in m.groupby(["division", "season"])
        ]
    )


def _pct(v, signed=True) -> str:
    sign = "+" if signed else ""
    return f"{v[0] * 100:{sign}.1f}% ({v[1] * 100:{sign}.1f} to {v[2] * 100:{sign}.1f})"


def _num(v, fmt) -> str:
    return f"{v[0]:{fmt}} ({v[1]:{fmt}} to {v[2]:{fmt}})"


def report_markdown(matches: pd.DataFrame, seasons: list[str], config: FitConfig) -> str:
    groups = periods(seasons)
    gaps, flat, best, kelly, checks, promoted, draws, kinds = ([] for _ in range(8))
    splits = {"favourite": [], "side": [], "clubs": [], "month": []}
    for div, name in DIVISIONS.items():
        preds = walk_forward(matches, seasons, config, div)
        for label, codes in groups.items():
            p = preds[preds.season.isin(codes)]
            key = {"division": name, "seasons": label}
            g = log_loss_gaps(p)
            gaps.append(
                key
                | {"matches": g["n"]}
                | {k: f"{g[k]:.4f}" for k in ("model", "pre", "close")}
                | {"model - pre": _num(g["gap_pre"], "+.4f")}
                | {"model - close": _num(g["gap_close"], "+.4f")}
            )
            for t in THRESHOLDS:
                r = evaluate_bets(p, t)
                key_t = key | {"threshold": f"{t:.0%}", "bets": _num(r["bets"], ".0f")}
                flat.append(
                    key_t
                    | {"CLV": _pct(r["clv"]), "move": _pct(r["move"]), "yield": _pct(r["yield"])}
                    | {"max drawdown (units)": _num(r["drawdown"], ".0f")}
                )
                best.append(key_t | {"CLV": _pct(r["best_clv"]), "yield": _pct(r["best_yield"])})
                kelly.append(
                    key_t
                    | {"CLV": _pct(r["k_clv"]), "yield": _pct(r["k_yield"])}
                    | {"max drawdown": _pct(r["k_drawdown"], signed=False)}
                    | {"final bankroll": _num(r["k_bank"], ".0f")}
                )
        for who, r in controls(preds).items():
            checks.append(
                {"division": name, "forecast used": CONTROL_NAMES[who]}
                | {"bets": _num(r["bets"], ".0f"), "CLV": _pct(r["clv"]), "move": _pct(r["move"])}
                | {"yield": _pct(r["yield"]) if "yield" in r else ""}
            )
        df = breakdown.annotate(preds, matches, div)
        for column, rows in splits.items():
            for r in breakdown.split(df, column).itertuples():
                rows.append(
                    {"division": name, column: r.slice, "matches": r.matches}
                    | {"% of matches": f"{r.match_share:.0%}", "% of gap": f"{r.gap_share:.0%}"}
                    | {"gap": _num(r.gap, "+.3f"), "v other matches": _num(r.v_rest, "+.3f")}
                    | {"seasons worse": r.seasons_worse}
                )
        for r in breakdown.promoted_win_rates(df, matches, div).itertuples():
            promoted.append(
                {"division": name, "when": r.when, "games": r.games}
                | {k: f"{getattr(r, k):.1%}" for k in ("model", "closing", "actual")}
            )
        for r in breakdown.draw_rates(df).itertuples():
            draws.append(
                {"division": name, "favourite": r.favourite, "matches": r.matches}
                | {"model": f"{r.model:.1%}", "closing": f"{r.closing:.1%}"}
                | {"actual": _pct(r.actual, signed=False)}
            )
        model, close = score(df, "model").log_loss, score(df, "market").log_loss
        fixable = (model - breakdown.recalibrated_loss(df)) / (model - close)
        kinds.append(
            {"division": name, "gap": f"{model - close:+.4f}"}
            | {"from draws": f"{df.gap_draw.mean() / df.gap.mean():.0%}"}
            | {"fixable by recalibrating": f"{fixable:.0%}"}
            | {"season-long club misrating": f"{breakdown.season_long_share(df):.0%}"}
        )
    parts = [
        "Walk-forward test of whether the raw model, which never sees odds, could have bet "
        "profitably. Brackets are 95% intervals from resampling whole matchweeks.",
        "",
        "## Log-loss",
        "",
        "`pre` is the average pre-match price (Friday afternoon for weekend games, Tuesday "
        "afternoon for midweek) and `close` the average closing price, both de-vigged. Lower is "
        "better, so a positive gap means the model is worse.",
        "",
        _md_table(pd.DataFrame(gaps)),
        "",
        "## Flat stakes",
        "",
        "One unit on the biggest edge in each match, if model probability x average pre-match "
        "price is above 1 + threshold. `CLV` is closing line value, the main result. `move` is "
        "how far the market moved towards the bet before kick-off; no skill gives about 0.",
        "",
        _md_table(pd.DataFrame(flat)),
        "",
        "## Same bets at the best price",
        "",
        "The bets above, settled at the highest pre-match price any bookmaker offered. This "
        "assumes an account everywhere, no stake limits and always finding the top price, so "
        "treat it as a ceiling. CLV rises with the threshold here even for random picks: a higher "
        "threshold means longer odds, and long odds differ most between bookmakers.",
        "",
        _md_table(pd.DataFrame(best)),
        "",
        "## Quarter Kelly",
        "",
        f"The same bets, staking a quarter of Kelly on the bankroll at the start of each "
        f"matchweek. Each block of seasons starts from {BANKROLL:.0f}. `CLV` is weighted by stake.",
        "",
        _md_table(pd.DataFrame(kelly)),
        "",
        "## Is the test itself sound?",
        "",
        "All five seasons, 0% threshold. Shuffling the model's disagreements with the market "
        "between matches leaves no skill (its brackets are the range over 200 shuffles). Using "
        "the closing odds as the forecast gives a real edge, which the test should find.",
        "",
        _md_table(pd.DataFrame(checks)),
        "",
        "## Where the gap to closing odds comes from",
        "",
        "All five seasons. `gap` is model minus closing log-loss per match. `v other matches` "
        "compares it with every match outside the slice: if that bracket includes 0, the slice "
        "doesn't stand out. `seasons worse` counts the seasons in which the slice's gap was the "
        "bigger one.",
        "",
        "### Strength of favourite (closing win probability)",
        "",
        _md_table(pd.DataFrame(splits["favourite"])),
        "",
        "### Home or away favourite",
        "",
        _md_table(pd.DataFrame(splits["side"])),
        "",
        "### Promoted clubs",
        "",
        "Matches involving a club in its first season up. In the Championship those come from "
        "League One, which isn't in the data, so the model starts them at an average rating.",
        "",
        _md_table(pd.DataFrame(splits["clubs"])),
        "",
        "How often those clubs won, against the forecasts:",
        "",
        _md_table(pd.DataFrame(promoted)),
        "",
        "### Month",
        "",
        "August includes the few matches played at the end of July.",
        "",
        _md_table(pd.DataFrame(splits["month"])),
        "",
        "## Draws",
        "",
        _md_table(pd.DataFrame(draws)),
        "",
        "## What kind of mistake is it?",
        "",
        "`from draws` is the share of the gap from judging draw or no draw; the rest is who "
        "wins. `fixable by recalibrating` is the most that adjusting the probabilities could "
        "recover, chosen with hindsight. `season-long club misrating` is the share of the "
        "model's disagreement with closing odds explained by clubs being rated too high or too "
        "low all season.",
        "",
        _md_table(pd.DataFrame(kinds)),
        "",
        "## Odds coverage",
        "",
        "Matches with all three prices. Missing prices are left blank, never filled from another "
        "column. The newest Premier League results arrive from FPL a few days before their odds.",
        "",
        _md_table(coverage(matches, seasons)),
    ]
    return "\n".join(parts) + "\n"
