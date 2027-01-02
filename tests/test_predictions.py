"""The pre-kick-off forecast log: what gets logged, that rows never change, and scoring."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from lms import predictions
from lms.forecast import MARKET_COLS, RAW_COLS, BlendConfig, forecast, model_probs
from lms.model import DixonColes, FitConfig
from tests.test_model import simulate

NOW = datetime(2027, 1, 2, 18, 30, tzinfo=UTC)


@pytest.fixture(scope="module")
def model():
    return DixonColes(FitConfig(half_life_days=1e6, ridge=0.01)).fit(simulate(n_rounds=20))


@pytest.fixture(scope="module")
def fc(model):
    """In play; kicking off now; upcoming; upcoming without odds; odds but no kick-off time."""
    fixtures = pd.DataFrame(
        [
            ("2027-01-02T17:30:00Z", "a", "b"),
            ("2027-01-02T18:30:00Z", "c", "d"),
            ("2027-01-03T14:00:00Z", "a", "e"),
            ("2027-01-10T14:00:00Z", "b", "d"),
            (None, "d", "e"),
        ],
        columns=["kickoff_utc", "home_id", "away_id"],
    ).assign(fixture_id=range(5), gw=19)
    market = fixtures.drop(index=3)[["home_id", "away_id"]].assign(
        p_home=0.3, p_draw=0.3, p_away=0.4, n_books=12
    )
    return forecast(model, fixtures, market, BlendConfig())


def test_raw_columns_come_from_the_unadjusted_model(model, fc):
    np.testing.assert_allclose(fc[RAW_COLS], model_probs(model, fc))
    # The odds disagree with the model, so the nudged p_model_* must not be what gets logged.
    row = predictions.snapshot(fc, NOW).iloc[0]
    game = fc[fc.kickoff_utc == row.kickoff_utc].iloc[0]
    assert row.p_raw_home == game.p_raw_home
    assert abs(row.p_raw_home - game.p_model_home) > 0.05
    assert row.p_blend_home == game.p_home
    assert row.p_market_home == game[MARKET_COLS[0]]


def test_snapshot_only_keeps_matches_with_odds_that_have_not_kicked_off(fc):
    rows = predictions.snapshot(fc, NOW)
    assert list(zip(rows.home_id, rows.away_id, strict=True)) == [("a", "e")]
    assert list(rows.columns) == predictions.COLUMNS
    assert rows.logged_utc[0] == "2027-01-02T18:30:00Z"
    assert rows.n_books[0] == 12
    for cols in predictions.LOG_COLS.values():
        assert rows[cols].sum(axis=1)[0] == pytest.approx(1.0)


def test_append_never_changes_existing_rows(fc, tmp_path):
    path = tmp_path / "predictions" / "2627.csv"
    predictions.append(predictions.snapshot(fc, NOW), path)
    before = path.read_bytes()
    predictions.append(predictions.snapshot(fc, NOW + timedelta(hours=1)), path)
    after = path.read_bytes()
    assert after.startswith(before) and len(after) > len(before)
    assert len(pd.read_csv(path)) == 2  # one header, one row per run


def test_append_refuses_a_file_with_other_columns(fc, tmp_path):
    path = tmp_path / "2627.csv"
    path.write_text("something,else\n1,2\n")
    with pytest.raises(ValueError, match="different columns"):
        predictions.append(predictions.snapshot(fc, NOW), path)
    assert path.read_text() == "something,else\n1,2\n"


def test_stale_odds():
    odds = pd.DataFrame({"fetched_at": ["2026-12-30T06:00:00+00:00", "2027-01-02T18:00:00+00:00"]})
    assert not predictions.odds_are_stale(odds, NOW)
    assert predictions.odds_are_stale(odds, NOW + timedelta(days=1))


def _row(logged, kickoff, home, away, raw_home):
    return {
        "logged_utc": logged,
        "kickoff_utc": kickoff,
        "home_id": home,
        "away_id": away,
        "p_raw_home": raw_home,
        "p_raw_draw": 0.25,
        "p_raw_away": 0.75 - raw_home,
        "p_blend_home": 0.5,
        "p_blend_draw": 0.25,
        "p_blend_away": 0.25,
        "p_market_home": 0.4,
        "p_market_draw": 0.2,
        "p_market_away": 0.4,
        "n_books": 10,
    }


def test_scores_the_last_row_before_the_actual_kickoff():
    log = pd.DataFrame(
        [
            _row("2027-01-01T06:00:00Z", "2027-01-03T14:00:00Z", "a", "b", 0.1),
            _row("2027-01-03T13:59:59Z", "2027-01-03T14:00:00Z", "a", "b", 0.5),
            _row("2027-01-03T14:00:00Z", "2027-01-03T14:00:00Z", "a", "b", 0.7),  # too late
            # Brought forward a day after it was logged: the second row was after kick-off.
            _row("2027-01-01T06:00:00Z", "2027-01-05T20:00:00Z", "c", "d", 0.2),
            _row("2027-01-05T06:00:00Z", "2027-01-05T20:00:00Z", "c", "d", 0.6),
            _row("2027-01-01T06:00:00Z", "2027-01-09T15:00:00Z", "e", "a", 0.3),  # not played
        ]
    )
    results = pd.DataFrame(
        [("2027-01-03T14:00:00Z", "a", "b", 2, 0), ("2027-01-04T20:00:00Z", "c", "d", 1, 1)],
        columns=["kickoff_utc", "home_id", "away_id", "home_score", "away_score"],
    )
    scored = predictions.last_before_kickoff(log, results)
    assert list(scored.p_raw_home) == [0.5, 0.2]
    assert list(scored.result) == ["H", "D"]

    table = predictions.score_table(scored).set_index("forecast")
    assert table.log_loss["raw"] == pytest.approx(-np.log([0.5, 0.25]).mean())
    assert table.log_loss["market"] == pytest.approx(-np.log([0.4, 0.2]).mean())
    assert (table.n == 2).all()
