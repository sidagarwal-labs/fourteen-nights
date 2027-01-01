# Fourteen Nights

**Can a model choose four measurements, then protect eight telescope bookings it has never seen?**

Fourteen Nights is a synthetic benchmark for making decisions with limited
evidence. The public track, **Blind Calibration v1**, tests a single incident
in an observatory archive. No real telescope or booking is involved.

**[Daily findings and leaderboards](results/README.md)** · [Scores as CSV](results/scores.csv) · [Simulator](discovery.py) · [Exact reference strategies](discovery_study.py)

![Mean bookings protected, by API snapshot release date, with game counts](results/release-scores.svg)

<!-- latest-findings:start -->

## Latest findings | 2027-01-01 UTC

812 games completed across 18 scored snapshots; 20 partial games saved. On 2027-01-01 UTC: 177 new games (35 large pool, 142 small pool).

**Small pool.** On 112 shared games, gpt-5.6-terra led with 510/896 (no change: 570). It fixed 103 faults and changed 163 healthy bookings. On 26 newly matched games it saved 117/208 versus 130 without changes.

**Large pool.** On 4 shared games, 2 models tied at 28/32 (no change: 20). Newly matched: 4 games (no change: 20/32).

**Next question.** Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?

![Models compared on identical pairs against a fixed-check solver and leaving bookings alone](results/matched.svg)

Refreshed with each daily publication. [Matched leaderboards, every snapshot and token use](results/README.md)

<!-- latest-findings:end -->

## Initial observations

The first two development runs and smoke test produced **235 completed games**
through December 30, 2026 UTC. Eighteen snapshots answered, seventeen had a
complete game, and twelve unfinished games were saved. The charts above update
with each publication. The observations below describe that initial sample.

* **Changing less often helped.** Across 34 identical games (17 paired
  layouts), GPT-5.4 Nano protected 158 of 272 bookings and Mini protected
  129. Nano preserved 32 more healthy bookings but corrected three fewer
  genuine faults. Leaving every booking alone protected **182**.
* **Useful readings did not guarantee useful decisions.** GPT-5.6 Terra
  protected 150. Giving a reference solver the same readings protected 208.
  With the first four standards every time, the same solver protected 206.
  The solver knows the exact generator; models get only a qualitative description.
  This is a diagnostic comparison, not a claim that the model had the same information.
* **A perfect game still involved luck.** GPT-6.1 Sol and GPT-6 Astra
  both checked S8, S6, S3, S2 and saw +1, +1, 0, +1. Seven targets were
  determined. For T6, two compatible mechanisms predicted 0 and two predicted
  +2. Sol chose +2 and scored 8/8; Astra chose +1 and scored 7/8. The
  midpoint gets no credit. Neither model had played the opposite world yet.

These are public development cases, not a hidden test or a ranking of general
intelligence. Compare **the same complete pairs**, not the most impressive
single game. The unit of replication is a layout, not an individual booking.

## The experiment

1. Four binary settings (camera, firmware, trigger, reducer) produce 16
   distinct instrument routes. Eight randomly assigned standards have known
   reference times. The other eight routes are the unseen targets.
2. Choose one unmeasured standard and predict its bias **before** seeing the
   reading. Repeat four times. At each turn the model sees the public routes
   and measurements so far, not the seed, answer key or earlier rationale.
3. Predict the recorded-minus-true time on eight targets and four unused
   standards. Biases are signed integers from -3 to +3 in 12-minute units.
   An exact hit protects a booking; an unnecessary correction loses it.
4. Repeat with the same layout and all signs reversed. The [runner](ladder.py)
   freezes 64 pairs per model, the model ID, effort and output limit. Each
   game has five stateless Responses API calls; games are independent.

An activating setting gates a base offset and two conditional effects.
There are **768 equally weighted mechanisms but only 480 distinct tables**:
different explanations can agree on every observable consequence. Signs
can also cancel. There are 70 ways to pick four standards in advance,
1,680 ordered sequences, and 7^8 possible target submissions. Readings
are noiseless, so this is a deliberately narrow test.

| Metric | Meaning |
| --- | --- |
| Actual /8 | Exact target hits against the sampled hidden world. |
| Expected /8 | The submitted answers averaged over mechanisms still consistent with the model's own readings. |
| Refit | Replace only the final decisions with the most frequent compatible bias on each target, breaking ties toward zero. |
| Unchanged | Predict zero everywhere on the same games. Its population expectation is 5/8, not necessarily the sample mean. |
| Transfer /4 | Hits on the four unmeasured standards. Recorded separately, not added to the target score. |

Invalid, refused or truncated answers are flagged and the remaining decisions
use no change. Missing turns stay pending, not zero. Written explanations are
not scored for scientific truth. Model aliases can change at the provider.

On the first 17 layouts, exact enumeration gave **6.004/8** for the best
preplanned checks and **6.389/8** for optimal adaptive checks. The gap is
only 0.385. The next question is whether model-chosen checks improve on
fixed ones with the **same** solver. Keep v1 frozen. In a separate study,
give all models identical observations to isolate interpretation, and test
cases where early readings change which experiment is worth doing next.

## Why this might matter outside the game

Imagine debugging a checkout failure across browser, device, feature flag
and locale. You have time to run four tests. Which combinations would
separate competing explanations? Which untested customers are affected?
Would a proposed fix break an unaffected group?

The same choices occur in support triage and equipment diagnostics. A high
score on fresh cases would support a **task-specific** claim about sparse
prediction and restraint, not autonomous coding, causal discovery in general
or production reliability. A transfer test would hide the fixes to resolved
bugs, allow four diagnostic tests and compare predictions against the full
regression suite, including false positives and cost.

## Reproduce the controls without an API key

Python 3.10+; the simulator, runner and public exporter use the standard
library. The exact study and its tests also use NumPy. From the checkout:

```sh
python -m pip install -r requirements.txt
python -m unittest discover
python -c "import ladder as l, discovery_study as d; print(d.study([s for s, *_ in l.SUITE_PAIRS[:17]])['means'])"
```

The [public results](results/) are aggregates, not replayable raw answers.
To replay a private checkpoint of your own, use `python ladder_report.py
PATH_TO_CHECKPOINT` (private HTML and JSON alongside it). `python results.py
PATH_TO_CHECKPOINT` builds the public tables, two SVG charts and the
[Factory note](results/factory-update.json) locally, and refreshes the
generated Latest findings block at the top of this README. It requires at
least one complete pair in common for the six-model comparison. Nothing is
pushed by either reporting command.

## Collection and publication

**Live requests can cost money.** The [OpenAI sharing program](https://help.openai.com/en/articles/10306912)
requires eligible traffic, a positive balance and enrollment for the same
project. API access is not proof of free service. Shared data may be used for
training. Use only the synthetic public protocol, never private incidents.

* For a new private run, `python ladder.py` offers a one-game smoke test
  (after that it shows status). Verify the incentive tier in
  [Usage](https://platform.openai.com/settings/organization/usage) before
  `python ladder.py --go`. The interactive runner requests confirmation.
  Reuse a single checkpoint. Do not run another copy on another computer.
* A local Windows worker can perform **one** unattended window after explicit
  authorization. [daily.py](daily.py) requires an existing external checkpoint,
  a saved Windows Credential Manager entry, and `--confirmed-build-through`
  with an inclusive UTC end date within 30 days. See `python daily.py --help`.
  It does not create a timer, accept remote commands, pull remote code or
  prompt for a key. Only the owner checkout can use `--publish`.
* The worker checks [shutdown dates](https://developers.openai.com/api/docs/deprecations)
  and model access. It does not substitute snapshots. It stops at 64 pairs
  per model or the available daily headroom. It reserves request bytes plus
  overhead and the full output limit **before** each call. A request of
  uncertain delivery stays charged. Reservations include in-flight work.
* The daily limits are **225,000 large and 2,250,000 small tokens** per UTC
  day per assigned organization, shared across each pool, not per model. Other organizational traffic
  is invisible here and can cause charges. A request crossing the provider's
  allowance may be billed in full. The worker cannot guarantee zero spend.
* Stop new admissions with a `PAUSE` file beside the private checkpoint.
  A second window on the same day, an unsettled ledger, an invalid credential,
  a changed checkout or missing evidence cannot start a published rerun.
  A two-hour admission limit and UTC rollover stop new calls, not requests
  already in flight. Review interrupted runs manually. Do not delete the ledger.
* `--publish` requires a clean, synced `main` in the owned repository and a
  checkpoint that reproduces the prior publication. Only five fixed aggregate
  files under `results/` and the generated Latest findings block in this
  README are eligible; README text outside the block is never rewritten.
  No raw model text, request IDs, key,
  personal paths or checkpoint is published. Git history retains previous
  scorecards. Each leaderboard commit includes the dated findings and the
  same four-field report used by [Factory Room 08](https://agarwal-labs.com/factory).
  After pushing, the publisher checks the room's registration and public report.
  It retries only those reads across up to six minute boundaries to allow
  GitHub's five-minute cache to expire. If verification still fails, check
  the feeds again, not the benchmark. **Published**
  identifies the last verified report, not a running worker.

Daily completions use the UTC date of the last real response in a scored
game, including resumed games. A layout enters a pool's leaderboard only
when all registered snapshots in that pool have finished both signs. The
newly matched column includes both signs once, on the day the layout first
qualifies. Tied models share a rank. The usage table combines recorded
assignments; it is not a billing statement.

### Throughput is not the score

The first PC run finished in 29m 55s with 688 responses. We then replayed
observed turn lengths and token counts offline, scaling waits by 1/120 and
excluding disk writes. A missing GPT-5.5 final turn was estimated. With the
same caps and all 18 models, the prior scheduler completed 128 games in
1,817 simulated seconds from the PC checkpoint. The revised scheduler
completed 134 in 1,108. From the earlier laptop checkpoint it completed
150 instead of 131. These are scheduling experiments, **not** additional
benchmark results or promised live speeds. Wider 20- and 24-game windows
left more games unfinished. The default stays at 16, with smaller windows
for tight pools. No change to prompts, scoring or reasoning effort.
