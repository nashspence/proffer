# Integrating separate native evidence records

## Scope and provenance

This handoff supplies confidence-tested reference code and experiments. It does
not modify Fishhat, confer native qualification, or establish a new prerequisite
for implementation work. The inspected Fishhat tree was
[`1021b66`](https://github.com/nashspence/fishhat/tree/1021b66bc325ba203d383c9faaf4f4663eafd0d0).
Historical artifact experiments use source
[`c1c42b7`](https://github.com/nashspence/fishhat/commit/c1c42b7cb47c7ea2ed767808ea0075ba3b3d9a67),
run `47604559092`; they do not provide fresh observations of the inspected tree.
At handoff preparation, [PR #502](https://github.com/nashspence/fishhat/pull/502)
was already addressing immediate reply streaming and diagnostics. Coordinate
with that change; this proposal should neither duplicate nor block it.

## First migration: retain the existing fixture

Keep the same guest, installed runtime, observation sink, workload chronology,
watchdogs, and current qualification obligations. Initially add no VM, workflow
job, prerequisite policy, or selective retry rule. Separate evidence ownership
and serialization first.

The relevant seams are:

- `native_checkpoint_inspection_remote.Observer.finish()` reads entire trace
  files into `trace_originals[*].original`. Export those complete files after
  actor join and process-absence observations, while their owned paths still
  exist.
- `Observer.exercise_cases()` already dispatches inspection/publication,
  process-scope, writer-fence, and joint journal-writer experiments. Scope and
  journal-writer witnesses have separate results, actors, trace directories,
  cleanup, and helper postflight checks. Inspection/publication initially belong
  together because they share the parent's actor map.
- Shared runtime/program inventories and outer cleanup finish after all those
  experiments. Emit a final common record carrying these observations. A
  completed domain record alone must not imply that shared postflight or
  whole-guest cleanup succeeded.

Preserve the journal-writer experiment's actual checkpoint/fence/process-scope/
descriptor composition. Likewise preserve source continuity across capture,
later-source advancement, restore, and restart. Partitioning observations does
not permit replacing these timelines with independently constructed fixtures.

## Producer lifetime and complete originals

The current outer cleanup deletes `observation_mount/inspection` and the owned
installation/journal paths. Export joined actors' trace bytes before that
deletion. A prototype integration can spool under a separately owned location
on the existing observation disk, outside the deleted experiment subtree, or
stream completed members while retaining compact records. Give that export
location explicit ownership and cleanup; do not silently retain a new resource.

Retain complete original bytes and their observed metadata. Keep domain cleanup
results, final shared postflight, independently observed actor/path absence,
and eventual observation-disk/whole-guest destruction distinct. An archive's
valid CRC or final index proves none of those physical events by itself.

Any new producer helper must enter the existing `_prepare_inputs()` packaging,
input-member hashing, helper-source checks, and observed installed-origin
checks. Preserve the fixed command, credentials, approved wheel/runtime bytes,
observer identity, and isolated imports. A host-side helper digest cannot
replace observation of the code actually executed in the guest.

## Host capture and failure handling

`native_linux_enrollment.run()` currently captures SSH stdout in memory, decodes
it, and returns text. The caller hashes another encoding and parses the whole
reply; `main()` serializes the accumulated report again. Add an explicit binary
output-spool route through `Guest.ssh()`/`guarded()` and the command runner,
preserving their enrollment, boot, controller, host-key and deadline checks.
Write into a caller-owned protected file with chunked I/O and recorded complete
extent/digest. Keep ordinary text commands' behavior explicit.

Retain current SSH timeouts and whole-guest cleanup. Publish only the existing
closed, nonsecret stderr classifications and deliberately selected phase/resource
diagnostics. A failed command, truncated archive, missing domain, missing common
record, changed custody, or unavailable cleanup observation stays failed.
Preserve partial bytes for diagnosis without promoting them to accepted
evidence. A verification claim requires both complete transport and the
independent semantic/common readers; producer assertions are insufficient.
Export failures must not bypass existing actor joins and owned-resource cleanup.
Exercise that failure path before moving an exporter into the guest's cleanup
sequence; the inert archive tests alone do not establish it.

The reference archive uses compression level 6 on the host. The historical
experiment measured approximately 139 MB against the original approximately
146 MB archive. This is an artifact-size observation, not evidence that the
same compression CPU cost is suitable inside a TCG guest. Host-side archival
scheduling, or a `ZIP_STORED` transport followed by host compression, deserves a
focused follow-up experiment; neither scheduling change is implemented here.

## Reader migration and remaining obligations

`TraceSource` supplies explicit complete-line, range, prefix, suffix and search
operations, with byte/digest verification and custody checks. Its differential
control changes only `trace_events()`'s iteration source and compares actual
parser results/refusals. It does not migrate every reader. Review
`native_process_scope_observation.lines()`, which rejoins unfinished syscalls,
the retained `"\n".join(lines(raw))` normalization in `traced_actor()`, and the
three whole-trace regular-expression searches. Preserve line numbering,
resumption ordering, complete originals and every existing predicate when
replacing these operations. Largest actual lines and requested results still
consume memory; no arbitrary total-trace cap is introduced.

Use targeted differential, truncation, mutation, early-abort, and cleanup-failure
controls for each changed seam. Keep software identities and historical replay
provenance explicit. Physical fixture cohorts, selective reruns, and broader
qualification scheduling are later policy decisions, not implemented features
or conditions this handoff adds before progress can resume.
