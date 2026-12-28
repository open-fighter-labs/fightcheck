import contextlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fightcheck.__main__ import main
from fightcheck.files import inventory
from fightcheck.inspect import inspect, render
from fightcheck.scan import check, REQUIRED
from fightcheck.sff import read_directory


def legacy(pairs):
    """One synthetic 2x1 PCX followed by linked sprites with separate axes."""
    data = bytearray(512)
    data[:12] = b"ElecbyteSpr\0"
    data[15] = 1
    struct.pack_into("<4I", data, 16, 1, len(pairs), 512, 32)
    pcx = bytearray(128)
    pcx[:4] = bytes([10, 5, 1, 8])
    pcx[8], pcx[65], pcx[66] = 1, 1, 2
    pcx.extend(b"\x00\x01\x0c" + bytes(range(256)) * 3)
    for idx, (group, num) in enumerate(pairs):
        length = len(pcx) if not idx else 0
        following = len(data) + 32 + length if idx + 1 < len(pairs) else 0
        data.extend(struct.pack("<IIhhHHHB13x", following, length, idx, -2, group, num, 0, 0))
        if length:
            data.extend(pcx)
    return data


class VisualReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fighter"
        self.path.mkdir()
        self.manifest = self.path / "fighter.def"
        self.manifest.write_text("[Info]\nname = Test\n[Files]\ncmd=test.cmd\ncns=test.cns\n"
                                 "sprite=test.sff\nanim=test.air\npal1=test.act\n")
        for ext in ("cns", "cmd"):
            (self.path / ("test." + ext)).write_text("; empty test")
        (self.path / "test.ACT").write_bytes(bytes(768))
        self.air = self.path / "test.air"
        self.air.write_text("[Begin Action 000]\n0,0,0,0,1\n-1,0,0,0,1\n")
        self.sff = self.path / "test.sff"
        self.sff.write_bytes(legacy([(0, 0), (9000, 0), (9000, 1)] + sorted(REQUIRED)))

    def test_links_and_palette_case(self):
        row = inspect(self.path, include_art=True)["fighters"][0]
        self.assertEqual(row["status"], "warn")
        self.assertIn("filename case", row["warnings"][0])
        self.assertEqual(row["sprites"]["version"], 1)
        self.assertEqual(row["sprites"]["required"], 63)
        self.assertEqual(row["sprites"]["throw"], 11)
        self.assertEqual(row["visual"]["legacy"][1][2:4], (1, -2))
        self.assertEqual(row["visual"]["palettes"]["pal1"]["name"], "test.ACT")
        self.assertEqual(row["missingFrames"], [])
        (self.path / "test.ACT").rename(self.path / "test.act")
        self.assertEqual(check(self.path)["status"], "pass")

    def test_directory_bounds(self):
        for offset, value in [(24, 0), (28, 16), (20, 900000), (512, 512),
                              (512, 0), (516, 0xFFFFFFFF), (516, 0)]:
            with self.subTest(offset=offset, value=value):
                data = legacy([(0, 0), (1, 0)])
                struct.pack_into("<I", data, offset, value)
                self.sff.write_bytes(data)
                with self.assertRaises(ValueError):
                    read_directory(self.sff)
        self.sff.write_bytes(legacy([(0, 0), (1, 0)])[:-1])
        self.assertEqual(check(self.path)["status"], "fail")

    def test_duplicate_and_missing(self):
        self.sff.write_bytes(legacy([(0, 0), (0, 0)]))
        row = check(self.path)
        self.assertIn("Duplicate sprite", str(row["warnings"]))
        self.assertEqual(len(row["sprites"]["missingThrow"]), 11)
        self.assertEqual(row["sprites"]["missingPortraits"], ["9000,0", "9000,1"])

    def test_gaps_json_and_privacy(self):
        self.air.write_text("[Begin Action 0]\n0,0,0,0,1\n8,2,0,0,1\n"
                            "[Begin Action 300]\n8,2,0,0,1\n-1,0,0,0,1\n")
        original = inventory(self.path)
        with patch("fightcheck.__main__.play") as play, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["inspect", str(self.path), "--json"]), 1)
            play.assert_not_called()
        data = json.loads(out.getvalue())
        self.assertEqual(data["format"], "fightcheck-inspector/1")
        item = data["fighters"][0]
        self.assertEqual(item["missingReferences"], ["8,2"])
        self.assertEqual(item["missingFrames"], [
            dict(action=0, sprite="8,2", line=3), dict(action=300, sprite="8,2", line=5)])
        self.assertNotIn("visual", item)
        self.assertEqual(inventory(self.path), original)

    def test_before_after_and_html_safety(self):
        self.manifest.write_text(self.manifest.read_text().replace("Test", "</script><script>bad()</script>"))
        data = inspect(self.path, self.path, include_art=True)
        self.assertIn("before", data["fighters"][0])
        html = render(data)
        self.assertNotIn("<script>bad()", html)
        self.assertIn("default-src 'none'", html)
        self.assertIn("fightcheck-inspector/1", html)
        self.assertIn("Compare earlier build", html)

    def test_artist_picker_and_cancel(self):
        import sys
        from unittest.mock import MagicMock
        tk = MagicMock()
        with patch.dict(sys.modules, {"tkinter": tk}), patch("fightcheck.inspect.webbrowser.open") as browser:
            tk.filedialog.askdirectory.return_value = ""
            self.assertEqual(main(["inspect"]), 0)
            browser.assert_not_called()
            tk.filedialog.askdirectory.return_value = str(self.path)
            target = self.path.parent / "review.html"
            self.assertEqual(main(["inspect", "-o", str(target)]), 0)
            self.assertIn("Fighter inspector", target.read_text())
            self.assertEqual(tk.Tk.return_value.destroy.call_count, 2)
            browser.assert_not_called()

    def test_compare_fixed_copy(self):
        from shutil import copytree
        fixed = copytree(self.path, self.path.parent / "fixed")
        self.air.write_text("[Begin Action 0]\n0,1,0,0,1\n")
        report = inspect(fixed, self.path)
        self.assertEqual(report["summary"], {"warn": 1})
        item = report["fighters"][0]
        self.assertEqual(item["missingReferences"], [])
        self.assertEqual(item["before"]["missingReferences"], ["0,1"])
        self.assertEqual(item["before"]["status"], "fail")

    def test_output_protection(self):
        with contextlib.redirect_stderr(io.StringIO()):
            original = inventory(self.path)
            self.assertEqual(main(["inspect", str(self.path), "-o", str(self.path / "x.html")]), 1)
            self.assertEqual(inventory(self.path), original)
            target = self.path.parent / "old"
            target.write_text("keep")
            self.assertEqual(main(["inspect", str(self.path), "-o", str(target)]), 1)
            self.assertEqual(target.read_text(), "keep")

    def test_bad_sff_still_renders_report(self):
        self.sff.write_bytes(b"bad")
        report = inspect(self.path, include_art=True)
        self.assertEqual(report["summary"], {"fail": 1})
        self.assertIn("invalid SFF header", render(report))


if __name__ == "__main__":
    unittest.main()
