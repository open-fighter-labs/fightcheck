"""Build the release scanner with the reviewed, silent comparison embedded."""

import argparse
import hashlib
from pathlib import Path

from fightcheck.inspect import render

CLIP_SHA256 = "ea858dc4d93320aa891612b151948aeaa9ae53d04ebe753660c3baf03abbb0ab"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    args = parser.parse_args()
    clip = args.clip.read_bytes()
    if hashlib.sha256(clip).hexdigest() != CLIP_SHA256:
        parser.error("Unexpected comparison video")
    target = Path("public/index.html")
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(render(comparison=clip).encode())


if __name__ == "__main__":
    main()
