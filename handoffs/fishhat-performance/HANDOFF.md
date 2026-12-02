# Approved Fishhat viability budgets: integration handoff

Owning issue: https://github.com/nashspence/fishhat/issues/457

Unless otherwise qualified, issue and PR numbers in this packet refer to `nashspence/fishhat`.

**Status: initial numerical design approved; integration, activation and native qualification pending.** The maintainer approved the numbers on 2026-12-02: “I approve these numbers as an initial starting point.” This replaces the earlier request to obtain numerical approval. It does not turn the original local diagnostic or a reference handoff into a production pass.

## First action and scope

Read the owning issue and this handoff, then reconcile the issue surface and implement #451's small, already executable checkpoint pair through the existing shared runner. Review exact bindings and candidate provenance. Use the resumption packet below to select and explicitly disposition the next minimal native slice; do not infer blanket unpause from the approved numbers.

This handoff owns approved-design intake, issue reconciliation and the restart decision. #451 retains its policy cutover and executable CI ownership. Existing operation and qualification issues retain product implementation. Keep this research/planning branch out of Fishhat main; integrate maintained authority, bindings and necessary code through ordinary reviewed product PRs. No parallel performance registry, timer, calibration service or recurring consumer qualification campaign is requested.

The [original proposal](evidence/original-proposal.pdf) and [original evidence](evidence/original-research-evidence.zip) are preserved byte-for-byte. Their PROPOSED/NOT APPROVED labels are historical. The owning issue records the subsequent maintainer approval; [approved-workloads.json](approved-workloads.json) carries the unchanged values and all workload/start/finish details. Proffer transports evaluation input and does not independently confer authority.

## Approved initial requirements

| Complete operation | Approved starting maximum | Existing operation owner(s) |
| --- | ---: | --- |
| Inspect complete owner context | 2 s direct / 5 s SSH | #181, #183 |
| Prepare exact host Plan | 2 s direct / 5 s SSH | #179 |
| Capture complete live scope | 5 s | #177 |
| Apply reviewed host Plan | 10 s | #264 |
| Upgrade stateful app | 30 s routine / 60 s cold closure | #238 |
| Restart accepted app | 10 s | #238 |
| Discover and replay accepted work | 2 s direct / 5 s SSH | #181, #179, #166 |
| Resume interrupted host change | 10 s | #265, #264 |
| Backup 1 GiB + closure | 120 s | #250, #241 |
| Drill and dispose, 1 GiB | 180 s | #249, #224 |
| Total-loss recovery, 1 GiB | 300 s | #257 |
| Relocation, 1 GiB | 360 s | #256 |
| Clean reviewed frontier | 10 s | #224 |

For D=16 GiB, with the same C=256 MiB and bounded K: backup **1,500 s**, drill/dispose **1,800 s**, independent-kit recovery **2,100 s**, relocation **3,600 s**. These remain with the same operation owners. They need appropriately qualified native/release facilities; they cannot be inserted wholesale into the small CI runner's 30-second phase / 300-second cohort / 32-case bounds.

The [initial-limits.json](initial-limits.json) payload contains only:

| ID | Shared profile | Approved maximum |
| --- | --- | ---: |
| `checkpoint_cas16_warm` | `public-linux-x64-4cpu-prepared-ext4-v2` | `500000000` ns |
| `checkpoint_cas16_process` | same | `1000000000` ns |

These are whole sixteen-publication windows. Each has three observations. The six maxima sum to 4.5 s arithmetically; there is no pooled pass allowance and no 4.5 s CI-job promise. Every raw observation independently must be complete, correct, qualified and within its own unchanged limit.

Future genuinely applicable optional progress, recovery-save and logging modes initially receive **zero additional headroom**, using shared canonical cases and deduplication. Mandatory state that naturally permits resume stays core. Review real producer applicability/activity; neither absent features nor unused fixture branches justify manufactured modes or silent omissions. The explanatory 64 MiB/s work model is not measured capability or resource calibration. Workload points and K's envelope are fixture dimensions, not limits on accepted production extent.

## Complete workloads and boundaries

- Inspection is one owner, 16 authorized resources, 256 small inline operation records and one 2 MiB referenced observation. The selected direct case has a 2 s ceiling; one fresh loopback SSH channel has 5 s. Discover + two observation pages + four history pages + eleven record chunks means 18 sequential exchanges. Fix inline/reference layout and include connection/authentication/startup/closure. #450's commissioned checkpoint inspection is a different operation.
- Host plan/apply uses 8 files of 8 KiB, 4 groups of 2 members from 8 existing fixture users and 4 pinned native services. Planning finishes with the exact complete Plan. Applying starts with submission of a reviewed Plan, includes admission and every required native effect/check, and ends with the committed complete result. Use p1/p2/p4 only where a real collection operation supports them, retaining all 16 members.
- Capture covers 256 regular nonsecret files / 64 MiB, including 64 changed and 192 unchanged files, exact preimage and retained complete proposal. It does not silently publish or activate source.
- Stateful upgrade includes its required-on-change checkpoint. The 30 s routine case has independently retained old release/secret closure but still performs current checks and required re-verification; the separate 60 s case must retain that missing old closure. Both acquire the fixed new material: 256 MiB transferred, 512 MiB expanded, 4,096 regular files and a pinned remaining manifest. One live 64 MiB dataset, one secret binding, three component roles and the exact migration/invariants remain part of the fixture.
- Backup/recovery fixes D=1 GiB and C=256 MiB with native consistency, all receiving, backend verification and complete immutable outcomes. Drill-and-dispose explicitly composes independently approved disposal; app.drill's own success does not imply cleanup. Full relocation begins with a live source and produces a new checkpoint before restore/cutover.
- Total-loss baseline uses **one replacement host on an explicitly enrolled base OS**, with normal Git/registry/directory/trackers and original management services unavailable. It includes tools/runtime installation, accounts/authority/fencing and useful service recovery. K names runtime, wheels, launcher, installer and manifests: proposed fixture envelope 128 MiB archives / 512 MiB retained plus installed content / 4,096 regular files, exact full manifest to be checked. Runtime archive alone is 67,921,566 bytes; complete K remains unmeasured. OS provisioning, interactive key retrieval and arbitrary source compilation are separate stated workloads. Physical host count and authority participant count are distinct.
- Complete cleanup covers the exact 16 eligible candidates / 64 MiB within a fixed 64-resource protected graph. No first page, accepted handle, pending result, unknown effect, skipped candidate or whole-store pruning shortcut can satisfy a promised successful complete operation.

Human review separates completed Plan preparation from execution of an approved input. Required preparation/receiving, current authority, per-request locks, persistence, joins/drain and process/descendant completion stay in the clock. A verifier or close hook cannot finish deferred useful work.

## Initial #451 integration packet

1. Use the actual installed `CheckpointStore`, unchanged guards and real required synchronization. Adopt two ordinary schema-2 rows after reviewing optional-producer applicability. Reuse the guarded #66 recipe, updated to the real candidate and current public shared entrypoint; do not install its old private experimental coordinator as the gate.
2. After shared resource admission, create three separate canonical-null fixtures per case (six total). Warm preparation may open its three stores; command preparation already runs per repeat with `{repeat}`/`{work}` context. Never reset accepted state. Fixed head values are inputs; none of the sixteen measured new heads is published during preparation. Genesis itself durably creates the initial null record and is explicitly outside this publication operation.
3. Warm timing covers request dispatch through the complete sixteen-result response, with every recurring lock, comparison, write/replace, sync and acknowledgment. The process counterpart covers launch, imports, attributable initialization, actual open/validation, the same sixteen publications, required output, handle closure and foreground/descendant exit. It inherits no open handle. Independent final-state verification inspects completed work.
4. Pin installed shared implementation, independently approved authority/bindings and candidate source separately. Install/build outside a clean candidate checkout, including ignored/untracked artifacts. Record source-to-wheel/runtime/installed-module provenance, fixture/verifier identities before and after, and all completion checks.
5. Use exact Python **3.12.16** and actual protected prepared-v2 resources on the authentic approved runner context. The shared parent owns admission, timing and verdict. The local UID1000 ordinary-enrollment substitutions and development Python 3.12.3 are diagnostic only. #439 guest failure/custody qualification remains separate; no per-PR repeat of the entire guest campaign is required.
6. Establish reviewed trusted main-ref dispatch with an independently selected candidate SHA and a required result on that exact candidate. Prove that missing, failed, unqualified, incomplete and over-budget evidence cannot satisfy acceptance. Report actual permission/profile/facility blockers rather than converting them to advisory results or spoofing event/ref. Post-merge dashboard success is insufficient.
7. Keep all three raw results per case. Preserve failures and the original verdict through unconditional postflight/owned cleanup, including partial setup. Report excluded setup/admission/verification/cleanup separately; do not average, choose fastest repeats, subtract null processes, add slack or use a later probe to excuse a miss.

Current profile decisions are per selected profile. The retained snapshot found prepared-v2 active and core native-api-v1 suspended. Check **current prepared approval at every real invocation**; unselected core reinstatement is not a blocker. Preserve Riverhog's designated first-consumer sequencing when recording shared activation; do not copy Riverhog's numbers, fixtures or optional matrix, or treat its entire issue surface as a work ban. Shared #68/#69 implementation is complete and does not need reopening for this consumer adoption.

The historical 473.010732 / 605.141475 ms observations remain misses under their original unapproved 320 ms comparison; the new approval does not rewrite their verdicts. The local 405-publication diagnostic and its five-sample distributions remain scoped, unqualified evidence. The interrupted reference growth attempt supplies no passing receipt.

## Complete issue-surface reconciliation

Use [ISSUE-SURFACE.md](ISSUE-SURFACE.md) and [issue-adjustment-map.json](issue-adjustment-map.json), not only the few aggregate canaries. The snapshot covers all **170 open issues**, **341 comments**, and **319 actual dependency edges** (296 to open prerequisites). **151 issues need an advisory-language disposition**, including 126 occurrences of the full boilerplate clause. The snapshot precedes the new handoff issue; refresh it at integration and account explicitly for any added/closed/changed item.

Preserve original bodies and accepted/closed history. Add specific superseding decisions to affected issues. Distinguish advisory profiling/validation-duration goals from required approved production budgets, and name applicable operation/profile/workload/activation scope. Add or correct native parent/sub-issue/dependency links only when the actual prerequisite warrants it. Do not encode all #84, unrelated providers or future release workloads as blanket blockers. Reconcile parent navigation, leaf acceptance, inherited templates and open legacy PR directions, not just terminology.

The new issue is the intake/reconciliation owner, not a replacement implementation queue for all thirteen operations. #451 owns the initial pair and hard cut; #181/#183, #179, #177, #264/#265, #238, #250, #249/#224, #257 and #256 keep their real operations. #247/#258/#260 retain selected native-slice qualification. Preserve independent release authority and all existing safety obligations.

## What must be established before implementation resumes

The current pause is the maintainer's qualification-cost review hold, not an automatic timing gate: [#450's pause](https://github.com/nashspence/fishhat/issues/450#issuecomment-7101784167), [#137's explanation](https://github.com/nashspence/fishhat/issues/137#issuecomment-7102166017). The [independent #84 disposition](https://github.com/nashspence/fishhat/issues/84#issuecomment-7351577717) accepts scoped cost findings but expressly does not resume #450. Numerical approval now resolves the missing design numbers; it does not, by itself, mark paused native work resumed.

### A. Bounded adoption and evidence work can proceed now

Continue #451's already authorized contract/CI adoption, this issue reconciliation, independent binding review and finite experiments or cost fixes needed to establish the selected path. Do not ask again for the same numerical approval. #456 remains with its current integration owner and must not be integrated a second time through this handoff.

### B. Before unpausing the minimum native implementation path

Integration must produce a concrete resumption packet and record the applicable scoped decision in #137 and #450:

1. **Resolve the cost-review direction.** Disposition the independently reviewed #84 findings for the selected next slice: identify which measured amplification is addressed before adding more serial qualification work, which is safely retained with a reason, and which uncertainty needs one bounded experiment. Preserve complete originals, source identity, independent acceptance, interruption/late-writer controls and cleanup. Validation elapsed time stays advisory; invent no CI-duration cutoff and require neither all of #84 nor all suggested investigations to close.
2. **Make the implementation plan coherent.** Reconcile the selected path and its governing pause/acceptance decisions, assign the exact approved operations to their real owners, identify the smallest required native prerequisites and preserve their actual dependency graph. Complete the wider issue inventory as this coordination issue's separate obligation, not as a new prerequisite to every native leaf. Name the next leaf step and the intended first complete host workflow. Record what remains paused; an unqualified helper is not the complete workflow. #450 is only authenticated commissioned checkpoint inspection, not the catalogue's 16-resource/256-history inspection row.
3. **Make the selected acceptance executable.** Freeze actual workload bytes/files/graphs, starting custody, configuration, complete timing boundary and independent correctness oracle. Identify the native profile, installed artifacts and available facilities. Separate already executable #451 rows from still-unimplemented native rows. Where the prerequisite itself builds a required fixture or capability, explicitly bound that bootstrap work instead of demanding its completed workflow evidence before implementation can start.
4. **Establish an effective contractual integration path.** Name the reviewed authority/bindings, exact-candidate check design, available facilities and actual remaining blockers for the selected acceptance. #451's checkpoint-pair acceptance requires the real admitted candidate and all six passing raw observations; a missing, failed or unqualified result cannot count as acceptance. That completed gate is not a new prerequisite to every native bootstrap leaf. Explicitly named work needed to build the gate, fixture or capability may begin under the scoped decision before its first pass. Missing candidate association, privileges, current profile approval or facilities stay concrete blockers to the acceptance they affect.
5. **Record scoped resumption, not a global inference.** The integration agent must cite the evidence above and the applicable maintainer authorization in the new #137/#450 disposition, naming the next permitted native scope and remaining constraints. This handoff does not claim that disposition already exists. If existing authorization does not cover resuming that named paused native leaf, return the completed packet for that one decision. Do not reopen numerical approval or add an unspecified repeat-review gate.

The selected direction is a bounded path to the first complete host plan/apply/check and lost-reply/recovery result. The minimum native prerequisites may be implemented after that scoped readiness decision. Requiring a finished host workflow before its own prerequisites can be implemented would be circular and is not this handoff's rule.

### C. Before broader architecture depends on the new path

Establish an actual small complete native workflow within its approved aggregate limit, with complete extent, required growth evidence, current authority/custody, known native outcomes and relevant lost-reply/interruption proofs. Record the exact installed source/profile and accepted scope under #247/#137. A green checkpoint pair or PR #456 does not supply that evidence. Subsequent app, protection and cross-owner work follows its real prerequisites and owner-specific activation requirements.

Do not require the whole catalogue, every provider alternative, all optional matrices, a large-release campaign, closure of #84, reinstatement of an unselected shared core profile, or the retired #418 framework before beginning the minimum useful implementation path. Do not waive any applicable correctness, custody, extent, growth or approved production-budget obligation. Production publication/deployment remains separately governed.


## Completion and disposition

This coordination issue can finish when numerical approval is recorded unchanged, the complete current issue surface has actual dispositions/links, #451's executable acceptance state is accurately recorded, and a concrete scoped resumption decision (or explicit remaining blocker and next action) is posted at the governing pause. Do not require every future native operation or large campaign to finish merely to close this intake task. Leave unfinished implementations with their existing owners.

Post a Proffer consumer disposition in the owning issue, identifying the immutable supplied commit, portions adopted/adapted/deferred, actual integration commits and checks, accepted native/performance scopes and remaining limitations. Publication/disposition records stay in the issue, outside this commit. Validation of this handoff checks consistency; it is not native qualification or permission to bypass product review.

## Source identities and read-first decisions

- Fishhat inspected main and original diagnostic source: `544c52dde66e79d4c9dabfebc2f76bb2390a49f9`. PR #456 is separately owned; re-read its actual integration outcome before choosing candidate artifacts.
- Shared contract inspected at `dad330df42c49a4096f2ac0f3d0fa4a33ff3084c`; use current compatible approved implementation and current profile decision at activation.
- Proffer publication base: `2ce5e15c3191fcdc2be70213c0170f57c852a883`. See [VALIDATION.md](VALIDATION.md) and [source-provenance.json](evidence/source-provenance.json).
- [#451 adoption owner](https://github.com/nashspence/fishhat/issues/451), [#84 accepted cost-review disposition](https://github.com/nashspence/fishhat/issues/84#issuecomment-7351577717), [#137 pause](https://github.com/nashspence/fishhat/issues/137#issuecomment-7102166017), [#450 pause](https://github.com/nashspence/fishhat/issues/450#issuecomment-7101784167), [shared timing contract](https://github.com/nashspence/all/blob/dad330df42c49a4096f2ac0f3d0fa4a33ff3084c/docs/performance.md).
