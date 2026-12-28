"""Read sprite directories without executing a fighter or decoding pixel streams."""

import struct
from collections import Counter

MAX_ENTRIES = 500_000


def _read(stream, offset, size):
    stream.seek(offset)
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("Truncated SFF directory")
    return data


def _legacy(stream, header, size):
    count, offset, subheader = struct.unpack_from("<III", header, 20)
    if not (0 < count <= MAX_ENTRIES and offset >= 512 and subheader == 32
            and offset + count * 32 <= size):
        raise ValueError("Invalid or oversized SFF v1 directory")
    for n in range(count):
        data = _read(stream, offset, 32)
        following, length, x, y, group, number, link, shared = struct.unpack_from("<IIhhHHHB", data)
        start = offset + 32
        end = start + length
        if end > size or (length and length < 128):
            raise ValueError(f"SFF v1 sprite {n} has invalid data length")
        if not length and link >= n:
            raise ValueError(f"SFF v1 sprite {n} has invalid back reference {link}")
        # Only earlier sprites can be linked. Next pointers must advance past
        # the whole block, including any palette. Some writers end at EOF.
        if following and (following < end or following > size):
            raise ValueError(f"SFF v1 sprite {n} has invalid next offset")
        if n + 1 < count and (not following or following + 32 > size):
            raise ValueError(f"SFF v1 directory ends early at sprite {n}")
        yield (group, number), (x, y, start, length, link, shared)
        offset = following


def read_directory(path, visual=None):
    """Return (version, key counts). Keep offsets for the optional inspector."""
    with path.open('rb') as stream:
        header = stream.read(68)
        if len(header) != 68 or header[:12] != b"ElecbyteSpr\0":
            raise ValueError(f"{path.name}: invalid SFF header")
        version = header[15]
        size = path.stat().st_size
        if version == 1:
            keys, rows = Counter(), []
            for key, record in _legacy(stream, header, size):
                keys[key] += 1
                if visual is not None:
                    rows.append(key + record)
            if visual is not None:
                visual["legacy"] = rows
            return version, keys
        if version != 2:
            raise ValueError(f"{path.name}: unknown SFF version")
        offset, count = struct.unpack_from("<II", header, 36)
        if not 0 < count <= MAX_ENTRIES or offset < 68 or offset + count * 28 > size:
            raise ValueError(f"{path.name}: invalid or oversized SFF v2 directory")
        rows = _read(stream, offset, count * 28)
        return version, Counter(struct.iter_unpack("<HH24x", rows))
