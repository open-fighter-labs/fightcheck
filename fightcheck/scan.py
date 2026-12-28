"""Static checks. Never invoke the game or interpret fighter scripts."""

import re
import struct
from collections import Counter
from pathlib import PurePosixPath

from .files import fingerprint, inventory

# Elecbyte's required get-hit sprites, including variants with different axes.
REQUIRED = {(g + variant, index * 10)
            for g, count in [(5000, 3), (5010, 3), (5020, 3), (5030, 6),
                             (5040, 3), (5060, 2), (5070, 3)]
            for index in range(count)
            for variant in range(1 if g == 5020 else 3)}
THROW = {(5000, 0), (5010, 0), (5010, 10), (5061, 0), (5071, 0),
         (5071, 10), (5071, 20), (5031, 0), (5011, 0), (5030, 40), (5030, 30)}
MANDATORY = ("cmd", "cns", "sprite", "anim")


def lines(path):
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError(f"{path.name} exceeds the 32 MiB text limit")
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    for n, line in enumerate(text.splitlines(), 1):
        line = line.partition(";")[0].strip()
        if line:
            yield n, line


def definition(folder):
    defs = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".def" and p.is_file())
    primary = [p for p in defs if p.stem.casefold() == folder.name.casefold()]
    if len(primary) == 1:
        return primary[0]
    choices = [p for p in defs if any(s.lower() == "[files]" for _, s in lines(p))]
    if len(choices) != 1:
        raise ValueError("Expected folder.def or one unambiguous fighter DEF with [Files]")
    return choices[0]


def sprite_ids(path):
    with path.open("rb") as f:
        header = f.read(68)
        if len(header) != 68 or header[:12] != b"ElecbyteSpr\0":
            raise ValueError(f"{path.name}: invalid SFF header")
        if header[15] == 1:
            return None
        if header[15] != 2:
            raise ValueError(f"{path.name}: unknown SFF version")
        offset, count = struct.unpack_from("<II", header, 36)
        if not 0 < count <= 500000 or offset < 68 or offset + count * 28 > path.stat().st_size:
            raise ValueError(f"{path.name}: invalid or oversized SFF v2 directory")
        f.seek(offset)
        rows = f.read(count * 28)
        if len(rows) != count * 28:
            raise ValueError(f"{path.name}: truncated SFF directory")
        return Counter(struct.iter_unpack("<HH24x", rows))


def keys(pairs):
    return [f"{a},{b}" for a, b in sorted(pairs)]


def check(folder):
    info = dict(folder=folder.name, errors=[], warnings=[], runtime={"status": "untested"})
    errors, warnings = info["errors"], info["warnings"]
    try:
        files = inventory(folder)
        info.update(files=files, buildSha256=fingerprint(files))
        manifest = definition(folder)
        info["definition"] = manifest.name
        section, entries = "", {}
        for n, line in lines(manifest):
            if line.startswith("["):
                section = line.strip("[] ").lower()
                continue
            key, sep, value = line.partition("=")
            key, value = key.strip().lower(), value.strip().strip('"')
            if not sep or not value:
                continue
            if section == "info":
                if key in ("name", "displayname"):
                    info[key] = value
                if key == "localcoord" and not re.fullmatch(r"\d+\s*,\s*\d+", value):
                    errors.append(f"{manifest.name}:{n} expected localcoord = width,height")
            if section == "files" and re.fullmatch(r"cmd|cns|st\d*|stcommon|sprite|anim|sound|pal\d+", key):
                if key in entries:
                    warnings.append(f"{manifest.name}:{n} repeated {key}, using last entry")
                entries[key] = (n, value)
        if not info.get("name"):
            errors.append(f"{manifest.name}: missing [Info] name")
        for key in MANDATORY:
            if key not in entries:
                errors.append(f"{manifest.name}: missing [Files] {key}")
        resolved = {}
        for key, (n, raw) in entries.items():
            rel = PurePosixPath(raw.replace("\\", "/"))
            ref = rel.as_posix()
            where = f"{manifest.name}:{n} {key}"
            if rel.is_absolute() or ".." in rel.parts or ":" in raw:
                errors.append(f"{where} points outside the package or uses a drive path")
                continue
            if ref not in files:
                matches = [f for f in files if f.casefold() == ref.casefold()]
                if len(matches) == 1:
                    ref = matches[0]
                    warnings.append(f"{where} match filename case to {ref}")
                elif key == "stcommon" and ref.lower() == "common1.cns":
                    info["engineProvided"] = ref
                    continue
                else:
                    errors.append(f"{where} missing or ambiguous file {ref}")
                    continue
            if not (folder / ref).stat().st_size:
                errors.append(f"{where} empty file {ref}")
                continue
            resolved[key] = folder / ref
        for path in sorted({v for k, v in resolved.items() if k in ("cmd", "cns") or k.startswith("st")}):
            warnings.extend(portability(path))
        ids = None
        if "sprite" in resolved:
            ids = sprite_ids(resolved["sprite"])
            if ids is None:
                warnings.append("SFF v1 directory not checked. Sprite coverage unknown")
            else:
                missing = REQUIRED - ids.keys()
                info["sprites"] = dict(total=len(ids), required=len(REQUIRED) - len(missing),
                                       throw=len(THROW & ids.keys()), missing=keys(missing))
                if max(ids.values()) > 1:
                    warnings.append("Duplicate sprite keys in SFF. Review sprite order")
                if missing:
                    warnings.append(f"Missing {len(missing)}/63 reaction sprites. Check throw poses and axes")
                if not {(9000, 0), (9000, 1)} <= ids.keys():
                    warnings.append("Check select and versus portraits 9000,0 and 9000,1")
        if "anim" in resolved:
            air = resolved["anim"]
            actions, refs = set(), {}
            for n, line in lines(air):
                action = re.fullmatch(r"\[\s*begin\s+action\s+(-?\d+)\s*\]", line, re.I)
                frame = re.match(r"(\d+)\s*,\s*(\d+)\s*,", line)
                if action:
                    number = int(action[1])
                    if number in actions:
                        warnings.append(f"{air.name}:{n} duplicate action {number}")
                    actions.add(number)
                elif frame:
                    refs.setdefault((int(frame[1]), int(frame[2])), n)
            info.update(actions=len(actions), referencedSprites=len(refs))
            if 0 not in actions:
                errors.append(f"{air.name}: missing standing action 0")
            if ids is not None:
                absent = refs.keys() - ids.keys()
                info["missingReferences"] = keys(absent)
                if absent:
                    g, i = min(absent, key=refs.get)
                    errors.append(f"{air.name}:{refs[g,i]} missing sprite {g},{i} ({len(absent)} unresolved)")
    except (OSError, ValueError, RecursionError) as exc:
        errors.append(str(exc))
    info["status"] = "fail" if errors else "warn" if warnings else "pass"
    return info


def discover(path):
    if path.is_symlink() or not path.is_dir():
        raise ValueError("Supply an extracted fighter or roster directory")
    children = sorted(path.iterdir())
    if any(p.suffix.lower() == ".def" for p in children):
        return [path]
    folders = [p for p in children if p.is_symlink() or p.is_dir()]
    if not folders:
        raise ValueError("No fighter folders found")
    return folders


def portability(path):
    """Targeted review hints from the Arin 1.1 beta 1 load test."""
    victory = None
    for n, line in lines(path):
        if re.match(r"\[\s*statedef\b", line, re.I):
            if victory:
                yield f"{path.name}:{victory} state 180 has no controllers. Review for MUGEN 1.1"
            victory = n if re.fullmatch(r"\[\s*statedef\s+180\s*\]", line, re.I) else None
        if re.match(r"\[\s*state\b", line, re.I):
            victory = None
        if re.search(r"\bP2Dist\s+X\s*=\s*\[[^]]+]\s*&&", line, re.I):
            yield f"{path.name}:{n} test P2Dist range in MUGEN 1.1. Consider explicit bounds"
    if victory:
        yield f"{path.name}:{victory} state 180 has no controllers. Review for MUGEN 1.1"
