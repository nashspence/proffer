"""Confidence tests for trace access, not native or product qualification.

Set FISHHAT_CHECKOUT to a local Fishhat checkout to also compare its actual
trace_events parser with a copy changing only raw.splitlines() to raw.lines().
No Fishhat files are written and no native commands are executed.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import os
import posixpath
import re
import tempfile
import tracemalloc
import types
import unittest
from pathlib import Path, PurePosixPath
from typing import Any
from unittest import mock

from trace_source import TraceSource, TraceSourceError


def _metered_text() -> tuple[type[str], dict[str, int]]:
    """Count copied characters and indexed pattern comparisons, not wall time."""
    work = {"copied": 0, "indexed": 0}

    class Text(str):
        def __add__(self, other: str) -> Text:
            work["copied"] += len(self) + len(other)
            return Text(str.__add__(self, other))

        def __radd__(self, other: str) -> Text:
            work["copied"] += len(self) + len(other)
            return Text(str.__add__(other, self))

        def __getitem__(self, key: int | slice) -> str:
            value = str.__getitem__(self, key)
            if isinstance(key, slice):
                work["copied"] += len(value)
                return Text(value)
            work["indexed"] += 1
            return value

        def rstrip(self, chars: str | None = None) -> Text:
            value = str.rstrip(self, chars)
            work["copied"] += len(value)
            return Text(value)

    return Text, work


class TraceFixture(unittest.TestCase):
    def setUp(self) -> None:
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(directory)
        self.serial = 0

    def source(self, text: str | bytes, *, chunk_bytes: int = 7) -> TraceSource:
        raw = text.encode() if isinstance(text, str) else text
        self.serial += 1
        path = self.root / str(self.serial)
        path.write_bytes(raw)
        return TraceSource(
            path,
            expected_bytes=len(raw),
            expected_sha256=hashlib.sha256(raw).hexdigest(),
            chunk_bytes=chunk_bytes,
        )


class TraceSourceTests(TraceFixture):
    def test_full_splitlines_semantics_across_utf8_and_crlf_boundaries(self) -> None:
        separators = ["\n", "\r", "\r\n", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"]
        values = ["", "unclosed", "\n", "\r", "\r\n", "\r\r\n", "\n\n"]
        for separator in separators:
            values.extend([separator, "α🐟" + separator, "α" + separator + separator + "尾"])
        values.append("".join("🐟" + separator for separator in separators) + "last")
        for chunk_bytes in (1, 2, 3, 7, 31):
            for value in values:
                with self.subTest(chunk_bytes=chunk_bytes, value=value):
                    with self.source(value, chunk_bytes=chunk_bytes) as source:
                        self.assertEqual(list(source.lines()), value.splitlines())
                        self.assertEqual(list(source.lines(keepends=True)), value.splitlines(True))

    def test_line_ranges_match_nonnegative_slices(self) -> None:
        value = "zero\rone\r\n🐟\u2028three\nfour"
        with self.source(value, chunk_bytes=1) as source:
            for start, stop in ((0, None), (1, 4), (0, 0), (9, None), (4, 2), (3, 99)):
                self.assertEqual(list(source.line_range(start, stop)), value.splitlines()[start:stop])
                self.assertEqual(
                    list(source.line_range(start, stop, keepends=True)),
                    value.splitlines(True)[start:stop],
                )
            for start, stop in ((-1, None), (False, 2), (0, -2), (0, True)):
                with self.assertRaises(TraceSourceError):
                    list(source.line_range(start, stop))

    def test_prefix_tail_and_search_match_text_operations(self) -> None:
        values = ["", " ", "\u2003\n", "α🐟 middle 尾\r\n\u2003", "a " * 20 + "z" + "\u2003" * 50]
        patterns = ["", "α", "α🐟", "🐟 middle", "middle", "尾", "missing", " ", "\r\n\u2003"]
        for value in values:
            with self.source(value, chunk_bytes=2) as source:
                for amount in (0, 1, 2, 7, len(value), len(value) + 10):
                    self.assertEqual(source.head(amount), value[:amount])
                    self.assertEqual(source.tail(amount), value[-amount:] if amount else "")
                    self.assertEqual(
                        source.tail(amount, strip=True),
                        value.rstrip()[-amount:] if amount else "",
                    )
                for pattern in patterns:
                    self.assertEqual(source.startswith(pattern), value.startswith(pattern))
                    self.assertEqual(source.endswith(pattern), value.endswith(pattern))
                    self.assertEqual(source.endswith(pattern, strip=True), value.rstrip().endswith(pattern))
                    self.assertEqual(source.contains(pattern), pattern in value)
                for choices in ((), ("missing", "α"), ("", "尾")):
                    self.assertEqual(source.startswith(choices), value.startswith(choices))
                    self.assertEqual(source.endswith(choices, strip=True), value.rstrip().endswith(choices))

    def test_oversized_single_line_remains_complete(self) -> None:
        line = "🐟" + "x" * (2 * 1024 * 1024) + "尾"
        with self.source(line + "\nnext", chunk_bytes=257) as source:
            rows = source.lines()
            self.assertEqual(next(rows), line)
            self.assertEqual(next(rows), "next")
            with self.assertRaises(StopIteration):
                next(rows)
            self.assertEqual(source.byte_count, len((line + "\nnext").encode()))

    def test_many_small_lines_do_not_materialize_the_total_trace(self) -> None:
        path = self.root / "large"
        line = b"read(7, \"complete retained original\", 26) = 26\n"
        block = line * 1024
        digest = hashlib.sha256()
        repeats = 256
        with path.open("wb") as stream:
            for _ in range(repeats):
                stream.write(block)
                digest.update(block)
        with TraceSource(
            path,
            expected_bytes=len(block) * repeats,
            expected_sha256=digest.hexdigest(),
            chunk_bytes=8192,
        ) as source:
            tracemalloc.start()
            try:
                count = sum(1 for _ in source.lines())
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertEqual(count, 1024 * repeats)
            self.assertGreater(source.byte_count, 10 * 1024 * 1024)
            self.assertLess(peak, 2 * 1024 * 1024)

    def test_reads_are_chunk_bounded_and_independent_of_call_order(self) -> None:
        with self.source("a\nb\nc\n" * 100, chunk_bytes=11) as source:
            pread = os.pread
            with mock.patch("trace_source.os.pread", wraps=pread) as observed:
                self.assertEqual(source.head(1), "a")
                self.assertEqual(source.tail(2), "c\n")
                self.assertEqual(list(source.line_range(1, 3)), ["b", "c"])
                source.verify()
            self.assertTrue(observed.call_args_list)
            self.assertTrue(all(call.args[1] <= 11 for call in observed.call_args_list))

    def test_growing_suffix_extent_does_not_repeat_large_copies(self) -> None:
        for extent in (128, 512, 2048):
            for strip in (False, True):
                value = "a" * extent + " " * (2 * extent) + "z" + " " * (2 * extent)
                text, work = _metered_text()
                # A large first chunk followed by tiny chunks specifically
                # catches repeatedly slicing the same retained large prefix.
                chunks = [text(value[:extent])] + [text(character) for character in value[extent:]]
                with self.source(value, chunk_bytes=13) as source:
                    with mock.patch.object(source, "_text_chunks", return_value=(item for item in chunks)):
                        observed = source.tail(extent, strip=strip)
                expected = value.rstrip() if strip else value
                self.assertEqual(observed, expected[-extent:])
                self.assertLessEqual(work["copied"], 3 * len(value))

    def test_adversarial_growing_search_patterns_have_linear_work(self) -> None:
        for extent in (128, 512, 2048):
            for found in (False, True):
                value = "a" * (extent * 4) + ("b" if found else "c")
                text, work = _metered_text()
                pattern = text("a" * extent + "b")
                chunks = [text(value[offset : offset + 13]) for offset in range(0, len(value), 13)]
                with self.source(value, chunk_bytes=13) as source:
                    with mock.patch.object(source, "_text_chunks", return_value=(item for item in chunks)):
                        self.assertEqual(source.contains(pattern), found)
                self.assertLessEqual(work["copied"], 3 * len(value))
                self.assertLessEqual(work["indexed"], 8 * (len(value) + len(pattern)))

    def test_missing_digest_mismatch_and_incomplete_sources_fail(self) -> None:
        path = self.root / "raw"
        path.write_bytes(b"original")
        expected = hashlib.sha256(b"original").hexdigest()
        for size, digest in ((9, expected), (8, "0" * 64), (7, expected)):
            with self.assertRaises(TraceSourceError):
                TraceSource(path, expected_bytes=size, expected_sha256=digest)
        with self.assertRaises(TraceSourceError):
            TraceSource(self.root / "absent", expected_bytes=8, expected_sha256=expected)
        for malformed in (b"\xff", b"valid\xf0\x9f"):
            with self.assertRaises(TraceSourceError):
                self.source(malformed, chunk_bytes=1)

    def test_same_size_content_change_and_path_replacement_fail(self) -> None:
        with self.source("original") as source:
            source.path.write_bytes(b"changed!")
            with self.assertRaises(TraceSourceError):
                source.startswith("o")
        with self.source("original") as source:
            replacement = self.root / "replacement"
            replacement.write_bytes(b"original")
            replacement.replace(source.path)
            with self.assertRaises(TraceSourceError):
                source.verify()

    def test_change_during_iteration_and_early_close_are_detected(self) -> None:
        with self.source("first\nsecond\nthird\n", chunk_bytes=2) as source:
            rows = source.lines()
            self.assertEqual(next(rows), "first")
            source.path.write_bytes(b"first\nSECOND\nthird\n")
            with self.assertRaises(TraceSourceError):
                list(rows)
        with self.source("first\nsecond\n", chunk_bytes=2) as source:
            rows = source.lines()
            self.assertEqual(next(rows), "first")
            source.path.unlink()
            with self.assertRaises(TraceSourceError):
                rows.close()

    def test_symlink_and_nonregular_source_are_rejected(self) -> None:
        target = self.root / "target"
        target.write_bytes(b"")
        link = self.root / "link"
        link.symlink_to(target)
        expected = hashlib.sha256(b"").hexdigest()
        for path in (link, self.root):
            with self.assertRaises(TraceSourceError):
                TraceSource(path, expected_bytes=0, expected_sha256=expected)

    def test_read_errors_short_reads_and_use_after_close_fail(self) -> None:
        with self.source("original", chunk_bytes=2) as source:
            with mock.patch("trace_source.os.pread", side_effect=OSError("injected read error")):
                with self.assertRaises(TraceSourceError):
                    source.verify()
            with mock.patch("trace_source.os.pread", side_effect=[b"or", b""]):
                with self.assertRaises(TraceSourceError):
                    list(source.lines())
            source.verify()
        with self.assertRaises(TraceSourceError):
            source.contains("")

    def test_invalid_configuration_and_arguments_fail(self) -> None:
        path = self.root / "empty"
        path.write_bytes(b"")
        valid = {"expected_bytes": 0, "expected_sha256": hashlib.sha256(b"").hexdigest()}
        for bad in (
            {"expected_bytes": False},
            {"expected_bytes": -1},
            {"expected_sha256": "f" * 63},
            {"expected_sha256": "F" * 64},
            {"chunk_bytes": 0},
            {"chunk_bytes": True},
        ):
            with self.assertRaises(TraceSourceError):
                TraceSource(path, **(valid | bad))
        with self.source("") as source:
            for call in (lambda: source.head(-1), lambda: source.tail(False)):
                with self.assertRaises(TraceSourceError):
                    call()
            for call in (lambda: source.startswith(("", 1)), lambda: source.contains(None)):
                with self.assertRaises(TypeError):
                    call()


def _fishhat_parser_pair(checkout: Path) -> tuple[Any, Any]:
    """Load only the actual pure parser and its helpers, avoiding dependency setup.

    Both variants execute exactly the source AST from the checkout.  The second
    changes the single iteration source from raw.splitlines() to raw.lines().
    The assertion wrapper retains the predicate and refusal reason, but uses
    ValueError instead of importing Fishhat's guest exception hierarchy.
    """
    def require(value: bool, reason: str) -> None:
        if not value:
            raise ValueError(reason)

    globals_: dict[str, Any] = {
        "Any": Any,
        "re": re,
        "os": os,
        "posixpath": posixpath,
        "PurePosixPath": PurePosixPath,
        "require": require,
        "_require": require,
    }
    execution_tree = ast.parse((checkout / "scripts/native_linux_owner_entrypoint.py").read_text())
    literal = next(node for node in execution_tree.body if isinstance(node, ast.FunctionDef) and node.name == "_literal_values")
    exec(compile(ast.Module(body=[literal], type_ignores=[]), "fishhat-literal-values", "exec"), globals_)
    globals_["execution"] = types.SimpleNamespace(_literal_values=globals_["_literal_values"])
    tree = ast.parse((checkout / "scripts/native_checkpoint_observation.py").read_text())
    constants = {"_HEX", "_OPEN", "_IO", "_CHANGE", "_UNLINK"}
    helpers = {"_bytes", "_owned_path", "_descriptor_change", "trace_events"}
    nodes = [
        node for node in tree.body
        if (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in constants for target in node.targets))
        or (isinstance(node, ast.FunctionDef) and node.name in helpers)
    ]
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, "fishhat-trace-events-original", "exec"), globals_)
    original = globals_["trace_events"]
    modified = copy.deepcopy(module)
    replaced = 0
    for node in ast.walk(modified):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "raw"
            and node.func.attr == "splitlines"
        ):
            node.func.attr = "lines"
            replaced += 1
    if replaced != 1:
        raise AssertionError("Fishhat parser seam changed; inspect the differential harness")
    modified_globals = dict(globals_)
    exec(compile(modified, "fishhat-trace-events-streaming", "exec"), modified_globals)
    return original, modified_globals["trace_events"]


class FishhatParserDifferentialTests(TraceFixture):
    def test_actual_parser_acceptance_events_and_refusals_match(self) -> None:
        configured = os.environ.get("FISHHAT_CHECKOUT")
        if not configured:
            self.skipTest("Set FISHHAT_CHECKOUT for the read-only actual-parser differential")
        original, streaming = _fishhat_parser_pair(Path(configured))

        def quoted(value: str) -> str:
            return '"' + "".join(f"\\x{byte:02x}" for byte in value.encode()) + '"'

        authority = "/owned/authority"
        rows = [
            f"openat(AT_FDCWD, {quoted(authority)}, O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) = 4",
            f"openat(4, {quoted('anchor')}, O_RDONLY|O_NOFOLLOW|O_CLOEXEC) = 5",
            "flock(5, LOCK_EX|LOCK_NB) = 0",
            f"openat(4, {quoted('.pending')}, O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, 0600) = 6",
            f"write(6, {quoted('ab')}, 2) = 2",
            "fsync(6) = 0",
            f"renameat(4, {quoted('.pending')}, 4, {quoted('current')}) = 0",
            f"write(1, {quoted('{}')}, 2) = 2",
            "close(6) = 0",
        ]
        good = "\n".join(rows)
        variants = [
            good,
            good.replace("\n", "\r\n"),
            good.replace("\n", "\u2028"),
            good + "\nignored original " + "x" * 131072,
            good.replace("O_NOFOLLOW|", "", 1),
            good.replace(f"write(6, {quoted('ab')}, 2)", f"write(6, {quoted('ab')}, 3)"),
            good.replace("openat(4,", "openat(99,", 1),
        ]
        refusals = 0
        for text in variants:
            with self.subTest(text=text[:60]):
                try:
                    expected = original(text, authority)
                except ValueError as error:
                    refusals += 1
                    with self.source(text, chunk_bytes=13) as source:
                        with self.assertRaises(ValueError) as actual:
                            streaming(source, authority)
                    self.assertEqual(str(actual.exception), str(error))
                else:
                    with self.source(text, chunk_bytes=13) as source:
                        self.assertEqual(streaming(source, authority), expected)
        self.assertEqual(refusals, 3)


if __name__ == "__main__":
    unittest.main()
