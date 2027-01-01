# Fourteen Nights | 2027-01-01 UTC

## Daily findings

812 games completed across 18 scored snapshots; 20 partial games saved. On 2027-01-01 UTC: 177 new games (35 large pool, 142 small pool).

**Small pool.** On 112 shared games, gpt-5.6-terra led with 510/896 (no change: 570). It fixed 103 faults and changed 163 healthy bookings. On 26 newly matched games it saved 117/208 versus 130 without changes.

**Large pool.** On 4 shared games, 2 models tied at 28/32 (no change: 20). Newly matched: 4 games (no change: 20/32).

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched leaderboards

Ranks use exact hits on complete sign-reversed pairs shared by every model in that pool. Newly matched hits count both games when the last model completes the pair, not just today's calls. Refit gives a solver the same readings and the exact rules that models did not receive. Small samples are descriptive, not evidence of general superiority.

### Small pool

![Actual hits on identical games versus no change](matched.svg)

Shared layouts: 56. No change: 570/896. Fixed checks plus solver: 637/896.

The solver protected 666/896 using measurements from **gpt-5.6-terra**. The model itself protected 510/896.

| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |
|---:|---|---:|---:|---:|---:|---:|
| 1 | gpt-5.6-terra | 510/896 | 117/208 | 4.58 | 666/896 | 10,288 |
| 2 | gpt-5.4-nano | 485/896 | 121/208 | 4.53 | 669/896 | 26,146 |
| 3 | gpt-5.6-luna | 455/896 | 108/208 | 4.23 | 655/896 | 29,422 |
| 4 | gpt-5.4-mini | 398/896 | 73/208 | 3.45 | 640/896 | 53,679 |
| 5 | gpt-4.1-mini | 354/896 | 85/208 | 3.16 | 641/896 | 2,854 |
| 6 | gpt-4o-mini | 284/896 | 54/208 | 2.50 | 636/896 | 2,787 |

### Large pool

Shared layouts: 2. No change: 20/32. Fixed checks plus solver: 30/32.

| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |
|---:|---|---:|---:|---:|---:|---:|
| 1 | gpt-6-astra | 28/32 | 28/32 | 7.12 | 30/32 | 13,476 |
| 1 | gpt-6.1-sol | 28/32 | 28/32 | 6.65 | 29/32 | 12,116 |
| 3 | gpt-5.1 | 27/32 | 27/32 | 7.08 | 30/32 | 68,590 |
| 4 | gpt-5.2 | 25/32 | 25/32 | 6.25 | 29/32 | 13,613 |
| 5 | gpt-5.4 | 23/32 | 23/32 | 5.81 | 29/32 | 70,260 |
| 5 | gpt-5.6-sol | 23/32 | 23/32 | 6.22 | 28/32 | 14,333 |
| 7 | gpt-5.5 | 22/32 | 22/32 | 5.26 | 25/32 | 46,545 |
| 7 | gpt-6-sol | 22/32 | 22/32 | 5.38 | 28/32 | 6,745 |
| 9 | gpt-6-luna | 21/32 | 21/32 | 4.90 | 27/32 | 15,522 |
| 10 | gpt-4o-2024-08-06 | 15/32 | 15/32 | 3.71 | 26/32 | 2,843 |
| 11 | gpt-4o | 14/32 | 14/32 | 3.38 | 28/32 | 2,826 |
| 12 | gpt-4.1 | 11/32 | 11/32 | 2.50 | 29/32 | 2,941 |

## All snapshots

![Bookings protected by release date](release-scores.svg)

Each row uses that model's completed games. Compare game counts before scores. Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.

| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini-2024-07-18 | 124 | 62 | 1 | 0 | 2.60 | 2.53 | 5.08 | 2,787 |
| gpt-4o-2024-08-06 | 21 | 10 | 2 | 0 | 3.14 | 3.31 | 5.19 | 2,831 |
| gpt-4o-2024-11-20 | 21 | 10 | 2 | 0 | 3.14 | 3.36 | 5.19 | 2,817 |
| gpt-4.1-2025-04-14 | 21 | 10 | 2 | 0 | 3.62 | 3.44 | 5.19 | 2,952 |
| gpt-4.1-mini-2025-04-14 | 124 | 62 | 1 | 0 | 3.11 | 3.12 | 5.08 | 2,854 |
| gpt-5.1-2025-11-13 | 4 | 2 | 2 | 0 | 6.75 | 7.08 | 5.00 | 68,590 |
| gpt-5.2-2025-12-11 | 6 | 3 | 0 | 0 | 5.83 | 5.58 | 4.33 | 14,399 |
| gpt-5.4-2026-03-05 | 4 | 2 | 2 | 0 | 5.75 | 5.81 | 5.00 | 70,260 |
| gpt-5.4-mini-2026-03-17 | 112 | 56 | 3 | 0 | 3.55 | 3.45 | 5.09 | 53,679 |
| gpt-5.4-nano-2026-03-17 | 115 | 57 | 0 | 0 | 4.31 | 4.52 | 5.08 | 26,251 |
| gpt-5.5-2026-04-23 | 4 | 2 | 2 | 0 | 5.50 | 5.26 | 5.00 | 46,545 |
| gpt-5.6-sol | 6 | 2 | 0 | 0 | 5.33 | 5.69 | 4.50 | 13,451 |
| gpt-5.6-terra | 115 | 57 | 0 | 0 | 4.57 | 4.59 | 5.08 | 10,318 |
| gpt-5.6-luna | 112 | 56 | 3 | 0 | 4.06 | 4.23 | 5.09 | 29,422 |
| gpt-6-astra | 6 | 2 | 0 | 0 | 6.33 | 6.64 | 4.50 | 13,001 |
| gpt-6-sol | 6 | 2 | 0 | 0 | 4.83 | 4.93 | 4.50 | 7,056 |
| gpt-6-luna | 6 | 2 | 0 | 0 | 4.83 | 4.25 | 4.50 | 15,214 |
| gpt-6.1-sol | 5 | 2 | 0 | 0 | 6.20 | 6.27 | 4.60 | 13,902 |

## Completed sessions

Local reservations include ambiguous calls; this is not an invoice.

| UTC start | Duration | Responding models | Attempts | Stop |
|---|---:|---:|---:|---|
| 2026-12-28 23:59 | 0:03:10 | not recorded | 5 | done |
| 2026-12-29 00:04 | 3:35:03 | not recorded | 520 | cap |
| 2026-12-30 01:46 | 0:29:55 | 18 | 688 | cap |
| 2026-12-30 17:17 | 0:26:17 | 18 | 707 | cap |
| 2026-12-31 04:54 | 0:20:59 | 18 | 689 | cap |
| 2026-12-31 05:15 | 0:21:05 | 18 | 621 | cap |
| 2027-01-01 01:05 | 0:20:39 | 18 | 632 | cap |
| 2027-01-01 01:26 | 0:16:09 | 16 | 267 | cap |

Combined across all recorded assignments.

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 437,426 | 4,487,012 |
| 2026-12-31 | 437,058 | 4,476,040 |
| 2027-01-01 | 436,848 | 3,322,953 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
