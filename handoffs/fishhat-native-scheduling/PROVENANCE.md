# Scheduling and evidence provenance

This is an independently reviewed integration design for Fishhat source
`3676b1f76f1c809f87840a1a6b593e6d92c3f765`. The reference scheduler exercises
selection and rejection rules with inert evidence. It is not an authenticated
GitHub collector, a native observation reader, or permission to accept a native
cohort. GitHub documentation and the exact pinned action sources below were
inspected on 2026-12-06.

## Protect an explicitly selected campaign inside the existing workflow

The current [CI workflow](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/.github/workflows/ci.yml)
uses one branch-scoped concurrency group with cancellation enabled. A newer
`main` push can therefore cancel the older run's native work, even if a native
job has its own concurrency setting. Give an explicitly selected
`workflow_dispatch` campaign its own run-specific group, while ordinary main
pushes and pull requests retain their existing ref-scoped cancellation:

```yaml
concurrency:
  group: ci-${{ github.workflow }}-${{ github.event_name == 'workflow_dispatch' && github.run_id || github.ref }}
  cancel-in-progress: ${{ github.event_name != 'workflow_dispatch' }}
```

Later `main` pushes cannot cancel that selected dispatch through the shared
branch group. The change uses the existing workflow and same-run candidate
build, with no cross-run artifact transfer. `GITHUB_RUN_ID` remains the same
when retrying the dispatched run. Source checkout must remain that run's
immutable `GITHUB_SHA`, never the then-current `main`. The existing native job
conditions permit dispatch on `refs/heads/main`; there is no arbitrary old-SHA
input. Verify the actual event SHA recorded for the dispatch before identifying
it as the intended candidate.

This protects only explicitly dispatched campaigns. Ordinary automatic main
runs can still be superseded, and their cancellation remains unaccepted
evidence. The selected run's results can establish evidence only for its exact
candidate; they do not qualify newer source merely because it is now on `main`.

The capacity tradeoff is narrower than protecting every main push. A dispatch
starts a new full CI run, including its candidate build and unit work, and can
duplicate an already-running automatic campaign. It cannot retroactively
protect that automatic run. Select a campaign deliberately and avoid redundant
dispatches; separately dispatched campaigns each receive their own group and
can still compete for runner capacity. A matrix `max-parallel` bounds jobs
within one campaign, not all campaigns in the repository. Keep queue pressure
and observed elapsed time visible without silently dropping required suites
or treating an unrun candidate as qualified.

Changing only `cancel-in-progress` to false on the old shared group is
insufficient. Current GitHub concurrency defaults replace an already-pending
run when another arrives. GitHub now documents `queue: max`, which permits up
to 100 pending entries and cancels additional arrivals. That is not a durable
complete queue, and it cannot be combined with `cancel-in-progress: true`.
The proposed per-run key does not depend on this optional queue feature or
claim FIFO admission.

Sources: [concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency),
[run variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables),
[matrix failure and parallelism behavior](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations).

## Stage A: independent execution, one complete native attempt

Introduce only independently owned fixture suites whose setup, workloads,
live authority/recovery timelines, observations and positive cleanup are
complete within that suite. Repeated setup is an explicit cost of isolation;
splitting a continuous timeline into parallel phases is not allowed. The
source-linked boundary analysis in this packet identifies candidate cuts and
the obligations they retain.

Every required suite remains required for the same exact candidate. If a
matrix is used, `fail-fast: false` prevents one failure cancelling the other
independent suites. Keep `continue-on-error` false for required work. A failed
suite is a failed campaign; it must not turn into a successful job merely
because an artifact was uploaded. A final collector must classify failed,
cancelled, skipped and missing results instead of being skipped itself by a
normal successful-`needs` condition. Its diagnostic execution does not imply
acceptance.

Stage A accepts evidence only from one native execution attempt. Targeted
diagnostic selections can be useful before then, but cannot supply a complete
campaign verdict. Required inventory and expected candidate conditions come
from the exact reviewed source and trusted invocation, not from whichever
scopes a producer happened to report.

## Stage B: retry one complete fixture with its original identity retained

GitHub can rerun one failed job and its dependent jobs. Jobs not rerun keep
their earlier outputs. The run ID and event SHA stay fixed, while
`GITHUB_RUN_ATTEMPT` increments. Consequently, a retrying aggregator's attempt
number is not the producer attempt number of every artifact it receives.

The candidate build and each native fixture require distinct producer
identities:

| Item | Identity that must remain explicit |
| --- | --- |
| Candidate input | Repository, exact source/tree, build workflow/run/attempt/job, immutable artifact ID, complete bytes and digest, installed profile and dependency/runtime closure |
| Native fixture original | Campaign, suite, exact source and fixed workload/reader configuration, workflow/run/attempt/job, unique fixture/resource identity, artifact ID, complete bytes and digest |
| Reader result | Which complete original was consumed, exact independent reader source/configuration, scope/result, and positive cleanup evidence for that fixture |
| Campaign selection | Complete authoritative attempt history, latest attempted original for each required suite, all unsuccessful predecessors, and every unresolved cleanup obligation |

Do not rebuild the candidate merely to make its attempt number match a
retrying fixture. Rebuilding or replacing it changes the producer tuple and
may change bytes; any such change starts a new campaign. Conversely, keeping
the same source string does not authorize arbitrary candidate artifacts.

Select the latest attempt for each required suite from a complete,
independently obtained execution history. A later failure, cancellation,
missing original or unfinished execution must prevent falling back to an
older passing original. A latest passing whole-fixture retry may replace that
suite's failed verdict only under the new explicit Stage B policy, with the
failed original retained and independently resolved cleanup. Do not combine
phases, case subsets or cleanup from different fixtures. A successful retry
does not retroactively make an earlier failed native cohort successful.

Missing cleanup is a separate unresolved obligation. A GitHub cancellation
conclusion, timeout, terminated process tree, fresh runner or success flag is
not positive proof that all guest actors, owned paths, endpoints and storage
lifetimes were closed. Neither the complete campaign nor a retry of an
affected fixture may be admitted while its required cleanup remains unknown.
An independent complete closure observation can resolve that obligation only
with the old fixture's exact identity; the new fixture's cleanup cannot do so.

Source: [rerunning workflows and jobs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs),
[cancellation mechanics](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation).

## Current Fishhat gates that must remain intact

[`native_linux_owner_wheels._prepare_inputs`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_owner_wheels.py)
requires clean exact source, matching installed platform, unchanged candidate
bytes, the matching bootstrap, and bundle provenance whose `github_run_id`
equals the current `GITHUB_RUN_ID`.
[`test_controller_downloads_same_run_candidate_after_installed_gate`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/tests/test_native_owner_wheels.py)
also requires the installed Linux dependency and rejects `run-id` and
`repository` overrides in the candidate download step. Keep those properties
through Stage A. The current bundle provenance alone does not record every
producer field needed by Stage B, so an independently bound build receipt and
exact artifact selection are integration work, not something this model
silently assumes exists.

[`unit_shards.check_constituents`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/unit_shards.py)
requires all unit shard receipts and their assembler to share the same
workflow run and attempt, with exact clean source, complete disjoint inventory
and all phases passing. Do not apply native retry composition to unit shards.
[`check_evidence.current_run`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/check_evidence.py)
selects the latest exact-source canonical unit run and validates it; it does
not search backward for an older green result if the latest is invalid.

The [observed journal cleanup-reader mismatch on `3676b1f`](https://github.com/nashspence/fishhat/issues/499#issuecomment-7462442275)
needs a source repair. Such a repair changes the candidate: Stage B cannot reuse the old
source's passing suites to qualify that new source. This packet does not
implement cross-commit proof reuse or rewrite any failed cohort.

## The pinned download action is not an acceptance reader

Fishhat currently pins
[`download-artifact` d3f86a1](https://github.com/actions/download-artifact/blob/d3f86a106a0bac45b974a628896c90dbdf5c8093/src/download-artifact.ts)
and
[`upload-artifact` ea165f8](https://github.com/actions/upload-artifact/blob/ea165f8d65b6e75b540449e92b4886f43607fa02/action.yml).
Inspecting those exact sources exposed three consequential details:

1. The downloader supports explicit artifact IDs, but its ID-selection path
   lists artifacts with `latest: true`. If only some requested IDs are found,
   it warns and can still succeed. Zero matches fails.
2. This pinned downloader warns on an artifact digest mismatch; it does not
   fail the step. Newer action documentation describes different defaults.
3. Uploading with `overwrite: true` deletes the old artifact first. Default
   `overwrite: false` instead fails a duplicate name.

Use attempt-unique original names and preserve `overwrite: false`. Do not
recover history by merging same-named files or globs into one directory. The
collector must independently require the full expected artifact-ID inventory
and verify complete bytes, extent and digests. Fetch original artifacts by
exact immutable ID using a complete authenticated inventory; a green download
step or an artifact's friendly name does not establish those joins. Artifact
expiration is a visible inability to reconstruct a campaign, never a reason
to waive an original or silently substitute another one.

## Trust boundary of the reference scheduler

The scheduler receives trusted plan and history inputs. Their Python types,
hashes or flags do not authenticate a GitHub origin. A production adapter must
read all pages of all relevant run-attempt/job inventories, join exact
workflow/repository/source identities, account for jobs that produced no
artifact, and reject duplicate, foreign or ambiguous records. It must resolve
the complete expected suite inventory from reviewed source before observing
results. A caller cannot omit an inconvenient attempt and still claim the
history is complete. The adapter must also establish that all native work
admitted for that generation is represented and terminal. The reference takes
an explicit trusted `Admission(suite, attempt)` inventory, recorded by the
calling coordinator before requesting native execution. It does not derive
that inventory from producer JSON or the job rows being checked. A job with
no admission is rejected; an admission without a job keeps the result waiting,
even when an older or newer job for that suite passed.

An increased run attempt with only older job rows visible is not evidence
that no retry is pending: new rows may not have materialized yet. This race
was reproduced against the first reference revision and corrected with the
explicit admission inventory. The tests include missing new rows, an older
admitted hole, duplicate/foreign/future intents, and an intent change during
reading. A collector running within CI needs this native dependency/admission
closure boundary; simply waiting for the whole workflow to finish inside that
workflow's own final job would deadlock.

This is a validation scheduling input, not product authority or a new request
for maintainer approval. The packet implements no persistent coordinator,
GitHub dispatch adapter or permissions change. An adapter must serialize its
admission view with retry requests and account for retries initiated outside
that route. It must also give a definite, independently established request
rejection an explicit disposition; a timeout cannot be treated as proof that
the request was not accepted. Those request-lifecycle operations are outside
the pure model, which safely leaves an unmaterialized intent waiting.

History also has a freshness boundary. Freeze a closed campaign selection for
evaluation or reread authoritative history before publishing its verdict. A
result verified before a new retry begins must not masquerade as the latest
campaign state after that retry has failed or remains unfinished. The final
receipt should bind the history revision/digest and the selected producer
tuples; independent readers consume the referenced original bytes. An
integration should reject a concurrent history change and retry collection,
not accept a stale selection.

The prototype deliberately leaves a failed or missing original with unknown
cleanup blocked. It has no API that fabricates retrospective closure or lets
a later successful fixture close the earlier lifetime. An integration that
supports deferred cleanup needs the owning cleanup implementation's separate
independent closure record and exact fixture join.

The fixture tests can demonstrate rejection of stale or contradictory input
records. They cannot demonstrate that a real API collector paginates,
authenticates, detects concurrent change or preserves artifacts correctly,
because that adapter has not been implemented here. The independent native
semantic readers and positive cleanup readers likewise remain required.
