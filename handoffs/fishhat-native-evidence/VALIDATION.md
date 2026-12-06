# Confidence validation

## Identities and scope

- Proffer protocol base: `2ce5e15c3191fcdc2be70213c0170f57c852a883`.
- Inspected Fishhat base and synthetic parser source:
  `1021b66bc325ba203d383c9faaf4f4663eafd0d0`.
- Historical native source and historical observation readers:
  `c1c42b7cb47c7ea2ed767808ea0075ba3b3d9a67`.
- Historical Actions run `47604559092`, attempt 1, artifact `15971374275`.
- Original archive: 145,643,179 bytes, SHA-256
  `885eda2c1eca4f78b4b7fbc2f336ab80b09c18cabc10a133345a4a14278cf225`.
- Reviewed reference bundle: 138,924,796 bytes, SHA-256
  `e68f65c203d3815158a296d911098da902a98d1b3bc7546090a532d991eb1472`.

The measurements ran on Linux x86_64, kernel 6.18.64, glibc 2.41, with Python
3.12.16. The synthetic report records the exact executable, CPU availability,
implementation hashes and source hashes. Historical replay results record their
own source/import identities. These observations are not a qualified runner
profile or a complete Fishhat unit receipt.

## Completed confidence controls

| Check | Result and meaning |
|---|---|
| Proffer protocol tests | 3 tests passed. Record-contract validation only. |
| Evidence bundle controls | 32 methods passed, including attack subcases. Complete extent, source/profile/run/attempt binding, exact inventories, strict finite JSON, corruption, truncation, early close, path substitution, synthetic common cleanup, producer failures, and independent reader failures. |
| TraceSource controls | 15 methods passed, including all Python line-separator semantics, Unicode/chunk boundaries, long lines, mutation and I/O failures, deterministic growing suffix/search work controls, and actual Fishhat `trace_events` differential acceptance/refusals. |
| Synthetic harness self-tests | 3 tests passed. Complete byte/structure equality and the whole-string JSON-encoder limitation. |
| Synthetic measurement cohort | All 36 isolated worker observations completed with matching per-worker/cohort source identities and actual temporary-output/fixture cleanup. |
| Historical representation replay | All six partition fingerprints match; all 181 selected trace-original fields are consumed completely and verified. |
| Historical semantic replay | All three unchanged historical observation readers passed, including inspection's publication/process/fence subreaders and entrypoint's paired owner-identity reader. Foreign-scope controls were rejected. All 32 imported source files and all 932 tracked files were bound to the unchanged historical checkout. |
| Static checks | Python compilation and Ruff E4/E7/E9/F checks on the supplied Python files. These supply no native behavior evidence. |

The transport tests initially found malformed domain-type admission and
unnormalized corrupt-ZIP errors. Independent review found overflowing JSON
exponents, early-close custody checks, and avoidable domain-count scans. The
trace adapter's growing suffix/search cases were corrected to avoid repeated
large copies. Final controls retain these failure cases. This record does not
claim absence of all possible defects.

## Synthetic measurements

The dimensions are 4, 16 and 64 MiB of raw trace originals; 1 and 16 actors;
three implementations; two repetitions. Each measured implementation runs in a
fresh process. The original fixtures are deterministic and highly repetitive.

| 64 MiB of raw originals | Buffered JSON | `json.dump` / `json.load` | Member bundle |
|---|---:|---:|---:|
| 16 actors, process peak RSS | 242.770–242.781 MiB | 170.191 MiB | 23.660–23.664 MiB |
| 1 actor, process peak RSS | 233.926 MiB | 233.922 MiB | 157.824–157.836 MiB |

These are individual process-lifetime high-water values, not deltas, subtree
sums, or simultaneous guest/host memory. The bundle's legacy consumer explicitly
materializes one original; the one-actor result exposes that remaining cost.

JSON strategies write uncompressed JSON; the bundle writes DEFLATE level 6.
Stage timings and wire/uncompressed byte counts are retained. This is not an
equal-work elapsed-time comparison, and the synthetic compression ratio cannot
be extrapolated to native traces. No wall-clock threshold is used as a gate.

## Historical original-data experiment

`historical-pack.json` records the one-time import of the existing 2,044,861,806
byte JSON report and creation of the new representation. `historical-values.json`
records a separate fresh process verifying that representation.

| Operation | Elapsed | Own CPU | Process lifetime peak RSS |
|---|---:|---:|---:|
| Legacy full JSON import | 24.079 s | 24.009 s | 4,118,630,400 bytes |
| Complete legacy import and pack | 85.368 s | 85.052 s | 4,118,630,400 bytes |
| Complete streamed representation verification | 23.865 s | 23.740 s | 84,803,584 bytes |

The first two rows overlap: they must not be added. The new reader performs
complete archive/member checks, complete typed-value/original-byte comparisons,
and final byte-custody verification. The legacy-import timing is parsing, not the
same semantic work. These figures demonstrate the change in representation
memory; they are not a native campaign speedup or production-operation result.

The selected trace-original extents are:

| Storage partition | Original fields | Raw bytes | Largest original |
|---|---:|---:|---:|
| Checkpoint | 74 | 1,302,458,235 | 17,764,452 |
| Entrypoint | 11 | 16,340,394 | 2,267,133 |
| Inspection/publication | 30 | 125,348,972 | 4,312,579 |
| Process scope | 41 | 62,200,157 | 4,238,027 |
| Writer fence | 25 | 105,132,525 | 4,275,479 |
| Remainder | 0 | 0 | 0 |
| Total | 181 | 1,611,480,283 | 17,764,452 |

Shared postflight, identities, cleanup, metadata and all other report values are
retained in the compact records. Splitting their storage does not declare
independent native acceptance or retry boundaries.

## Historical reader compatibility

The unchanged historical readers consume strings, so `replay_readers.py`
explicitly rehydrates selected partitions. It reattaches inspection's process
and fence subrecords and invokes the original reader functions. It checks the
historical checkout before and after, overrides current editable-package paths,
binds imported files to that old checkout, and blocks actor/network operations
during reader execution. Cheap foreign-scope controls exercise rejection as well
as the original successful observations.

The original reader calls require context beyond the serialized observation.
Checkpoint requires its recorded inputs and the matching guest account inventory;
inspection requires the full input object in place of the projected remote
configuration. Entrypoint ran before reboot, so its consumed context is joined
to the recorded pre-reboot identity rather than the later checkpoint boot.

Two historical program renderers embed a Python dictionary representation. The
old final report's sorted JSON loses the source's insertion order. The replay
restores only the explicit field order from the pinned historical source, checks
semantic mapping equality and the exact complete retained program bytes, and
leaves the semantic predicates unchanged. This is a pre-existing reader replay
fragility, not permission to relax a program-origin check. The setup failures
encountered while reconstructing these exact reader calls are retained separately
and are not reclassified as native failures or successful qualification.

The final unchanged-reader replay took 64.059 seconds elapsed and 63.914 seconds
own CPU, with 1,462,300,672 bytes process-lifetime peak RSS. This is the deliberate
legacy string compatibility path, separate from the 84,803,584-byte streamed
representation check. It does not replay all 37 historical prerequisite scopes
or the 71 later journal-writer cases. The historical producer recorded passing
scope results; this run reproduces those outcomes from the new representation,
without claiming a second monolithic-reader comparison.

## Reproduction

Run from the Proffer branch. Use an absolute Fishhat checkout path at the
inspected commit for the parser differential; without it, that optional test
cannot supply the recorded no-skip result.

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python check.py .reference/proffer.json
FISHHAT_CHECKOUT=/absolute/path/to/fishhat python -m unittest discover -s handoffs/fishhat-native-evidence -p 'test_*.py' -v
python handoffs/fishhat-native-evidence/experiments.py --self-test
python handoffs/fishhat-native-evidence/experiments.py --fishhat /absolute/path/to/fishhat --mib 4 16 64 --actors 1 16 --repeat 2 --output synthetic-reproduction.json
```

For historical replay, obtain the exact original archive above from the retained
evidence or its Actions artifact while available. The importer verifies its
complete digest and byte count. The large archive and derived bundle are
temporary experiment inputs, not committed repository files. Choose a new,
caller-owned workspace directory for `--directory`.

```bash
python handoffs/fishhat-native-evidence/replay_original.py pack --archive /absolute/path/to/original.zip --directory /absolute/path/to/new-replay-workspace
python handoffs/fishhat-native-evidence/replay_original.py verify --directory /absolute/path/to/new-replay-workspace --output historical-values-reproduction.json
/absolute/path/to/locked-fishhat-python handoffs/fishhat-native-evidence/replay_readers.py --directory /absolute/path/to/new-replay-workspace --source /absolute/path/to/fishhat-at-c1c42b7 --output historical-readers-reproduction.json
```

Historical reader replay needs Fishhat's locked Python dependencies. Its
historical source must be clean; it imports old source explicitly and writes no
bytecode there. Recorded software identities must match the imported pack and
reader. An artifact's integrity, or the success of this reference packet, never
substitutes for a fresh native execution.

## Not performed

No QEMU guest, root mount, cgroup actor, SSH native fixture, privileged native
operation, complete Fishhat unit suite, protected main-native qualification,
production benchmark, release, or cross-commit proof acceptance was performed.
The 71 later journal-writer native cases are not present in the historical
artifact. Original/current native failures and holds remain unchanged.
