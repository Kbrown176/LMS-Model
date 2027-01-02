"""Splitting the gap to closing odds: labels, sums that must add up, and the error checks."""

import numpy as np
import pandas as pd
import pytest

from lms import betting, breakdown

RNG = np.random.default_rng(3)
N = 600


def _probs(n, spread=0.5):
    z = RNG.normal(0, spread, (n, 3)) + [0.4, 0.0, 0.1]
    p = np.exp(z)
    return p / p.sum(axis=1, keepdims=True)


@pytest.fixture(scope="module")
def frame():
    """Matches whose results are drawn from the closing odds, with a noisier model."""
    market = _probs(N)
    model = market * np.exp(RNG.normal(0, 0.3, (N, 3)))
    model /= model.sum(axis=1, keepdims=True)
    result = [RNG.choice(["H", "D", "A"], p=q) for q in market]
    teams = np.array([f"t{i}" for i in range(20)])
    home = RNG.integers(20, size=N)
    return pd.DataFrame(
        {
            "season": np.where(np.arange(N) < N // 2, "2425", "2526"),
            "date": pd.to_datetime("2024-08-10") + pd.to_timedelta(np.arange(N), unit="D"),
            "home_id": teams[home],
            "away_id": teams[(home + 1 + RNG.integers(18, size=N)) % 20],
            "result": result,
            **{c: model[:, i] for i, c in enumerate(breakdown.MODEL)},
            **{c: market[:, i] for i, c in enumerate(breakdown.CLOSING)},
        }
    )


def _matches(rows):
    return pd.DataFrame(rows, columns=["season", "division", "home_id"])


@pytest.fixture(scope="module")
def annotated(frame):
    clubs = [(s, "E0", f"t{i}") for s in ("2324", "2425", "2526") for i in range(20)]
    return breakdown.annotate(frame, _matches(clubs), "E0")


def test_slices_add_up_to_the_whole_gap(annotated):
    for column in ("favourite", "side", "clubs", "month"):
        s = breakdown.split(annotated, column, n_boot=50)
        assert s.matches.sum() == N
        assert s.match_share.sum() == pytest.approx(1)
        assert s.gap_share.sum() == pytest.approx(1)


def test_gap_splits_exactly_into_draw_and_winner(annotated):
    df = annotated
    y = df.result.map({"H": 0, "D": 1, "A": 2}).to_numpy()
    p, m = df[breakdown.MODEL].to_numpy(), df[breakdown.CLOSING].to_numpy()

    def winner_loss(q):  # of the matches that weren't drawn, who won?
        row = np.arange(N)
        return np.where(y == 1, 0, -np.log(q[row, y] / (1 - q[:, 1])))

    np.testing.assert_allclose(df.gap, df.gap_draw + winner_loss(p) - winner_loss(m))


def test_club_labels():
    matches = _matches(
        [("2425", "E0", "top"), ("2425", "E0", "down"), ("2425", "E1", "up"), ("2425", "E1", "mid")]
    )
    games = pd.DataFrame(
        [("top", "up"), ("down", "mid"), ("mid", "new"), ("down", "new"), ("mid", "mid2")],
        columns=["home_id", "away_id"],
    ).assign(season="2526")
    assert breakdown.club_labels(games[:1], matches, "E0") == ["promoted club"]
    assert breakdown.club_labels(games[1:4], matches, "E1") == [
        "relegated club",
        "promoted club",
        "promoted club",
    ]
    settled = games[:1].assign(home_id="top", away_id="down")
    assert breakdown.club_labels(settled, matches, "E0") == ["neither"]


def test_promoted_win_rates():
    matches = _matches([("2425", "E0", "top"), ("2425", "E1", "up")])
    games = pd.DataFrame(
        {
            "season": "2526",
            "month": ["Aug", "Sep", "Sep"],
            "home_id": ["up", "top", "up"],
            "away_id": ["top", "up", "top"],
            "result": ["A", "A", "D"],
            "p_home": [0.5, 0.6, 0.4],
            "p_away": [0.2, 0.3, 0.3],
            "m_home": [0.4, 0.7, 0.3],
            "m_away": [0.3, 0.1, 0.4],
        }
    )
    r = breakdown.promoted_win_rates(games, matches, "E0").set_index("when")
    assert list(r.loc["August", ["model", "closing", "actual", "games"]]) == [0.5, 0.4, 0, 1]
    assert r.loc["rest of season", "model"] == pytest.approx((0.3 + 0.4) / 2)
    assert r.loc["rest of season", "actual"] == 0.5


def test_a_planted_weakness_stands_out(frame):
    clubs = _matches([("2425", "E0", "t0"), ("2425", "E1", "t1")])
    bad = frame.copy()
    october = bad.date.dt.month == 10
    worse = bad.loc[october, breakdown.MODEL].to_numpy() ** 3  # wildly overconfident
    bad.loc[october, breakdown.MODEL] = worse / worse.sum(axis=1, keepdims=True)
    s = breakdown.split(breakdown.annotate(bad, clubs, "E0"), "month", n_boot=500)
    s = s.set_index("slice")
    assert s.v_rest["Oct"][1] > 0  # its whole interval is above zero
    assert s.gap_share["Oct"] > 2 * s.match_share["Oct"]


def test_recalibration_undoes_overconfidence_but_not_noise(frame, annotated):
    market = frame[breakdown.CLOSING].to_numpy()
    sharp = market**2 / (market**2).sum(axis=1, keepdims=True)
    overconfident = frame.assign(**dict(zip(breakdown.MODEL, sharp.T, strict=True)))
    y = frame.result.map({"H": 0, "D": 1, "A": 2}).to_numpy()
    best = -np.log(market[np.arange(N), y]).mean()
    assert breakdown.recalibrated_loss(overconfident) <= best + 1e-4
    assert breakdown.recalibrated_loss(annotated) > best  # random errors can't be undone


def test_season_long_share_separates_misrated_clubs_from_noise(frame):
    bias = pd.Series(np.linspace(-0.15, 0.15, 20), index=[f"t{i}" for i in range(20)])
    d = (frame.home_id.map(bias) - frame.away_id.map(bias)).to_numpy() / 2
    fixed = frame.assign(
        p_home=frame.m_home + d / 2, p_draw=frame.m_draw, p_away=frame.m_away - d / 2
    )
    assert breakdown.season_long_share(fixed) == pytest.approx(1)
    assert breakdown.season_long_share(frame) < 0.2


def test_draw_rates(annotated):
    d = breakdown.draw_rates(annotated, n_boot=50)
    assert d.matches.iloc[0] == N == d.matches.iloc[1:].sum()
    assert d.actual.iloc[0][0] == pytest.approx((annotated.result == "D").mean())
    assert d.model.iloc[0] == pytest.approx(annotated.p_draw.mean())


def test_report_keeps_the_written_findings():
    first = betting.merge("", "tables v1\n")
    written = first.replace(betting.MARKER, "My findings.\n\n" + betting.MARKER)
    second = betting.merge(written, "tables v2\n")
    assert "My findings." in second and "tables v2" in second and "v1" not in second
    assert betting.merge(second, "tables v2\n") == second
