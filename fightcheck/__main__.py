"""FightCheck command line."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .engine import play
from .html import page
from .scan import check, discover
from .verify import verify


def report(fighters):
    return {"format": "fightcheck-scan/1", "version": __version__,
            "summary": dict(Counter(item["status"] for item in fighters)),
            "fighters": fighters}


def show(*fields):
    # Never emit terminal control sequences from a downloaded character or log.
    print(" ".join("".join(ch if ch.isprintable() else "?" for ch in str(value))
                   for value in fields))


def display(data):
    for item in data["fighters"]:
        show(f"{item['status'].upper():4}  {item.get('displayname', item['folder'])}  "
              f"{item.get('buildSha256', '')[:12]}")
        for problem in item["errors"] + item["warnings"]:
            show(f"      {problem}")
        run = item["runtime"]
        show("      First opponent: stock Kung Fu Man · CPU 8 vs 8 · single round:", run["status"])
        show("      Controlled throw and ten-round benchmark require separate tests.")
        if run["status"] != "untested":
            show("      IKEMEN GO:", run["status"], run.get("finish", ""),
                  run.get("winner") or "", run.get("reason", ""))
            for warning in run.get("warnings", {}):
                show("     ", warning)
    show("Static checks:", data["summary"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fightcheck", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    subs = parser.add_subparsers(required=True, dest="command")
    scan = subs.add_parser("scan", help="check an extracted fighter or roster")
    scan.add_argument("path", type=Path)
    output = scan.add_mutually_exclusive_group()
    output.add_argument("--html", action="store_true", help="write a standalone HTML report to stdout")
    output.add_argument("--json", action="store_true", help="write JSON to stdout")
    scan.add_argument("--strict", action="store_true", help="fail on warnings too")
    scan.add_argument("--trusted-game", type=Path, metavar="DIR",
                      help="run one level-8 round against stock Kung Fu Man in a trusted Linux game copy")
    browser = subs.add_parser("browser", help="build a standalone HTML scanner without fighter data")
    browser.add_argument("-o", "--output", type=Path, required=True, help="new HTML file to create")
    view = subs.add_parser("inspect", help="open the visual inspector or export a structured review")
    view.add_argument("path", nargs="?", type=Path, help="fighter or roster (opens a folder picker if omitted)")
    view.add_argument("--before", type=Path, help="earlier fighter or roster for side-by-side review")
    view.add_argument("--json", action="store_true", help="export metadata and repair suggestions without art")
    view.add_argument("-o", "--output", type=Path, help="write a new file instead of opening the browser")
    cert = subs.add_parser("verify", help="verify an optional signed kit against a pinned key")
    cert.add_argument("path", type=Path)
    cert.add_argument("--kit", type=Path, required=True)
    cert.add_argument("--issuer-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "browser":
            from .inspect import render
            html = render()
            with args.output.open("x", encoding="utf-8") as target:
                target.write(html)
            return 0
        if args.command == "inspect":
            from .inspect import run
            return run(args)
        if args.command == "verify":
            print(json.dumps(verify(args.path, args.kit, args.issuer_sha256), indent=2))
            return 0
        fighters = []
        failed = False
        for folder in discover(args.path):
            item = check(folder)
            fighters.append(item)
            failed |= bool(item["errors"]) or (args.strict and bool(item["warnings"]))
            if args.trusted_game and not item["errors"]:
                try:
                    run = play(folder, args.trusted_game, item["buildSha256"])
                except (OSError, ValueError) as exc:
                    run = dict(status="inconclusive", reason=str(exc))
                if run["status"] == "completed" and run["players"][0] != item["name"]:
                    run.update(status="inconclusive", reason="Challenger name differs from DEF")
                item["runtime"] = run
                item["validation"]["smoke"] = run["status"]
                failed |= run["status"] != "completed" or (args.strict and bool(run.get("warnings")))
        data = report(fighters)
        if args.html:
            sys.stdout.buffer.write(page(data).encode("utf-8"))
        elif args.json:
            print(json.dumps(data, indent=2))
        else:
            display(data)
        return int(failed)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"fightcheck: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
