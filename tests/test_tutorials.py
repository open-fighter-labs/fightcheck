"""Check the bundled guide against the archived evidence without any fighter assets."""

import base64
import json
import re
import unittest
from pathlib import Path

from fightcheck.inspect import render

ROOT = Path(__file__).resolve().parents[1]


class TutorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = render()
        cls.evidence = json.loads(re.search(
            r'id="lessonEvidence">(.*?)</script>', cls.page, re.S
        )[1])

    def test_standalone_guide(self):
        for route in ("tutorials", "tavi", "genpaku"):
            self.assertIn(f'href="#{route}"', self.page)
        self.assertIn('id="payload" type="application/json">null</script>', self.page)
        for target in ("throwResults", "effectResults", "saveEvidence", "jumpLine"):
            self.assertIn(f'id="{target}"', self.page)
        image = re.search(r'data:image/jpeg;base64,([^"]+)', self.page)[1]
        self.assertEqual(base64.b64decode(image), (ROOT / "docs/tutorials/tavi-throw.jpg").read_bytes())

    def test_tavi_scan_evidence(self):
        for revision, warnings in (("before", 11), ("after", 0)):
            expected = json.loads((ROOT / f"examples/tavi-{revision}.json").read_text())["fighters"][0]
            actual = self.evidence["tavi"][revision]
            self.assertEqual(actual["build"], expected["buildSha256"])
            self.assertEqual(actual["status"], expected["status"])
            self.assertEqual(actual["throw"], expected["sprites"]["throw"])
            self.assertEqual(actual["reactions"], expected["sprites"]["required"])
            self.assertEqual(actual["entries"], expected["sprites"]["total"])
            self.assertEqual(actual["airGaps"], len(expected["missingReferences"]))
            self.assertEqual(actual["action820Warnings"], warnings)
            self.assertEqual((actual["returnTick"], actual["hp"]), (464, 922))

    def test_genpaku_air_only(self):
        pair = self.evidence["genpaku"]
        before, after = pair["before"], pair["after"]
        self.assertEqual(before["sff"], after["sff"])
        self.assertNotEqual(before["air"], after["air"])
        self.assertEqual(before["entries"], after["entries"])
        self.assertEqual((before["ticksPerAction"], after["ticksPerAction"]), (16, 16))
        self.assertEqual(before["missingKeys"], ["1300,9"])
        self.assertEqual(before["affected"], [
            dict(action=action, line=line, sprite="1300,9")
            for action, line in [(11230, 2609), (11240, 2622), (11340, 2672)]
        ])
        self.assertEqual((after["missingKeys"], after["affected"]), ([], []))

    def test_genpaku_engine_observations(self):
        pair = self.evidence["genpaku"]
        actions = pair["engineTest"]["actions"]
        self.assertEqual([row["action"] for row in actions],
                         [gap["action"] for gap in pair["before"]["affected"]])
        for row in actions:
            with self.subTest(action=row["action"]):
                self.assertEqual(row["before"]["missingSpriteWarnings"], 1)
                self.assertEqual(row["after"]["missingSpriteWarnings"], 0)
                self.assertEqual(row["before"]["redArcTicks"], [13, 14])
                self.assertEqual(row["after"]["redArcTicks"], [13, 14, 15, 16])

    def test_video_is_self_contained_in_release(self):
        self.assertNotIn("<video ", self.page)
        self.assertIn("https://open-fighter-labs.github.io/fightcheck/#genpaku", self.page)
        bundled = render(comparison=b"test movie")
        self.assertIn('src="data:video/mp4;base64,dGVzdCBtb3ZpZQ=="', bundled)
        self.assertIn("media-src data:", bundled)
        self.assertIn('id="payload" type="application/json">null</script>', bundled)
        self.assertNotIn("@effectVideo@", bundled)
