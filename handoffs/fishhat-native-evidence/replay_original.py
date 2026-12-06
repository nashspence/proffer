"""Partition a pinned historical report and compare complete decoded originals.

This is an offline representation experiment. It does not rerun native actors,
establish current authority, or supply a fresh native qualification. The import
step intentionally uses the old full JSON reader once; it is measured separately
from verification of the new representation. Only small experiment results are
intended for publication; the large archive remains in a caller-owned workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import resource
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

from evidence_bundle import BundleReader, BundleWriter, OriginalRef, canonical, require

ARCHIVE_SHA256 = "885eda2c1eca4f78b4b7fbc2f336ab80b09c18cabc10a133345a4a14278cf225"
ARCHIVE_BYTES = 145643179
JSON_BYTES = 2044861806
SOURCE = "c1c42b7cb47c7ea2ed767808ea0075ba3b3d9a67"
TRACE_KEYS = {"original", "trace_original", "trace_before_original", "partial_trace"}
PARTITIONS = (
    ("process-scope", ("guest", "owner_checkpoint_inspection", "original_observation", "process_scope")),
    ("writer-fence", ("guest", "owner_checkpoint_inspection", "original_observation", "writer_fence")),
    ("inspection", ("guest", "owner_checkpoint_inspection")),
    ("checkpoint", ("guest", "owner_checkpoint")),
    ("entrypoint", ("guest", "owner_entrypoint")),
)


class TextBytes(io.RawIOBase):
    """Bounded UTF-8 conversion of an already present legacy string."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.offset = 0
        self.pending = b""

    def read(self, size: int = -1) -> bytes:
        require(size > 0, "explicit read quantum required")
        if not self.pending and self.offset < len(self.text):
            end = min(self.offset + max(1, size // 4), len(self.text))
            self.pending = self.text[self.offset:end].encode("utf-8", errors="surrogatepass")
            self.offset = end
        result, self.pending = self.pending[:size], self.pending[size:]
        return result


def string_chunks(value: str):
    source = TextBytes(value)
    while block := source.read(65536):
        yield block


def fingerprint(value: Any, reader: BundleReader | None = None) -> str:
    """Typed tree digest, preserving every key, value and complete original byte.

    Strings and OriginalRefs use the same framing. The reference extent/hash is
    independently checked by BundleReader; every original is consumed to EOF.
    This is a representation equality check, not a semantic native verifier.
    """
    checksum = hashlib.sha256()

    def sized(tag: bytes, length: int) -> None:
        checksum.update(tag + str(length).encode() + b":")

    def visit(item: Any) -> None:
        if isinstance(item, OriginalRef):
            require(reader is not None, "reader missing")
            assert reader is not None
            sized(b"s", item.bytes)
            for block in reader.chunks(item):
                checksum.update(block)
        elif isinstance(item, str):
            size = sum(len(block) for block in string_chunks(item))
            sized(b"s", size)
            for block in string_chunks(item):
                checksum.update(block)
        elif isinstance(item, dict):
            sized(b"d", len(item))
            for key in sorted(item):
                visit(key)
                visit(item[key])
        elif isinstance(item, list):
            sized(b"l", len(item))
            for child in item:
                visit(child)
        else:
            raw = canonical(item)
            sized(b"j", len(raw))
            checksum.update(raw)

    visit(value)
    return checksum.hexdigest()


def software() -> dict[str, str]:
    return {
        name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in ("replay_original.py", "evidence_bundle.py")
    }


def metrics(started: float, cpu: float) -> dict[str, Any]:
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return {
        "elapsed_seconds": time.monotonic() - started,
        "cpu_seconds": time.process_time() - cpu,
        "maxrss_bytes": usage.ru_maxrss * (1024 if sys.platform != "darwin" else 1),
        "maxrss_scope": "current-process-lifetime-high-water-excludes-children",
        "io": {"input_blocks": usage.ru_inblock, "output_blocks": usage.ru_oublock},
        "io_scope": "current-process-lifetime-block-counters-not-logical-bytes",
    }


def identity(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": path.stat().st_size, "sha256": digest}


def base_result() -> dict[str, Any]:
    return {
        "scope": "historical-original-representation-experiment-only",
        "native_qualified": False,
        "source_commit": SOURCE,
        "source_run": "47604559092",
        "source_artifact_id": "15971374275",
        "source_archive": {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA256},
        "python": sys.version,
        "platform": platform.platform(),
        "software_sha256": software(),
    }


def pack(args: argparse.Namespace) -> None:
    initial = software()
    started, cpu = time.monotonic(), time.process_time()
    require(identity(args.archive) == {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA256}, "foreign archive")
    args.directory.mkdir(mode=0o700)
    print("Reading complete pinned historical JSON once", file=sys.stderr, flush=True)
    with zipfile.ZipFile(args.archive) as archive:
        require(archive.namelist() == ["controller-enrollment.json"], "source member inventory")
        require(archive.getinfo("controller-enrollment.json").file_size == JSON_BYTES, "source extent")
        with archive.open("controller-enrollment.json") as source:
            report = json.load(source)
    parse_metrics = metrics(started, cpu)
    print("Partitioning and preserving complete originals", file=sys.stderr, flush=True)
    parts: dict[str, Any] = {}
    for domain, path in PARTITIONS:
        parent = report
        for key in path[:-1]:
            parent = parent[key]
        require(path[-1] in parent, "missing source partition")
        parts[domain] = parent[path[-1]]
        parent[path[-1]] = None
    parts["remainder"] = report
    del report
    binding = {
        "source": SOURCE,
        "archive_sha256": ARCHIVE_SHA256,
        "run_id": "47604559092",
        "attempt": 1,
        "profile": "historical-report-representation-only",
        "fixture": "one-existing-report-no-new-native-lifetime",
    }
    expected: dict[str, str] = {}
    amounts: dict[str, dict[str, int]] = {}
    target = args.directory / "originals.bundle.zip"
    with target.open("xb") as stream, BundleWriter(stream, binding=binding, domains=tuple(parts)) as writer:
        for domain in tuple(parts):
            value = parts.pop(domain)
            expected[domain] = fingerprint(value)
            counts = {"original_count": 0, "original_bytes": 0, "largest_original_bytes": 0}

            def separate(item: Any, key: str | None = None) -> Any:
                if isinstance(item, str) and key in TRACE_KEYS:
                    ref = writer.add_original(domain, TextBytes(item))
                    counts["original_count"] += 1
                    counts["original_bytes"] += ref.bytes
                    counts["largest_original_bytes"] = max(counts["largest_original_bytes"], ref.bytes)
                    return ref
                if isinstance(item, dict):
                    for child_key in item:
                        item[child_key] = separate(item[child_key], child_key)
                elif isinstance(item, list):
                    for index, child in enumerate(item):
                        item[index] = separate(child)
                return item

            writer.write_record(domain, {"value": separate(value)})
            amounts[domain] = counts
            del value
        common = {
            "kind": "representation-completion-only",
            "partition_paths": {domain: list(path) for domain, path in PARTITIONS},
            "source_archive_sha256": ARCHIVE_SHA256,
            "no_native_acceptance": True,
        }
        writer.finish(common)
    require(software() == initial, "experiment source changed")
    result = base_result() | {
        "phase": "legacy-import-and-pack",
        "json_bytes": JSON_BYTES,
        "legacy_parse": parse_metrics,
        "complete_import_and_pack": metrics(started, cpu),
        "binding": binding,
        "domains": list(expected),
        "typed_value_sha256": expected,
        "originals": amounts,
        "bundle": identity(target),
        "common": common,
        "limitations": [
            "Legacy import still materializes the existing complete JSON once.",
            "Partitions change storage only; shared postflight and cleanup dependencies remain in the original values.",
            "Representation equality supplies no fresh actor, authority, cleanup or native qualification evidence.",
        ],
    }
    (args.directory / "pack.json").write_bytes(canonical(result) + b"\n")
    print(json.dumps(result, sort_keys=True), flush=True)


def verify(args: argparse.Namespace) -> None:
    initial = software()
    started, cpu = time.monotonic(), time.process_time()
    original = json.loads((args.directory / "pack.json").read_bytes())
    require(original["software_sha256"] == initial, "different experiment source")
    observed: dict[str, str] = {}
    per_domain: dict[str, Any] = {}
    admission_started = time.monotonic()
    with BundleReader(
        args.directory / "originals.bundle.zip",
        expected_binding=original["binding"],
        expected_domains=original["domains"],
        expected_sha256=original["bundle"]["sha256"],
        expected_bytes=original["bundle"]["bytes"],
    ) as reader:
        admission_seconds = time.monotonic() - admission_started

        def read_domain(domain: str):
            def check(record: dict[str, Any], bundle: BundleReader) -> None:
                begin = time.monotonic()
                require(set(record) == {"value"}, "record shape")
                observed[domain] = fingerprint(record["value"], bundle)
                require(observed[domain] == original["typed_value_sha256"][domain], "decoded values changed")
                per_domain[domain] = {"elapsed_seconds": time.monotonic() - begin}
            return check

        def common(record: dict[str, Any], _: BundleReader) -> None:
            require(canonical(record) == canonical(original["common"]), "partition completion changed")

        verdict = reader.verify_with(
            producer_returncode=0,
            readers={domain: read_domain(domain) for domain in original["domains"]},
            common_reader=common,
        )
    require(software() == initial, "experiment source changed")
    result = base_result() | {
        "phase": "streamed-representation-verification",
        "bundle": original["bundle"],
        "originals": original["originals"],
        "typed_value_sha256": observed,
        "all_partition_values_and_original_bytes_match": observed == original["typed_value_sha256"],
        "bundle_admission_seconds": admission_seconds,
        "domain_seconds": per_domain,
        "complete_verification": metrics(started, cpu),
        "verdict": verdict,
        "limitations": [
            "Original native semantic predicates have not been rerun by this typed-value equality check.",
            "Historical source and native actors differ from the current unqualified journal-writer addition.",
            "Compact metadata, member indexes and output event structures still consume memory proportional to their extent.",
        ],
    }
    args.output.write_bytes(canonical(result) + b"\n")
    print(json.dumps(result, sort_keys=True), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    p = subparsers.add_parser("pack")
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p = subparsers.add_parser("verify")
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    (pack if args.command == "pack" else verify)(args)


if __name__ == "__main__":
    main()
