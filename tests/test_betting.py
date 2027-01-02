"""Bet selection, staking and the matchweek bootstrap, checked against hand-worked numbers."""

import numpy as np
import pandas as pd
import pytest

from lms import betting as b
from lms.calibration import walk_forward
from lms.market import devig
from lms.model import DixonColes, FitConfig
from tests.test_lookahead import _season

COLS = ["date", "home_id", "away_id", "p_home", "p_draw", "p_away", *b.PRE, *b.MAX, *b.CLOSE]


def _preds(rows, results):
    """rows: (date, model probs, pre-match prices, closing prices). Best price = average + 0.1."""
    data = [
        (d, f"h{i}", f"a{i}", *p, *pre, *(x + 0.1 for x in pre), *close)
        for i, (d, p, pre, close) in enumerate(rows)
    ]
    df = pd.DataFrame(data, columns=COLS).assign(result=results)
    df["date"] = pd.to_datetime(df.date)
    df["m_home"], df["m_draw"], df["m_away"] = devig(*(df[c] for c in b.CLOSE))
    return df


FAIR = (3.0, 3.0, 3.0)  # no margin: each outcome is worth a third


def test_backs_only_the_biggest_edge_above_the_threshold():
    preds = _preds(
        [
            ("2026-10-24", (0.50, 0.10, 0.40), (2.2, 5.0, 3.0), FAIR),  # edges +10%, -50%, +20%
            ("2026-10-24", (0.34, 0.33, 0.33), FAIR, FAIR),  # best edge +2%
            ("2026-10-24", (0.30, 0.30, 0.40), (3.0, 3.0, 2.4), FAIR),  # no edge
        ],
        ["A", "H", "H"],
    )
    bets = b.choose_bets(preds, 0.0)
    assert list(bets.pick) == [2, 0]
    np.testing.assert_allclose(bets.edge, [0.2, 0.02])
    np.testing.assert_allclose(bets.profit, [2.0, 2.0])
    np.testing.assert_allclose(bets.best_profit, [2.1, 2.1])
    assert len(b.choose_bets(preds, 0.05)) == 1
    assert len(b.choose_bets(preds, 0.25)) == 0


def test_closing_line_value():
    # Backed at 3.0; the close implies 40% once its margin is removed, so CLV = 3 x 0.4 - 1.
    close = tuple(1 / (q * 1.05) for q in (0.4, 0.3, 0.3))
    pre = (3.0, 3.0, 2.5)  # implied 1/3, 1/3, 0.4: margin 6.67%, so 31.25% for the home side
    bet = b.choose_bets(_preds([("2026-10-24", (0.5, 0.25, 0.25), pre, close)], ["A"]), 0.0)
    assert bet.clv[0] == pytest.approx(0.2)
    assert bet.best_clv[0] == pytest.approx(3.1 * 0.4 - 1)
    assert bet.move[0] == pytest.approx(0.4 / 0.3125 - 1)
    assert bet.profit[0] == -1


def test_selection_ignores_closing_odds_and_results():
    rows = [("2026-10-24", (0.5, 0.2, 0.3), (2.2, 3.4, 3.4), FAIR)] * 3
    before = b.choose_bets(_preds(rows, ["H", "D", "A"]), 0.0)
    moved = [(d, p, pre, (1.2, 8.0, 15.0)) for d, p, pre, _ in rows]
    after = b.choose_bets(_preds(moved, ["A", "A", "A"]), 0.0)
    same = ["week", "home_id", "pick", "price", "edge"]
    pd.testing.assert_frame_equal(before[same], after[same])


def test_betting_with_the_markets_own_view_finds_nothing():
    pre = (2.0, 3.5, 3.8)
    p = tuple(x.item() for x in devig(*pre))
    assert b.choose_bets(_preds([("2026-10-24", p, pre, FAIR)], ["H"]), 0.0).empty


def test_matches_missing_a_price_are_skipped():
    preds = _preds([("2026-10-24", (0.5, 0.2, 0.3), FAIR, FAIR)] * 2, ["H", "H"])
    preds.loc[0, "pre_draw"] = np.nan
    assert list(b.choose_bets(preds, 0.0).home_id) == ["h1"]


def test_staking_drawdown_and_weekly_bankroll():
    # Model 50% at 3.0: full Kelly (1.5 - 1) / 2 = 25%, so a quarter is 6.25% of bankroll.
    p = (0.5, 0.25, 0.25)
    rows = [(d, p, FAIR, FAIR) for d in ("2026-10-24", "2026-10-26", "2026-10-31", "2026-11-14")]
    preds = _preds(rows, ["H", "A", "A", "A"])  # Saturday and Monday share a matchweek
    weeks = pd.to_datetime(["2026-10-20", "2026-10-27", "2026-11-03", "2026-11-10"]).to_numpy()
    weekly = b.weekly_totals(b.choose_bets(preds, 0.0), weeks)
    assert list(weekly.n) == [2, 1, 0, 1]  # a week without bets is kept
    r = b.performance(weekly, np.arange(4)[None, :])
    assert r["yield"][0] == pytest.approx((2 - 1 - 1 - 1) / 4)
    assert r["drawdown"][0] == pytest.approx(2)  # +1, 0, 0, -1

    f = 0.0625
    week1 = 100 * (1 + 2 * f - f)  # both week-1 stakes come from the opening 100
    week2 = week1 * (1 - f)
    final = week2 * (1 - f)
    staked = 100 * 2 * f + week1 * f + week2 * f
    assert r["k_bank"][0] == pytest.approx(final)
    assert r["k_yield"][0] == pytest.approx((final - 100) / staked)
    assert r["k_drawdown"][0] == pytest.approx(1 - final / week1)


def test_kelly_never_stakes_more_than_the_bankroll():
    rows = [("2026-10-24", (0.98, 0.01, 0.01), FAIR, FAIR)] * 8  # 24% each
    weekly = b.weekly_totals(b.choose_bets(_preds(rows, ["A"] * 8), 0.0), _weeks("2026-10-20"))
    assert weekly.k_stake.iloc[0] == pytest.approx(1.0)
    assert b.performance(weekly, np.array([[0]]))["k_bank"][0] == pytest.approx(0)


def _weeks(*days):
    return pd.to_datetime(list(days)).to_numpy()


def test_bootstrap_resamples_whole_weeks():
    # Every week is one win and one loss at 3.0. Resampling bets would vary; weeks can't.
    p = (0.5, 0.25, 0.25)
    days = pd.date_range("2026-08-22", periods=12, freq="7D").astype(str)
    preds = _preds([(d, p, FAIR, FAIR) for d in days for _ in range(2)], ["H", "A"] * 12)
    value, low, high = b.evaluate_bets(preds, 0.0, n_boot=500)["yield"]
    assert value == low == high == pytest.approx(0.5)
    gaps = b.log_loss_gaps(preds, n_boot=500)
    assert gaps["gap_close"][1] == pytest.approx(gaps["gap_close"][0])


def test_tuned_seasons_are_kept_apart():
    groups = b.periods(["2223", "2324", "2425", "2526", "2627"])
    assert list(groups.values()) == [["2223"], ["2324", "2425", "2526"], ["2627"]]


def test_walk_forward_covers_the_championship():
    early, late = _season("2425", "2024-08-17"), _season("2526", "2025-08-16")
    second = late.assign(home_id="x" + late.home_id, away_id="x" + late.away_id)
    matches = pd.concat(
        [early, early.assign(division="E1"), late, second.assign(division="E1")],
        ignore_index=True,
    )
    preds = walk_forward(matches, ["2526"], FitConfig(270, 1.0), "E1")
    assert len(preds) == 48 and set(preds.division) == {"E1"}
    # The last week must equal a fit on earlier matches only, using Championship parameters.
    last = preds[preds.date == preds.date.max()].iloc[0]
    model = DixonColes(FitConfig(270, 1.0)).fit(matches, as_of=last.date)
    expected = model.predict(last.home_id, last.away_id, "E1")
    np.testing.assert_allclose([last.p_home, last.p_draw, last.p_away], expected, atol=1e-3)
