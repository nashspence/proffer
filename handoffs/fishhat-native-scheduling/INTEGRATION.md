# Receiving the scheduling handoff

The reference is based on Fishhat
`3676b1f76f1c809f87840a1a6b593e6d92c3f765`. Review the current source and active
native work before selecting a finite change. Do not merge the Proffer branch
into Fishhat; it also contains inert experiments and handoff documentation.

## 1. Protect one selected campaign

`patches/protect-selected-candidate.patch` changes only workflow concurrency.
An explicit `workflow_dispatch` on main has its own run-ID group. Automatic
main and PR runs retain their existing grouping and cancellation. This is a
small independently reviewable change; it does not require completing the
fixture split or the new retry adapter first.

The complete candidate is the event's exact source plus the same run's installed
Linux build. Verify the actual event SHA before calling the dispatch the intended
candidate. New pushes can move main without moving that run's checkout. Manual
cancellation, platform failure, watchdog expiry and queue capacity remain possible
and remain failed or incomplete evidence. A dispatch starts a new full build and
CI run, so avoid repeatedly dispatching the same work merely to poll progress.

Keep the existing source/bundle checks and read-only token. No new secret,
`pull_request_target`, `workflow_run` privilege boundary, or external run-ID
candidate-download override is needed.

## 2. Separate complete native fixtures

Apply/rework the Stage A fixture, workflow, scoped policy-test and generated
accounting patches together against the receiving source. They provide three
controller profiles while retaining smoke and restored/source work. Existing
helper predicates are not rewritten by the fixture patch. It changes orchestration
and a profile-specific cleanup expectation for runtime's absent storage workload.

The concrete control paths are `boot_guest`, `qualify_checkpoint_experiments`,
`captured_guest_checks`, `verify_guest_cleanup`, and `main` in
`scripts/native_linux_enrollment.py`. `BOUNDARIES.md` maps their actual source
dependencies. Do not split journal/fence authority phases, inspection's common
postflight, or the capture/restore/restart timeline into retryable steps.

The patches retain a diagnostic `baseline` route for differential confidence
testing. The integrated authoritative profile inventory needs one hard cut to the
new owners. Keep the original scope obligations in source-owned readers/accounting;
do not install a second hand-maintained scope registry from the generic model.

The new matrix has two controller slots, failure propagation, unchanged per-profile
watchdogs and attempt-specific original names. Existing smoke and restored/source
uploads also gain attempt suffixes. Their own jobs, dependency boundaries and
payload commands remain intact. No original may be overwritten on retry.

Complete Stage A when independently checked originals establish the complete
required source-owned inventory for one candidate and one native attempt. Missing,
skipped, cancelled or failed suites prevent completion. Targeted profile runs are
diagnostics until that complete join exists. Individual GitHub job success or an
artifact upload is not native semantic or cleanup proof.

The reference assembler demonstrates these joins with synthetic records; it is
not automatically wired into the workflow patch. Adapt the existing independent
Fishhat readers and evidence route to the new profile owners. Preserve every
retained native prerequisite and journal case rather than substituting the probe's
25 helper-call count for native coverage.

Coordinate evidence ownership and transport with
[#503](https://github.com/nashspence/fishhat/issues/503). The checkpoint composition
still has its large original evidence. Job splitting alone does not make that
producer or its readers bounded. Resolve the reported short-read custody issue
through the actual evidence owner; never treat unchanged metadata as immutable
bytes or add a whole-file scan to every short query.

Measure fresh guest preparation, actual suite work, verification, final cleanup,
elapsed time, runner work and artifact storage in the receiving configuration.
Compare matching work and conditions. Retain the simulation's adverse setup-cost
and capacity cases as investigation questions, not numeric performance gates.

## 3. Add complete-fixture retries under an explicit native join

`campaign.py` is a small pure reference, not a service to deploy. It separates:

- `Plan`: exact source/tree, fixed workload and reader conditions, complete expected
  suite inventories, and the original installed-candidate producer identity.
- `Snapshot`: the complete authenticated job history, the current upstream
  candidate identity, and independently owned scheduling admissions.
- `Artifact`: immutable ID, full byte extent and digest for an original.
- `Verdict`: independent scope semantics and independent whole-fixture cleanup.
- `Outcome`: latest selections, references to all historical originals, unresolved obligations,
  complete history identity and a verdict for that observed generation.

The plan binds the campaign's expected candidate. A suite that does not consume
the wheel bundle must not pretend it did; its actual dependency and provenance
requirements remain with its native reader. Likewise a conditions digest is not
proof that observed tool/runtime/profile conditions match it. The real readers
must establish those joins from originals and admitted inputs.

Before permitting Stage B acceptance, implement the following boundary with the
existing workflow and review owner:

1. Record the exact suite/attempt requested before submitting a retry. The trusted
   expected set cannot be inferred from only the currently visible job rows.
   Reconcile manual/UI retries, definitive request failures and uncertain request
   outcomes. An admitted retry whose row is absent remains waiting. This is
   validation orchestration context, not authority over product operations.
2. Read every relevant job and artifact page, including unsuccessful and previous
   attempts. Reject ambiguous/foreign/duplicate producers and missing expected
   inventory. The generic `Snapshot` class cannot authenticate a fabricated caller.
3. Retain the original successful installed-build run/attempt/job/artifact tuple.
   If that upstream producer is rerun, replaced, fails, or changes conditions,
   invalidate the old plan. Do not relabel an old build as the current attempt.
4. Obtain originals by exact immutable identity and verify full extent/digests.
   The exact pinned download action warns about partial ID matches and digest
   mismatches; its successful step is insufficient. Preserve failed originals and
   use explicit per-attempt storage paths, never merging convenient filename globs.
5. Run the complete suite's independent semantic reader and a separate complete
   fixture-cleanup interpretation. The synthetic readers in the test modules are
   examples of the interface only and must never become native predicates.
6. Select the latest admitted complete fixture for each required suite. Never
   splice phase/case results or select an older green behind a newer failure or
   unmaterialized retry. Old semantic failures may remain correctly failed while
   their cleanup is positively closed; an invalid or missing original cannot be
   disguised as such a closed failure.
7. Bind the final receipt to the full history fingerprint and original selections.
   Reject history/admission changes during assembly. Before publishing or consuming
   a result as current, reconcile that same generation with retry admission. Two
   reads inside the pure model do not implement an atomic live publication protocol.

Keep the existing one-attempt requirement for complete unit receipts. Native
composition does not authorize combining unit shards from different attempts or
turn an old source's complete receipts into current-source proofs.

Use direct per-attempt owner reviews for retry decisions and one complete final
join. Running the full historical reader set after each failure creates quadratic
cumulative work; `campaign_work.py` demonstrates the error. The model has no
persistent byte cache and makes no cached current-authority claim. Repeated final
assembly after a process loss or invalidated collection has an explicit reread
cost that must remain visible in complete integration growth evidence.

## Cleanup and current failures

The existing producer's exception path unwinds resource owners but can bypass the
later `verify_guest_cleanup` observer. Unwinding, a fresh runner, a cancelled job
or a new passing guest cannot replace independent positive cleanup of the failed
fixture. Obtain that observation from the owning lifetime or leave the obligation
unresolved. The reference does not implement retrospective closure of a missing
or uncertain original.

The [current #499 defect](https://github.com/nashspence/fishhat/issues/499#issuecomment-7462442275)
is a native trace-reader mismatch. A source repair creates a new candidate and
therefore needs fresh candidate-scoped evidence. Stage B does not allow an agent
to combine old passing suites with the repaired source. It helps same-candidate
transient retries and diagnostic isolation; it does not repair that verifier.

These changes do not reopen approved budgets, reclassify old failed cohorts,
change native release governance, or introduce another global prerequisite to
ordinary authorized implementation. Record the receiving disposition and exact
integrated evidence in the owning Fishhat issue using Proffer's existing protocol.
