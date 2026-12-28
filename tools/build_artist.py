"""Build a portable folder-picker launcher using only the standard library."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ENTRY = """from fightcheck.__main__ import main
import sys
sys.exit(main(["inspect", *sys.argv[1:]]))
"""


def build():
    target = ROOT / "dist" / "FightCheck-Artist.pyz"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as bundle:
        bundle.writestr("__main__.py", ENTRY)
        bundle.write(ROOT / "LICENSE", "LICENSE")
        for pattern in ("*.py", "ui/*.js", "ui/*.css", "ui/*.html", "ui/*.woff2", "ui/*.txt", "ui/*.jpg", "ui/*.json"):
            for path in sorted((ROOT / "fightcheck").glob(pattern)):
                bundle.write(path, path.relative_to(ROOT).as_posix())
    print(target)


if __name__ == "__main__":
    build()
