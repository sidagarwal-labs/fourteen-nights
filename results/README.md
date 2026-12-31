# Fourteen Nights | 2026-12-31 UTC

## Daily findings

635 games completed across 18 scored snapshots; 19 partial games saved. On 2026-12-31 UTC: 269 new games (41 large pool, 228 small pool).

**Small pool.** On 86 shared games, gpt-5.6-terra led with 393/688 (no change: 440). It fixed 78 faults and changed 125 healthy bookings. On 36 newly matched games it saved 165/288 versus 182 without changes.

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched leaderboards

Ranks use exact hits on complete sign-reversed pairs shared by every model in that pool. Newly matched hits count both games when the last model completes the pair, not just today's calls. Refit gives a solver the same readings and the exact rules that models did not receive. Small samples are descriptive, not evidence of general superiority.

### Small pool

![Actual hits on identical games versus no change](matched.svg)

Shared layouts: 43. No change: 440/688. Fixed checks plus solver: 486/688.

The solver protected 510/688 using measurements from **gpt-5.6-terra**. The model itself protected 393/688.

| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |
|---:|---|---:|---:|---:|---:|---:|
| 1 | gpt-5.6-terra | 393/688 | 165/288 | 4.55 | 510/688 | 10,202 |
| 2 | gpt-5.4-nano | 364/688 | 138/288 | 4.38 | 502/688 | 25,762 |
| 3 | gpt-5.6-luna | 347/688 | 140/288 | 4.24 | 502/688 | 29,385 |
| 4 | gpt-5.4-mini | 325/688 | 135/288 | 3.57 | 487/688 | 54,163 |
| 5 | gpt-4.1-mini | 269/688 | 107/288 | 3.09 | 491/688 | 2,853 |
| 6 | gpt-4o-mini | 230/688 | 90/288 | 2.55 | 489/688 | 2,786 |

### Large pool

No complete sign-reversed layout is shared by all models in this pool yet. Individual scores below are not a ranking.

## All snapshots

![Bookings protected by release date](release-scores.svg)

Each row uses that model's completed games. Compare game counts before scores. Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.

| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini-2024-07-18 | 106 | 53 | 1 | 0 | 2.59 | 2.52 | 5.11 | 2,786 |
| gpt-4o-2024-08-06 | 15 | 7 | 1 | 0 | 3.07 | 3.30 | 4.73 | 2,832 |
| gpt-4o-2024-11-20 | 15 | 7 | 0 | 0 | 3.00 | 3.38 | 4.73 | 2,817 |
| gpt-4.1-2025-04-14 | 14 | 7 | 2 | 0 | 3.50 | 3.34 | 4.57 | 2,947 |
| gpt-4.1-mini-2025-04-14 | 106 | 53 | 1 | 0 | 3.12 | 3.10 | 5.11 | 2,854 |
| gpt-5.1-2025-11-13 | 3 | 1 | 1 | 0 | 6.33 | 6.78 | 5.33 | 72,924 |
| gpt-5.2-2025-12-11 | 4 | 1 | 1 | 0 | 6.25 | 6.08 | 4.75 | 14,743 |
| gpt-5.4-2026-03-05 | 3 | 1 | 1 | 0 | 6.00 | 6.08 | 5.33 | 72,683 |
| gpt-5.4-mini-2026-03-17 | 87 | 43 | 2 | 0 | 3.78 | 3.58 | 5.11 | 54,144 |
| gpt-5.4-nano-2026-03-17 | 87 | 43 | 2 | 0 | 4.24 | 4.39 | 5.11 | 25,754 |
| gpt-5.5-2026-04-23 | 2 | 0 | 2 | 0 | 7.00 | 6.12 | 5.00 | 52,126 |
| gpt-5.6-sol | 4 | 2 | 0 | 0 | 5.75 | 6.22 | 5.00 | 14,333 |
| gpt-5.6-terra | 87 | 43 | 2 | 0 | 4.61 | 4.57 | 5.11 | 10,207 |
| gpt-5.6-luna | 87 | 43 | 2 | 0 | 4.02 | 4.24 | 5.11 | 29,358 |
| gpt-6-astra | 4 | 2 | 0 | 0 | 7.00 | 7.12 | 5.00 | 13,476 |
| gpt-6-sol | 4 | 2 | 0 | 0 | 5.50 | 5.38 | 5.00 | 6,745 |
| gpt-6-luna | 4 | 2 | 0 | 0 | 5.25 | 4.90 | 5.00 | 15,522 |
| gpt-6.1-sol | 3 | 1 | 1 | 0 | 6.67 | 6.20 | 5.33 | 13,637 |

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

Combined across all recorded assignments.

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 437,426 | 4,487,012 |
| 2026-12-31 | 437,058 | 4,476,040 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
