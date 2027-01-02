"""Where does the model lose to the closing odds, and what kind of mistake is it?

Every match has a gap: the model's log-loss minus the closing odds'. This module splits it by
favourite, promoted clubs and month. Log-loss also separates exactly into two questions, "was
it a draw?" and "if not, who won?", which shows whether draws are the problem:

    -log p(result) = -log p(draw or not) - log p(winner | not a draw)

With dozens of slices some will look bad by luck, so each is compared with all the other
matches, with a 95% interval from resampling whole matchweeks.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from lms.calibration import walk_forward_weeks
from lms.model import _prev_season

MODEL = ["p_home", "p_draw", "p_away"]
CLOSING = ["m_home", "m_draw", "m_away"]
N_BOOT = 10_000
MONTHS = ["Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May"]
FAVOURITE = ["under 40%", "40-50%", "50-60%", "60-70%", "70% or more"]


def _outcome(preds: pd.DataFrame) -> np.ndarray:
    return preds.result.map({"H": 0, "D": 1, "A": 2}).to_numpy()


def annotate(preds: pd.DataFrame, matches: pd.DataFrame, division: str) -> pd.DataFrame:
    """Add each match's gap, its draw part, and the slice it falls in for every split."""
    df = preds.reset_index(drop=True)
    p, m, y = df[MODEL].to_numpy(), df[CLOSING].to_numpy(), _outcome(df)
    row, drawn = np.arange(len(df)), y == 1

    def draw_loss(q):
        return -np.log(np.where(drawn, q[:, 1], 1 - q[:, 1]))

    favourite = np.maximum(m[:, 0], m[:, 2])
    month = df.date.dt.strftime("%b").replace({"Jul": "Aug", "Jun": "May"})  # season edges
    return df.assign(
        week=walk_forward_weeks(df.date),
        gap=np.log(m[row, y]) - np.log(p[row, y]),
        gap_draw=draw_loss(p) - draw_loss(m),
        drawn=drawn,
        favourite=pd.cut(favourite, [0, 0.4, 0.5, 0.6, 0.7, 1], right=False, labels=FAVOURITE),
        side=np.where(m[:, 0] >= m[:, 2], "home favourite", "away favourite"),
        clubs=club_labels(df, matches, division),
        month=pd.Categorical(month, MONTHS),
    )


def _members(matches: pd.DataFrame) -> dict[tuple[str, str], set[str]]:
    return {k: set(g.home_id) for k, g in matches.groupby(["season", "division"])}


def _last_season(members: dict, season: str, division: str) -> tuple[set[str], set[str]]:
    """(clubs that aren't new to `division`, clubs that were in the Premier League)."""
    top, second = (members.get((_prev_season(season), d), set()) for d in ("E0", "E1"))
    return (top if division == "E0" else top | second), top


def club_labels(df: pd.DataFrame, matches: pd.DataFrame, division: str) -> list[str]:
    """Which matches involve a club new to the division. Each match gets one label."""
    members = _members(matches)
    labels = []
    for s, home, away in zip(df.season, df.home_id, df.away_id, strict=True):
        known, top = _last_season(members, s, division)
        if {home, away} - known:
            labels.append("promoted club")
        elif division == "E1" and {home, away} & top:
            labels.append("relegated club")
        else:
            labels.append("neither")
    return labels


def promoted_win_rates(df: pd.DataFrame, matches: pd.DataFrame, division: str) -> pd.DataFrame:
    """How often promoted clubs win, against what the model and closing odds expected."""
    members = _members(matches)
    sides = []
    for club, p, m, won in (
        ("home_id", "p_home", "m_home", "H"),
        ("away_id", "p_away", "m_away", "A"),
    ):
        new = [
            c not in _last_season(members, s, division)[0]
            for s, c in zip(df.season, df[club], strict=True)
        ]
        g = df[new]
        sides.append(
            pd.DataFrame(
                {"month": g.month, "model": g[p], "closing": g[m], "actual": g.result == won}
            )
        )
    both = pd.concat(sides, ignore_index=True)
    when = np.where(both.month == "Aug", "August", "rest of season")
    out = both.groupby(when)[["model", "closing", "actual"]].mean()
    return out.assign(games=both.groupby(when).size()).rename_axis("when").reset_index()


def _resampled(columns: dict[str, np.ndarray], week, n_boot: int) -> dict[str, np.ndarray]:
    """Totals of each column over bootstrap samples of whole matchweeks."""
    g = pd.DataFrame(columns).groupby(np.asarray(week)).sum()
    pick = np.random.default_rng(0).integers(len(g), size=(n_boot, len(g)))
    return {c: g[c].to_numpy()[pick].sum(axis=1) for c in g}


def _interval(x) -> tuple[float, float]:
    if np.isnan(x).all():  # the slice is every match, so there is nothing to compare it with
        return (np.nan, np.nan)
    return tuple(np.nanquantile(x, [0.025, 0.975]))


def split(df: pd.DataFrame, column: str, n_boot: int = N_BOOT) -> pd.DataFrame:
    """For each slice of `column`: its gap, its share of the total, and how it differs from
    every other match."""
    rows = []
    for name, g in df.groupby(column, observed=True):
        mine = (df[column] == name).to_numpy()
        rest = df.gap[~mine]
        s = _resampled(
            {"a": df.gap * mine, "na": mine * 1.0, "b": df.gap * ~mine, "nb": ~mine * 1.0},
            df.week,
            n_boot,
        )
        with np.errstate(invalid="ignore", divide="ignore"):
            a, b = s["a"] / s["na"], s["b"] / s["nb"]
        rows.append(
            {
                "slice": name,
                "matches": len(g),
                "match_share": len(g) / len(df),
                "gap": (g.gap.mean(), *_interval(a)),
                "gap_share": g.gap.sum() / df.gap.sum(),
                "v_rest": (g.gap.mean() - rest.mean(), *_interval(a - b)),
                "seasons_worse": _seasons_worse(df, mine),
            }
        )
    return pd.DataFrame(rows)


def _seasons_worse(df: pd.DataFrame, mine: np.ndarray) -> str:
    """In how many seasons the slice's gap was bigger than the rest's."""
    by = df.gap.groupby([df.season, mine]).mean().unstack().reindex(columns=[True, False])
    diff = (by[True] - by[False]).dropna()
    return f"{(diff > 0).sum()} of {len(diff)}"


def draw_rates(df: pd.DataFrame, n_boot: int = N_BOOT) -> pd.DataFrame:
    """Draws forecast and played, overall and by strength of favourite."""
    rows = []
    groups = [("all matches", df), *df.groupby("favourite", observed=True)]
    for name, g in groups:
        s = _resampled({"d": g.drawn * 1.0, "n": np.ones(len(g))}, g.week, n_boot)
        rows.append(
            {
                "favourite": name,
                "matches": len(g),
                "model": g.p_draw.mean(),
                "closing": g.m_draw.mean(),
                "actual": (g.drawn.mean(), *_interval(s["d"] / s["n"])),
            }
        )
    return pd.DataFrame(rows)


def recalibrated_loss(df: pd.DataFrame) -> float:
    """Model log-loss after the best possible recalibration, chosen with hindsight.

    It may sharpen or soften every forecast and shift home wins and draws up or down. Whatever
    gap is left can't be fixed by adjusting the probabilities: it is missing information.
    """
    logp, y, row = np.log(df[MODEL].to_numpy()), _outcome(df), np.arange(len(df))

    def loss(theta):
        z = theta[0] * logp + np.array([theta[1], theta[2], 0.0])
        z = z - z.max(axis=1, keepdims=True)
        return -(z[row, y] - np.log(np.exp(z).sum(axis=1))).mean()

    return float(minimize(loss, [1.0, 0.0, 0.0], method="Nelder-Mead").fun)


def season_long_share(df: pd.DataFrame) -> float:
    """Share of the model's disagreement with closing odds that is a club being rated too high
    or too low all season (adjusted R-squared of club-season effects)."""
    d = ((df.p_home - df.p_away) - (df.m_home - df.m_away)).to_numpy()
    home, away = df.season + df.home_id, df.season + df.away_id
    clubs = {c: i for i, c in enumerate(sorted(set(home) | set(away)))}
    x = np.zeros((len(df), len(clubs) + 1))
    row = np.arange(len(df))
    x[row, home.map(clubs)] = 1
    x[row, away.map(clubs)] -= 1
    x[:, -1] = 1
    beta, _, rank, _ = np.linalg.lstsq(x, d, rcond=None)
    left = d - x @ beta
    return float(1 - (left @ left / (len(df) - rank)) / d.var(ddof=1))
