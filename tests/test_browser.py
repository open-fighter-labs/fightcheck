"""Compare browser reports against Python using only generated files."""

import base64
import contextlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from fightcheck.__main__ import main
from fightcheck.inspect import inspect, render
from fightcheck.scan import REQUIRED
from test_fightcheck import DEF, sff
from test_inspector import legacy


class BrowserPage(unittest.TestCase):
    def test_empty_public_build(self):
        with tempfile.TemporaryDirectory() as root:
            page = Path(root) / "index.html"
            args = ["browser", "-o", str(page)]
            self.assertEqual(main(args), 0)
            html = page.read_text(encoding="utf-8")
            self.assertIn('id="payload" type="application/json">null</script>', html)
            self.assertIn('worker-src blob:', html)
            self.assertIn('webkitdirectory', html)
            self.assertNotIn('<script src=', html)
            self.assertNotIn('@worker@', html)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 1)
            self.assertEqual(html, page.read_text(encoding="utf-8"))


@unittest.skipUnless(shutil.which("node"), "Node.js 18+ required for browser worker")
class BrowserScan(unittest.TestCase):
    def worker(self, pairs):
        rules = json.loads(re.search(r'id="rules" type="application/json">(.*?)</script>', render())[1])
        data = dict(rules=rules, files=[(p, base64.b64encode(b).decode()) for p, b in pairs])
        result = subprocess.run(["node", str(Path(__file__).with_name("browser-worker.cjs"))],
                                input=json.dumps(data), text=True, capture_output=True, timeout=15, check=True)
        return json.loads(result.stdout)

    def test_roster_matches_cli(self):
        with tempfile.TemporaryDirectory() as root:
            roster = Path(root) / "chars"
            keys = [(0, 0), (9000, 0), (9000, 1)] + sorted(REQUIRED)
            for name, archive in [("pass", sff(keys)), ("gaps", legacy(keys)), ("bad", b"invalid")]:
                fighter = roster / name
                fighter.mkdir(parents=True)
                (fighter / "demo.def").write_text(DEF + "pal1 = colors/test.act\n")
                (fighter / "colors").mkdir()
                (fighter / "colors" / "test.act").write_bytes(bytes(768))
                (fighter / "demo.sff").write_bytes(archive)
                (fighter / "demo.cmd").write_text("[Command]")
                (fighter / "demo.cns").write_text("[Data]")
                (fighter / "visual").write_bytes(b"metadata")
                air = "[Begin Action 0]\n0,0,0,0,1\n-1,0,0,0,1\n"
                if name == "gaps":
                    air += "[Begin Action 203]\n20,10,0,0,1\n2,5,0,0,1\n20,10,0,0,2\n"
                    (fighter / "demo.def").write_text(DEF + "pal1=colors/TEST.act\nst2=../no.cns\n")
                (fighter / "demo.air").write_text(air)
            files = [(p.relative_to(root).as_posix(), p.read_bytes()) for p in roster.rglob("*") if p.is_file()]
            result = self.worker(files)["report"]
            self.assertEqual(result["summary"], {"pass": 1, "fail": 2})
            self.assertEqual(result, inspect(roster))
            self.assertEqual(self.worker([(p.split("/", 1)[1], b) for p, b in files])["report"], result)

    def test_archive_only(self):
        data = self.worker([("demo.sff", legacy([(0, 0)]))])["report"]["fighters"][0]
        self.assertEqual(data["status"], "warn")
        self.assertEqual(data["sprites"]["version"], 1)
        self.assertNotIn("missingFrames", data)

    def test_input_errors(self):
        for path in ["roster.zip", "../outside/demo.def", "/absolute.sff", "root//file.def"]:
            with self.subTest(path=path):
                self.assertIn("error", self.worker([(path, b"x")]))
        self.assertIn("error", self.worker([("same.sff", b"x")] * 2))
