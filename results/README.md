# Fourteen Nights | 2026-12-31 UTC

635 games completed across 18 scored snapshots; 19 partial games saved. Four measurements must protect eight unseen bookings.

On 86 shared games, the highest of six small-model scores was 393/688 (gpt-5.6-terra). No change: 440. Four fixed checks plus a rule-aware solver: 486.

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched comparison

Only complete sign-reversed pairs shared by all six small models. Refit uses the same four readings but gives the solver the exact rules that models did not receive.

![Actual hits on identical games versus no change](matched.svg)

| Model | Hits | Expected /8 | Refit hits |
|---|---:|---:|---:|
| gpt-5.6-terra | 393/688 | 4.55 | 510/688 |
| gpt-5.4-nano | 364/688 | 4.38 | 502/688 |
| gpt-5.6-luna | 347/688 | 4.24 | 502/688 |
| gpt-5.4-mini | 325/688 | 3.57 | 487/688 |
| gpt-4.1-mini | 269/688 | 3.09 | 491/688 |
| gpt-4o-mini | 230/688 | 2.55 | 489/688 |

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

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 218,595 | 2,243,660 |
| 2026-12-31 | 218,597 | 2,243,651 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
