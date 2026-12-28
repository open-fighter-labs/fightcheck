"""Build offline visual reviews or metadata-only reports from the same scan."""

import base64
import json
import tempfile
import webbrowser
from collections import Counter
from importlib.resources import files
from pathlib import Path

from . import __version__
from .scan import check, discover, keys, THROW

LIMIT = 192 * 1024 * 1024


def _encode(data):
    return base64.b64encode(data).decode("ascii")


def _visual_data(visual, item, remaining):
    sources = visual.pop("sources", {})
    visual["palettes"] = {}
    if "sprites" not in item:
        return 0
    sprite = sources["sprite"]
    size = sprite.stat().st_size
    if size > remaining:
        raise ValueError("Inspector exceeds 192 MiB of SFF data. Inspect a smaller selection.")
    visual["sff"] = _encode(sprite.read_bytes())
    for key, path in sources.items():
        if key.startswith("pal") and len(visual["palettes"]) < 32:
            if path.stat().st_size not in (768, 772):
                visual.setdefault("notes", []).append(f"{path.name} is not a 256-color ACT palette.")
                continue
            visual["palettes"][key] = dict(name=path.name, data=_encode(path.read_bytes()[:768]))
    return size


def advice(item):
    steps = []
    sprites = item.get("sprites", {})
    if not sprites:
        steps.append("Check the DEF and sprite archive before judging coverage.")
    if any("pal" in m and "missing" in m for m in item["errors"]):
        steps.append("Locate the original ACT palette or correct the palette path in the DEF.")
    if any("filename case" in m for m in item["warnings"]):
        steps.append("Match the capitalization of DEF paths to the actual filenames.")
    if item.get("missingFrames"):
        steps.append("Check the flagged AIR lines. Correct the key or restore the intended sprite in a copy.")
    if sprites.get("missingThrow"):
        steps.append("Check the missing throw poses and their axes. Test the lift, release and landing.")
    elif sprites.get("missing"):
        steps.append("Review the missing reaction poses and their axes.")
    if sprites.get("missingPortraits"):
        steps.append("Check the character-select and versus portraits.")
    if not steps:
        steps.append("Review recorded messages and inspect stance, alignment and transparency by eye.")
    return steps


def inspect(path, before=None, *, include_art=False):
    """Match by folder for a roster or explicitly pair two individual fighters."""
    folders = discover(path)
    old = discover(before) if before else []
    if old and len(old) == len(folders) == 1:
        pairs = {folders[0].name: old[0]}
    else:
        pairs = {f.name: f for f in old}
    if old and not any(f.name in pairs for f in folders):
        raise ValueError("No matching folder names for comparison")
    size = 0

    def review(folder):
        nonlocal size
        visual = {} if include_art else None
        item = check(folder, visual=visual)
        item["suggestions"] = advice(item)
        if include_art:
            size += _visual_data(visual, item, LIMIT - size)
            item["visual"] = visual
        return item

    fighters = []
    for folder in folders:
        row = review(folder)
        if folder.name in pairs:
            row["before"] = review(pairs[folder.name])
        fighters.append(row)
    return dict(format="fightcheck-inspector/1", version=__version__, mode="static",
                throwKeys=keys(THROW), summary=dict(Counter(f["status"] for f in fighters)),
                fighters=fighters)


def render(data):
    ui = files("fightcheck").joinpath("ui")

    def text(name):
        return ui.joinpath(name).read_text(encoding="utf8")

    css = text("style.css")
    licenses = []
    for font in ["anton", "manrope"]:
        css = css.replace("@" + font + "@", _encode(ui.joinpath(font + ".woff2").read_bytes()))
        licenses.append(text(font.capitalize() + "-OFL.txt"))
    # No fighter-controlled strings in markup or JS source. The script data
    # element is inert and cannot be closed by a name containing </script>.
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    template = text("index.html").replace("@styles@", css).replace("@decoder@", text("sprites.js"))
    template = template.replace("@app@", text("app.js")).replace("@version@", __version__)
    template = template.replace("@licenses@", "\n".join(licenses).replace("--", "—"))
    return template.replace("@payload@", payload)


def run(args):
    path = args.path
    if path is None:
        if args.json:
            raise ValueError("Supply a folder for JSON output")
        try:
            from tkinter import Tk, filedialog
        except ImportError as exc:
            raise ValueError("Install Tk or supply a folder on the command line") from exc
        try:
            root = Tk()
        except Exception as exc:
            raise ValueError("No desktop display. Supply a folder and -o review.html") from exc
        root.withdraw()
        try:
            chosen = filedialog.askdirectory(title="FightCheck • Choose a fighter or roster")
        finally:
            root.destroy()
        if not chosen:
            return 0
        path = Path(chosen)
    data = inspect(path, args.before, include_art=not args.json)
    output = json.dumps(data, indent=2) if args.json else render(data)
    if args.output:
        dest = args.output.resolve()
        for folder in [path, args.before]:
            if folder and dest.is_relative_to(folder.resolve()):
                raise ValueError("Save reviews outside the scanned folders")
        with args.output.open("x", encoding="utf-8") as f:
            f.write(output)
    elif args.json:
        print(output)
    else:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".html", prefix="fightcheck-",
                                         encoding="utf-8", delete=False) as f:
            f.write(output)
        print("Local review saved at", f.name)
        webbrowser.open(Path(f.name).as_uri())
    return int(bool(data["summary"].get("fail")))
