"""Independent attack controls for the inert reference evidence transport.

These fixtures represent bytes and asserted lifecycle records, not real actors,
permissions, cleanup or native qualification. A successful assertion here only
establishes the recorded behavior of the reference bundle and independent-reader
interface. Malformed producer controls recompute the outer wire digest on purpose
so inner checks cannot rely on the outer digest rejecting the fixture first.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from typing import Any

import evidence_bundle as bundle


REJECTION = (ValueError, OSError)


def encoded(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def plain(value: Any) -> Any:
    """Normalize reference values without using the implementation's encoder."""
    if isinstance(value, bundle.OriginalRef):
        return {"member": value.member, "bytes": value.bytes, "sha256": value.sha256}
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [plain(item) for item in value]
    return value


class EvidenceBundleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.owned = tempfile.TemporaryDirectory(prefix="proffer-evidence-controls-")
        self.addCleanup(self.owned.cleanup)
        self.directory = Path(self.owned.name)
        self.path = self.directory / "original.zip"
        self.serial = 0
        self.binding = {
            "source": "1" * 40,
            "candidate": "2" * 64,
            "run_id": "synthetic-reference-run",
            "attempt": 1,
            "fixture": "synthetic-fixture-one",
            "profile": {"system": "inert", "native_qualified": False},
        }
        self.domains = ("a", "b")
        self.raw = {
            "a": [
                ('read(7, "complete \\n π", 4096) = 19\n' * 2051).encode(),
                bytes(range(256)) * 17,
                b"",
            ],
            "b": [("restore-observation λ\n" * 137).encode()],
        }
        self.expected_common = {
            "fixture": self.binding["fixture"],
            "run_id": self.binding["run_id"],
            "attempt": self.binding["attempt"],
            "postflight": {"verified": True, "domains": ["a", "b"]},
            "cleanup": {"actors_absent": True, "paths_absent": True, "errors": []},
            "observation_kind": "synthetic-only",
        }
        self.expected_records, self.refs = self.build(self.path)
        self.original_wire = self.wire(self.path)

    def new_path(self) -> Path:
        self.serial += 1
        return self.directory / f"control-{self.serial}.zip"

    @staticmethod
    def wire(path: Path) -> dict[str, Any]:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return {"expected_sha256": digest, "expected_bytes": path.stat().st_size}

    def build(
        self,
        path: Path,
        *,
        common: dict[str, Any] | None = None,
        change_record: Any = None,
        finish: bool = True,
    ) -> tuple[dict[str, Any], dict[str, list[bundle.OriginalRef]]]:
        records: dict[str, Any] = {}
        refs: dict[str, list[bundle.OriginalRef]] = {}
        with path.open("xb") as target:
            with bundle.BundleWriter(target, binding=self.binding, domains=self.domains) as writer:
                for domain in self.domains:
                    refs[domain] = [writer.add_original(domain, io.BytesIO(raw)) for raw in self.raw[domain]]
                    record = {
                        "case": domain,
                        "fixture": self.binding["fixture"],
                        "run_id": self.binding["run_id"],
                        "attempt": self.binding["attempt"],
                        "producer_claim": "passed",
                        "observed_sequence": ["prepare", "observe", "stop"],
                        "originals": refs[domain],
                        "nested": {"labels": ["π", "complete", "\\literal"]},
                    }
                    if change_record is not None:
                        change_record(domain, record)
                    records[domain] = copy.deepcopy(record)
                    writer.write_record(domain, record)
                if finish:
                    writer.finish(self.expected_common if common is None else common)
        return records, refs

    def reader(self, path: Path | None = None, **overrides: Any) -> bundle.BundleReader:
        selected = self.path if path is None else path
        args = {
            "expected_binding": self.binding,
            "expected_domains": self.domains,
            **self.wire(selected),
            **overrides,
        }
        return bundle.BundleReader(selected, **args)

    def independent_reader(self, domain: str):
        def check(record: dict[str, Any], reader: bundle.BundleReader) -> None:
            if encoded(plain(record)) != encoded(plain(self.expected_records[domain])):
                raise ValueError("independent semantic record mismatch")
            for ref, expected in zip(record["originals"], self.raw[domain], strict=True):
                raw = b"".join(reader.chunks(ref, chunk_bytes=37))
                if raw != expected:
                    raise ValueError("independent original mismatch")
                if hashlib.sha256(raw).hexdigest() != ref.sha256 or len(raw) != ref.bytes:
                    raise ValueError("independent original extent or digest mismatch")
        return check

    def independent_common(self, common: dict[str, Any], reader: bundle.BundleReader) -> None:
        if encoded(common) != encoded(self.expected_common):
            raise ValueError("independent common lifecycle mismatch")

    def verify(self, reader: bundle.BundleReader, **overrides: Any) -> dict[str, bool]:
        args = {
            "producer_returncode": 0,
            "readers": {domain: self.independent_reader(domain) for domain in self.domains},
            "common_reader": self.independent_common,
            **overrides,
        }
        return reader.verify_with(**args)

    def entries(self, path: Path | None = None) -> list[tuple[str, bytes]]:
        with zipfile.ZipFile(self.path if path is None else path) as archive:
            return [(info.filename, archive.read(info)) for info in archive.infolist()]

    def rewrite(self, mutate: Any, *, path: Path | None = None) -> Path:
        entries = self.entries(path)
        mutate(entries)
        target = self.new_path()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as archive:
                for name, raw in entries:
                    archive.writestr(name, raw)
        return target

    @staticmethod
    def replace_entry(entries: list[tuple[str, bytes]], name: str, raw: bytes) -> None:
        position = next(index for index, row in enumerate(entries) if row[0] == name)
        entries[position] = (name, raw)

    def change_index(self, mutate: Any) -> Path:
        def change(entries: list[tuple[str, bytes]]) -> None:
            index = json.loads(dict(entries)["index.json"])
            mutate(index)
            self.replace_entry(entries, "index.json", encoded(index))
        return self.rewrite(change)

    def change_json_member(self, name: str, mutate: Any) -> Path:
        """Produce internally hashed bad semantics, isolating the semantic parser."""
        def change(entries: list[tuple[str, bytes]]) -> None:
            value = json.loads(dict(entries)[name])
            replacement = mutate(value)
            raw = replacement if isinstance(replacement, bytes) else encoded(value)
            self.replace_entry(entries, name, raw)
            index = json.loads(dict(entries)["index.json"])
            refs = [*index["records"].values(), *index["originals"].values(), index["common"]]
            for ref in refs:
                if ref["member"] == name:
                    ref["bytes"] = len(raw)
                    ref["sha256"] = hashlib.sha256(raw).hexdigest()
            self.replace_entry(entries, "index.json", encoded(index))
        return self.rewrite(change)

    def assert_rejected(self, path: Path, **overrides: Any) -> None:
        with self.assertRaises(REJECTION):
            with self.reader(path, **overrides):
                pass

    def test_complete_originals_records_and_independent_readers_roundtrip(self) -> None:
        for path in [self.path, self.rewrite(lambda entries: None)]:
            with self.subTest(compression=path.name), self.reader(path) as reader:
                for domain in self.domains:
                    self.assertEqual(reader.record(domain), self.expected_records[domain])
                    for ref, original in zip(reader.record(domain)["originals"], self.raw[domain], strict=True):
                        chunks = list(reader.chunks(ref, chunk_bytes=101))
                        self.assertTrue(all(len(block) <= 101 for block in chunks))
                        self.assertEqual(b"".join(chunks), original)
                self.assertEqual(reader.read_text(self.refs["a"][0]), self.raw["a"][0].decode())
                self.assertEqual(reader.common(), self.expected_common)
                self.assertEqual(self.verify(reader), {"reference_verified": True, "native_qualified": False})

    def test_all_expected_readers_and_common_reader_run(self) -> None:
        observed = []
        readers = {}
        for domain in self.domains:
            def read(record, reader, domain=domain):
                self.independent_reader(domain)(record, reader)
                observed.append(domain)
            readers[domain] = read
        def common(value, reader):
            self.independent_common(value, reader)
            observed.append("common")
        with self.reader() as reader:
            self.verify(reader, readers=readers, common_reader=common)
        self.assertEqual(observed, ["a", "b", "common"])

    def test_returned_records_and_common_do_not_mutate_originals(self) -> None:
        with self.reader() as reader:
            record = reader.record("a")
            record["nested"]["labels"].append("injected")
            record["originals"].clear()
            common = reader.common()
            common["cleanup"]["errors"].append("invented")
            self.assertEqual(reader.record("a"), self.expected_records["a"])
            self.assertEqual(reader.common(), self.expected_common)
            self.verify(reader)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            self.refs["a"][0].bytes = 0

    def test_no_extraction_is_required(self) -> None:
        before = {path.name for path in self.directory.iterdir()}
        with self.reader() as reader:
            self.verify(reader)
        self.assertEqual({path.name for path in self.directory.iterdir()}, before)

    def test_foreign_expected_bindings_and_boolean_attempt_are_refused(self) -> None:
        for field in self.binding:
            with self.subTest(field=field):
                expected = copy.deepcopy(self.binding)
                expected[field] = "foreign"
                self.assert_rejected(self.path, expected_binding=expected)
        expected = copy.deepcopy(self.binding)
        expected["attempt"] = True
        self.assert_rejected(self.path, expected_binding=expected)

    def test_expected_domain_inventory_is_complete_and_unique(self) -> None:
        for domains in [(), ("a",), ("a", "b", "c"), ("a", "a"), ("b", "a")]:
            with self.subTest(domains=domains):
                self.assert_rejected(self.path, expected_domains=domains)

    def test_public_domain_inputs_require_actual_sequences_of_valid_names(self) -> None:
        for domains in ["ab", None, True, {"a": 1, "b": 2}, ["a", []], ["a", 1], ["A", "b"], ["a/b", "b"]]:
            with self.subTest(domains=domains):
                self.assert_rejected(self.path, expected_domains=domains)
                with self.assertRaises(REJECTION):
                    with bundle.BundleWriter(io.BytesIO(), binding=self.binding, domains=domains):
                        pass

    def test_wire_digest_and_complete_extent_are_independent_inputs(self) -> None:
        for overrides in [
            {"expected_sha256": "0" * 64},
            {"expected_bytes": self.original_wire["expected_bytes"] - 1},
            {"expected_bytes": self.original_wire["expected_bytes"] + 1},
            {"expected_bytes": True},
        ]:
            with self.subTest(overrides=overrides):
                self.assert_rejected(self.path, **overrides)

    def test_incomplete_writer_cannot_supply_finalized_evidence(self) -> None:
        path = self.new_path()
        self.build(path, finish=False)
        self.assert_rejected(path)

    def test_writer_exception_preserves_diagnostics_without_final_index(self) -> None:
        path = self.new_path()
        with self.assertRaisesRegex(RuntimeError, "controlled producer failure"):
            with path.open("xb") as target:
                with bundle.BundleWriter(target, binding=self.binding, domains=self.domains) as writer:
                    ref = writer.add_original("a", io.BytesIO(b"retained failure original"))
                    writer.write_record("a", {"original": ref})
                    raise RuntimeError("controlled producer failure")
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.read(ref.member), b"retained failure original")
            self.assertNotIn("index.json", archive.namelist())
        self.assert_rejected(path)

    def test_nonbinary_read_result_is_not_treated_as_complete_empty_original(self) -> None:
        class Nonbinary:
            def __init__(self, value):
                self.value = value

            def read(self, count):
                return self.value

        for value in [None, "", 0, bytearray()]:
            with self.subTest(read_result=value):
                path = self.new_path()
                with self.assertRaises(REJECTION):
                    with path.open("xb") as target:
                        with bundle.BundleWriter(target, binding=self.binding, domains=self.domains) as writer:
                            writer.add_original("a", Nonbinary(value))
                with zipfile.ZipFile(path) as archive:
                    self.assertNotIn("index.json", archive.namelist())
                self.assert_rejected(path)

    def test_missing_duplicate_extra_and_foreign_zip_members_are_refused(self) -> None:
        mutations = {
            "missing-index": lambda rows: rows.__setitem__(slice(None), [row for row in rows if row[0] != "index.json"]),
            "missing-common": lambda rows: rows.__setitem__(slice(None), [row for row in rows if row[0] != "common.json"]),
            "missing-record": lambda rows: rows.__setitem__(slice(None), [row for row in rows if row[0] != "records/a.json"]),
            "missing-original": lambda rows: rows.__setitem__(slice(None), [row for row in rows if row[0] != self.refs["b"][0].member]),
            "duplicate-original": lambda rows: rows.append(next(row for row in rows if row[0] == self.refs["a"][0].member)),
            "duplicate-index": lambda rows: rows.append(next(row for row in rows if row[0] == "index.json")),
            "extra": lambda rows: rows.append(("foreign-data", b"foreign")),
            "traversal": lambda rows: rows.append(("../outside", b"foreign")),
        }
        for name, mutation in mutations.items():
            with self.subTest(attack=name):
                self.assert_rejected(self.rewrite(mutation))

    def test_truncated_and_non_zip_bytes_are_refused(self) -> None:
        raw = self.path.read_bytes()
        for label, data in [("one-byte", raw[:-1]), ("end-record", raw[:-22]), ("half", raw[: len(raw) // 2]), ("not-zip", b"not a zip")]:
            with self.subTest(attack=label):
                path = self.new_path()
                path.write_bytes(data)
                self.assert_rejected(path)

    def test_raw_content_hash_change_is_detected_with_valid_crc_and_wire_hash(self) -> None:
        target = self.refs["b"][0].member
        raw = self.raw["b"][0]
        changed = bytes([raw[0] ^ 1]) + raw[1:]
        path = self.rewrite(lambda rows: self.replace_entry(rows, target, changed))
        # Domain b is never explicitly requested: constructor must verify it too.
        self.assert_rejected(path)

    def test_corrupt_data_crc_is_detected_after_outer_wire_is_rebound(self) -> None:
        path = self.rewrite(lambda rows: None)
        target = self.refs["b"][0].member
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo(target)
        with path.open("r+b") as stream:
            stream.seek(info.header_offset)
            header = stream.read(30)
            name_size, extra_size = struct.unpack_from("<HH", header, 26)
            offset = info.header_offset + 30 + name_size + extra_size
            stream.seek(offset)
            original = stream.read(1)
            stream.seek(offset)
            stream.write(bytes([original[0] ^ 1]))
        self.assert_rejected(path)

    def test_index_source_and_member_descriptor_mutations_are_refused(self) -> None:
        mutations = {
            "binding": lambda index: index["binding"].__setitem__("source", "3" * 40),
            "domain": lambda index: index.__setitem__("domains", ["a"]),
            "record-inventory": lambda index: index["records"].pop("b"),
            "extent": lambda index: index["originals"][self.refs["a"][0].member].__setitem__("bytes", self.refs["a"][0].bytes + 1),
            "digest": lambda index: index["originals"][self.refs["a"][0].member].__setitem__("sha256", "f" * 64),
            "boolean-extent": lambda index: index["originals"][self.refs["a"][0].member].__setitem__("bytes", True),
            "common-name": lambda index: index["common"].__setitem__("member", "records/a.json"),
        }
        for name, mutate in mutations.items():
            with self.subTest(attack=name):
                self.assert_rejected(self.change_index(mutate))

    def test_duplicate_json_fields_and_nonfinite_json_are_refused(self) -> None:
        def duplicate(rows):
            raw = dict(rows)["index.json"]
            self.replace_entry(rows, "index.json", b'{"format":"' + bundle.FORMAT.encode() + b'",' + raw[1:])
        self.assert_rejected(self.rewrite(duplicate))
        for name in ["records/a.json", "common.json"]:
            with self.subTest(member=name):
                path = self.change_json_member(name, lambda value: b'{"duplicate":1,"duplicate":2}')
                self.assert_rejected(path)
                path = self.change_json_member(name, lambda value: b'{"not_finite":NaN}')
                self.assert_rejected(path)

    def test_malformed_index_domain_types_are_refused(self) -> None:
        for value in ["ab", None, True, ["a", None], ["a", "b", "b"]]:
            with self.subTest(domains=value):
                path = self.change_index(lambda index: index.__setitem__("domains", value))
                self.assert_rejected(path)

    def test_overflowing_json_numbers_are_refused_with_valid_member_hashes(self) -> None:
        for number in (b"1e999", b"-1e999"):
            with self.subTest(number=number):
                with self.assertRaises(REJECTION):
                    bundle.decode(b'{"elapsed":' + number + b"}")
                for name in ("records/a.json", "common.json"):
                    # Preserve all existing references and closure fields, and
                    # rebind member/index/wire hashes: only the numeric parser
                    # should reject this otherwise complete transport.
                    path = self.change_json_member(
                        name, lambda value: encoded(value)[:-1] + b',"elapsed":' + number + b"}"
                    )
                    self.assert_rejected(path)

    def test_foreign_domain_reference_and_unreferenced_original_are_refused(self) -> None:
        other = self.refs["b"][0]
        def foreign(record):
            record["originals"][0] = {"$original": {"member": other.member, "bytes": other.bytes, "sha256": other.sha256}}
        self.assert_rejected(self.change_json_member("records/a.json", foreign))
        def omitted(record):
            record["originals"].pop()
        self.assert_rejected(self.change_json_member("records/a.json", omitted))

    def test_common_cannot_smuggle_a_domain_original(self) -> None:
        ref = self.refs["a"][0]
        def inject(common):
            common["original"] = {"$original": {"member": ref.member, "bytes": ref.bytes, "sha256": ref.sha256}}
        self.assert_rejected(self.change_json_member("common.json", inject))

    def test_nonzero_producer_remains_inspectable_but_cannot_verify(self) -> None:
        for status in [1, 255, -9, False, "0", None]:
            with self.subTest(status=status), self.reader() as reader:
                self.assertEqual(reader.record("a"), self.expected_records["a"])
                with self.assertRaises(REJECTION):
                    self.verify(reader, producer_returncode=status)

    def test_missing_extra_or_unapproved_reader_cannot_verify(self) -> None:
        baseline = {domain: self.independent_reader(domain) for domain in self.domains}
        for readers in [{}, {"a": baseline["a"]}, baseline | {"c": lambda record, reader: None}]:
            with self.subTest(readers=list(readers)), self.reader() as reader:
                with self.assertRaises(REJECTION):
                    self.verify(reader, readers=readers)
        with self.reader() as reader:
            with self.assertRaises(REJECTION):
                self.verify(reader, common_reader=None)

    def test_reader_return_values_cannot_invent_acceptance(self) -> None:
        for result in [False, True, {}, "passed", 0]:
            for location in ["domain", "common"]:
                with self.subTest(result=result, location=location), self.reader() as reader:
                    def callback(record, source, result=result):
                        return result
                    overrides = {"common_reader": callback} if location == "common" else {
                        "readers": {"a": callback, "b": self.independent_reader("b")}
                    }
                    with self.assertRaises(REJECTION):
                        self.verify(reader, **overrides)

    def test_reader_failure_has_no_cached_green_fallback(self) -> None:
        def fail(record, reader):
            raise ValueError("controlled independent-reader failure")
        with self.reader() as reader:
            self.verify(reader)
            with self.assertRaisesRegex(ValueError, "controlled independent-reader failure"):
                self.verify(reader, readers={"a": fail, "b": self.independent_reader("b")})
            with self.assertRaisesRegex(ValueError, "controlled independent-reader failure"):
                self.verify(reader, common_reader=fail)

    def test_incomplete_or_foreign_cleanup_cannot_verify(self) -> None:
        for field, value in [
            ("actors_absent", False),
            ("paths_absent", False),
            ("errors", ["unobserved-cleanup"]),
        ]:
            with self.subTest(field=field):
                common = copy.deepcopy(self.expected_common)
                common["cleanup"][field] = value
                path = self.new_path()
                self.build(path, common=common)
                with self.reader(path) as reader, self.assertRaises(REJECTION):
                    self.verify(reader)
        for key, value in [("fixture", "other-fixture"), ("attempt", 2), ("postflight", {})]:
            with self.subTest(key=key):
                common = copy.deepcopy(self.expected_common)
                common[key] = value
                path = self.new_path()
                self.build(path, common=common)
                with self.reader(path) as reader, self.assertRaises(REJECTION):
                    self.verify(reader)

    def test_same_fixture_lifetime_cannot_be_stitched_from_another_attempt(self) -> None:
        for key, value in [("fixture", "other-fixture"), ("run_id", "other-run"), ("attempt", 2)]:
            with self.subTest(key=key):
                path = self.new_path()
                def change(domain, record):
                    if domain == "b":
                        record[key] = value
                self.build(path, change_record=change)
                with self.reader(path) as reader:
                    self.assertEqual(reader.record("b")["producer_claim"], "passed")
                    with self.assertRaises(REJECTION):
                        self.verify(reader)

    def test_mutation_during_independent_reader_is_detected_by_final_custody_check(self) -> None:
        def mutate(record, reader):
            self.independent_reader("a")(record, reader)
            with self.path.open("r+b") as target:
                target.seek(0)
                value = target.read(1)
                target.seek(0)
                target.write(bytes([value[0] ^ 1]))
        with self.reader() as reader:
            with self.assertRaises(REJECTION):
                self.verify(reader, readers={"a": mutate, "b": self.independent_reader("b")})

    def test_path_replacement_and_symlink_are_not_admitted_as_same_custody(self) -> None:
        replacement = self.new_path()
        replacement.write_bytes(self.path.read_bytes())
        with self.reader() as reader:
            os.replace(replacement, self.path)
            with self.assertRaises(REJECTION):
                self.verify(reader)
        link = self.new_path()
        link.symlink_to(self.path)
        self.assert_rejected(link)

    def test_early_original_stream_close_checks_current_custody(self) -> None:
        with self.reader() as reader:
            chunks = reader.chunks(self.refs["a"][0], chunk_bytes=1)
            self.assertEqual(next(chunks), self.raw["a"][0][:1])
            with self.path.open("ab") as target:
                target.write(b"changed-after-first-chunk")
            with self.assertRaises(REJECTION):
                chunks.close()
            with self.assertRaises(REJECTION):
                self.verify(reader)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO control requires a POSIX host")
    def test_nonregular_fifo_is_refused_without_waiting_for_a_writer(self) -> None:
        fifo = self.directory / "owned-fifo"
        os.mkfifo(fifo, mode=0o600)
        # A separate process gives a concrete timeout even if a regression uses
        # a blocking open. No writer is started, and no native actor is involved.
        source = """
import hashlib
import sys
from evidence_bundle import BundleReader
try:
    with BundleReader(sys.argv[1], expected_binding={"fixture": "inert"},
                      expected_domains=("a",), expected_bytes=0,
                      expected_sha256=hashlib.sha256(b"").hexdigest()):
        raise SystemExit("nonregular FIFO was admitted")
except (ValueError, OSError):
    pass
"""
        completed = subprocess.run(
            [sys.executable, "-c", source, str(fifo)],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_forged_original_handle_and_invalid_chunk_extent_are_refused(self) -> None:
        ref = self.refs["a"][0]
        for forged in [
            bundle.OriginalRef(ref.member, ref.bytes + 1, ref.sha256),
            bundle.OriginalRef(ref.member, ref.bytes, "f" * 64),
            bundle.OriginalRef("foreign", ref.bytes, ref.sha256),
        ]:
            with self.subTest(ref=forged), self.reader() as reader:
                with self.assertRaises(REJECTION):
                    list(reader.chunks(forged))
        for size in [0, -1, True, None]:
            with self.subTest(chunk_bytes=size), self.reader() as reader:
                with self.assertRaises(REJECTION):
                    list(reader.chunks(ref, chunk_bytes=size))


if __name__ == "__main__":
    unittest.main(verbosity=2)
