# Native scheduling in two stages

This is a confidence-tested reference handoff requested by the Fishhat maintainer.
It supplies concrete Fishhat patches, executable routing checks, an adverse-tested
native attempt assembler, and reproducible scheduling experiments. It does not
qualify a native profile or authorize merging the reference branch wholesale.

The owning issue is [Fishhat #504](https://github.com/nashspence/fishhat/issues/504),
also recorded in `.reference/proffer.json`. Its publication comment supplies the
immutable Proffer commit. The inspected Fishhat
base is `3676b1f76f1c809f87840a1a6b593e6d92c3f765`. This packet is separate from
the [evidence-transport handoff in #503](https://github.com/nashspence/fishhat/issues/503).

## Recommended integration

Start by evaluating `patches/protect-selected-candidate.patch`. It changes two
concurrency expressions in the existing CI workflow. An explicitly dispatched
qualification run on main gets its own concurrency group and survives later
automatic main pushes. Ordinary main and PR runs keep their current supersession
behavior. The actual event SHA remains the candidate; no detached workflow,
cross-run wheel download, moving-main checkout, or permission expansion is needed.

This selected run is a new complete CI run and build. It does not retroactively
protect an automatic run already executing, and repeated dispatches can duplicate
work. Verify the dispatched event SHA and reuse its run identity for the same
campaign. This deliberately avoids protecting every automatic main push and
accumulating an unbounded qualification backlog.

Then integrate the two scheduling stages independently:

| Stage | Concrete reference | Acceptance boundary |
| --- | --- | --- |
| A: independent complete fixtures | `stage-a-fixtures.patch`, `stage-a-workflow.patch`, scoped policy-test/accounting patches, source-extracted routing probe | Every required suite must pass for one exact candidate and one native attempt, with independent positive cleanup |
| B: retry one complete fixture | `campaign.py`, independent adverse controls, complete-history/admission model | Latest admitted attempt for each required suite; explicit original producer tuples; all failed originals retained; every old and current cleanup obligation resolved |

Stage B is an executable protocol reference, not a wired GitHub collector or
native acceptance gate. Do not enable mixed-attempt native acceptance merely by
adding attempt suffixes to artifact names. The receiving implementation must
establish the trusted inputs and native reader joins described in `PROVENANCE.md`.

## Stage A fixture boundaries

The controller's existing owned workloads are routed into three complete profiles:

| Profile | Owned workload |
| --- | --- |
| `runtime` | Protected inputs, Python/state/wheels/bootstrap/launcher, installed entrypoint and paired owner identity |
| `checkpoint` | Real reboot/storage/observation preparation, checkpoint, and the complete inspection/publication/process-scope/writer-fence/journal-writer composition |
| `lifecycle` | Reboot/storage, process/transport/quota experiments, continuous capture/private restore/restored boot/retained restart, and controller/storage/reboot fault fixtures |

The existing restored/source comparison and smoke jobs remain required and
separate. The controller matrix begins with two simultaneous jobs and
`fail-fast: false`. Its existing nominal watchdog and scaling rules remain in
place for each profile. Two is a concurrency choice, not a limit on total scope
or a measured optimal configuration; the rest of CI runs outside that matrix.

The checkpoint/writer composition and the recovery timeline remain indivisible.
Every profile owns fresh guest/controller/input lifetimes and actual teardown.
The checkpoint and lifecycle profiles repeat real reboot/storage preparation;
no predecessor status is fabricated or borrowed from another guest. Source review
found independent checkpoint/inspection runtime installation and no concrete lost
setup dependency, but that is not native independence proof.

The new fixtures change native conditions: runtime ends before reboot, lifecycle
uses a fresher guest, and allocation/cache history and setup cost differ. Keep the
existing workload predicates and qualify the new profile conditions before
accepting split native coverage. The retained `baseline` route exists only for
reference differential testing; integration must make a hard cut in authoritative
profile accounting rather than maintain two alternative acceptance routes.

## What was confidence-tested

The packet's final source hashes and raw command results are in
`evidence/confidence-controls.json`; reproduction is in `VALIDATION.md`.

- 76 reference test methods cover orchestration, workflow changes, same-candidate
  assembly, adversarial provenance, and deterministic scheduling.
- The routing experiment covers all 25 distinct baseline owned operation calls,
  42 injected action failures and 13 rejected missing-cleanup conditions. It
  executes extracted orchestration with inert doubles, not native helpers.
- 768 small schedules check modeled work conservation, resource nonoverlap and
  indivisible phases. Increasing-extent scheduling observations reach 16,384
  complete fixture attempts.
- The final-join experiment reaches 12,288 originals across 4,096 synthetic
  suites and three attempts. Every original is read once in that final join;
  8,192 failed predecessors remain retained.
- The actual unchanged watchdog planner returns identical plans at scales 1 and
  4 for the patched workflow; the maintained workflow watchdog guard passes.
- Proffer's three protocol tests, compilation, lint, and patch-application checks
  are separate from Fishhat's complete validation requirements.

Focused existing Fishhat checks and their maintained collection refresh are
reported separately in `evidence/target-controls.json`: 223 selected checks pass.
Twenty-four socket-dependent checks remain unpassed because this host refuses
Unix-domain socket binding; an unchanged-baseline control and direct bind control
reproduce the same failure. Their failures remain retained, not reclassified. The
maintained full collection refresh collected 7,981 tests / 7,988 assertion groups
and executed none; only three native entrypoint fingerprints and the matrix scope
expression changed. A focused dirty-worktree receipt is not a complete clean
current-source unit proof.

## Findings that changed the design

The initial concurrency idea protected every main run. The arrival experiment
shows that preserving every arrival can trade cancellation waste for a growing
queue. The delivered patch protects an explicitly selected dispatch instead.

The initial assembler could observe a new run attempt before the retry's job row
appeared and mistake older green jobs for completion. Trusted expected admission
tuples now keep both recent and historical unmaterialized requests visible.
The receipt also binds the entire observed history, not just an attempt number
and a list of job IDs. These controls were independently tested.

Repeated full-history assembly after every retry would introduce triangular
reader work. Use each attempt's direct owner reader for the retry decision and
one complete final join. The adverse experiment measures this distinction; there
is no persistent verification cache or cached current-authority assertion here.

## Expected benefit and limits

The mechanism can preserve completed independent work and shorten the native
critical path when enough runners are available and repeated setup is modest.
The simulations also contain cases where splitting is slower and where selective
retry saves runner work without reducing elapsed time. No native speedup is
measured or promised. See `EXPERIMENTS.md` for complete assumptions and adverse
results.

The latest inspected failed controller run took 46m47s; its longest successful
unit shard took 46m39s. These are different jobs with different start times, not
a matched performance experiment. The controller failed on the #499 reader
mismatch. Fixing that reader changes source, so this same-candidate retry model
cannot reuse the old source's passing suites to qualify the repaired source.

The packet does not establish all 37 retained native scopes, the 71 journal
cases, complete native cleanup, complete host-workflow budgets, growth conformance
of an integrated scheduler, or release eligibility. It does not implement
cross-commit proof reuse, cross-run candidate reuse, deferred cleanup resolution,
or an authenticated GitHub dispatch/collector/publisher. Unknown cleanup stays
unresolved; a new guest passing cannot close the old guest's lifetime.

Coordinate the fixture split with #503's bounded evidence work, including its
independently reported short-read custody defect. This packet does not import its
metadata-only short-read assumption. The cancellation patch can be evaluated
separately. No new blanket implementation hold, numerical budget, approval layer,
or product policy registry is introduced.

## Read next

- `INTEGRATION.md`: finite receiving steps and concrete completion criteria.
- `BOUNDARIES.md`: source-linked ownership and routing experiment details.
- `PROVENANCE.md`: exact GitHub/Fishhat constraints and remaining adapter duties.
- `EXPERIMENTS.md`: assumptions, observed metadata, simulations and cumulative work.
- `VALIDATION.md`: commands, actual test scopes and unqualified areas.
