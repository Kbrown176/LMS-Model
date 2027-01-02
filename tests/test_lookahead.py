"""Odds from a later week must not reach an earlier forecast.

Closing odds for week k+1 are set after week k's results, so a week-k forecast that has seen
them has seen a hint of its own answers.
"""

import numpy as np
import pandas as pd
import pytest

from lms import forecast as fc_mod
from lms.backtest import prepare_season
from lms.forecast import BlendConfig, evaluate
from lms.model import FitConfig

TEAMS = [f"t{i:02d}" for i in range(16)]
WEEKS = 6
CHANGED = 4  # the week (1-based) whose odds are changed
ODDS = ["odds_home", "odds_draw", "odds_away"]


def _season(season: str, first_saturday: str) -> pd.DataFrame:
    """Six full rounds of 8 matches, a week apart, every match with closing odds."""
    rng = np.random.default_rng(int(season))
    rows = []
    for week in range(WEEKS):
        # Circle method: nobody plays twice in a round, no fixture repeats.
        rest = TEAMS[1:]
        order = [TEAMS[0], *rest[week:], *rest[:week]]
        for i in range(8):
            rows.append(
                {
                    "season": season,
                    "division": "E0",
                    "date": str((pd.Timestamp(first_saturday) + pd.Timedelta(weeks=week)).date()),
                    "home_id": order[i],
                    "away_id": order[-1 - i],
                    "home_goals": rng.poisson(1.5),
                    "away_goals": rng.poisson(1.2),
                    "odds_home": rng.uniform(1.6, 3.5),
                    "odds_draw": 3.5,
                    "odds_away": rng.uniform(1.8, 4.0),
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def matches():
    return pd.concat(
        [_season("2425", "2024-08-17"), _season("2526", "2025-08-16")], ignore_index=True
    )


@pytest.fixture(scope="module")
def changed(matches):
    """The same matches with only week `CHANGED` of 2025/26 priced differently."""
    day = str((pd.Timestamp("2025-08-16") + pd.Timedelta(weeks=CHANGED - 1)).date())
    out = matches.copy()
    out.loc[out.date == day, ODDS] = [1.1, 9.0, 21.0]
    assert (out[ODDS] != matches[ODDS]).any(axis=1).sum() == 8
    return out


def _evaluate_forecasts(matches, monkeypatch) -> dict[int, list[np.ndarray]]:
    """Every set of probabilities `evaluate` produces, keyed by the week it stood in."""
    made: dict[int, list[np.ndarray]] = {}
    real = fc_mod.model_probs

    def recorder(model, games, promoted=frozenset()):
        p = real(model, games, promoted)
        week = (model.as_of - pd.Timestamp("2025-08-12")).days // 7 + 1
        made.setdefault(week, []).append(p)
        return p

    with monkeypatch.context() as mp:
        mp.setattr(fc_mod, "model_probs", recorder)
        evaluate(matches, ["2526"], FitConfig(270, 1.0), weights=(0.0,), ridges=(0.03,))
    return made


def test_evaluate_ignores_later_odds(matches, changed, monkeypatch):
    before = _evaluate_forecasts(matches, monkeypatch)
    after = _evaluate_forecasts(changed, monkeypatch)
    assert sorted(before) == list(range(1, WEEKS + 1))
    for week in range(1, CHANGED):
        for p, q in zip(before[week], after[week], strict=True):
            np.testing.assert_array_equal(p, q, err_msg=f"week {week} saw week {CHANGED}'s odds")
    assert np.abs(before[CHANGED][0] - after[CHANGED][0]).max() > 0.05  # its own odds do count


def test_backtest_ignores_later_odds(matches, changed):
    args = ("2526", FitConfig(270, 1.0), BlendConfig(), WEEKS)
    before, after = prepare_season(matches, *args), prepare_season(changed, *args)
    assert before.rounds == list(range(1, WEEKS + 1))
    for rd in range(1, CHANGED):
        pd.testing.assert_frame_equal(before.views[rd], after.views[rd], check_exact=True)
    moved = (before.views[CHANGED].p_win - after.views[CHANGED].p_win).abs()
    assert moved.max() > 0.05


def test_backtest_only_blends_the_current_round(matches):
    view = prepare_season(matches, "2526", FitConfig(270, 1.0), BlendConfig(), WEEKS).views[2]
    assert set(view.gw[view.source == "blend"]) == {2}
    assert set(view.gw) == {2, 3, 4, 5, 6}
