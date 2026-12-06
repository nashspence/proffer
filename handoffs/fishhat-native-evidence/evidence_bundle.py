"""Reference evidence transport, never native acceptance or resource authority.

Raw originals stream into ZIP members; compact records explicitly refer to them.
The caller supplies the expected identity and independent semantic readers. ZIP
members are never extracted. Storage lives in a caller-owned private workspace.
Memory scales with compact metadata and the consumer's chosen read operation,
not with the sum of raw originals. ``read_text`` deliberately materializes one
original for comparison with an existing reader; it is not a bounded parser.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import zipfile
import zlib
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO

FORMAT = "fishhat-native-evidence-reference/v1"
CHUNK = 65536


class BundleError(ValueError):
    """Incomplete, foreign, changed, or independently rejected evidence."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise BundleError(reason)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise BundleError("nonfinite JSON number: " + value)


def finite_float(value: str) -> float:
    result = float(value)
    require(math.isfinite(result), "nonfinite JSON exponent")
    return result


def decode(raw: bytes) -> Any:
    try:
        return json.loads(
            raw, object_pairs_hook=pairs, parse_constant=invalid_constant, parse_float=finite_float
        )
    except (UnicodeError, json.JSONDecodeError) as error:
        raise BundleError("invalid JSON") from error


def domains_tuple(values: Any) -> tuple[str, ...]:
    require(isinstance(values, (list, tuple)), "domain inventory is not a sequence")
    result = tuple(values)
    require(
        all(isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9-]*", v) for v in result),
        "invalid domain name",
    )
    require(bool(result) and len(set(result)) == len(result), "missing or duplicate domains")
    return result


@dataclass(frozen=True)
class OriginalRef:
    member: str
    bytes: int
    sha256: str

    def record(self) -> dict[str, Any]:
        return {"member": self.member, "bytes": self.bytes, "sha256": self.sha256}


def reference(value: Any) -> OriginalRef:
    require(isinstance(value, dict) and set(value) == {"member", "bytes", "sha256"}, "reference shape")
    require(isinstance(value["member"], str), "reference member")
    require(type(value["bytes"]) is int and value["bytes"] >= 0, "reference extent")
    require(
        isinstance(value["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is not None,
        "reference digest",
    )
    return OriginalRef(**value)


def transform(value: Any, convert: Callable[[OriginalRef], Any], *, packing: bool) -> Any:
    if isinstance(value, OriginalRef):
        require(packing, "unexpected decoded reference")
        return convert(value)
    if isinstance(value, dict):
        require(all(isinstance(k, str) for k in value), "nonstring JSON key")
        if "$original" in value:
            require(not packing and set(value) == {"$original"}, "reserved original marker")
            return convert(reference(value["$original"]))
        return {key: transform(item, convert, packing=packing) for key, item in value.items()}
    if isinstance(value, list):
        return [transform(item, convert, packing=packing) for item in value]
    require(value is None or type(value) in (str, int, float, bool), "non-JSON record value")
    return value


class BundleWriter:
    def __init__(self, stream: BinaryIO, *, binding: dict[str, Any], domains: Any) -> None:
        require(isinstance(binding, dict) and bool(binding), "missing binding")
        self.binding = decode(canonical(binding))
        self.domains = domains_tuple(domains)
        self.domain_originals: dict[str, set[str]] = {domain: set() for domain in self.domains}
        self.archive = zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6)
        self.originals: dict[str, OriginalRef] = {}
        self.records: dict[str, OriginalRef] = {}
        self.finished = False
        self.closed = False

    def __enter__(self) -> BundleWriter:
        return self

    def __exit__(self, *_: Any) -> None:
        self.archive.close()
        self.closed = True

    def _active(self) -> None:
        require(not self.finished and not self.closed, "writer is closed or finalized")

    def _write(self, name: str, source: BinaryIO) -> OriginalRef:
        checksum = hashlib.sha256()
        total = 0
        with self.archive.open(name, "w", force_zip64=True) as target:
            while True:
                block = source.read(CHUNK)
                require(isinstance(block, bytes), "original is not a binary stream")
                if not block:
                    break
                target.write(block)
                checksum.update(block)
                total += len(block)
        return OriginalRef(name, total, checksum.hexdigest())

    def add_original(self, domain: str, source: BinaryIO) -> OriginalRef:
        self._active()
        require(domain in self.domain_originals and domain not in self.records, "unknown or completed domain")
        name = f"originals/{domain}/{len(self.originals):016d}"
        result = self._write(name, source)
        self.originals[name] = result
        self.domain_originals[domain].add(name)
        return result

    def _json(self, name: str, value: Any) -> OriginalRef:
        import io

        # Record/member order is supplied by the producer. Sorting a growing
        # original inventory is unnecessary for an independently hashed member.
        raw = json.dumps(value, separators=(",", ":"), allow_nan=False).encode()
        return self._write(name, io.BytesIO(raw))

    def write_record(self, domain: str, record: dict[str, Any]) -> None:
        self._active()
        require(domain in self.domain_originals and domain not in self.records, "unknown or duplicate record")
        require(isinstance(record, dict), "record is not an object")
        seen: set[str] = set()

        def pack(ref: OriginalRef) -> dict[str, Any]:
            reference(ref.record())
            require(
                self.originals.get(ref.member) == ref and ref.member.startswith(f"originals/{domain}/"),
                "foreign original reference",
            )
            seen.add(ref.member)
            return {"$original": ref.record()}

        packed = transform(record, pack, packing=True)
        expected = self.domain_originals[domain]
        require(seen == expected, "unreferenced original")
        self.records[domain] = self._json(f"records/{domain}.json", packed)

    def finish(self, common: dict[str, Any]) -> None:
        self._active()
        require(set(self.records) == set(self.domains), "missing domain records")
        require(isinstance(common, dict), "common record is not an object")

        def reject(_: OriginalRef) -> None:
            raise BundleError("common record cannot own domain originals")

        packed = transform(common, reject, packing=True)
        common_ref = self._json("common.json", packed)
        self._json(
            "index.json",
            {
                "format": FORMAT,
                "binding": self.binding,
                "domains": list(self.domains),
                "records": {key: value.record() for key, value in self.records.items()},
                "originals": {key: value.record() for key, value in self.originals.items()},
                "common": common_ref.record(),
            },
        )
        self.finished = True


class BundleReader:
    def __init__(
        self,
        path: str | Path,
        *,
        expected_binding: dict[str, Any],
        expected_domains: Any,
        expected_sha256: str,
        expected_bytes: int,
    ) -> None:
        self.path = Path(path)
        self.expected_binding = canonical(expected_binding)
        require(isinstance(expected_binding, dict) and bool(expected_binding), "missing expected binding")
        self.domains = domains_tuple(expected_domains)
        require(type(expected_bytes) is int and expected_bytes >= 0, "expected wire extent")
        require(re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is not None, "expected wire digest")
        self.expected_bytes = expected_bytes
        self.expected_sha256 = expected_sha256
        self.stream: BinaryIO | None = None
        self.archive: zipfile.ZipFile | None = None

    def __enter__(self) -> BundleReader:
        try:
            descriptor = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
            self.stream = os.fdopen(descriptor, "rb")
            self.initial_stat = self._stat(os.fstat(self.stream.fileno()))
            self._wire()
            self.archive = zipfile.ZipFile(self.stream, "r")
            self._admit()
            return self
        except (zipfile.BadZipFile, zlib.error, EOFError) as error:
            self.__exit__()
            raise BundleError("invalid or incomplete ZIP") from error
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *_: Any) -> None:
        if self.archive is not None:
            self.archive.close()
            self.archive = None
        if self.stream is not None:
            self.stream.close()
            self.stream = None

    @staticmethod
    def _stat(value: os.stat_result) -> tuple[int, ...]:
        require(stat.S_ISREG(value.st_mode), "bundle is not a regular file")
        return (value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_mtime_ns, value.st_ctime_ns)

    def _custody(self) -> None:
        require(self.stream is not None, "reader is closed")
        assert self.stream is not None
        require(self._stat(os.fstat(self.stream.fileno())) == self.initial_stat, "bundle changed")
        require(self._stat(os.stat(self.path, follow_symlinks=False)) == self.initial_stat, "bundle rebound")

    def _wire(self) -> None:
        self._custody()
        assert self.stream is not None
        self.stream.seek(0)
        checksum = hashlib.sha256()
        total = 0
        while block := self.stream.read(CHUNK):
            total += len(block)
            checksum.update(block)
        require(total == self.expected_bytes and checksum.hexdigest() == self.expected_sha256, "wire mismatch")
        self._custody()
        self.stream.seek(0)

    def _json(self, ref: OriginalRef) -> Any:
        return decode(b"".join(self._chunks(ref, CHUNK)))

    def _chunks(self, ref: OriginalRef, chunk_bytes: int) -> Iterator[bytes]:
        self._custody()
        require(self.archive is not None, "reader is closed")
        require(type(chunk_bytes) is int and chunk_bytes > 0, "invalid chunk size")
        assert self.archive is not None
        checksum = hashlib.sha256()
        total = 0
        try:
            require(self.archive.getinfo(ref.member).file_size == ref.bytes, "member extent mismatch")
            with self.archive.open(ref.member, "r") as source:
                while block := source.read(chunk_bytes):
                    total += len(block)
                    checksum.update(block)
                    yield block
        except (zipfile.BadZipFile, zlib.error, EOFError) as error:
            raise BundleError("invalid or incomplete ZIP member") from error
        finally:
            # A consumer may stop early or raise before the complete digest
            # comparison. Initial admission already checked all raw bytes;
            # even an early close must still observe a lost file lifetime.
            self._custody()
        require(total == ref.bytes and checksum.hexdigest() == ref.sha256, "member mismatch")
        self._custody()

    def _admit(self) -> None:
        assert self.archive is not None
        infos = self.archive.infolist()
        names = [info.filename for info in infos]
        require(len(set(names)) == len(names), "duplicate ZIP member")
        require(
            all(
                not info.is_dir() and not (info.flag_bits & 1)
                and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                for info in infos
            ),
            "unsupported ZIP member",
        )
        require("index.json" in names, "missing final index")
        index = decode(self.archive.read("index.json"))
        require(
            isinstance(index, dict)
            and set(index) == {"format", "binding", "domains", "records", "originals", "common"}
            and index["format"] == FORMAT,
            "index shape",
        )
        require(canonical(index["binding"]) == self.expected_binding, "foreign binding")
        require(isinstance(index["domains"], list), "domain inventory is not a list")
        require(domains_tuple(index["domains"]) == self.domains, "foreign domain inventory")
        require(isinstance(index["records"], dict) and set(index["records"]) == set(self.domains), "record inventory")
        require(isinstance(index["originals"], dict), "original inventory")
        self.records = {key: reference(value) for key, value in index["records"].items()}
        self.originals = {key: reference(value) for key, value in index["originals"].items()}
        self.domain_originals = {domain: set() for domain in self.domains}
        self.common_ref = reference(index["common"])
        require(self.common_ref.member == "common.json", "common member")
        for domain, ref in self.records.items():
            require(ref.member == f"records/{domain}.json", "record member")
        for name, ref in self.originals.items():
            require(name == ref.member, "original key mismatch")
            matched = re.fullmatch(r"originals/([a-z][a-z0-9-]*)/[0-9]+", name)
            require(
                matched is not None and matched[1] in self.domain_originals,
                "original member name",
            )
            assert matched is not None
            self.domain_originals[matched[1]].add(name)
        expected = {"index.json", "common.json"} | {r.member for r in self.records.values()} | set(self.originals)
        require(set(names) == expected, "ZIP member inventory mismatch")
        for ref in self.originals.values():
            for _ in self._chunks(ref, CHUNK):
                pass
        for domain in self.domains:
            self.record(domain)
        self.common()
        self._custody()

    def record(self, domain: str) -> dict[str, Any]:
        require(domain in self.domain_originals, "unknown domain")
        packed = self._json(self.records[domain])
        require(isinstance(packed, dict), "record is not an object")
        seen: set[str] = set()

        def unpack(ref: OriginalRef) -> OriginalRef:
            require(
                self.originals.get(ref.member) == ref and ref.member.startswith(f"originals/{domain}/"),
                "foreign original reference",
            )
            seen.add(ref.member)
            return ref

        result = transform(packed, unpack, packing=False)
        expected = self.domain_originals[domain]
        require(seen == expected, "unreferenced original")
        return result

    def common(self) -> dict[str, Any]:
        value = self._json(self.common_ref)
        require(isinstance(value, dict), "common record is not an object")

        def reject(_: OriginalRef) -> None:
            raise BundleError("common record contains domain original")

        return transform(value, reject, packing=False)

    def chunks(self, ref: OriginalRef, chunk_bytes: int = CHUNK) -> Iterator[bytes]:
        require(isinstance(ref, OriginalRef) and self.originals.get(ref.member) == ref, "foreign original")
        reference(ref.record())
        yield from self._chunks(ref, chunk_bytes)

    def read_text(self, ref: OriginalRef) -> str:
        """Explicit legacy adapter: allocates one complete original, never a full bundle."""
        return b"".join(self.chunks(ref)).decode("utf-8", errors="surrogatepass")

    def verify_with(
        self,
        *,
        producer_returncode: int,
        readers: Mapping[str, Callable[[dict[str, Any], BundleReader], None]],
        common_reader: Callable[[dict[str, Any], BundleReader], None],
    ) -> dict[str, bool]:
        require(type(producer_returncode) is int and producer_returncode == 0, "producer did not succeed")
        require(set(readers) == set(self.domains), "independent reader inventory")
        require(callable(common_reader), "independent common reader missing")
        for domain in self.domains:
            require(readers[domain](self.record(domain), self) is None, "independent reader rejected")
        require(common_reader(self.common(), self) is None, "independent common reader rejected")
        self._wire()
        return {"reference_verified": True, "native_qualified": False}
