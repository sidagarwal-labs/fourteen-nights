# Fourteen Nights | 2026-12-30 UTC

366 games completed across 17 scored snapshots; 28 partial games saved. Four measurements must protect eight unseen bookings.

On 50 shared games, the highest of six small-model scores was 228/400 (gpt-5.6-terra). No change: 258. Four fixed checks plus a rule-aware solver: 290.

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched comparison

Only complete sign-reversed pairs shared by all six small models. Refit uses the same four readings but gives the solver the exact rules that models did not receive.

![Actual hits on identical games versus no change](matched.svg)

| Model | Hits | Expected /8 | Refit hits |
|---|---:|---:|---:|
| gpt-5.6-terra | 228/400 | 4.61 | 296/400 |
| gpt-5.4-nano | 226/400 | 4.56 | 299/400 |
| gpt-5.6-luna | 207/400 | 4.29 | 297/400 |
| gpt-5.4-mini | 190/400 | 3.59 | 283/400 |
| gpt-4.1-mini | 162/400 | 3.22 | 293/400 |
| gpt-4o-mini | 140/400 | 2.76 | 290/400 |

## All snapshots

![Bookings protected by release date](release-scores.svg)

Each row uses that model's completed games. Compare game counts before scores. Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.

| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini-2024-07-18 | 65 | 32 | 2 | 0 | 2.71 | 2.64 | 5.11 | 2,787 |
| gpt-4o-2024-08-06 | 7 | 3 | 2 | 0 | 3.43 | 3.77 | 4.29 | 2,833 |
| gpt-4o-2024-11-20 | 7 | 3 | 2 | 0 | 3.14 | 3.68 | 4.29 | 2,817 |
| gpt-4.1-2025-04-14 | 7 | 3 | 2 | 0 | 2.86 | 3.00 | 4.29 | 2,927 |
| gpt-4.1-mini-2025-04-14 | 65 | 32 | 2 | 0 | 3.26 | 3.15 | 5.11 | 2,853 |
| gpt-5.1-2025-11-13 | 1 | 0 | 2 | 0 | 5.00 | 6.33 | 6.00 | 94,675 |
| gpt-5.2-2025-12-11 | 2 | 1 | 1 | 0 | 6.00 | 6.00 | 6.00 | 12,394 |
| gpt-5.4-2026-03-05 | 1 | 0 | 2 | 0 | 6.00 | 6.00 | 6.00 | 53,360 |
| gpt-5.4-mini-2026-03-17 | 50 | 25 | 3 | 0 | 3.80 | 3.59 | 5.16 | 55,029 |
| gpt-5.4-nano-2026-03-17 | 51 | 25 | 2 | 0 | 4.57 | 4.58 | 5.18 | 26,784 |
| gpt-5.5-2026-04-23 | 0 | 0 | 2 | 0 | - | - | - | - |
| gpt-5.6-sol | 2 | 0 | 0 | 0 | 6.50 | 7.10 | 5.00 | 12,450 |
| gpt-5.6-terra | 51 | 25 | 2 | 0 | 4.55 | 4.61 | 5.18 | 9,993 |
| gpt-5.6-luna | 50 | 25 | 3 | 0 | 4.14 | 4.29 | 5.16 | 28,247 |
| gpt-6-astra | 2 | 0 | 0 | 0 | 7.50 | 7.50 | 5.00 | 12,222 |
| gpt-6-sol | 2 | 0 | 0 | 0 | 5.00 | 4.75 | 5.00 | 6,712 |
| gpt-6-luna | 2 | 0 | 0 | 0 | 5.50 | 4.80 | 5.00 | 17,433 |
| gpt-6.1-sol | 1 | 0 | 1 | 0 | 8.00 | 7.50 | 6.00 | 10,182 |

## Completed sessions

Local reservations include ambiguous calls; this is not an invoice.

| UTC start | Duration | Responding models | Attempts | Stop |
|---|---:|---:|---:|---|
| 2026-12-28 23:59 | 0:03:10 | not recorded | 5 | done |
| 2026-12-29 00:04 | 3:35:03 | not recorded | 520 | cap |
| 2026-12-30 01:46 | 0:29:55 | 18 | 688 | cap |
| 2026-12-30 17:17 | 0:26:17 | 18 | 707 | cap |

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 218,595 | 2,243,660 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
