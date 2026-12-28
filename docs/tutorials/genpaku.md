# Genpaku · One sprite, three gaps

[Watch all three effects in the browser](https://open-fighter-labs.github.io/fightcheck/#genpaku) · [Download the silent MP4](https://github.com/open-fighter-labs/fightcheck/releases/download/v0.2.0/Genpaku-Before-After.mp4)

Three effects in KGenjuro’s Ogata Genpaku request the same final sprite. This walkthrough uses the fighter files from [donswelt/Genpaku-Mugen at f3b91fb](https://github.com/donswelt/Genpaku-Mugen/tree/f3b91fb92323a79749847d8d1f3fb26897c68b6c). The exercise changes a local copy only. The author’s intended ending is unknown.

## Find the common frame

Open the extracted fighter folder in FightCheck and choose **AIR gaps**. Select each affected line and step back once. In this revision, each action requests group 1300, images 2 through 9, for two ticks each. The SFF v1 archive ends this group at image 8.

| Effect | Action | Line in genpaku.air | Previous key | Missing key |
| --- | ---: | ---: | --- | --- |
| Air blast | 11230 | 2609 | 1300,8 | 1300,9 |
| Ground blast | 11240 | 2622 | 1300,8 | 1300,9 |
| Flame | 11340 | 2672 | 1300,8 | 1300,9 |

Open **Community tutorials → Ogata Genpaku**. The scanner uses the loaded archive to display the last frames if the SFF hash matches. **Inspect line** is available for the original and test AIR hashes. Other builds show the example keys. Check action numbers and surrounding frames before using any line numbers from this guide.

## Test a two-tick hold

Keep the original folder intact. In the test copy we changed the last line of each of those three actions. The only edit in each line was the second number.

```diff
-1300,9, 0,0, 2
+1300,8, 0,0, 2
```

This holds image 8 for four ticks in total. The same image now covers the last two slots. A missing reference might have represented a different drawing or a deliberate blank. Ask the creator before treating the hold as the intended result.

## Compare the scans

Use the browser to scan each folder separately or run this command from the v0.2.0 source folder. Replace the paths with your two extracted copies.

    python3 -m fightcheck inspect ./revised/genpaku --before ./original/genpaku --json -o comparison.json

| Static check | Original | Test copy |
| --- | ---: | ---: |
| Status | FAIL | PASS |
| Missing keys | 1 | 0 |
| Affected AIR lines | 3 | 0 |
| Ticks per action | 16 | 16 |
| SFF keys | 316 | 316 |

The SFF hash stayed the same. The AIR hash changed. See [the saved comparison data](../../fightcheck/ui/tutorials.json) for build identities. The scan confirms that each reference resolves.

## Watch ticks 13 through 16 in IKEMEN GO

Watch the red arc between the fighters. On ticks 13 and 14, both copies show it. Step forward twice to see the difference.

| Effect | Original on ticks 15–16 | Test copy on ticks 15–16 |
| --- | --- | --- |
| Air blast · 11230 | The arc disappears above the fighters. | The arc stays in place until the blast ends. |
| Ground blast · 11240 | The arc disappears at floor level. | The arc stays near the floor until the blast ends. |
| Dragon flame · 11340 | The arc disappears before the next loop. | The arc travels with the falling projectile. |

We used IKEMEN GO on Linux (revision `9097056`) in the Training Room with Genpaku on the left and an idle, invulnerable Kung Fu Man on the right. To isolate the bonus-mode effects we triggered the two blast helpers directly, then used the dragon head’s flame state to launch one projectile. We matched the slow captures by effect age and chose flames with zero horizontal velocity in both runs.

For the warning check, start a fresh session for each action and build. The engine can suppress repeated warnings for the same missing sprite in a single session. All three original runs logged `missing sprite 1300,9`. None of the three test runs did. Each run also logged 11 unrelated Genpaku warnings.

The hold preserves the 16-tick cycle. We did not test normal bonus-mode spawning, hits or balance. Check the effect at normal speed in your own setup before deciding whether the longer hold fits the artwork.
