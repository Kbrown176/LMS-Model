# Model against the market

Walk-forward test of whether the raw model, which never sees odds, could have bet profitably. Brackets are 95% intervals from resampling whole matchweeks.

## Log-loss

`pre` is the average pre-match price (Friday afternoon for weekend games, Tuesday afternoon for midweek) and `close` the average closing price, both de-vigged. Lower is better, so a positive gap means the model is worse.

| division | seasons | matches | model | pre | close | model - pre | model - close |
|---|---|---|---|---|---|---|---|
| Premier League | 2022/23 | 380 | 0.9921 | 0.9658 | 0.9620 | +0.0263 (+0.0095 to +0.0437) | +0.0300 (+0.0129 to +0.0479) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 1140 | 0.9840 | 0.9650 | 0.9597 | +0.0190 (+0.0105 to +0.0278) | +0.0243 (+0.0144 to +0.0342) |
| Premier League | 2026/27 so far | 180 | 1.0210 | 1.0230 | 1.0221 | -0.0019 (-0.0199 to +0.0160) | -0.0010 (-0.0207 to +0.0191) |
| Championship | 2022/23 | 552 | 1.0717 | 1.0565 | 1.0572 | +0.0151 (-0.0064 to +0.0374) | +0.0145 (-0.0087 to +0.0379) |
| Championship | 2023/24 to 2025/26 (tuned on) | 1656 | 1.0471 | 1.0281 | 1.0260 | +0.0190 (+0.0109 to +0.0276) | +0.0212 (+0.0120 to +0.0306) |
| Championship | 2026/27 so far | 288 | 1.0866 | 1.0551 | 1.0524 | +0.0314 (+0.0101 to +0.0536) | +0.0341 (+0.0122 to +0.0575) |

## Flat stakes

One unit on the biggest edge in each match, if model probability x average pre-match price is above 1 + threshold. `CLV` is closing line value, the main result. `move` is how far the market moved towards the bet before kick-off; no skill gives about 0.

| division | seasons | threshold | bets | CLV | move | yield | max drawdown (units) |
|---|---|---|---|---|---|---|---|
| Premier League | 2022/23 | 0% | 342 (314 to 375) | -3.6% (-4.5 to -2.7) | +0.3% (-0.6 to +1.3) | -10.3% (-24.5 to +5.4) | 45 (17 to 88) |
| Premier League | 2022/23 | 2% | 321 (293 to 353) | -3.5% (-4.5 to -2.5) | +0.4% (-0.6 to +1.4) | -9.8% (-24.3 to +6.8) | 39 (16 to 84) |
| Premier League | 2022/23 | 5% | 271 (240 to 304) | -3.5% (-4.6 to -2.4) | +0.4% (-0.7 to +1.6) | -8.3% (-24.1 to +9.9) | 33 (13 to 71) |
| Premier League | 2022/23 | 10% | 211 (183 to 239) | -3.3% (-4.7 to -1.9) | +0.6% (-0.8 to +2.0) | -11.8% (-30.7 to +9.9) | 37 (14 to 69) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 0% | 1002 (943 to 1065) | -4.9% (-5.4 to -4.4) | -0.3% (-0.9 to +0.2) | -11.2% (-22.2 to +0.0) | 134 (55 to 233) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 2% | 899 (839 to 963) | -4.8% (-5.4 to -4.3) | -0.3% (-0.9 to +0.3) | -12.5% (-23.9 to -0.8) | 132 (55 to 225) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 5% | 751 (696 to 811) | -4.9% (-5.5 to -4.2) | -0.3% (-1.0 to +0.4) | -11.9% (-24.7 to +1.3) | 111 (45 to 195) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 10% | 565 (524 to 609) | -4.7% (-5.4 to -3.9) | -0.1% (-0.9 to +0.7) | -15.9% (-31.2 to +0.5) | 106 (45 to 184) |
| Premier League | 2026/27 so far | 0% | 136 (122 to 154) | -5.0% (-6.3 to -3.5) | +1.1% (-0.3 to +2.7) | -11.3% (-33.8 to +13.1) | 26 (8 to 47) |
| Premier League | 2026/27 so far | 2% | 112 (99 to 129) | -5.1% (-6.5 to -3.4) | +1.0% (-0.5 to +2.8) | -5.3% (-29.5 to +21.3) | 14 (6 to 35) |
| Premier League | 2026/27 so far | 5% | 84 (67 to 103) | -4.4% (-6.2 to -2.3) | +1.7% (-0.2 to +3.9) | -2.4% (-27.1 to +30.4) | 12 (4 to 28) |
| Premier League | 2026/27 so far | 10% | 56 (43 to 68) | -4.0% (-6.6 to -1.2) | +2.1% (-0.7 to +5.0) | -14.8% (-48.6 to +21.2) | 13 (4 to 29) |
| Championship | 2022/23 | 0% | 490 (423 to 556) | -5.8% (-6.4 to -5.0) | -0.7% (-1.4 to +0.1) | +6.7% (-6.0 to +20.0) | 13 (9 to 52) |
| Championship | 2022/23 | 2% | 462 (398 to 526) | -5.8% (-6.5 to -5.0) | -0.7% (-1.4 to +0.1) | +5.0% (-8.0 to +18.8) | 13 (9 to 53) |
| Championship | 2022/23 | 5% | 390 (335 to 445) | -5.8% (-6.5 to -4.9) | -0.7% (-1.5 to +0.2) | +2.9% (-12.1 to +17.7) | 17 (9 to 62) |
| Championship | 2022/23 | 10% | 289 (246 to 331) | -6.0% (-6.9 to -5.1) | -1.0% (-1.9 to +0.0) | +3.5% (-17.1 to +23.7) | 17 (9 to 61) |
| Championship | 2023/24 to 2025/26 (tuned on) | 0% | 1367 (1260 to 1477) | -6.1% (-6.5 to -5.6) | -0.6% (-1.0 to -0.1) | -11.8% (-19.8 to -4.4) | 166 (81 to 272) |
| Championship | 2023/24 to 2025/26 (tuned on) | 2% | 1216 (1118 to 1319) | -6.1% (-6.6 to -5.7) | -0.7% (-1.2 to -0.2) | -13.3% (-22.1 to -4.8) | 168 (82 to 271) |
| Championship | 2023/24 to 2025/26 (tuned on) | 5% | 1025 (935 to 1121) | -6.1% (-6.6 to -5.6) | -0.7% (-1.2 to -0.1) | -13.2% (-22.3 to -4.5) | 141 (68 to 232) |
| Championship | 2023/24 to 2025/26 (tuned on) | 10% | 746 (678 to 819) | -6.2% (-6.8 to -5.4) | -0.7% (-1.4 to +0.1) | -15.3% (-26.2 to -4.4) | 119 (56 to 200) |
| Championship | 2026/27 so far | 0% | 229 (191 to 269) | -7.4% (-8.3 to -6.4) | -1.2% (-2.1 to -0.2) | -28.3% (-47.1 to -11.2) | 65 (31 to 108) |
| Championship | 2026/27 so far | 2% | 202 (170 to 236) | -7.3% (-8.1 to -6.3) | -1.1% (-2.0 to -0.1) | -28.7% (-47.2 to -12.7) | 58 (29 to 95) |
| Championship | 2026/27 so far | 5% | 164 (138 to 192) | -7.2% (-8.1 to -6.1) | -1.0% (-1.9 to +0.1) | -30.0% (-53.0 to -9.3) | 49 (22 to 83) |
| Championship | 2026/27 so far | 10% | 114 (93 to 136) | -7.2% (-8.5 to -5.7) | -1.0% (-2.3 to +0.6) | -31.4% (-59.6 to -3.0) | 36 (15 to 66) |

## Same bets at the best price

The bets above, settled at the highest pre-match price any bookmaker offered. This assumes an account everywhere, no stake limits and always finding the top price, so treat it as a ceiling. CLV rises with the threshold here even for random picks: a higher threshold means longer odds, and long odds differ most between bookmakers.

| division | seasons | threshold | bets | CLV | yield |
|---|---|---|---|---|---|
| Premier League | 2022/23 | 0% | 342 (314 to 375) | +1.3% (+0.1 to +2.7) | -6.5% (-21.5 to +10.3) |
| Premier League | 2022/23 | 2% | 321 (293 to 353) | +1.5% (+0.2 to +3.0) | -5.8% (-21.2 to +11.8) |
| Premier League | 2022/23 | 5% | 271 (240 to 304) | +1.8% (+0.2 to +3.4) | -4.1% (-20.9 to +15.3) |
| Premier League | 2022/23 | 10% | 211 (183 to 239) | +2.3% (+0.4 to +4.3) | -7.6% (-27.7 to +15.6) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 0% | 1002 (943 to 1065) | +0.3% (-0.3 to +0.9) | -7.0% (-18.7 to +5.0) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 2% | 899 (839 to 963) | +0.5% (-0.2 to +1.1) | -8.3% (-20.5 to +4.3) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 5% | 751 (696 to 811) | +0.7% (+0.0 to +1.4) | -7.5% (-21.1 to +6.6) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 10% | 565 (524 to 609) | +1.3% (+0.5 to +2.2) | -11.5% (-27.9 to +6.3) |
| Premier League | 2026/27 so far | 0% | 136 (122 to 154) | +0.6% (-1.0 to +2.3) | -6.8% (-30.3 to +18.6) |
| Premier League | 2026/27 so far | 2% | 112 (99 to 129) | +0.7% (-1.2 to +2.9) | -0.4% (-26.0 to +27.8) |
| Premier League | 2026/27 so far | 5% | 84 (67 to 103) | +1.9% (-0.5 to +4.9) | +3.2% (-23.5 to +37.9) |
| Premier League | 2026/27 so far | 10% | 56 (43 to 68) | +3.0% (-0.7 to +7.0) | -8.6% (-45.4 to +30.2) |
| Championship | 2022/23 | 0% | 490 (423 to 556) | -0.9% (-1.6 to -0.1) | +12.3% (-1.2 to +26.3) |
| Championship | 2022/23 | 2% | 462 (398 to 526) | -0.8% (-1.6 to -0.0) | +10.5% (-3.3 to +25.0) |
| Championship | 2022/23 | 5% | 390 (335 to 445) | -0.7% (-1.5 to +0.2) | +8.5% (-7.5 to +24.1) |
| Championship | 2022/23 | 10% | 289 (246 to 331) | -0.8% (-1.7 to +0.2) | +9.2% (-12.7 to +30.6) |
| Championship | 2023/24 to 2025/26 (tuned on) | 0% | 1367 (1260 to 1477) | -1.3% (-1.8 to -0.8) | -7.5% (-16.0 to +0.4) |
| Championship | 2023/24 to 2025/26 (tuned on) | 2% | 1216 (1118 to 1319) | -1.2% (-1.8 to -0.7) | -9.0% (-18.3 to +0.1) |
| Championship | 2023/24 to 2025/26 (tuned on) | 5% | 1025 (935 to 1121) | -1.1% (-1.7 to -0.4) | -8.8% (-18.5 to +0.5) |
| Championship | 2023/24 to 2025/26 (tuned on) | 10% | 746 (678 to 819) | -0.8% (-1.6 to +0.1) | -10.6% (-22.4 to +1.0) |
| Championship | 2026/27 so far | 0% | 229 (191 to 269) | -2.7% (-3.8 to -1.5) | -25.1% (-44.9 to -7.1) |
| Championship | 2026/27 so far | 2% | 202 (170 to 236) | -2.4% (-3.5 to -1.1) | -25.4% (-44.9 to -8.4) |
| Championship | 2026/27 so far | 5% | 164 (138 to 192) | -2.1% (-3.2 to -0.7) | -26.6% (-50.8 to -4.6) |
| Championship | 2026/27 so far | 10% | 114 (93 to 136) | -1.4% (-3.1 to +0.7) | -27.4% (-57.5 to +2.9) |

## Quarter Kelly

The same bets, staking a quarter of Kelly on the bankroll at the start of each matchweek. Each block of seasons starts from 100. `CLV` is weighted by stake.

| division | seasons | threshold | bets | CLV | yield | max drawdown | final bankroll |
|---|---|---|---|---|---|---|---|
| Premier League | 2022/23 | 0% | 342 (314 to 375) | -4.5% (-5.6 to -3.8) | -6.4% (-21.4 to +8.9) | 70.1% (28.0 to 86.3) | 58 (16 to 207) |
| Premier League | 2022/23 | 2% | 321 (293 to 353) | -4.5% (-5.6 to -3.7) | -6.4% (-21.5 to +8.8) | 69.8% (28.0 to 86.1) | 58 (16 to 204) |
| Premier League | 2022/23 | 5% | 271 (240 to 304) | -4.5% (-5.7 to -3.7) | -5.7% (-21.2 to +10.1) | 67.7% (26.4 to 84.1) | 63 (18 to 213) |
| Premier League | 2022/23 | 10% | 211 (183 to 239) | -4.4% (-5.8 to -3.6) | -7.7% (-25.6 to +9.7) | 69.8% (27.1 to 84.5) | 58 (18 to 186) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 0% | 1002 (943 to 1065) | -4.3% (-5.4 to -3.7) | -9.6% (-28.9 to -3.6) | 95.3% (72.1 to 99.1) | 7 (1 to 47) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 2% | 899 (839 to 963) | -4.3% (-5.4 to -3.7) | -9.6% (-29.1 to -3.8) | 95.2% (71.8 to 99.1) | 7 (1 to 47) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 5% | 751 (696 to 811) | -4.3% (-5.4 to -3.6) | -10.0% (-30.4 to -3.6) | 94.7% (70.2 to 99.0) | 8 (1 to 50) |
| Premier League | 2023/24 to 2025/26 (tuned on) | 10% | 565 (524 to 609) | -4.2% (-5.4 to -3.4) | -9.8% (-33.4 to -3.1) | 93.1% (65.5 to 98.7) | 10 (2 to 61) |
| Premier League | 2026/27 so far | 0% | 136 (122 to 154) | -4.1% (-6.2 to -1.8) | -6.8% (-32.0 to +22.0) | 21.7% (8.0 to 47.1) | 90 (56 to 141) |
| Premier League | 2026/27 so far | 2% | 112 (99 to 129) | -4.0% (-6.2 to -1.7) | -5.9% (-31.4 to +23.4) | 21.4% (7.7 to 46.2) | 91 (57 to 143) |
| Premier League | 2026/27 so far | 5% | 84 (67 to 103) | -3.9% (-6.2 to -1.3) | -5.5% (-32.6 to +26.5) | 20.9% (7.7 to 45.6) | 92 (58 to 145) |
| Premier League | 2026/27 so far | 10% | 56 (43 to 68) | -3.8% (-6.7 to -0.7) | -9.3% (-46.2 to +25.5) | 20.8% (6.7 to 44.1) | 90 (59 to 138) |
| Championship | 2022/23 | 0% | 490 (423 to 556) | -5.2% (-6.3 to -4.3) | -16.4% (-36.6 to +13.2) | 85.4% (37.8 to 99.0) | 28 (1 to 388) |
| Championship | 2022/23 | 2% | 462 (398 to 526) | -5.2% (-6.3 to -4.3) | -16.6% (-36.8 to +13.2) | 85.5% (37.9 to 99.0) | 28 (1 to 385) |
| Championship | 2022/23 | 5% | 390 (335 to 445) | -5.2% (-6.4 to -4.3) | -18.8% (-40.0 to +12.7) | 86.2% (38.4 to 99.2) | 25 (1 to 354) |
| Championship | 2022/23 | 10% | 289 (246 to 331) | -5.3% (-6.6 to -4.3) | -17.3% (-41.5 to +16.2) | 82.9% (35.8 to 98.9) | 31 (1 to 403) |
| Championship | 2023/24 to 2025/26 (tuned on) | 0% | 1367 (1260 to 1477) | -6.3% (-7.0 to -5.0) | -11.6% (-33.3 to -6.3) | 99.0% (90.3 to 99.9) | 1 (0 to 14) |
| Championship | 2023/24 to 2025/26 (tuned on) | 2% | 1216 (1118 to 1319) | -6.3% (-7.0 to -5.0) | -11.7% (-33.7 to -6.4) | 99.0% (90.4 to 99.9) | 1 (0 to 14) |
| Championship | 2023/24 to 2025/26 (tuned on) | 5% | 1025 (935 to 1121) | -6.3% (-7.1 to -5.0) | -12.2% (-34.3 to -6.4) | 98.8% (89.4 to 99.9) | 1 (0 to 15) |
| Championship | 2023/24 to 2025/26 (tuned on) | 10% | 746 (678 to 819) | -6.4% (-7.3 to -4.9) | -14.7% (-37.6 to -7.0) | 98.6% (88.2 to 99.8) | 2 (0 to 17) |
| Championship | 2026/27 so far | 0% | 229 (191 to 269) | -6.1% (-8.4 to -5.3) | -44.5% (-60.4 to -13.4) | 74.1% (45.8 to 89.3) | 26 (11 to 61) |
| Championship | 2026/27 so far | 2% | 202 (170 to 236) | -6.1% (-8.4 to -5.3) | -45.2% (-61.1 to -13.8) | 74.2% (46.2 to 89.3) | 26 (11 to 61) |
| Championship | 2026/27 so far | 5% | 164 (138 to 192) | -6.0% (-8.5 to -5.2) | -46.3% (-64.4 to -12.4) | 73.9% (44.1 to 89.3) | 27 (11 to 65) |
| Championship | 2026/27 so far | 10% | 114 (93 to 136) | -6.0% (-8.7 to -4.9) | -46.7% (-68.2 to -10.6) | 69.6% (39.1 to 86.6) | 32 (14 to 74) |

## Odds coverage

Matches with all three prices. Missing prices are left blank, never filled from another column. The newest Premier League results arrive from FPL a few days before their odds.

| division | season | matches | pre-match average | pre-match best | closing average |
|---|---|---|---|---|---|
| Premier League | 2022/23 | 380 | 380 | 380 | 380 |
| Premier League | 2023/24 | 380 | 380 | 380 | 380 |
| Premier League | 2024/25 | 380 | 380 | 380 | 380 |
| Premier League | 2025/26 | 380 | 380 | 380 | 380 |
| Premier League | 2026/27 | 187 | 180 | 180 | 180 |
| Championship | 2022/23 | 552 | 552 | 552 | 552 |
| Championship | 2023/24 | 552 | 552 | 552 | 552 |
| Championship | 2024/25 | 552 | 552 | 552 | 552 |
| Championship | 2025/26 | 552 | 552 | 552 | 552 |
| Championship | 2026/27 | 288 | 288 | 288 | 288 |
