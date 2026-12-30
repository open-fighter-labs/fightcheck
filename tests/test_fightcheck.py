import contextlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fightcheck.__main__ import main, report
from fightcheck.engine import parse_result
from fightcheck.files import inventory
from fightcheck.html import page
from fightcheck.scan import REQUIRED, THROW, check

DEF = """[Info]
name = demo
displayname = Demo
localcoord = 320,240
[Files]
cmd = demo.cmd
cns = demo.cns
st = demo.cns
stcommon = common1.cns
sprite = demo.sff
anim = demo.air
"""


def sff(ids):
    data = bytearray(512)
    data[:12] = b"ElecbyteSpr\0"
    data[15] = 2
    struct.pack_into("<II", data, 36, 512, len(ids))
    return data + b"".join(struct.pack("<HH24x", *pair) for pair in ids)


class ScanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.f = self.root / "demo"
        self.f.mkdir()
        self.manifest = self.f / "demo.def"
        self.manifest.write_text(DEF)
        (self.f / "demo.air").write_text("[Begin Action 0]\n0,0,0,0,1\n-1,0,0,0,1\n")
        (self.f / "demo.cmd").write_text("[Command]\n")
        (self.f / "demo.cns").write_text("[Data]\n")
        self.sprite = self.f / "demo.sff"
        self.sprite.write_bytes(sff(REQUIRED | {(9000, 0), (9000, 1), (0, 0)}))

    def test_read_only_unsigned_scan(self):
        before = inventory(self.f)
        with patch("fightcheck.__main__.play") as play, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["scan", str(self.root), "--json"]), 0)
            play.assert_not_called()
        row = json.loads(out.getvalue())["fighters"][0]
        self.assertEqual(row["status"], "pass")
        self.assertEqual(row["sprites"]["required"], 63)
        self.assertEqual(row["sprites"]["throw"], 11)
        self.assertEqual(before, inventory(self.f))

    def test_kfm_first_is_opt_in_and_never_claims_a_benchmark(self):
        self.assertEqual(check(self.f)["validation"]["smoke"], "untested")
        result = dict(status="completed", players=["demo", "Kung Fu Man"],
                      winner="Kung Fu Man", life=[0, 50], finish="KO")
        with patch("fightcheck.__main__.play", return_value=result), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["scan", str(self.f), "--trusted-game", str(self.root), "--json"]), 0)
        item = json.loads(out.getvalue())["fighters"][0]
        self.assertEqual(item["validation"], dict(firstOpponent="Kung Fu Man", aiLevel=8,
                         smoke="completed", controlledThrow="untested", benchmark="untested"))
        self.assertIn("ten-round benchmark", page(report([item])))

    def test_missing_kfm_never_substitutes_a_roster_fighter(self):
        with patch("subprocess.run") as run, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["scan", str(self.f), "--trusted-game", str(self.root), "--json"]), 1)
            run.assert_not_called()
        item = json.loads(out.getvalue())["fighters"][0]
        self.assertEqual(item["validation"]["smoke"], "inconclusive")
        self.assertIn("kfm.def", item["runtime"]["reason"])

    def test_case_and_missing(self):
        self.manifest.write_text(DEF.replace("demo.cmd", "Demo.cmd") + "sound=gone.snd\n")
        row = check(self.f)
        self.assertIn("filename case", row["warnings"][0])
        self.assertIn("gone.snd", row["errors"][0])

    def test_corrupt_directory(self):
        self.sprite.write_bytes(sff([(1, 0)])[:-1])
        self.assertIn("SFF v2 directory", check(self.f)["errors"][0])

    def test_malformed_legacy_directory(self):
        data = sff([])
        data[15] = 1
        self.sprite.write_bytes(data)
        self.assertIn("SFF v1 directory", check(self.f)["errors"][0])

    def test_missing_action_sprite(self):
        self.sprite.write_bytes(sff(REQUIRED))
        self.assertIn("demo.air:2", check(self.f)["errors"][0])

    def test_missing_throws_and_strict(self):
        self.sprite.write_bytes(sff({(0, 0)} | (REQUIRED - THROW)))
        self.assertEqual(check(self.f)["sprites"]["throw"], 0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["scan", str(self.f)]), 0)
            self.assertEqual(main(["scan", str(self.f), "--strict"]), 1)

    def test_duplicate_coord(self):
        self.manifest.write_text(DEF.replace("320,240", "localcoord = 320,240"))
        self.assertIn("demo.def:4", check(self.f)["errors"][0])

    def test_traversal(self):
        self.manifest.write_text(DEF.replace("demo.cmd", "../alt.cmd"))
        self.assertIn("outside", check(self.f)["errors"][0])

    def test_link(self):
        (self.f / "extra").symlink_to(self.manifest)
        self.assertIn("Symlink", check(self.f)["errors"][0])

    def test_portability(self):
        (self.f / "demo.cns").write_text("[Statedef 180]\nanim=180\n[Statedef 181]\n")
        (self.f / "demo.cmd").write_text("trigger2 = AILevel && P2Dist X = [86,148] && Random < 9\n")
        self.assertEqual(len(check(self.f)["warnings"]), 2)

    def test_report_escape(self):
        self.manifest.write_text(DEF.replace("Demo", "<script>"))
        self.assertIn("&lt;script&gt;", page(report([check(self.f)])))

    def test_inconclusive(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["scan", str(self.f), "--trusted-game", str(self.root)]), 1)


class ResultTests(unittest.TestCase):
    def test_loss_is_a_finished_round(self):
        log = '\n'.join(f'["{k}"] => {v}' for k, v in [
            ("LastRound", 1), ("AILevel", 8), ("AILevel", 8),
            ("Name", '"demo"'), ("Name", '"Kung Fu Man"'), ("Life", 0), ("Life", 1),
            ("Win", "false"), ("Win", "true"), ("WinKO", "false"), ("WinKO", "true")])
        self.assertEqual(parse_result(log)["winner"], "Kung Fu Man")
        with self.assertRaises(ValueError):
            parse_result(log.replace("Kung Fu Man", "Other"))
        with self.assertRaises(ValueError):
            parse_result(log.replace("demo", "Kung Fu Man"))

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            parse_result('["LastRound"] => 1')
