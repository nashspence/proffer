# Separate native originals from the accumulating campaign report

This is a confidence-tested reference handoff for independent Fishhat evaluation.
It supplies executable transport and trace-access prototypes, adversarial tests,
synthetic measurements, and replay of historical original evidence. It does not
modify Fishhat or supply a merge-ready Fishhat patch. It establishes no native
profile, production performance contract, resource authority, or permission to
integrate. Full qualification remains with the receiving work.

## Recommendation

Move large trace originals into separately addressed archive members. Keep
compact per-scope records and an explicit final shared postflight/cleanup record.
Read originals through explicit bounded access instead of embedding all trace
strings in every enclosing report. Preserve the existing guest, installed
runtime, observation disk, case predicates, and continuous authority/recovery
lifetimes during the first migration.

This gives the existing inspection/publication, process-scope, fence, and journal
writer boundaries their own evidence ownership without immediately creating more
guests, jobs, acceptance rules, or cross-commit reuse. The inspected controller
already has these module/verifier seams. Physical job separation and independently
retryable fixtures can follow once their real dependencies are explicit.

The concrete first integration is described in [INTEGRATION.md](INTEGRATION.md).
Coordinate with Fishhat [PR #502](https://github.com/nashspence/fishhat/pull/502),
which was already addressing immediate diagnostics and JSON reply streaming at
handoff preparation. This work is a follow-up to the accumulated-evidence problem,
not another condition before that repair or other authorized implementation.

## Findings that changed the design

1. `json.dump()` avoids a whole encoded document, but still constructs an entire
   escaped string token. `json.load()` reads the whole input before parsing.
   The synthetic one-trace control reproduces the remaining memory cost.
2. A lazy string proxy would hide allocations in existing verifier operations.
   Fishhat retains raw traces, calls `splitlines()`, hashes `raw.encode()`, and
   materializes normalized syscall text. The reference uses explicit handles;
   it does not pretend the existing full verifier has already become bounded.
3. Domain results share final runtime inventories and guest cleanup. A valid
   domain archive cannot independently establish that this shared lifetime
   completed. The reference requires a separate independent common reader.
4. Compression level 1 increased the historical archive from 145,643,179 to
   255,903,028 bytes. Level 6 reduced the reviewed representation to 138,924,796
   bytes. The selected host-archive implementation uses level 6. No guest CPU
   suitability or end-to-end elapsed-time claim follows from this choice.
5. Adversarial review found malformed domain inventory, overflowing JSON-number,
   early iterator-close custody, and avoidable metadata-scan issues. They were
   corrected and retained as regression controls before publication.

## What is supplied

| File | Role |
|---|---|
| `evidence_bundle.py` | Streaming raw-member writer, strict closed archive reader, complete integrity checks, explicit original handles, and independent domain/common reader joins. |
| `trace_source.py` | Verified file-backed complete lines, ranges, prefix/suffix and search access; no transparent string emulation. |
| `test_evidence_bundle.py` | 32 inert transport/provenance/closure/corruption controls, including attack subcases. |
| `test_trace_source.py` | 15 trace-access controls, actual Fishhat parser differential, and deterministic work controls for increasing suffix/search extents. |
| `experiments.py` | Source-bound, subprocess-isolated synthetic comparison of buffered JSON, streamed JSON and the actual member-bundle path. |
| `replay_original.py` | Historical artifact import and complete per-partition typed-value/original-byte equality experiment. |
| `replay_readers.py` | Explicit compatibility replay of unchanged historical Fishhat observation readers, including refusal controls and source/import binding. |
| `evidence/` | Small original measurement and reader results; large native archives are not copied into this repository. |
| `VALIDATION.md` | Commands, identities, measured results, and the exact limits of each result. |

## Observed benefit

The reviewed historical artifact is the accepted controller report from Fishhat
source `c1c42b7cb47c7ea2ed767808ea0075ba3b3d9a67`, Actions run `47604559092`,
artifact `15971374275`. Its archive SHA-256 is
`885eda2c1eca4f78b4b7fbc2f336ab80b09c18cabc10a133345a4a14278cf225`.

It contains 2,044,861,806 JSON bytes. The experiment separates 181 trace-original
fields, totaling 1,611,480,283 raw bytes, into six storage partitions. Complete
typed-value/original-byte fingerprints match for every partition. These are
storage partitions, not six independently qualified native lifetimes.

| Local measured operation | Process lifetime peak RSS |
|---|---:|
| Import the existing complete JSON | 4,118,630,400 bytes |
| Verify the separated representation, including all originals and typed values | 84,803,584 bytes |

The latter is about 49 times smaller for this experiment. It does not mean the
native campaign is 49 times faster, or that native semantic-verifier memory is
now 85 MB. The importer still materializes the old representation once; new
native producers would need to emit separated originals directly. The unchanged
reader compatibility replay deliberately still materializes each selected
partition's strings and is measured separately.

Synthetic trials also demonstrate the boundary: at 64 MiB across 16 originals,
the reference uses about 23.7 MiB peak RSS versus about 242.8 MiB for buffered
JSON. With a single 64 MiB original, its explicit legacy `read_text()` consumer
still uses about 157.8 MiB. The trace-access prototype supplies a tested seam for
removing that remaining allocation; full native-reader migration is outstanding.

## Evidence and authority boundaries

The caller supplies the expected source, candidate/profile, run/attempt, fixture,
domain inventory and outer archive identity. The archive cannot choose its own
expected identity. Full raw-member length, CRC and SHA-256 checks detect omitted,
substituted and truncated originals. Archive members are never extracted.

Passing integrity checks supplies no semantic proof. Every selected domain and
the shared final record require independent reader callbacks. A nonzero producer
result, missing common record, rejected reader, changed file lifetime, or foreign
fixture remains unsuccessful. Failed complete bundles can still be inspected for
diagnosis. A previously successful read does not substitute for a later failure.

The prototype owns no actors and authenticates no guest. Its cleanup test records
are inert examples. Actual native cleanup, current authority, writer exclusion,
source continuity, observation-disk destruction, and accepted production budgets
must continue to be established by Fishhat's existing owning predicates.

## Deliberate limits

- This is an executable reference design, not a completed Fishhat integration.
- The current inspected Fishhat base is `1021b66bc325ba203d383c9faaf4f4663eafd0d0`;
  historical evidence and historical semantic readers are pinned separately to
  `c1c42b7`. The later 71 journal-writer cases are not present in that artifact.
- Nothing here establishes the cause of the exit-255 failure in #499. OOM remains
  unestablished, and the failed cohort remains failed.
- Compact metadata and parsed event structures consume memory proportional to
  their extent. One actual line or requested result may be large. There is no
  hidden total-trace or case-count cap.
- Complete byte checks remain explicit passes. Repeated trace queries should use
  retained event indexes rather than multiply whole-file scans. This packet does
  not claim Fishhat's complete growth qualification for the eventual integration.
- Host archive compression measurements do not justify adding equivalent CPU
  work inside a TCG guest. Transfer/archival placement needs a focused measurement.
- No current-source unit receipt, native release qualification, cross-attempt
  acceptance protocol, cross-commit proof reuse, or relaxed custody rule is added.

The receiving agent should select the smallest useful transport/evidence change,
carry its exact source and cleanup obligations with it, and run the target's
normal integration checks. It need not finish every later scheduling or parser
optimization to use the result of this handoff.
