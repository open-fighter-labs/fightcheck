"""Build identity independent of timestamps and the parent path."""

import hashlib
import json


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(folder):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Expected a real directory")
    files = {}

    def walk(directory):
        for p in sorted(directory.iterdir()):
            if p.is_symlink():
                raise ValueError(f"Symlink refused: {p.name}")
            if p.is_dir():
                walk(p)
            elif p.is_file():
                files[p.relative_to(folder).as_posix()] = sha(p)
            else:
                raise ValueError(f"Special file refused: {p.name}")

    walk(folder)
    return files


def fingerprint(files):
    data = json.dumps(files, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()
