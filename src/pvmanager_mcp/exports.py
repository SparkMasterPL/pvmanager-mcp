"""Collect file identities at startup. No application data is deserialized."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
import os
import re
import stat

MAX_BYTES = 256 * 1024 * 1024
MAX_FILES = 32


@dataclass(frozen=True)
class Export:
    size_bytes: int
    sha256: str
    exch_marker: bool

    def summary(self):
        return asdict(self)


def _identity(st):
    key = st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns
    # Windows 3.12 can report different creation times via lstat and fstat.
    return key if os.name == "nt" else (*key, st.st_ctime_ns)


def inspect_export(path: Path) -> Export:
    if path.suffix.lower() != ".sav" or str(path).startswith(("\\", "//")):
        raise ValueError("Expected a local .sav file.")
    if os.name == "nt" and (":" in str(path)[2:] or path.drive.startswith("\\")):
        raise ValueError("Unsupported Windows path.")
    path = path.absolute()
    for part in reversed([path, *path.parents]):
        attrs = part.lstat()
        if stat.S_ISLNK(attrs.st_mode) or getattr(attrs, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Links and reparse points are unsupported.")
    if not stat.S_ISREG(attrs.st_mode) or not 36 <= attrs.st_size <= MAX_BYTES:
        raise ValueError("Unsupported file or size.")
    digest = sha256()
    with path.open("rb") as stream:
        if _identity(os.fstat(stream.fileno())) != _identity(attrs):
            raise ValueError("File was replaced.")
        header = stream.read(36)
        digest.update(header)
        count = len(header)
        while chunk := stream.read(1024 * 1024):
            count += len(chunk)
            if count > attrs.st_size:
                raise ValueError("File grew during read.")
            digest.update(chunk)
        if count != attrs.st_size or _identity(os.fstat(stream.fileno())) != _identity(attrs):
            raise ValueError("File changed during read.")
    if _identity(path.lstat()) != _identity(attrs):
        raise ValueError("File was replaced.")
    return Export(count, digest.hexdigest(), header[32:36] == b"EXCH")


def load_exports(pairs):
    if len(pairs) > MAX_FILES:
        raise ValueError("Too many exports.")
    result = {}
    for pair in pairs:
        alias, sep, path = pair.partition("=")
        if not sep or alias in result or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", alias):
            raise ValueError("Invalid or duplicate alias.")
        result[alias] = inspect_export(Path(path))
    return result


def compare(before: Export, after: Export):
    return {
        "same_sha256": before.sha256 == after.sha256,
        "size_delta_bytes": after.size_bytes - before.size_bytes,
        "before_exch_marker": before.exch_marker,
        "after_exch_marker": after.exch_marker,
    }


def inventory(exports):
    by_digest = {}
    missing = []
    for alias, item in exports.items():
        by_digest.setdefault(item.sha256, []).append(alias)
        if not item.exch_marker:
            missing.append(alias)
    return {
        "aliases": list(exports),
        "distinct_hashes": len(by_digest),
        "duplicate_groups": [group for group in by_digest.values() if len(group) > 1],
        "without_exch_marker": missing,
    }
