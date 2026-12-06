# Scheduling experiments and their limits

The executable experiment tests scheduling arithmetic and exposes cases where
splitting or queueing makes things worse. It does not run Fishhat, qualify a
native fixture, verify cleanup, predict GitHub runner availability, or measure
the speed of the proposed native profiles. The independent attempt assembler
in this handoff owns the reference provenance and retry decisions; this timing
model receives complete fixture costs as inputs.

Separating fixtures also changes native conditions. Lifecycle work now follows
a fresh guest setup rather than the former runtime/checkpoint sequence; the
runtime profile finishes before reboot. Cache state, prior disk allocation and
fixture overhead can therefore differ. Source review found no missing explicit
input dependency in the proposed routing, but it does not establish identical
native behavior or performance. Each owned continuous timeline and its case
predicates remain intact; the former whole-controller chronology does not.

## Separately observed current context

The GitHub jobs API was read for [run 47675506275, attempt
1](https://github.com/nashspence/fishhat/actions/runs/47675506275), exact source
`3676b1f76f1c809f87840a1a6b593e6d92c3f765`. The response contained 26 jobs.
The selected IDs, timestamps, conclusions and exact URLs are retained in
`evidence/scheduling-experiments.json`; their timestamp arithmetic is checked
by the experiment.

| Observed job | Start and completion, UTC | Job elapsed | Conclusion |
| --- | --- | ---: | --- |
| [Controller](https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146166138325) | 16:56:55–17:43:42 | 46m47s | Failed |
| [Longest unit shard, Python 3.12 shard 1](https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146165227495) | 16:54:10–17:40:49 | 46m39s | Passed |
| [Existing restored/source comparison](https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146165227394) | 16:55:20–17:15:51 | 20m31s | Passed |

The controller did not complete the successful campaign. Its 46m47s is **not** a
successful baseline and was not divided into hypothetical suite timings.
These job metadata observations do not reclassify the failed cohort or replay
any native original. They show why reducing native elapsed time need not
produce a matching reduction in all CI elapsed time: unit work is also long,
and the actual job starts and downstream joins differ.

## Parallel execution and repeated fixture overhead

The synthetic case assigns 18, 30 and 12 minutes of complete scope work to the
proposed runtime, checkpoint and lifecycle groups, plus 20 minutes to the
already separate restored/source group. The source boundary analysis is in
`BOUNDARIES.md`; **these durations are chosen inputs, not measurements**.

Each owned fixture adds six hypothetical minutes for its own bootstrap and
teardown. The current-shaped baseline combines the first three groups under
one fixture and runs the already separate restored/source fixture alongside
it. This avoids claiming that the existing restored job is newly parallelized.
The split model uses the same complete logical scopes and repeats the declared
fixture overhead. All fixtures become eligible at common time zero. There is
no queue delay, CPU contention, image-download variance, or additional build
delay in this arithmetic.

| Hypothetical schedule | Slots | Completion | Total runner work |
| --- | ---: | ---: | ---: |
| Current-shaped controller plus existing restored/source | 2 | 66 min | 92 runner-min |
| Four independent fixtures | 1 | 104 min | 104 runner-min |
| Four independent fixtures | 2 | 62 min | 104 runner-min |
| Four independent fixtures | 4 | 36 min | 104 runner-min |

The four-slot case illustrates a possible critical-path reduction, while total
work rises by 12 runner-min because setup and teardown are repeated. Two slots
yield a much smaller improvement. With 30 minutes of overhead per fixture,
the two-slot split takes **110 minutes versus the baseline's 90 minutes**.
The supplied sensitivity table covers overheads of 0, 6, 15 and 30 minutes
with 1, 2 and 4 slots. Therefore, physical job splitting should retain measured
setup cost and runner demand in its decision, and it can be rejected or
regrouped if those costs outweigh its benefit.

Overlaying an independent 46m39s gate at the same hypothetical starting point
changes the four-slot end-to-end illustration from 66 minutes to 46m39s, not
36 minutes. This is only a second-critical-path example using an observed
duration. It does not reproduce the actual workflow DAG or predict its future
completion time.

## Whole-fixture retries

The retry cases assume that the first cohort has finished, the failed original
is retained, and independent checks have established the failed fixture's
cleanup. Those are external preconditions; `experiments.py` cannot authorize a
retry. Retry costs include every phase and fresh fixture overhead. Each
continuous writer or recovery timeline remains a single indivisible dispatch.

| Hypothetical failed fixture | Full split-cohort rerun | Retry only that whole fixture | Full rerun work | Selective retry work |
| --- | ---: | ---: | ---: | ---: |
| Lifecycle, 18 min including overhead | 72 min | 54 min | 208 runner-min | 122 runner-min |
| Checkpoint, 36 min including overhead | 72 min | 72 min | 208 runner-min | 140 runner-min |

These totals include the first cohort. Selective retry reduces unrelated work
in both cases. It does **not** necessarily reduce wall time when the retried
fixture already occupies the critical path. Retrying before the other first
attempts finish could change timing, but that strategy is not modeled or
required here. A failed attempt remains failed; a later complete fixture
attempt can contribute only under the handoff's separate acceptance rules.

## Newer pushes, pending work and admission

Another synthetic case introduces eight candidate requests ten minutes apart,
each requiring 45 minutes on one resource slot. Identities of all cancelled or
replaced requests are retained in the output.

| Arithmetic policy | Completed candidates | Discarded work or requests | Time until last completion |
| --- | --- | --- | ---: |
| Cancel running work on each arrival | Candidate 7 only | Seven cancellations; 70 runner-min spent before cancellation | 115 min |
| Preserve running work, replace the sole pending request | Candidates 0, 4 and 7 | Five replaced pending requests | 135 min |
| Preserve every admitted request in finite FIFO order | All eight | None in this finite model | 360 min |

The first policy assumes instantaneous cancellation only to calculate cost.
A real cancellation request, timeout, or exited workflow does not demonstrate
that native actors have stopped or their resources are clean.

The second model corresponds to the default single-pending-slot behavior, not
every available GitHub configuration. [Current GitHub concurrency
documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency),
reviewed December 6, 2026, also describes `queue: max`, which admits up to 100
pending executions and cancels further arrivals. Its FIFO ordering is by the
time execution starts waiting for the group, not a guarantee of dispatch
ordering. That option cannot be combined with `cancel-in-progress: true`.
The third row is a finite arithmetic FIFO illustration; it is not a replay of
GitHub's queue or a proposal to build an unbounded queue.

Preserving work can reveal a throughput deficit: requests arrive much faster
than this one-slot model can finish them. Pinning a candidate and preventing
cross-candidate cancellation protects useful progress, but does not create
runner capacity. Explicit candidate admission, visible pending disposition,
and separate ordinary PR cancellation are needed. A queue flag alone is not a
complete scheduling policy.

## Executable confidence checks

`test_experiments.py` contains 13 passing test methods. One enumerates all
256 four-fixture duration combinations from one to four time units across
three slot counts, for **768 schedules**, checking exact extent, work
conservation, resource nonoverlap and basic lower bounds. Other methods check
continuous phase adjacency, identical modeled scope partitions, whole-fixture
retry costs, a slower split configuration, invalid dispatch input, cancelled
and replaced candidate extent, and completion at an arrival boundary.

The model was exercised at 16, 64, 256, 1,024 and 4,096 fixture inputs across
one, two and four complete attempts, with four slots: **15 observations**, up
to 16,384 fixture attempts. The maximum observation made 16,384 dispatches,
49,152 phase visits, and 16,384 heap pops/pushes each. Explicit counts increase
with complete fixture-attempt extent, including retries. Every elapsed and CPU
observation is retained; single small timings are noisy and are not thresholds.

The dispatch implementation is `O(P + N log S)` for `P` phases, `N` fixture
attempts and `S` slots. With the fixed slot counts measured here this is linear
in input extent; output storage retains all modeled schedules. This is an
analysis of the inert simulator, not a growth proof for Fishhat, the integration
adapter, native fixtures, or GitHub's scheduler.

## The assembler is a final join, not a recurring full-history retry loop

`campaign.assemble()` reads every original in its supplied history. Calling it
after every retry would repeatedly download and parse earlier successful and
failed originals. With one suite and A attempts, that call pattern reads
`A(A + 1) / 2` originals instead of A. Per-call linearity does not make complete
campaign work linear.

Use each attempt's direct owner reader for that attempt's semantic and cleanup
decision, preserve its original and verdict, and run one complete final
assembly when the required fixture attempts are ready. If each original was
reviewed once as it arrived, this arrangement makes two original reads over the
modeled campaign lifetime: one direct review and one final join. The final
assembler independently reads the originals; a stored verdict does not supply
acceptance or current authority. This packet adds no persistent byte cache or
authority-reuse mechanism.

`campaign_work.py` imports the delivered assembler and the inert fixtures from
`test_campaign.py`. It measures one final join at 16, 128, 1,024 and 4,096 suites
with one or three complete attempts each. Each run checks exact download count,
complete raw-byte extent, selected latest attempts and preservation of failed
originals. It also deliberately exercises the rejected recurring-join pattern
at one, two, four and eight attempts, whose expected cumulative read counts are
1, 3, 10 and 36.

The source-bound output belongs in `evidence/campaign-work.json`. It records
preparation, direct owner reading and final assembly separately, plus complete
per-original and cumulative byte counts. These tiny synthetic originals are
not representative native archive sizes. Actual integration growth evidence
must include control-plane discovery, preparation, all retries, semantic
reading, final assembly and publication. Changed authoritative history can
require a new join; its cost must be counted rather than hidden behind an
earlier successful receipt.

To reproduce after the assembler and fixtures are frozen:

```sh
python campaign_work.py --output evidence/campaign-work.json
```

## Reproduction

From this directory, using Python 3.12:

```sh
python -m unittest -v test_experiments
python experiments.py --output evidence/scheduling-experiments.json
```

The retained run used Python 3.12.16 on Linux and completed all experiment
generation in approximately 0.254 seconds of elapsed time and 0.252 seconds
of own process CPU. Its source SHA-256 was identical before and after the
complete generation:

`7943fd30fd6536e31f7f848845a3f99972fe01b831626583304e6e7156879a17`

Reproduction reuses the explicitly retained job metadata observations and does
not contact GitHub. To refresh those observations, retrieve the recorded API
URL and review the source SHA, run attempt, complete job page, conclusions and
timestamps before changing the input record. New measurements do not replace
the old failed cohort's verdict.
