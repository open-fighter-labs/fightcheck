"""Opt-in IKEMEN GO smoke test on a trusted Linux installation."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import KFM
from .files import fingerprint, inventory, sha

STAGE = "stages/stage0.def"


def parse_result(text):
    def values(field):
        return re.findall(r'\["' + field + r'"\]\s*=>\s*([^\r\n]+)', text)

    if values("LastRound") != ["1"] or values("AILevel") != ["8", "8"]:
        raise ValueError("Expected a finished single round with two level 8 players")
    names = [v.strip('"') for v in values("Name")]
    life = [int(v) for v in values("Life")]
    wins = values("Win")
    if (len(names) != 2 or len(life) != 2 or names[1] != KFM
            or names[0].casefold() == KFM.casefold()):
        raise ValueError("Unrecognized player data or opponent")
    if wins in (["true", "false"], ["false", "true"]):
        winner = wins.index("true")
        if values("WinKO") == wins:
            finish = "KO"
        elif values("WinTime") == wins:
            finish = "time"
        else:
            raise ValueError("Missing KO or time result")
    elif wins == ["false", "false"] and values("DrawGame") == ["true", "true"]:
        winner, finish = None, "draw"
    else:
        raise ValueError("Inconsistent round result")
    return dict(players=names, life=life, winner=None if winner is None else names[winner],
                finish=finish, status="completed")


def play(folder, game, expected_build, timeout=180):
    """Always start fresh so a previous result cannot satisfy a failed run."""
    name = folder.name
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) or name.lower() == "kfm":
        raise ValueError("Use a simple challenger folder name other than kfm")
    if not (folder / (name + ".def")).is_file():
        raise ValueError("Runtime requires folder/folder.def with matching case")
    if not (game / "chars/kfm/kfm.def").is_file():
        raise ValueError("Missing stock Kung Fu Man at chars/kfm/kfm.def")
    with tempfile.TemporaryDirectory(prefix="fightcheck-") as tmp:
        dest = Path(tmp)
        for sub in ("data", "external", "font", "stages", "sound", "video", "lib", "chars/kfm"):
            if (game / sub).is_dir():
                shutil.copytree(game / sub, dest / sub)
        binary = "Ikemen_GO_Linux"
        shutil.copy2(game / binary, dest)
        config = game / "save/config.ini"
        if config.is_file():
            (dest / "save").mkdir()
            shutil.copy2(config, dest / "save/config.ini")
        opponent = fingerprint(inventory(dest / "chars/kfm"))
        challenger = dest / "chars" / name
        shutil.copytree(folder, challenger, symlinks=True)
        if fingerprint(inventory(challenger)) != expected_build:
            raise ValueError("Fighter changed after scan")
        args = [f"./{binary}", "-p1", name, "-p2", "kfm", "-p1.ai", "8", "-p2.ai", "8",
                "-rounds", "1", "-time", "99", "-s", STAGE, "-windowed", "-width", "640",
                "-height", "480", "-nojoy", "-nomusic", "-nosound", "-speed", "0",
                "-log", "result.txt"]
        metadata = dict(engineSha256=sha(dest / binary), opponentSha256=opponent,
                        stageSha256=sha(dest / STAGE), command=args,
                        configSha256=sha(dest / "save/config.ini") if config.is_file() else None)
        env = dict(os.environ, SDL_AUDIODRIVER="dummy")
        with (dest / "engine.log").open("w+b") as log:
            try:
                proc = subprocess.run(args, cwd=dest, env=env, timeout=timeout,
                                      stdout=log, stderr=subprocess.STDOUT)
                if proc.returncode or not (dest / "result.txt").is_file():
                    raise ValueError(f"Missing match result or engine exit {proc.returncode}")
                result = parse_result((dest / "result.txt").read_text(errors="replace"))
                log.seek(0)
                warnings = {}
                for line in log:
                    if line.startswith(b"WARNING:"):
                        message = line.decode(errors="replace").strip()[:500]
                        if len(warnings) < 100 or message in warnings:
                            warnings[message] = warnings.get(message, 0) + 1
                return dict(metadata, **result, logSha256=sha(dest / "result.txt"),
                            warnings=warnings)
            except (ValueError, subprocess.TimeoutExpired) as exc:
                log.seek(max(0, log.tell() - 1200))
                return dict(metadata, status="inconclusive", reason=str(exc),
                            logTail=log.read().decode(errors="replace"))
