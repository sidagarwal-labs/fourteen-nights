# Fourteen Nights | 2027-01-02 UTC

## Daily findings

910 games completed across 18 scored snapshots; 7 partial games saved. On 2027-01-02 UTC: 98 new games (32 large pool, 66 small pool).

**Small pool.** On 128 shared games, gpt-5.6-terra led with 591/1024 (no change: 654). It fixed 125 faults and changed 188 healthy bookings. On 16 newly matched games it saved 81/128 versus 84 without changes.

**Large pool.** On 4 shared games, 2 models tied at 28/32 (no change: 20). No new shared pairs today.

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

## Matched leaderboards

Ranks use exact hits on complete sign-reversed pairs shared by every model in that pool. Newly matched hits count both games when the last model completes the pair, not just today's calls. Refit gives a solver the same readings and the exact rules that models did not receive. Small samples are descriptive, not evidence of general superiority.

### Small pool

![Actual hits on identical games versus no change](matched.svg)

Shared layouts: 64. No change: 654/1024. Fixed checks plus solver: 726/1024.

The solver protected 756/1024 using measurements from **gpt-5.6-terra**. The model itself protected 591/1024.

| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |
|---:|---|---:|---:|---:|---:|---:|
| 1 | gpt-5.6-terra | 591/1024 | 81/128 | 4.58 | 756/1024 | 10,379 |
| 2 | gpt-5.4-nano | 558/1024 | 73/128 | 4.51 | 762/1024 | 26,168 |
| 3 | gpt-5.6-luna | 524/1024 | 69/128 | 4.23 | 749/1024 | 29,734 |
| 4 | gpt-5.4-mini | 457/1024 | 59/128 | 3.46 | 730/1024 | 53,694 |
| 5 | gpt-4.1-mini | 400/1024 | 46/128 | 3.10 | 732/1024 | 2,854 |
| 6 | gpt-4o-mini | 331/1024 | 47/128 | 2.54 | 725/1024 | 2,786 |

### Large pool

Shared layouts: 2. No change: 20/32. Fixed checks plus solver: 30/32.

| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |
|---:|---|---:|---:|---:|---:|---:|
| 1 | gpt-6-astra | 28/32 | - | 7.12 | 30/32 | 13,476 |
| 1 | gpt-6.1-sol | 28/32 | - | 6.65 | 29/32 | 12,116 |
| 3 | gpt-5.1 | 27/32 | - | 7.08 | 30/32 | 68,590 |
| 4 | gpt-5.2 | 25/32 | - | 6.25 | 29/32 | 13,613 |
| 5 | gpt-5.4 | 23/32 | - | 5.81 | 29/32 | 70,260 |
| 5 | gpt-5.6-sol | 23/32 | - | 6.22 | 28/32 | 14,333 |
| 7 | gpt-5.5 | 22/32 | - | 5.26 | 25/32 | 46,545 |
| 7 | gpt-6-sol | 22/32 | - | 5.38 | 28/32 | 6,745 |
| 9 | gpt-6-luna | 21/32 | - | 4.90 | 27/32 | 15,522 |
| 10 | gpt-4o-2024-08-06 | 15/32 | - | 3.71 | 26/32 | 2,843 |
| 11 | gpt-4o | 14/32 | - | 3.38 | 28/32 | 2,826 |
| 12 | gpt-4.1 | 11/32 | - | 2.50 | 29/32 | 2,941 |

## All snapshots

![Bookings protected by release date](release-scores.svg)

Each row uses that model's completed games. Compare game counts before scores. Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.

| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-4o-mini-2024-07-18 | 128 | 64 | 0 | 0 | 2.59 | 2.54 | 5.11 | 2,786 |
| gpt-4o-2024-08-06 | 26 | 13 | 2 | 0 | 3.08 | 3.42 | 5.08 | 2,831 |
| gpt-4o-2024-11-20 | 27 | 13 | 1 | 0 | 3.11 | 3.19 | 5.11 | 2,816 |
| gpt-4.1-2025-04-14 | 26 | 13 | 2 | 0 | 3.62 | 3.44 | 5.08 | 2,948 |
| gpt-4.1-mini-2025-04-14 | 128 | 64 | 0 | 0 | 3.12 | 3.10 | 5.11 | 2,854 |
| gpt-5.1-2025-11-13 | 6 | 2 | 0 | 2 | 5.67 | 6.07 | 4.50 | 71,542 |
| gpt-5.2-2025-12-11 | 7 | 3 | 1 | 0 | 5.57 | 5.50 | 4.43 | 14,359 |
| gpt-5.4-2026-03-05 | 5 | 2 | 1 | 0 | 6.20 | 5.85 | 4.60 | 71,033 |
| gpt-5.4-mini-2026-03-17 | 128 | 64 | 0 | 0 | 3.57 | 3.46 | 5.11 | 53,694 |
| gpt-5.4-nano-2026-03-17 | 128 | 64 | 0 | 0 | 4.36 | 4.51 | 5.11 | 26,168 |
| gpt-5.5-2026-04-23 | 6 | 2 | 0 | 0 | 5.17 | 5.59 | 4.50 | 43,070 |
| gpt-5.6-sol | 8 | 4 | 0 | 0 | 4.62 | 5.22 | 4.25 | 13,151 |
| gpt-5.6-terra | 128 | 64 | 0 | 0 | 4.62 | 4.58 | 5.11 | 10,379 |
| gpt-5.6-luna | 128 | 64 | 0 | 0 | 4.09 | 4.23 | 5.11 | 29,734 |
| gpt-6-astra | 8 | 4 | 0 | 0 | 5.88 | 6.16 | 4.25 | 13,958 |
| gpt-6-sol | 8 | 4 | 0 | 0 | 4.62 | 4.48 | 4.25 | 7,315 |
| gpt-6-luna | 8 | 4 | 0 | 0 | 4.75 | 4.02 | 4.25 | 15,011 |
| gpt-6.1-sol | 7 | 3 | 0 | 0 | 5.57 | 6.06 | 4.29 | 13,656 |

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
| 2027-01-02 00:10 | 0:18:13 | 18 | 384 | cap |
| 2027-01-02 00:28 | 0:13:21 | 12 | 67 | cap |

Combined across all recorded assignments.

| UTC date | Large pool tokens | Small pool tokens |
|---|---:|---:|
| 2026-12-28 | 0 | 7,856 |
| 2026-12-29 | 191,681 | 2,216,712 |
| 2026-12-30 | 437,426 | 4,487,012 |
| 2026-12-31 | 437,058 | 4,476,040 |
| 2027-01-01 | 436,848 | 3,322,953 |
| 2027-01-02 | 436,858 | 1,676,842 |

[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)
