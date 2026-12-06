# Native fixture boundaries and routing experiment

## Decision

The first useful split is three complete fixtures in place of the current controller fixture: **runtime**, **checkpoint**, and **lifecycle**. Keep the already separate **restored-successor** fixture and existing smoke work. Every fixture owns a fresh admitted guest, its actual required setup, and its complete teardown. They may share an immutable candidate artifact; they do not share a live guest, mounted observation disk, authority handle, capture lifetime, or mutable installation.

The supplied `patches/stage-a-fixtures.patch` makes those three command routes concrete at Fishhat source **`3676b1f76f1c809f87840a1a6b593e6d92c3f765`**. It changes only `scripts/native_linux_enrollment.py`. The native helper implementations, semantic readers, watchdog values and workload cases remain unchanged. This is an experimental integration patch accompanied by inert confidence controls, not a complete Fishhat change or native qualification.

The patch retains the existing `baseline` route for the source differential experiment. That route is a diagnostic reference in this packet. An accepted Fishhat integration must make a hard cut in its authoritative profile/coverage inventory; the packet does not propose accepting old and new campaign shapes interchangeably.

## Actual ownership

| Route | Owned work | Real setup repeated in this fixture | Lifetime that stays indivisible |
|---|---|---|---|
| `runtime` | Protected inputs; Python; protected state; approved wheel payloads; bootstrap; launcher; entrypoint and paired identity observation | Controller package/probe, guest tools, private guest inputs, admitted controller, authenticated guest readiness and refusal checks | Each helper's complete interruption, retry, independent observation and cleanup; final whole guest/input/controller teardown |
| `checkpoint` | Existing checkpoint experiment followed by the complete inspection/publication/process-scope/writer-fence/journal-writer composite | Controller and guest setup; actual reboot and post-reboot refusal checks; actual storage permissions; separately owned observation disk and sink | Checkpoint experiment and cleanup precede inspection. The whole inspection composite retains its own actors, joint writer timelines, final installed/program inventories and common cleanup |
| `lifecycle` | Controller fault cases; reboot/storage; process kill; SSH transport loss; quota exhaustion, release/reuse, uncertain allocation cleanup and partial quota; cold capture, private restore, restored boot and retained-input restart; existing storage and reboot fault fixtures | Controller and guest setup, reboot and storage | Source custody → stopped original controller → live cold capture → private restore and restored boot → expired capture → retained original-input restart. The separate fault helpers remain whole fixtures |
| `restored-successor` | Existing older-restored/newer-source comparison and partial-restore interruption | Existing route unchanged | Its one source/capture/successor/restore comparison lifetime, including old and new canary identities and complete teardown |
| Existing smoke jobs | Existing disposable-runner prerequisites and interruption work | Existing workflow unchanged by the routing patch | Existing owners and cleanup conditions |

The checkpoint route repeats reboot and storage work that also remains in lifecycle. The patch does not manufacture `status: passed` prerequisite records or borrow a previous guest's storage proof. This duplication has a real cost. It is part of the scheduling experiment's setup-cost sensitivity, and actual native elapsed time and aggregate runner cost remain unmeasured.

All new routes retain clean source-before/source-after checks and `production_qualified: false` / `native_tools_qualified: false`. Runtime and checkpoint do not run controller fault qualification; lifecycle retains it. Restored-successor retains its existing controller fault calls, so the routing patch does not alter that already independent fixture.

## Why these cuts follow the current source

The current [enrollment orchestrator](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_enrollment.py) owns all the major calls in `boot_guest`. `qualify_checkpoint_experiments` explicitly owns one observation filesystem across two separately cleaned experiments. It calls checkpoint before inspection. The patch leaves that function unchanged, rather than replacing its prerequisite with an aggregate status from another job.

[`qualify_checkpoint`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_owner_checkpoint.py) requires the current verified guest and all three actual storage filesystems. [`qualify_inspection`](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_owner_checkpoint_inspection.py) independently requires verified storage and a passed checkpoint result. It builds its own complete installed input archive and fixture contexts, then independently checks the observer's cleanup reply for the full actor/path inventory before applying the semantic reader.

The [inspection observer](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_checkpoint_inspection_remote.py) invokes publication, process scope, writer fence and journal writer in `exercise_cases`. Publication uses the parent observer. Other sub-observers have their own local state, but the surrounding fixture still owns installed material, source/helper origins, the final unchanged inventories and shared cleanup. Module separation alone does not make these independent retry units. The proposed first split leaves this whole composite together; all existing 71 journal cases remain inside it.

The [guest session](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_guest.py) owns the guest directory, tool/input verification, controller process lifetime and optional observation disk. Returning from inside the existing controller and guest contexts still invokes those owners' exits. Runtime does not need the checkpoint observation disk, so the patch avoids allocating it. Checkpoint remains the only new route requesting that disk; its existing observation owner still requires confirmed writer absence before deletion.

The current `verify_guest_cleanup` unconditionally requires a storage report. Runtime has no storage workload after splitting, so the patch adds an explicit `storage_expected` input: false only for runtime. It keeps process reaping, guest/input removal, preserved base inputs and independently closed endpoint requirements. An unexpected storage report in runtime is rejected. Existing observation-storage checks, restored-boot cleanup and retained-restart cleanup remain intact for the routes that own them. This is a change in the set of resources a fixture creates, not permission to omit cleanup of created resources.

The [capture lifetime](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_successor.py) and [snapshot owner](https://github.com/nashspence/fishhat/blob/3676b1f76f1c809f87840a1a6b593e6d92c3f765/scripts/native_linux_snapshots.py) continue checking active ownership, exact source inputs, tool identity and sealed bytes. The split reduces unrelated prior reports in the lifecycle fixture because runtime and checkpoint no longer execute there. It does not replace those checks with a digest-only cache or attempt to transfer a live capture to another job.

## What the executable experiment checks

`boundary_probe.py` parses the unmodified and patched enrollment source and extracts **seven actual orchestration functions**. It does not import Fishhat modules. Every native-operation dependency, admitted guest and context owner is an inert double. Imports newly introduced inside extracted functions are refused. The experiment executes the real extracted `main`, `boot_guest`, checkpoint/capture orchestration and final cleanup-routing code against those doubles.

The saved result in `evidence/boundary-probe.json` records source SHA-256 values, normalized AST hashes, ordered action/context events, failure controls and limitations. The successful experiment established:

- The unchanged-source baseline and patched diagnostic baseline have identical ordered native-helper calls.
- The existing restored-successor route has the same ordered helper calls before and after the patch.
- The union of runtime, checkpoint and lifecycle covers all **25 distinct baseline owned operation calls** in this experiment. This is a call-routing count, not the repository's 37 prerequisite-scope inventory or the 71 journal-case inventory.
- Runtime, checkpoint and lifecycle each retain the intended ordered subsequence. Reboot and storage setup repeat deliberately in checkpoint and lifecycle.
- The unchanged checkpoint helper cannot be called without an owned observation sink and completed storage. Inspection cannot run without the preceding checkpoint result.
- Cold capture follows original controller exit. Both private restore and restored boot run inside the same simulated live capture. Retained restart follows capture exit.
- **42 injected failed-action controls** returned a failed report and left no simulated owned context open. No failed report became production qualification.
- **13 missing-cleanup controls** rejected missing base preservation, process reaping, directory removal or endpoint closure; checkpoint also rejects missing observation-writer settlement.
- **Six harness/adversarial tests** passed, including removed workload, omitted checkpoint prerequisite, unexpected runtime storage, interrupted capture lifetime, unknown profile and misrouted fault controls.

The failed-action controls cover orchestration failure propagation and context unwinding. They do not establish physical actor absence or model every exception inside a native helper. Controller/storage/reboot fault helpers and the restored-successor helper remain unchanged atomic calls in this harness. The doubles intentionally do not reinterpret their native contracts.

### Existing target controls and retained environment failures

The packet also supplies `patches/stage-a-policy-tests.patch` to adapt existing profile-routing mocks and workflow policy assertions. The mocks explicitly assert the new keyword arguments; the scope assertions follow their owning matrix rows; all three smoke and the restored-successor artifact selectors retain their complete original-file requirements with attempt-specific artifact names. The same-run approved wheel candidate test remains unchanged and passed.

The maintained full collection command collected **7,981 tests and 7,988 assertion groups, executing none**. Its generated `patches/stage-a-accounting.patch` changes only the three native workflow entrypoint fingerprints and the controller matrix scope expression. All pytest inventory/purpose rows are unchanged. The validation plugin was kept enabled.

A final focused run passed **223 existing controls in 2.93 seconds**, with the complete target diff identical before and after execution. **24 additional roundtrip controls remain unpassed in this environment**: the host refuses Unix-domain socket binding with `PermissionError`, errno 1. A short-path bind diagnostic reproduced that refusal, and the untouched Fishhat baseline's positive roundtrip control failed at the same successor-controller setup. Those 24 failures are retained and explicitly deselected from the final focused run; they are not counted as passing or removed from the supplied tests.

`evidence/target-controls.json` preserves the initial dependency/setup failure, stale-inventory refusal, collection refresh, initial 247-check run, policy-selector corrections, unchanged-baseline failure, direct socket control, final 223-check command and output, scope-limited statistics, and source/patch hashes. These checks are focused dirty-worktree confidence evidence, not a complete clean current-source unit receipt or native qualification.

The frozen observed source hashes are:

| File | SHA-256 |
|---|---|
| Original enrollment source | `e408d984e3663e557fcf9c71b8220c6922076849eb22d870b4cfd31590cf84ec` |
| Patched enrollment source | `81a1813b0b9ef5859550fe7b77c2c9f820df4c8c228cae442c64201d875c8207` |

## Reproduce without native execution

Use two isolated clean worktrees at the inspected Fishhat commit. Apply `patches/stage-a-fixtures.patch` only to the second. From this packet directory, run:

```sh
python boundary_probe.py \
  --original /absolute/original/scripts/native_linux_enrollment.py \
  --patched /absolute/patched/scripts/native_linux_enrollment.py \
  --output /absolute/results/boundary-probe.json

FISHHAT_ORIGINAL_FILE=/absolute/original/scripts/native_linux_enrollment.py \
FISHHAT_PATCHED_FILE=/absolute/patched/scripts/native_linux_enrollment.py \
python -m unittest -v test_boundary_probe
```

These commands run inert source extraction and ordinary temporary result-file I/O. Do not execute the new native profile commands locally as a substitute for the repository's explicitly enrolled hosted-runner requirements.

## Required integration work and remaining limits

The routing patch is deliberately small and reviewable. This packet supplies the workflow matrix, scoped existing-test adaptations and reviewed entrypoint-accounting refresh separately. The integration agent still needs to connect explicit exact-candidate receipt/required-scope accounting and profile-aware independent native readers, then refresh affected accounting and tests against the actual integrated source. Same-run candidate admission, clean exact-source qualification and complete unit receipts remain separate obligations. The reference scheduler's records cannot replace the native observation readers or current resource-authority checks.

Select the smallest accepted change through ordinary Fishhat gates. Run all retained workloads under the new actual fixtures and independently verify complete resource cleanup before treating these routes as independent successful evidence producers. Keep the inspection and recovery composites whole until a separately justified cut preserves their live relationships. No corpus of unit doubles can establish that the new native guest preparation has no hidden environmental dependency.

The patch does not fix the current journal `unlinkat`/`rmdir` verifier mismatch, incorporate the adjacent evidence-transport work, eliminate largest-original allocations, change cancellation policy by itself, or grant native release qualification. It provides the concrete producer-routing half of the scheduling handoff, with its remaining acceptance work visible.
