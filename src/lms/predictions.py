"""Forecasts logged before kick-off, and how they scored.

Every other accuracy number in this project replays the past, where a leak or a bit of
over-tuning can flatter the model. This log can't be replayed: each row is written before the
match and committed to git, so the forecast is fixed before the result exists.

Three forecasts are stored per match:
  p_raw_*     the model on results alone, before it has seen any odds
  p_blend_*   what the picks use: odds-adjusted ratings, blended with the odds
  p_market_*  the bookmakers, de-vigged and averaged

The file is append-only. Logging a match again adds a row; `last_before_kickoff` picks the one
that counts.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from lms.calibration import score
from lms.forecast import MARKET_COLS, PROB_COLS, RAW_COLS

SIDES = ("home", "draw", "away")
LOG_COLS = {name: [f"p_{name}_{side}" for side in SIDES] for name in ("raw", "blend", "market")}
COLUMNS = [
    "logged_utc",
    "kickoff_utc",
    "home_id",
    "away_id",
    *LOG_COLS["raw"],
    *LOG_COLS["blend"],
    *LOG_COLS["market"],
    "n_books",
]

# Rows can't be corrected later, so don't stamp old prices with a new time.
MAX_ODDS_AGE = timedelta(hours=6)


def odds_are_stale(odds: pd.DataFrame, now: datetime) -> bool:
    return now - pd.to_datetime(odds.fetched_at, utc=True).max() > MAX_ODDS_AGE


def snapshot(fc: pd.DataFrame, now: datetime) -> pd.DataFrame:
    """Rows to log from a `forecast()` frame: fixtures with odds that haven't kicked off.

    FPL lists a match as unfinished while it's being played, so the kick-off time is checked
    here rather than relying on `fc` holding only future games.
    """
    kickoff = pd.to_datetime(fc.kickoff_utc, utc=True)  # unscheduled = NaT, never > now
    games = fc[(kickoff > now) & fc.m_home.notna()].sort_values("kickoff_utc", kind="stable")
    source = {"raw": RAW_COLS, "blend": PROB_COLS, "market": MARKET_COLS}
    rows = games.rename(
        columns={old: new for k in source for old, new in zip(source[k], LOG_COLS[k], strict=True)}
    )
    rows["logged_utc"] = now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return rows[COLUMNS].astype({"n_books": int}).reset_index(drop=True)


def append(rows: pd.DataFrame, path: Path) -> None:
    """Add rows to the end of the log. Existing bytes are never rewritten."""
    new = not path.exists()
    if not new:
        with path.open() as f:
            header = f.readline().strip().split(",")
        if header != COLUMNS:
            raise ValueError(f"{path} has different columns; not appending to it.")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(path, mode="a", header=new, index=False, float_format="%.6f", lineterminator="\n")


def last_before_kickoff(log: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    """One row per finished match: the last forecast logged before it actually kicked off.

    Uses the kick-off time in `results`, not the one logged, because matches get moved.
    """
    df = log.rename(columns={"kickoff_utc": "kickoff_logged"}).merge(
        results, on=["home_id", "away_id"]
    )
    logged = pd.to_datetime(df.logged_utc, utc=True)
    df = df[logged < pd.to_datetime(df.kickoff_utc, utc=True)]
    df = df.sort_values("logged_utc", kind="stable").groupby(["home_id", "away_id"]).tail(1)
    df["result"] = np.select(
        [df.home_score > df.away_score, df.home_score == df.away_score], ["H", "D"], "A"
    )
    return df.sort_values("kickoff_utc", kind="stable", ignore_index=True)


def score_table(scored: pd.DataFrame) -> pd.DataFrame:
    """Log-loss and Brier for each logged forecast, on the same matches."""
    rows = []
    for name, cols in LOG_COLS.items():
        preds = scored.rename(columns=dict(zip(cols, PROB_COLS, strict=True)))
        s = score(preds, "model")
        rows.append({"forecast": name, "log_loss": s.log_loss, "brier": s.brier, "n": s.n})
    return pd.DataFrame(rows)
