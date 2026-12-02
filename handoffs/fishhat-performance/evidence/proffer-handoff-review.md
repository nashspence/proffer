# Proffer publication conventions and approved Fishhat activation scope

Read-only review for the handoff publisher. GitHub API retrieval on 2026-12-02 found Proffer main unchanged at `2ce5e15c3191fcdc2be70213c0170f57c852a883`. No repository, issue, branch or approval was written. The captured original records are in `proffer-source-snapshot.json`.

## Publication layout and protocol

The current [README](https://github.com/nashspence/proffer/blob/2ce5e15c3191fcdc2be70213c0170f57c852a883/README.md) requires the handoff record at `.reference/proffer.json`. Publication and consumer disposition records belong in the owning issue, not inside the published commit. The [schema](https://github.com/nashspence/proffer/blob/2ce5e15c3191fcdc2be70213c0170f57c852a883/schema/proffer.schema.json) owns the closed record forms; [check.py](https://github.com/nashspence/proffer/blob/2ce5e15c3191fcdc2be70213c0170f57c852a883/check.py) additionally checks commit-identity publication claims. Validation does not establish factual truth, numerical approval or integration acceptance.

Relevant existing examples:

| Repository and branch | Immutable handoff record | Pattern |
| --- | --- | --- |
| Proffer `handoff/fishhat-84-ci-growth-20261123` | [912dd2d](https://github.com/nashspence/proffer/blob/912dd2daab9c5d5d70b64ec3f8c84cadd4e0dff1/.reference/proffer.json) | `.reference/proffer.json` plus `handoffs/fishhat-ci-growth/HANDOFF.md`, validation notes, finite scripts and retained evidence. Source names Fishhat and its inspected base, with work_state `unchanged`. |
| Proffer `riverhog-991-native-batch-growth-reference` | [9e6613e](https://github.com/nashspence/proffer/blob/9e6613e201b51aa353806dd4792b70b6a05aa6e1/.reference/proffer.json) | Reference patch and evidence under `.reference/`; exact source tree, earlier failures and unfinished qualification are retained. |
| All `proffer/operational-wall-clock-allowances` | [a27cc75](https://github.com/nashspence/all/blob/a27cc75554d0526c1222fec2848da4cf23d6737a/.reference/proffer.json) | Small policy/test reference at `.reference/`; no new runner, calibration or consumer activation claimed. |
| Fishhat `reference/451-performance-policy-cutover` | [d491506](https://github.com/nashspence/fishhat/blob/d4915061829bba53c6039fb73c6d73ffdd92e79c/.reference/proffer.json) | Earlier cutover handoff with `.reference/HANDOFF.md`; its need for a numerical decision is now resolved by the user's approval. |

Recommended new Proffer branch: `handoff/fishhat-451-approved-performance-20261202`, based on the existing Proffer main. This is a naming recommendation, not a protocol mandate. Keep protocol implementation unchanged. Use `.reference/proffer.json` and `handoffs/fishhat-performance/` containing the integration handoff, approved design requirements, the two-row initial limits payload, compact evidence/provenance and validation results. Reference branches need not be merged into Proffer main or Fishhat main.

The handoff's `source.repository` should name `nashspence/fishhat`, with the actual inspected Fishhat revision and `work_state: unchanged` when no product code is supplied. This follows the existing Fishhat research example. The Proffer base is separate publication context. If current Fishhat is reread after the research baseline, `later_inspected` can record that revision without pretending the earlier experiments ran there.

Proffer has no special ban on PDF/ZIP artifacts and no mandatory separate binary format. Prefer an immediately readable handoff and machine-readable exact requirements; retain the historical proposal/report and original evidence unchanged, either as listed branch artifacts or immutable URL/SHA-256 companions. Do not put a mutable download URL in place of reproducible identity. Enumerate and verify actual listed artifacts: schema validation alone does not verify their existence or contents.

Before publication, run the existing Proffer tests and `python check.py .reference/proffer.json`. After the immutable commit exists, verify its content/commit or tree identity and post a separate valid publication record in the new owning Fishhat issue. That avoids a self-referential commit field inside the handoff. The later integration disposition belongs in that issue and identifies actual integration commits, checks and any partial/deferred scope. The new handoff may explain that it resolves the old #451 handoff's pending numerical authority; do not imply that all earlier cutover findings or accepted work were invalidated.

## Approval is settled; activation work is concrete

The user has now approved the proposal's numbers and workload scope. The new issue and handoff should say **approved design, integration/activation pending**. Do not ask the integration agent to obtain the same numerical approval again. Preserve the old `PROPOSED` report/JSON as historical research, then add an explicit current approval statement and unchanged approved requirements. The non-authoritative nature of a Proffer transport record does not erase the maintainer's separate approval; the owning Fishhat issue records that authority.

The exact reviewed workload JSON has SHA-256 `08cdc0cbf38869930dd447bb0876495e6decd5cc149d3fe019be7453e0cb61a1` before this handoff. The approved numbers are:

| Canonical operation | Approved seconds |
| --- | ---: |
| Inspect context | 2 direct / 5 SSH |
| Prepare host Plan | 2 direct / 5 SSH |
| Capture live scope | 5 |
| Apply host Plan | 10 at each genuinely supported p1/p2/p4 configuration |
| Upgrade stateful app | 30 routine / 60 cold recovery closure |
| Restart stateful app | 10 |
| Discover and exact replay | 2 direct / 5 SSH |
| Resume interrupted host change | 10 |
| Backup 1 GiB | 120 |
| Drill and dispose 1 GiB | 180 |
| Recover from independent kit, 1 GiB | 300 |
| Relocate stateful app, 1 GiB | 360 |
| Cleanup reviewed frontier | 10 |

The four fixed large release targets remain backup 16 GiB **1,500 s**, drill/dispose **1,800 s**, independent-kit recovery **2,100 s**, and relocation **3,600 s**. Preserve their exact D/C/K workload, complete boundaries, independent custody/fencing and declared preparation conditions. Do not derive new large limits by multiplying local measurements. Zero additional optional headroom remains part of the approved design for genuinely applicable future optional producers; null/inapplicable is not a way to omit real work.

The first executable pair is unchanged:

- `checkpoint_cas16_warm`: `500000000` ns on `public-linux-x64-4cpu-prepared-ext4-v2`.
- `checkpoint_cas16_process`: `1000000000` ns on the same profile.

Both publish the same sixteen new heads with one writer. Each uses three distinct legitimately initialized canonical-null fixtures; six observations total. Fixed target head values may be prepared as inputs, but no measured head may be prepublished and no required comparison, lock, I/O or synchronization may move into setup. Warm dispatch ends only with the complete response. The full-process counterpart includes interpreter/imports, actual open/validation, all sixteen publications, required output, closure and complete foreground/descendant exit. It cannot inherit a preopened handle. First genesis remains outside only because these cases are publication into already enrolled custody.

The user's approval settles requirements. It does not certify that a current implementation meets them, approve arbitrary thinner bindings or activate all unfinished native operations. The 13-operation catalogue and four large cases are normative requirements whose actual implementations/profiles/fixtures still need to exist. Current shared small-CI bounds are 32 cases, 30-second phases and a 300-second cohort; copying the full native/large catalogue into that authority would be an invalid activation, not completion of the task. Begin with the two available storage cases and attach later complete-operation activation to the existing owning packets.

## Minimum initial integration packet

1. **Two ordinary rows and thin bindings.** Use the current shared schema-2 ordinary limits without a new allowance compiler. Review that this checkpoint operation has no extra optional progress/resume-save/logging producer; mandatory publication and continuity work stays core. The binding must identify real installed `CheckpointStore`, exact workload/reset and completion semantics, preparation/adapter/verifier hashes, and the warm row's full-process counterpart. Reuse the guarded #66 recipe, but invoke the current public shared performance entrypoint rather than its older private experimental coordinator.
2. **Exact installed candidate.** Build/install the selected candidate and the shared package outside a clean candidate checkout, including ignored/untracked artifacts. Use the exact required Python 3.12.16. Record source-to-artifact/install provenance, actual module/runtime identities and fixture/verifier identity before and after execution. Naming a candidate SHA does not prove an unrelated installed binary came from it.
3. **Real prepared resources and current approval.** Use the shared prepared-v2 helper once per bounded cohort, with real root directory admission and the actual protected ext4 pair. Do not substitute the local ordinary_enrollment fixture. Shared package, independently approved limits/bindings and candidate are separately selected immutable revisions. The trusted parent owns admission, raw wall clock and verdict.
4. **Six complete raw observations.** Three for each row, every one correct and within its own approved cap. Separate setup, startup, verifier and cleanup costs according to the binding. `run` must complete promised work; verifier/close cannot finish omitted publication. Retain misses, failures and unqualified outcomes; no means, fastest-repeat selection, later rerun, null-process subtraction or added headroom changes their disposition.
5. **Exact-candidate required association.** Prepared v2 runs in an authentic allowlisted main-ref push/dispatch/schedule context. A reviewed trusted dispatch selects the reviewed PR candidate independently, builds/runs that exact SHA and associates the required result with that same SHA. Prove that missing, failed, unqualified or over-budget results cannot satisfy the required check. A post-merge dashboard is insufficient, and event/ref spoofing is prohibited. Report a concrete check-writing/branch-rule permission blocker if association cannot be configured; do not replace it with advisory success.
6. **Preserved cleanup and status.** Post-verify and remove only owned prepared resources on every outcome, including partial setup. Preserve the original gate exit status. Keep profile preparation, independent verification, teardown and provenance complete without introducing a project-specific timer, calibration service, registry or recurring 12-worker campaign.

Those are implementation and acceptance prerequisites, not a new numerical design pause. Keep the same approved values during implementation. A real infeasibility or owning-contract conflict calls for a concrete evidence-backed follow-up, not silently narrower work.

## Unpause and profile applicability

Do not turn unrelated shared core-profile suspension into a checkpoint-only blocker. The captured current-approval replay on 2026-12-02 found prepared-ext4-v2 active and native-api-v1 suspended. The actual runner calls `require_current` for the profiles present in its authority, so a two-row prepared-only authority evaluates prepared approval. The initial gate must perform its own live check; historical replay is not a current acceptance receipt. If the selected prepared profile is suspended/stale at execution time, only its shared owner can complete the actual reinstatement path. Fishhat cannot bypass it, but it also need not wait for core reinstatement when core is not selected.

Likewise, #439 guest custody qualification is separate from the prepared-host timing cohort. Do not rerun the entire guest campaign on each PR, or call the prepared timing pass a new native writer/recovery qualification. The approved future catalogue still requires its actual provider/capacity-qualified native facilities, complete current authority/fencing and independent completion evidence. The recovery-kit K envelope remains an explicit workload assumption to verify against its pinned artifact manifest, not a measured current kit or a product extent limit.

The existing historical 473.010732/605.141475 ms findings remain visible as misses against their original unapproved 320 ms comparison. The new 500 ms approval does not retroactively reclassify them. Local UID1000 diagnostic results likewise remain unqualified comparisons and do not earn either approved gate's pass.

## Validation scope of this review

Read only: current Proffer README/AGENTS/schema/validator/branch inventory and three relevant immutable examples; prior Fishhat #451 handoff identity; existing shared runner/profile documentation; approved proposal JSON and prior approval snapshot. No Proffer record was authored for publication, no external write occurred, no performance operation or broad validation ran, and no current shared approval was asserted beyond the retained snapshot.
