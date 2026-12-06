"""Explicit, file-backed access to complete UTF-8 trace originals.

This is a handoff prototype, not a replacement Fishhat verifier.  It provides
access operations for a future verifier migration; it never masquerades as a
``str``.  Construction verifies the complete byte count, digest and UTF-8 text.
The open file and its pathname are pinned for this object's lifetime.  Complete
passes recheck the digest; short prefix/range queries rely on that initial
verification and check file metadata before and after their reads.  Call
``verify()`` for a fresh complete check.

Reading is bounded by a chunk, the largest actual line, and the requested
prefix/suffix/search text.  There is no limit on total trace bytes or line
length.  Repeated queries make repeated passes: a production integration should
retain the existing parsed event indexes instead of using this as a query loop.
"""

from __future__ import annotations

import codecs
import hashlib
import os
import re
import stat
from collections import deque
from collections.abc import Iterator
from pathlib import Path


class TraceSourceError(ValueError):
    """An original is unavailable, invalid, changed, or no longer open."""


_LINE_BREAK = re.compile(r"[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")


def _identity(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _append_suffix(
    pieces: deque[tuple[str, int]], size: int, text: str, limit: int, start: int = 0
) -> int:
    """Retain a suffix without repeatedly copying an ever-growing prefix."""
    text_size = len(text) - start
    if not text_size:
        return size
    if text_size >= limit:
        pieces.clear()
        pieces.append((text, len(text) - limit))
        return limit
    pieces.append((text, start))
    size += text_size
    while size > limit:
        first, offset = pieces.popleft()
        available = len(first) - offset
        excess = size - limit
        if available <= excess:
            size -= available
        else:
            pieces.appendleft((first, offset + excess))
            size -= excess
    return size


class TraceSource:
    """A verified original with explicit streaming text access.

    The caller owns the surrounding evidence directory and its cleanup.  This
    class does not establish actor identity, writer exclusion, native authority,
    or a trusted path outside that directory.
    """

    def __init__(
        self,
        path: str | os.PathLike[str],
        *,
        expected_bytes: int,
        expected_sha256: str,
        chunk_bytes: int = 65536,
    ) -> None:
        if type(expected_bytes) is not int or expected_bytes < 0:
            raise TraceSourceError("invalid original byte count")
        if (
            not isinstance(expected_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None
        ):
            raise TraceSourceError("invalid original digest")
        if type(chunk_bytes) is not int or chunk_bytes < 1:
            raise TraceSourceError("invalid read chunk size")
        self.path = Path(path).absolute()
        self._bytes = expected_bytes
        self._sha256 = expected_sha256
        self._chunk_bytes = chunk_bytes
        self._descriptor: int | None = None
        try:
            descriptor = os.open(
                self.path,
                os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
            )
            self._descriptor = descriptor
            observed = os.fstat(descriptor)
            if not stat.S_ISREG(observed.st_mode):
                raise TraceSourceError("original is not a regular file")
            self._identity = _identity(observed)
            self.verify()
        except OSError as error:
            self.close()
            raise TraceSourceError("original cannot be opened or read") from error
        except BaseException:
            self.close()
            raise

    @property
    def byte_count(self) -> int:
        return self._bytes

    @property
    def sha256(self) -> str:
        return self._sha256

    def __enter__(self) -> TraceSource:
        self._check_state()
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        if self._descriptor is not None:
            os.close(self._descriptor)
            self._descriptor = None

    def _check_state(self) -> int:
        descriptor = self._descriptor
        if descriptor is None:
            raise TraceSourceError("original is closed")
        try:
            opened = os.fstat(descriptor)
            named = self.path.lstat()
        except OSError as error:
            raise TraceSourceError("original is unavailable") from error
        if (
            _identity(opened) != self._identity
            or _identity(named) != self._identity
            or opened.st_size != self._bytes
        ):
            raise TraceSourceError("original changed")
        return descriptor

    def _chunks(self) -> Iterator[bytes]:
        descriptor = self._check_state()
        offset = 0
        digest = hashlib.sha256()
        try:
            while True:
                try:
                    chunk = os.pread(descriptor, self._chunk_bytes, offset)
                except OSError as error:
                    raise TraceSourceError("original read failed") from error
                if not chunk:
                    break
                offset += len(chunk)
                digest.update(chunk)
                yield chunk
            if offset != self._bytes or digest.hexdigest() != self._sha256:
                raise TraceSourceError("original byte count or digest mismatch")
        finally:
            self._check_state()

    def _text_chunks(self) -> Iterator[str]:
        decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
        chunks = self._chunks()
        try:
            try:
                for chunk in chunks:
                    text = decoder.decode(chunk)
                    if text:
                        yield text
                final = decoder.decode(b"", final=True)
                if final:
                    yield final
            except UnicodeDecodeError as error:
                raise TraceSourceError("original is not complete UTF-8") from error
        finally:
            chunks.close()

    def verify(self) -> None:
        """Freshly check all bytes, the digest, UTF-8, and the pinned identity."""
        for _ in self._text_chunks():
            pass

    def lines(self, *, keepends: bool = False) -> Iterator[str]:
        """Yield exactly the lines of decoded_text.splitlines(keepends).

        All Python line separators, CRLF across chunk boundaries, a final
        incomplete line, and the empty-file case are preserved.  A giant line
        is yielded whole; it is never silently truncated to a read buffer.
        """
        pieces: list[str] = []
        pending_cr = False
        chunks = self._text_chunks()
        try:
            for text in chunks:
                start = 0
                if pending_cr:
                    start = 1 if text.startswith("\n") else 0
                    ending = "\r\n" if start else "\r"
                    yield "".join(pieces) + (ending if keepends else "")
                    pieces.clear()
                    pending_cr = False
                for boundary in _LINE_BREAK.finditer(text, start):
                    index = boundary.start()
                    if index < start:  # The LF of a CRLF pair was consumed.
                        continue
                    if index > start:
                        pieces.append(text[start:index])
                    if text[index] == "\r" and index + 1 == len(text):
                        pending_cr = True
                        start = len(text)
                        break
                    stop = index + 1
                    if text[index] == "\r" and text[stop : stop + 1] == "\n":
                        stop += 1
                    yield "".join(pieces) + (text[index:stop] if keepends else "")
                    pieces.clear()
                    start = stop
                if start < len(text):
                    pieces.append(text[start:])
            if pending_cr:
                yield "".join(pieces) + ("\r" if keepends else "")
            elif pieces:
                yield "".join(pieces)
        finally:
            chunks.close()

    def line_range(
        self, start: int = 0, stop: int | None = None, *, keepends: bool = False
    ) -> Iterator[str]:
        """Yield a nonnegative half-open line range without retaining its prefix."""
        if type(start) is not int or start < 0:
            raise TraceSourceError("invalid line range")
        if stop is not None and (type(stop) is not int or stop < 0):
            raise TraceSourceError("invalid line range")
        self._check_state()
        if stop is not None and stop <= start:
            return
        rows = self.lines(keepends=keepends)
        try:
            for index, line in enumerate(rows):
                if index >= start:
                    yield line
                if stop is not None and index + 1 >= stop:
                    break
        finally:
            rows.close()

    def head(self, characters: int) -> str:
        """Return at most this many initial Unicode characters."""
        if type(characters) is not int or characters < 0:
            raise TraceSourceError("invalid prefix extent")
        self._check_state()
        if not characters:
            return ""
        pieces = []
        remaining = characters
        chunks = self._text_chunks()
        try:
            for text in chunks:
                pieces.append(text[:remaining])
                remaining -= min(remaining, len(text))
                if not remaining:
                    break
        finally:
            chunks.close()
        return "".join(pieces)

    def tail(self, characters: int, *, strip: bool = False) -> str:
        """Return a suffix, optionally matching decoded_text.rstrip() first."""
        if type(characters) is not int or characters < 0:
            raise TraceSourceError("invalid suffix extent")
        self._check_state()
        if not characters:
            return ""
        tail: deque[tuple[str, int]] = deque()
        pending: deque[tuple[str, int]] = deque()
        tail_size = pending_size = 0
        for text in self._text_chunks():
            if not strip:
                tail_size = _append_suffix(tail, tail_size, text, characters)
                continue
            trimmed = text.rstrip()
            if trimmed:
                for piece, offset in pending:
                    tail_size = _append_suffix(tail, tail_size, piece, characters, offset)
                pending.clear()
                tail_size = _append_suffix(tail, tail_size, trimmed, characters)
                pending_size = _append_suffix(pending, 0, text, characters, len(trimmed))
            else:
                pending_size = _append_suffix(pending, pending_size, text, characters)
        return "".join(piece[offset:] for piece, offset in tail)

    @staticmethod
    def _patterns(value: str | tuple[str, ...]) -> tuple[str, ...]:
        values = value if isinstance(value, tuple) else (value,)
        if not all(isinstance(item, str) for item in values):
            raise TypeError("trace text patterns must be strings")
        return values

    def startswith(self, prefix: str | tuple[str, ...]) -> bool:
        prefixes = self._patterns(prefix)
        return self.head(max(map(len, prefixes), default=0)).startswith(prefixes)

    def endswith(self, suffix: str | tuple[str, ...], *, strip: bool = False) -> bool:
        suffixes = self._patterns(suffix)
        return self.tail(max(map(len, suffixes), default=0), strip=strip).endswith(suffixes)

    def contains(self, value: str) -> bool:
        if not isinstance(value, str):
            raise TypeError("trace search text must be a string")
        self._check_state()
        if not value:
            return True
        # KMP keeps work linear even when the search text is much larger than
        # a read chunk and has long repeated prefixes.  A concatenated overlap
        # buffer would repeatedly copy that prefix on every chunk.
        fallback = [0] * len(value)
        matched = 0
        for index in range(1, len(value)):
            character = value[index]
            while matched and value[matched] != character:
                matched = fallback[matched - 1]
            if value[matched] == character:
                matched += 1
            fallback[index] = matched
        matched = 0
        chunks = self._text_chunks()
        try:
            for text in chunks:
                for character in text:
                    while matched and value[matched] != character:
                        matched = fallback[matched - 1]
                    if value[matched] == character:
                        matched += 1
                    if matched == len(value):
                        return True
            return False
        finally:
            chunks.close()
