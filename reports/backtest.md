# Backtest

Last Man Standing replayed over 2022/23, 2023/24, 2024/25, 2025/26. A competition starts at every gameweek with at least 12 left; each strategy picks until it runs out of lives (a draw or loss costs one) or makes 20 picks. The model is refitted before every gameweek on earlier results only, and that gameweek's closing odds stand in for the odds you'd see at the deadline.

Strategies:

- **optimiser H=n**: this project; best distinct-team plan over the next n gameweeks, play its first pick, re-plan next week
- **biggest favourite**: the unused team with the shortest odds this week
- **random**: any unused team (averaged over 20 runs)

`mean`/`median` = gameweeks survived. `vs favourite` = extra gameweeks survived in the same competitions, with a rough standard error (`se`; overlapping competitions make it optimistic).

| lives | strategy | competitions | mean | median | 5+ rounds | 10+ rounds | vs favourite | se |
|---|---|---|---|---|---|---|---|---|
| 1 | biggest favourite | 99 | 2.980 | 2.000 | 0.212 | 0.030 | 0.000 | 0.000 |
| 1 | optimiser H=3 | 99 | 2.899 | 2.000 | 0.232 | 0.040 | -0.081 | 0.295 |
| 1 | optimiser H=1 | 99 | 2.889 | 2.000 | 0.202 | 0.030 | -0.091 | 0.096 |
| 1 | optimiser H=5 | 99 | 2.616 | 2.000 | 0.202 | 0.010 | -0.364 | 0.345 |
| 1 | optimiser H=10 | 99 | 2.465 | 2.000 | 0.182 | 0.010 | -0.515 | 0.321 |
| 1 | optimiser H=12 | 99 | 2.242 | 2.000 | 0.152 | 0.000 | -0.737 | 0.310 |
| 1 | optimiser H=8 | 99 | 2.192 | 2.000 | 0.172 | 0.000 | -0.788 | 0.305 |
| 1 | optimiser H=15 | 99 | 1.970 | 2.000 | 0.091 | 0.000 | -1.010 | 0.289 |
| 1 | random | 1980 | 0.619 | 0.000 | 0.009 | 0.000 | -2.361 | 0.292 |
| 2 | optimiser H=10 | 99 | 5.929 | 5.000 | 0.586 | 0.152 | 0.374 | 0.356 |
| 2 | optimiser H=5 | 99 | 5.899 | 5.000 | 0.636 | 0.141 | 0.343 | 0.388 |
| 2 | optimiser H=12 | 99 | 5.596 | 5.000 | 0.576 | 0.111 | 0.040 | 0.343 |
| 2 | biggest favourite | 99 | 5.556 | 4.000 | 0.465 | 0.172 | 0.000 | 0.000 |
| 2 | optimiser H=3 | 99 | 5.556 | 5.000 | 0.576 | 0.141 | 0.000 | 0.312 |
| 2 | optimiser H=1 | 99 | 5.475 | 4.000 | 0.455 | 0.162 | -0.081 | 0.057 |
| 2 | optimiser H=8 | 99 | 5.384 | 5.000 | 0.545 | 0.111 | -0.172 | 0.360 |
| 2 | optimiser H=15 | 99 | 5.071 | 5.000 | 0.515 | 0.061 | -0.485 | 0.363 |
| 2 | random | 1980 | 2.174 | 2.000 | 0.065 | 0.000 | -3.381 | 0.364 |

## By season (mean gameweeks survived, H=8)

| lives | strategy | 2022/23 | 2023/24 | 2024/25 | 2025/26 |
|---|---|---|---|---|---|
| 1 | biggest favourite | 2.30 | 2.57 | 4.44 | 2.42 |
| 1 | optimiser H=8 | 2.30 | 2.35 | 2.81 | 1.31 |
| 2 | biggest favourite | 4.87 | 4.78 | 7.48 | 4.85 |
| 2 | optimiser H=8 | 6.22 | 4.87 | 5.93 | 4.54 |

## Reading it

- Compare `vs favourite` with its `se`. Four seasons of overlapping competitions can't separate strategies that are less than about one gameweek apart.
- The next gameweek's odds are left out because closing odds are set after this gameweek's results. The live planner does see early prices for next week, so this is slightly harsh on the optimiser.
- Gameweeks are rebuilt from dates, and where a cut falls depends on the order of same-day matches (fixed here as alphabetical). Other orders move the means by a few tenths of a gameweek.
- LMS is high-variance: even the best strategy is usually out within a handful of gameweeks with one life, and season-to-season swings are large.
