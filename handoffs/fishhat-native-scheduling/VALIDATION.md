# Confidence evidence and reproduction

This packet has no complete Fishhat qualification claim. It contains executable
source-routing experiments, synthetic protocol controls, workflow policy checks,
focused existing Fishhat tests and modeled scheduling costs. No native campaign,
VM, privileged guest setup or production benchmark was launched for this handoff.

## Exact sources

- Fishhat base: `3676b1f76f1c809f87840a1a6b593e6d92c3f765`.
- Proffer protocol parent: `2ce5e15c3191fcdc2be70213c0170f57c852a883`.
- The owning issue's publication record names the final immutable reference commit.
- `evidence/confidence-controls.json` records final code/patch hashes, compilation,
  test/lint/application commands, source stability, and patched-worktree diff hash.
- `evidence/target-controls.json` records the focused target run and its generated
  collection/accounting review separately from the inert reference controls.
- Each experiment report binds its inputs and relevant implementation hashes.
- `evidence/patch-reconstruction.json` confirms that applying the complete supplied
  patch set in another fresh worktree reproduces the exact tested target diff.

The original Fishhat checkout remains unchanged. Patches were applied in isolated
worktrees. Dirty-worktree focused results do not supply a canonical unit receipt.

## Focused target controls

The final selected run passes 223 existing controls in
`test_native_linux_enrollment.py`, `test_native_linux_roundtrip.py`,
`test_native_owner_wheels.py` and `test_ci_config.py`, with the normal validation
plugin enabled. Its exact command and 24 explicit deselections are retained in
`evidence/target-controls.json`. Those 24 checks remain **unpassed**, not skipped
by changes to their source: the host rejects Unix-domain socket binding before
their fake successor controller starts. A direct short-path bind and the same
positive roundtrip control in the untouched baseline reproduce `EPERM`.

The initial 247-control run, the baseline/environment controls, correction runs,
and final run are retained separately. Stale artifact-name selectors and new
keyword-argument mocks were corrected without deleting their scope assertions.
The complete collection refresh used the maintained `--evidence-generate` route:
7,981 tests / 7,988 assertion groups collected, zero executed. Generated changes
are confined to the three native workflow fingerprints and the controller matrix
scope expression. No validation plugin or mandatory gate was disabled.

A final replay after two Ruff layout changes binds the passing selected run to
the final complete target diff. Earlier pre-format results retain their earlier
hashes. The 24 socket-dependent checks still require another environment, and the
rest of Fishhat's full validation was not run.

## Reproduction environment

Observed interpreter: Python 3.12.16 on Linux x86_64. Reference experiments use the
standard library except workflow inspection, which uses PyYAML 6.0.3. Proffer uses
its existing `requirements-dev.txt`. Target tests and lint use Fishhat's locked
environment; no project dependency versions were changed.

After fetching this Proffer commit and the exact Fishhat base, use a fresh Fishhat
worktree for the patches. The names below are shell variables for your paths; they
do not refer to hidden credentials or an external service.

```bash
packet=/absolute/path/to/proffer/handoffs/fishhat-native-scheduling
fishhat_base=/absolute/path/to/unchanged/fishhat
fishhat_trial=/absolute/path/to/isolated/fishhat-trial

git -C "$fishhat_base" worktree add --detach "$fishhat_trial" 3676b1f76f1c809f87840a1a6b593e6d92c3f765
git -C "$fishhat_trial" apply "$packet"/patches/*.patch

cd "$fishhat_trial"
uv sync --locked --all-packages --group dev --python 3.12

cd "$packet"
python run_confidence.py --original-root "$fishhat_base" --patched-root "$fishhat_trial" --output /tmp/scheduling-confidence.json
python boundary_probe.py --original "$fishhat_base/scripts/native_linux_enrollment.py" --patched "$fishhat_trial/scripts/native_linux_enrollment.py" --output /tmp/scheduling-boundaries.json
python workflow_probe.py --original-root "$fishhat_base" --patched-root "$fishhat_trial" --output /tmp/scheduling-workflow.json
python experiments.py --output /tmp/scheduling-model.json
python campaign_work.py --output /tmp/scheduling-campaign-work.json
```

Use the locked interpreter or an equivalent environment containing PyYAML for the
workflow probe. `run_confidence.py` uses the trial worktree's locked Ruff executable
and the interpreter that runs the script. The commands write local evidence only.
The source-extraction probe replaces all executable native dependencies with inert
doubles. The workflow probe imports only the inspected pure watchdog modules and
blocks actor/process/network execution through an audit hook.

## Reference controls

The final reference test command executes 76 methods:

| Group | Methods | Actual scope |
| --- | ---: | --- |
| Boundary extraction | 6 | Actual orchestration AST with inert dependencies; mutation controls |
| Campaign behavior | 15 | Complete expected extent, whole-fixture selection and cleanup retention |
| Independent campaign attacks | 36 | Identity/inventory/byte/history/admission corruption and race controls |
| Schedule simulation | 13 | Work conservation, modeled capacity/cancellation and atomic fixture phases |
| Workflow controls | 6 | Actual patched YAML, source pinning, no hidden failure/overwrite and unchanged gates |

Within those methods are 42 failed-action cases, 13 missing-cleanup controls,
768 exhaustive small schedules, and additional adversarial subcases. These are
not additional native case counts. Proffer's three schema/protocol tests are
run separately. Python compilation and Ruff E4/E7/E9/F check the supplied reference
code; they do not establish native behavior.

The assembly controls include old failure followed by a full successful retry,
latest failure behind older success, invalid/missing old originals, unresolved
old cleanup, unstarted skipped jobs, active jobs, exact source/configuration and
candidate joins, duplicate artifacts/jobs/fixtures, mixed native attempts,
reader errors, strict JSON, partial byte corruption and history changes.

The independent review caught and corrected the missing full-history identity
and the admitted-retry-before-job-row race. Regressions include an older missing
admission masked by a later successful attempt and a change only in the admission
set while readers execute. The tests do not authenticate their synthetic snapshots.

## Actual source-routing and workflow probes

The boundary probe compares original and patched baseline call order, unchanged
restored/source routing, complete union of 25 baseline owned call classes, and
42 injected failures. Every injected failure stays failed and closes its simulated
contexts. Thirteen missing cleanup facts are rejected. Native actor absence,
storage teardown and the 37/71 native scope/case inventory remain unqualified.

The workflow probe checks the delivered protection expressions against ordinary
main pushes, selected dispatches and separate/same PRs. Its expression evaluator
implements only the exact context/boolean/comparison subset used here. It is not
a substitute for execution by GitHub Actions. Actual unchanged Fishhat watchdog
planning returns identical plans at scales 1 and 4, and its maintained workflow
watchdog guard accepts the patch.

## Scheduling and cumulative work

`evidence/scheduling-experiments.json` separates actual GitHub job metadata from
invented scheduling durations. Its 15 extent observations reach 16,384 fixture
attempts/49,152 phases. `EXPERIMENTS.md` includes explicit cases where extra setup
makes splitting slower or unit work remains on the critical path.

`evidence/campaign-work.json` executes the delivered final assembler at eight
extents up to 4,096 suites and three attempts (12,288 originals). Every final join
reads each retained original once. With one preceding direct owner review per
original, the largest case has 24,576 lifetime original reads. The four adverse
recurring-join observations produce 1/3/10/36 reads for 1/2/4/8 attempts. These
synthetic byte and call counts establish the reference call boundary, not complete
integration growth or a speed estimate for gigabyte native evidence.

## Explicitly not established

- Complete `make check`, installed distribution smoke and exact-source full unit
  acceptance for Fishhat; the target patch remains a reference for integration.
- GitHub execution of the patched Fishhat workflow, authenticated pagination,
  real retry dispatch, admission reconciliation or race-free gate publication.
- Native fixture independence and all retained workloads under the new guest,
  filesystem, tool/runtime, allocation and cache conditions.
- Positive real cleanup after failed/cancelled attempts or deferred closure.
- Native semantic qualification of the 37 retained prerequisites and 71 journal
  cases, the complete first host workflow or approved aggregate production budgets.
- Cross-commit/cross-run proof reuse, release eligibility or any change in existing
  implementation holds outside the finite scheduling work.

Passing Proffer Contract CI confirms its existing protocol tests only. The
published issue records that CI separately from this packet's retained tests and
experiments. A consumer disposition belongs in the owning issue after independent
evaluation; it is not fabricated by the producer.
