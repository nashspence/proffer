#!/usr/bin/env python3
"""Inert, reproducible evidence-handling experiments; never native qualification.

The fixture has the actor/trace shape used by Fishhat's checkpoint inspection
observer. Its trace bytes are synthetic and cannot establish any native claim.
Each measured strategy runs in a new Python process. Fixture preparation is
outside the measured operation; reading, serialization, independent byte checks,
and removal of the strategy's temporary outputs are inside it.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gc
import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from typing import Any, Callable


BASE_COMMIT = "1021b66bc325ba203d383c9faaf4f4663eafd0d0"
SOURCE_PATHS = (
    "scripts/native_checkpoint_inspection_remote.py",
    "scripts/native_checkpoint_inspection_observation.py",
    "scripts/native_linux_owner_checkpoint_inspection.py",
    "scripts/native_linux_enrollment.py",
)
TRACE_LINE = (
    b'read(7, "\\x7b\\x22\\x73\\x74\\x61\\x74\\x65\\x22\\x3a\\x30\\x7d", 4096) = 11\n'
)
STRATEGIES = ("buffered-json", "streamed-json", "member-bundle")


def digest_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def prepare_fixture(directory: Path, total_bytes: int, actors: int) -> Path:
    """Write complete deterministic originals once, without retaining them in RAM."""
    if total_bytes <= 0 or actors <= 0 or total_bytes < actors:
        raise ValueError("positive bytes and actors, with at least one byte per actor, required")
    rows = []
    chunk = TRACE_LINE * max(1, 65536 // len(TRACE_LINE))
    for index in range(actors):
        size = total_bytes // actors + (index < total_bytes % actors)
        name = f"actor-{index:04d}.trace"
        path = directory / name
        checksum = hashlib.sha256()
        with path.open("xb") as stream:
            remaining = size
            while remaining:
                block = chunk[: min(len(chunk), remaining)]
                stream.write(block)
                checksum.update(block)
                remaining -= len(block)
        path.chmod(0o400)
        rows.append(
            {
                "label": f"synthetic-actor-{index}",
                "pid": 10000 + index,
                "member": name,
                "bytes": size,
                "sha256": checksum.hexdigest(),
            }
        )
    fixture = {
        "format": "fishhat-inert-evidence-fixture/v1",
        "synthetic_observation_only": True,
        "native_qualified": False,
        "total_trace_bytes": total_bytes,
        "actors": rows,
    }
    path = directory / "fixture.json"
    path.write_bytes(canonical(fixture) + b"\n")
    return path


def materialize_report(fixture: dict[str, Any], directory: Path) -> dict[str, Any]:
    """Match the observed nested actor/original representation, not native semantics."""
    actors = []
    for row in fixture["actors"]:
        actors.append(
            {
                "label": row["label"],
                "tracer_or_process_pid": row["pid"],
                "joined": True,
                "processes_absent": True,
                "stdout": "",
                "stderr": "",
                "trace_originals": [
                    {
                        "pid": row["pid"],
                        "metadata": {
                            "kind": "regular",
                            "mode": 0o600,
                            "bytes": row["bytes"],
                            "sha256": row["sha256"],
                        },
                        "original": (directory / row["member"]).read_text(encoding="utf-8"),
                        "absent": True,
                    }
                ],
            }
        )
    return {
        "scope": "inert-checkpoint-inspection-evidence-shape-only",
        "status": "synthetic",
        "native_product_qualified": False,
        "primary_error": None,
        "cleanup_errors": [],
        "actors": actors,
    }


def check_report(
    value: dict[str, Any],
    fixture: dict[str, Any],
    *,
    resolve: Callable[[Any], str] = lambda value: value,
) -> str:
    """Independently join every expected actor and hash every complete original."""
    if value.get("scope") != "inert-checkpoint-inspection-evidence-shape-only":
        raise ValueError("unexpected synthetic scope")
    if value.get("status") != "synthetic" or value.get("native_product_qualified") is not False:
        raise ValueError("synthetic output mislabeled")
    actual = value["actors"]
    expected = fixture["actors"]
    if len(actual) != len(expected):
        raise ValueError("incomplete actor extent")
    normalized = []
    for actor, original in zip(actual, expected, strict=True):
        if actor["label"] != original["label"] or actor["tracer_or_process_pid"] != original["pid"]:
            raise ValueError("actor identity mismatch")
        if len(actor["trace_originals"]) != 1:
            raise ValueError("trace extent mismatch")
        trace = actor["trace_originals"][0]
        text = resolve(trace["original"])
        if not isinstance(text, str):
            raise ValueError("original is not text")
        raw = text.encode("utf-8")
        metadata = trace["metadata"]
        if (
            trace["pid"] != original["pid"]
            or metadata["bytes"] != len(raw)
            or len(raw) != original["bytes"]
            or metadata["sha256"] != hashlib.sha256(raw).hexdigest()
            or metadata["sha256"] != original["sha256"]
        ):
            raise ValueError("original mismatch")
        # The complete structural record participates in the comparison. Raw
        # original bytes are represented by an independently recomputed digest.
        normalized.append(
            actor
            | {
                "trace_originals": [
                    trace | {"original": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}}
                ]
            }
        )
        del raw, text
    return hashlib.sha256(canonical(value | {"actors": normalized})).hexdigest()


def run_json_strategy(strategy: str, fixture: dict[str, Any], directory: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="fishhat-inert-wire-") as owned:
        output = Path(owned) / "reply.json"
        phase_started = time.monotonic()
        value = materialize_report(fixture, directory)
        if strategy == "buffered-json":
            # The current inspection emitter constructs a complete JSON string;
            # the receiver captures bytes, decodes, hashes and parses that reply.
            output.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
        elif strategy == "streamed-json":
            with output.open("x", encoding="utf-8") as stream:
                json.dump(value, stream, sort_keys=True)
                stream.write("\n")
        else:
            raise ValueError("unknown strategy")
        del value
        gc.collect()
        emission_seconds = time.monotonic() - phase_started
        phase_started = time.monotonic()
        wire_bytes = output.stat().st_size
        if strategy == "buffered-json":
            captured = output.read_bytes()
            raw = captured.decode("utf-8")
            # enrollment.run() returns decoded stdout; its CompletedProcess
            # and byte buffer are released before qualify_inspection() parses.
            del captured
            checksum = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            value = json.loads(raw)
            # The decoded reply remains live during qualify_inspection().
            semantic = check_report(value, fixture)
            del raw
        else:
            checksum = digest_file(output)
            with output.open("r", encoding="utf-8") as stream:
                value = json.load(stream)
            semantic = check_report(value, fixture)
        del value
        result = {
            "wire_bytes": wire_bytes,
            "wire_sha256": checksum,
            "semantic_sha256": semantic,
            "container": "json",
            "compression": "none",
            "uncompressed_member_bytes": wire_bytes,
            "emission_seconds": emission_seconds,
            "emission_includes_compression": False,
            "verification_seconds": time.monotonic() - phase_started,
        }
    if Path(owned).exists():
        raise AssertionError("experiment output cleanup failed")
    return result | {"temporary_outputs_removed": True}


def run_bundle_strategy(fixture: dict[str, Any], directory: Path) -> dict[str, Any]:
    """Exercise the supplied bundle implementation, resolving one original at a time."""
    from evidence_bundle import BundleReader, BundleWriter

    binding = {
        "source_commit": BASE_COMMIT,
        "fixture_sha256": digest_file(directory / "fixture.json"),
        "profile": "synthetic-no-native-qualification",
    }
    common = {"synthetic_observation_only": True, "native_qualified": False}
    domains = ("inspection",)
    with tempfile.TemporaryDirectory(prefix="fishhat-inert-bundle-") as owned:
        output = Path(owned) / "reply.bundle"
        phase_started = time.monotonic()
        with output.open("xb") as stream, BundleWriter(
            stream, binding=binding, domains=domains
        ) as writer:
            actors = []
            for row in fixture["actors"]:
                with (directory / row["member"]).open("rb") as original:
                    reference = writer.add_original("inspection", original)
                actors.append(
                    {
                        "label": row["label"],
                        "tracer_or_process_pid": row["pid"],
                        "joined": True,
                        "processes_absent": True,
                        "stdout": "",
                        "stderr": "",
                        "trace_originals": [
                            {
                                "pid": row["pid"],
                                "metadata": {
                                    "kind": "regular",
                                    "mode": 0o600,
                                    "bytes": row["bytes"],
                                    "sha256": row["sha256"],
                                },
                                "original": reference,
                                "absent": True,
                            }
                        ],
                    }
                )
            value = {
                "scope": "inert-checkpoint-inspection-evidence-shape-only",
                "status": "synthetic",
                "native_product_qualified": False,
                "primary_error": None,
                "cleanup_errors": [],
                "actors": actors,
            }
            writer.write_record("inspection", value)
            writer.finish(common)
        del writer, value, actors
        gc.collect()
        emission_seconds = time.monotonic() - phase_started
        phase_started = time.monotonic()
        wire_bytes = output.stat().st_size
        checksum = digest_file(output)
        with zipfile.ZipFile(output) as archive:
            uncompressed_bytes = sum(member.file_size for member in archive.infolist())
        results = {}

        def verify_inspection(value: dict[str, Any], reader: Any) -> None:
            results["semantic_sha256"] = check_report(value, fixture, resolve=reader.read_text)

        def verify_common(value: dict[str, Any], reader: Any) -> None:
            if value != common:
                raise ValueError("synthetic common record changed")

        with BundleReader(
            output,
            expected_binding=binding,
            expected_domains=domains,
            expected_sha256=checksum,
            expected_bytes=wire_bytes,
        ) as reader:
            reader.verify_with(
                producer_returncode=0,
                readers={"inspection": verify_inspection},
                common_reader=verify_common,
            )
        result = {
            "wire_bytes": wire_bytes,
            "wire_sha256": checksum,
            "semantic_sha256": results["semantic_sha256"],
            "container": "zip",
            "compression": "deflate-level-6",
            "uncompressed_member_bytes": uncompressed_bytes,
            "emission_seconds": emission_seconds,
            "emission_includes_compression": True,
            "verification_seconds": time.monotonic() - phase_started,
        }
    if Path(owned).exists():
        raise AssertionError("experiment output cleanup failed")
    return result | {"temporary_outputs_removed": True}


def worker(strategy: str, fixture_path: Path) -> dict[str, Any]:
    fixture = json.loads(fixture_path.read_text())
    experiment_hash = digest_file(Path(__file__))
    implementation_path = Path(__file__).with_name("evidence_bundle.py")
    implementation_hash = digest_file(implementation_path) if strategy == "member-bundle" else None
    before = resource.getrusage(resource.RUSAGE_SELF)
    started = time.monotonic()
    result = (
        run_bundle_strategy(fixture, fixture_path.parent)
        if strategy == "member-bundle"
        else run_json_strategy(strategy, fixture, fixture_path.parent)
    )
    after = resource.getrusage(resource.RUSAGE_SELF)
    elapsed_seconds = time.monotonic() - started
    if digest_file(Path(__file__)) != experiment_hash or (
        implementation_hash is not None and digest_file(implementation_path) != implementation_hash
    ):
        raise ValueError("experiment implementation changed during observation")
    return result | {
        "strategy": strategy,
        "experiment_sha256": experiment_hash,
        "bundle_implementation_sha256": implementation_hash,
        "total_trace_bytes": fixture["total_trace_bytes"],
        "actor_count": len(fixture["actors"]),
        "elapsed_seconds": elapsed_seconds,
        "user_cpu_seconds": after.ru_utime - before.ru_utime,
        "system_cpu_seconds": after.ru_stime - before.ru_stime,
        "maxrss_bytes": after.ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        "maxrss_scope": "worker-process-lifetime-high-water-not-delta-or-aggregate",
        "input_blocks": after.ru_inblock - before.ru_inblock,
        "output_blocks": after.ru_oublock - before.ru_oublock,
        "block_bytes": 512,
        "statistics_scope": "synthetic-emitter-and-reader-sequential-in-one-process-including-output-cleanup",
    }


def source_identity(root: Path) -> dict[str, Any]:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True))
    if head != BASE_COMMIT:
        raise ValueError(f"expected the inspected base {BASE_COMMIT}, found {head}")
    files = {}
    for path in SOURCE_PATHS:
        committed = subprocess.check_output(["git", "show", f"{BASE_COMMIT}:{path}"], cwd=root)
        files[path] = {"bytes": len(committed), "sha256": hashlib.sha256(committed).hexdigest()}
    return {
        "repository": "nashspence/fishhat",
        "commit": head,
        "working_tree_dirty": dirty,
        "committed_sources": files,
    }


def encoder_token_probe() -> dict[str, Any]:
    class Sink:
        def __init__(self) -> None:
            self.maximum = self.writes = self.total = 0

        def write(self, value: str) -> None:
            self.maximum = max(self.maximum, len(value))
            self.writes += 1
            self.total += len(value)

    sink = Sink()
    raw_bytes = 1024 * 1024
    json.dump({"actors": [{"trace_originals": [{"original": "x" * raw_bytes}]}]}, sink)
    return {
        "raw_string_characters": raw_bytes,
        "largest_write_characters": sink.maximum,
        "writes": sink.writes,
        "total_characters": sink.total,
        "finding": (
            "json.dump emits a whole escaped string token; it is not bounded "
            "independently of the largest string"
        ),
    }


def benchmark(args: argparse.Namespace) -> dict[str, Any]:
    results = []
    experiment_hash = digest_file(Path(__file__))
    implementation_path = Path(__file__).with_name("evidence_bundle.py")
    implementation_hash = (
        digest_file(implementation_path) if "member-bundle" in args.strategies else None
    )
    for mib in args.mib:
        for actors in args.actors:
            with tempfile.TemporaryDirectory(prefix="fishhat-inert-fixture-") as temporary:
                fixture_path = prepare_fixture(Path(temporary), mib * 1024 * 1024, actors)
                expected_semantic = expected_wire = None
                for repeat in range(args.repeat):
                    for strategy in args.strategies:
                        command = [
                            sys.executable,
                            str(Path(__file__).resolve()),
                            "--worker",
                            strategy,
                            "--fixture",
                            str(fixture_path),
                        ]
                        completed = subprocess.run(
                            command, capture_output=True, text=True, check=True, timeout=180
                        )
                        if completed.stderr:
                            raise ValueError("unexpected benchmark worker stderr")
                        row = json.loads(completed.stdout)
                        if row["experiment_sha256"] != experiment_hash or (
                            strategy == "member-bundle"
                            and row["bundle_implementation_sha256"] != implementation_hash
                        ):
                            raise ValueError("mixed experiment implementations")
                        if expected_semantic is None:
                            expected_semantic = row["semantic_sha256"]
                        if expected_wire is None and strategy != "member-bundle":
                            expected_wire = row["wire_sha256"]
                        if (
                            row["semantic_sha256"] != expected_semantic
                            or (
                                strategy != "member-bundle"
                                and row["wire_sha256"] != expected_wire
                            )
                        ):
                            raise ValueError("strategy evidence differs")
                        results.append(row | {"repeat": repeat + 1})
                for row in json.loads(fixture_path.read_text())["actors"]:
                    if digest_file(Path(temporary) / row["member"]) != row["sha256"]:
                        raise ValueError("read-only fixture changed")
            if Path(temporary).exists():
                raise AssertionError("fixture cleanup failed")
    if digest_file(Path(__file__)) != experiment_hash or (
        implementation_hash is not None and digest_file(implementation_path) != implementation_hash
    ):
        raise ValueError("experiment implementation changed during cohort")
    return {
        "format": "fishhat-native-evidence-confidence-experiment/v1",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "qualification": "none; synthetic evidence handling only",
        "source": source_identity(args.fishhat),
        "experiment_sha256": experiment_hash,
        "bundle_implementation_sha256": implementation_hash,
        "environment": {
            "python": sys.version,
            "executable": sys.executable,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
            "cpu_affinity_count": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        },
        "encoder_token_probe": encoder_token_probe(),
        "comparison": (
            "complete structural/original-byte fingerprints match every strategy; "
            "JSON strategies additionally have byte-identical wire output; bundle wire format differs"
        ),
        "compression_comparison_limit": (
            "JSON baselines are uncompressed; bundle emission includes deflate level 6 and "
            "verification includes decompression. Total times are not equal-work speedup estimates. "
            "The synthetic repeated trace is highly compressible, so its wire ratio does not "
            "predict compression of native originals. Memory scope and semantic preservation "
            "are reported independently of compressed size."
        ),
        "fixture_cleanup_confirmed": True,
        "results": results,
    }


class ConfidenceControls(unittest.TestCase):
    def test_complete_roundtrip_and_encoder_equivalence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture_path = prepare_fixture(Path(temporary), 16384, 3)
            fixture = json.loads(fixture_path.read_text())
            actual = [
                run_json_strategy(name, fixture, fixture_path.parent)
                for name in ("buffered-json", "streamed-json")
            ]
            for key in ("wire_bytes", "wire_sha256", "semantic_sha256"):
                self.assertEqual(actual[0][key], actual[1][key])
            bundle = run_bundle_strategy(fixture, fixture_path.parent)
            self.assertEqual(actual[0]["semantic_sha256"], bundle["semantic_sha256"])
            self.assertTrue(bundle["temporary_outputs_removed"])

    def test_missing_actor_or_altered_original_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture_path = prepare_fixture(Path(temporary), 4096, 2)
            fixture = json.loads(fixture_path.read_text())
            value = materialize_report(fixture, fixture_path.parent)
            value["actors"].pop()
            with self.assertRaisesRegex(ValueError, "incomplete actor"):
                check_report(value, fixture)
            value = materialize_report(fixture, fixture_path.parent)
            value["actors"][0]["trace_originals"][0]["original"] += "altered"
            with self.assertRaisesRegex(ValueError, "original mismatch"):
                check_report(value, fixture)

    def test_streaming_encoder_still_writes_whole_string_token(self) -> None:
        probe = encoder_token_probe()
        self.assertEqual(probe["largest_write_characters"], probe["raw_string_characters"] + 2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fishhat", type=Path)
    parser.add_argument("--mib", nargs="+", type=int, default=[4, 16, 64])
    parser.add_argument("--actors", nargs="+", type=int, default=[1, 16])
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--strategies", nargs="+", choices=STRATEGIES, default=list(STRATEGIES))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", choices=STRATEGIES)
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ConfidenceControls)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    if args.worker:
        if args.fixture is None:
            parser.error("--worker requires --fixture")
        print(json.dumps(worker(args.worker, args.fixture), sort_keys=True))
        return 0
    if args.fishhat is None:
        parser.error("--fishhat is required for source binding")
    if args.repeat <= 0 or any(value <= 0 for value in args.mib + args.actors):
        parser.error("extents, actor counts and repeat must be positive")
    report = benchmark(args)
    if args.output:
        args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        print(
            json.dumps(
                {
                    "output": str(args.output),
                    "sha256": digest_file(args.output),
                    "measurements": len(report["results"]),
                }
            )
        )
    else:
        print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
