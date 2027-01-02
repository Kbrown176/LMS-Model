# Model calibration

Walk-forward test on 1320 Premier League matches (2023/24, 2024/25, 2025/26, 2026/27). The model is refitted every week on earlier matches only, then compared with de-vigged average closing odds.

Settings: half-life 270 days, ridge 1. Lower log-loss and Brier are better.

## Overall

| forecast | log_loss | brier | matches |
|---|---|---|---|
| model | 0.9891 | 0.5903 | 1320 |
| market | 0.9682 | 0.5758 | 1320 |

## By season (log-loss)

| season | matches | model | market |
|---|---|---|---|
| 2023/24 | 380 | 0.9330 | 0.9007 |
| 2024/25 | 380 | 0.9759 | 0.9667 |
| 2025/26 | 380 | 1.0431 | 1.0118 |
| 2026/27 | 180 | 1.0211 | 1.0221 |

## Win-probability calibration

Every team in every match, bucketed by the model's win probability. `actual` is how often those teams won.

| bucket | n | model | market | actual |
|---|---|---|---|---|
| (-0.001, 0.3] | 918 | 0.197 | 0.196 | 0.183 |
| (0.3, 0.4] | 555 | 0.347 | 0.343 | 0.346 |
| (0.4, 0.5] | 479 | 0.447 | 0.444 | 0.436 |
| (0.5, 0.6] | 334 | 0.548 | 0.544 | 0.524 |
| (0.6, 0.7] | 224 | 0.647 | 0.642 | 0.638 |
| (0.7, 0.8] | 91 | 0.747 | 0.737 | 0.714 |
| (0.8, 1.0] | 39 | 0.848 | 0.821 | 0.923 |

## Promoted clubs (first PL season)

| promoted | n | model | market | actual |
|---|---|---|---|---|
| False | 2244 | 0.415 | 0.411 | 0.410 |
| True | 396 | 0.216 | 0.214 | 0.174 |

Learned promotion adjustment (log goals, applied to promoted clubs): attack -0.077, defence -0.157. Dixon-Coles rho -0.056.

## Tuning grid

| half_life_days | ridge | log_loss | brier |
|---|---|---|---|
| 270 | 1.0000 | 0.9840 | 0.5866 |
| 270 | 0.3000 | 0.9841 | 0.5867 |
| 365 | 1.0000 | 0.9844 | 0.5869 |
| 365 | 3.0000 | 0.9844 | 0.5869 |
| 270 | 3.0000 | 0.9845 | 0.5869 |
| 365 | 0.3000 | 0.9846 | 0.5871 |
| 180 | 0.3000 | 0.9850 | 0.5873 |
| 180 | 1.0000 | 0.9852 | 0.5874 |
| 180 | 3.0000 | 0.9861 | 0.5879 |
| 120 | 0.3000 | 0.9882 | 0.5894 |

## Market blend

Walk-forward on the tuning seasons. Each week that week's closing odds stand in for the odds you'd see; team ratings are nudged towards them (`adjust_ridge`, inf = no nudge), then blended with this week's odds (`market_weight`, 0 = model only, 1 = market only).

### This week (odds available)

| adjust_ridge | market_weight | log_loss | n |
|---|---|---|---|
| inf | 1.0000 | 0.9597 | 1140 |
| 0.0100 | 0.7000 | 0.9601 | 1140 |
| 0.0300 | 0.7000 | 0.9601 | 1140 |
| 0.1000 | 0.7000 | 0.9604 | 1140 |
| 0.0100 | 0.5000 | 0.9604 | 1140 |
| 0.0300 | 0.5000 | 0.9605 | 1140 |
| 0.0100 | 0.3000 | 0.9609 | 1140 |
| 0.3000 | 0.7000 | 0.9610 | 1140 |
| 0.1000 | 0.5000 | 0.9610 | 1140 |
| 0.0300 | 0.3000 | 0.9611 | 1140 |
| 0.1000 | 0.3000 | 0.9617 | 1140 |
| 0.0100 | 0.0000 | 0.9618 | 1140 |
| 0.0300 | 0.0000 | 0.9620 | 1140 |
| 0.3000 | 0.5000 | 0.9621 | 1140 |
| 0.1000 | 0.0000 | 0.9631 | 1140 |
| 0.3000 | 0.3000 | 0.9636 | 1140 |
| inf | 0.7000 | 0.9638 | 1140 |
| 0.3000 | 0.0000 | 0.9662 | 1140 |
| inf | 0.5000 | 0.9680 | 1140 |
| inf | 0.3000 | 0.9735 | 1140 |
| inf | 0.0000 | 0.9840 | 1140 |

### 2-9 weeks ahead (no odds yet)

| adjust_ridge | log_loss | n |
|---|---|---|
| 0.0300 | 0.9910 | 7806 |
| 0.0100 | 0.9912 | 7806 |
| 0.1000 | 0.9912 | 7806 |
| 0.3000 | 0.9923 | 7806 |
| inf | 0.9989 | 7806 |
