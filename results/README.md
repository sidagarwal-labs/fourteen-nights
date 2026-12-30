# Fourteen Nights | 2026-12-30 UTC

235 games completed across 17 scored snapshots; 12 partial games saved. Four measurements must protect eight unseen bookings.

On 34 shared games, the highest of six small-model scores was 158/272 (gpt-5.4-nano). No change: 182. Four fixed checks plus a rule-aware solver: 206.

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched comparison

Only complete sign-reversed pairs shared by all six small models. Refit uses the same four readings but gives the solver the exact rules that models did not receive.

![Actual hits on identical games versus no change](matched.svg)

| Model | Hits | Expected /8 | Refit hits |
|---|---:|---:|---:|
| gpt-5.4-nano | 158/272 | 4.55 | 207/272 |
| gpt-5.6-terra | 150/272 | 4.63 | 208/272 |
| gpt-5.6-luna | 147/272 | 4.46 | 210/272 |
| gpt-5.4-mini | 129/272 | 3.73 | 200/272 |
| gpt-4o-mini | 98/272 | 2.75 | 204/272 |
| gpt-4.1-mini | 94/272 | 2.91 | 212/272 |

## All snapshots

![Bookings protected by release date](release-scores.svg)

Each row uses that model's completed games. Compare game counts before scores. Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.

| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini-2024-07-18 | 39 | 19 | 1 | 0 | 2.85 | 2.73 | 5.33 | 2,788 |
| gpt-4o-2024-08-06 | 4 | 2 | 1 | 0 | 2.75 | 3.60 | 4.50 | 2,825 |
| gpt-4o-2024-11-20 | 4 | 2 | 1 | 0 | 2.50 | 3.47 | 4.50 | 2,813 |
| gpt-4.1-2025-04-14 | 4 | 2 | 1 | 0 | 2.50 | 2.64 | 4.50 | 2,924 |
| gpt-4.1-mini-2025-04-14 | 39 | 19 | 1 | 0 | 2.67 | 2.76 | 5.33 | 2,854 |
| gpt-5.1-2025-11-13 | 1 | 0 | 1 | 0 | 5.00 | 6.33 | 6.00 | 94,675 |
| gpt-5.2-2025-12-11 | 2 | 1 | 0 | 0 | 6.00 | 6.00 | 6.00 | 12,394 |
| gpt-5.4-2026-03-05 | 1 | 0 | 1 | 0 | 6.00 | 6.00 | 6.00 | 53,360 |
| gpt-5.4-mini-2026-03-17 | 34 | 17 | 1 | 0 | 3.79 | 3.73 | 5.35 | 55,173 |
| gpt-5.4-nano-2026-03-17 | 34 | 17 | 1 | 0 | 4.65 | 4.55 | 5.35 | 27,558 |
| gpt-5.5-2026-04-23 | 0 | 0 | 1 | 0 | - | - | - | - |
| gpt-5.6-sol | 1 | 0 | 0 | 0 | 5.00 | 6.20 | 6.00 | 12,590 |
| gpt-5.6-terra | 34 | 17 | 1 | 0 | 4.41 | 4.63 | 5.35 | 9,681 |
| gpt-5.6-luna | 34 | 17 | 1 | 0 | 4.32 | 4.46 | 5.35 | 28,172 |
| gpt-6-astra | 1 | 0 | 0 | 0 | 7.00 | 7.00 | 6.00 | 12,535 |
| gpt-6-sol | 1 | 0 | 0 | 0 | 4.00 | 4.00 | 6.00 | 6,155 |
| gpt-6-luna | 1 | 0 | 0 | 0 | 5.00 | 5.60 | 6.00 | 16,210 |
| gpt-6.1-sol | 1 | 0 | 0 | 0 | 8.00 | 7.50 | 6.00 | 10,182 |

## Completed sessions

Local reservations include ambiguous calls; this is not an invoice.

| UTC start | Duration | Responding models | Attempts | Stop |
|---|---:|---:|---:|---|
| 2026-12-28 23:59 | 0:03:10 | not recorded | 5 | done |
| 2026-12-29 00:04 | 3:35:03 | not recorded | 520 | cap |
| 2026-12-30 01:46 | 0:29:55 | 18 | 688 | cap |

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 218,595 | 2,243,660 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
