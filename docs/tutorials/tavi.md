# Why does Tavi disappear during a throw?

Kung Fu Man grabs Tavi Rook. His arms go up, Tavi vanishes, and her health drops by 78. A moment later, she reappears on the floor.

Tavi's own 96 animations referenced 474 distinct sprites. Every one was present. The missing references came from **the other fighter's throw**.

![Left, Kung Fu Man lifts empty air. Right, Tavi stays visible throughout the throw.](tavi-throw.jpg)

[Download the 53-second video](https://github.com/open-fighter-labs/fightcheck/releases/download/v0.1.0/Tavi-Certification-Tutorial.mp4) · [Download the offline guide](https://github.com/open-fighter-labs/fightcheck/releases/download/v0.1.0/Tavi-FightCheck-Guide.html)

The offline guide includes chapter controls and an optional local verifier. Download it and open the HTML file in a recent browser. No account is required.

## 1. Reproduce the same move

Use a separate test installation of IKEMEN GO. Keep a backup of the original fighter and use trusted files. Pick Kung Fu Man as P1, Tavi as P2, and the Training Room stage. Leave Tavi idle. Walk right until the two fighters touch. Hold forward and press the in-game **Y** button once. The default P1 keyboard binding on our build was **S**.

Watch the lift, rotation, release and landing. Check the engine log for this line.

    WARNING: chars/kfm/kfm.air, action 820: missing sprite 5000,0

The filename identifies the animation requesting the sprite. Kung Fu Man's state 820 uses ChangeAnim2 to play his throw animation on the captured fighter. Tavi supplies the pictures. Check her sprite archive before editing Kung Fu Man.

## 2. Scan a copy of the fighter

From an extracted [FightCheck source ZIP](https://github.com/open-fighter-labs/fightcheck/archive/refs/tags/v0.2.0.zip) with Python 3.10 or newer, point the scanner at the extracted character folder. Replace the paths with your own. Use py in place of python3 on Windows.

    python3 -m fightcheck scan ./before/od_tavi
    python3 -m fightcheck scan ./before/od_tavi --json > before.json

Look for the missing IDs under **sprites.missing**. Also check **missingReferences**, which covers the fighter's own AIR file. One can be empty while the other flags a problem.

| Check | Original | Repaired |
|---|---:|---:|
| SFF sprite entries | 531 | 594 |
| Standard reaction sprites | 0 of 63 | 63 of 63 |
| Sprites used by KFM's close throw | 0 of 11 | 11 of 11 |
| Unresolved references in Tavi's own AIR | 0 | 0 |
| Missing sprite warnings in action 820 | 11 | 0 |
| HP after recovery | 922 | 922 |

Compare the [original scan](../../examples/tavi-before.json) with the [repaired scan](../../examples/tavi-after.json). Both reports say **untested** under runtime because these files capture static scans. The gameplay results below come from separate tests.

## 3. Repair the poses and anchors

FightCheck diagnoses problems and leaves the files alone. We posed Tavi in OpenBone, rendered 23 transparent drawings and added 63 sprite entries to a copy of her SFF v2 archive. We preserved all 531 original sprite images and their axes.

The same pose can appear under several sprite IDs. Each axis tells the engine where to place the pose when another fighter takes control. For example, Tavi's medium body hit uses one PNG with three different axes, measured in pixels from the cropped image's upper-left corner.

| Sprite | Anchor | Tavi's X, Y |
|---|---|---:|
| 5010,10 | Feet | 162, 370 |
| 5011,10 | Midsection | 154, 174 |
| 5012,10 | Head | 244, 34 |

![The same Tavi drawing positioned by the feet, midsection and head axes.](tavi-anchors.png)

Use your own artwork's landmarks. If you use Fighter Factory, work in a copy of the sprite archive, add the required group and image numbers, set each axis and test the pose in the game. A full set of IDs can still produce a floating or sliding fighter if the axes are wrong.

For this illustrated Character Engine format, the [reaction importer](https://github.com/open-fighter-labs/character-engine/blob/dba4109fbca9c8888dd9d50c5aa38b179151a543/src/exporters/mugen/reactions.mjs) accepts the original SFF, cropped PNGs and a reaction manifest. It supports unlinked, single-palette RGBA exports. Use a fresh output filename.

    node src/exporters/mugen/reactions.mjs original.sff poses/reactions.json repaired.sff

Two separate portability hints concerned the empty victory state and a distance comparison. In Tavi's CNS we added an explicit Null controller under state 180. In her CMD we wrote the same inclusive 86–148 range using two comparisons. These edits preserve the intended behavior. The SFF additions address the disappearing throw.

## 4. Retest the exact build

    python3 -m fightcheck scan ./after/od_tavi --strict
    python3 -m fightcheck scan ./after/od_tavi --html > after.html

Repeat the close throw with the same opponent, stage and input. On our Linux IKEMEN GO build, both tests entered the throw at tick 292, hit the floor at 373, entered get-up at 444 and returned to standing at 464. Tavi stayed visible through the repaired throw. Kung Fu Man still logged a separate controller warning in state 1027 in both runs.

The original build hash starts with **241db2f0ff48**. The repaired build starts with **8f0e88036e5e**. These identify the exact folders, including filenames. Preserve the hashes with your notes so another creator can reproduce your result.

## 5. What the AI fights tell us

Tavi won four of ten matches against level 8 Kung Fu Man. The first match opened with a double KO and Kung Fu Man won the tiebreak. The shared benchmark expects one round per match, so we kept the original logs and ran an extra P1 match. That separate ten-single-round set verified at five wins and five losses, with a peak of 14 hits. The two sets share nine matches. They do not measure a change in balance.

This test covered a specific [IKEMEN GO build](https://github.com/open-fighter-labs/Ikemen-GO/commit/9097056ff36da9019ab7820e0e19892372ca1078) and the stock Training Room. Native MUGEN 1.1 and Fighter Factory were not tested.

## 6. Certify the tested release

**Tavi Rook received an optional, project-issued certificate for IKEMEN GO on Linux.** This covers one build on the Training Room stage against Kung Fu Man. It makes no claim about other opponents, safety, competitive balance or endorsement by the engine developers. Anyone can scan or play a character without a certificate.

Here is how we made that decision.

1. **Freeze the fighter folder.** Run the strict scan, keep its JSON output outside the fighter directory, and compare all six file hashes with the benchmark manifest. Reject a mismatch and retest the changed build.
2. **Review the evidence.** Check the throw footage against the trace. Recalculate the single-round results from the logs. We saw guard, recovery, a 14-hit combo, the Carry Through counter, Return Line and two powered attacks that connected. We recorded the tiebreak and the remaining KFM state 1027 warning. A separate final smoke test ended in a KFM win by KO. None of those wins or losses was a pass threshold.
3. **Create the certificate.** In the [FightCheck verification format](https://github.com/open-fighter-labs/fightcheck/blob/e87baf9c7f4998152ce82ba0cde558fc64f6b0e8/docs/verification.md), set the format field to **fightcheck/1**. Copy the scan's files map to **fighterFiles**, retain **buildSha256** and hash every evidence file by its relative path. Include the issuer, scope, tested engine, date, limitations and results.
4. **Sign and package.** The issuer signs the exact bytes of certificate.json with an Ed25519 private key. Ship certificate.sig, issuer.pem, certificate.json, od_tavi/ and evidence/ together. Leave the private key out. Share the full public key fingerprint separately. This release used a one-time key. A later key requires a new trusted fingerprint.

FightCheck performs the scan and verifies the signed package. Signing is a separate issuer action. For creators who already have a protected Ed25519 key and a reviewed certificate, these OpenSSL 3 commands show the signing step. Run them only for your own new release in a separate staging directory.

    openssl pkey -in "$ISSUER_KEY" -pubout -out issuer.pem
    openssl pkeyutl -sign -rawin -inkey "$ISSUER_KEY" -in certificate.json -out certificate.sig
    openssl pkey -pubin -in issuer.pem -outform DER | openssl dgst -sha256

The last command gives the fingerprint to share independently. Do not change the JSON formatting after signing. A new fighter, evidence file or result needs a new review and signature.

## 7. Verify Tavi before installing

Use a trusted copy of FightCheck. In an activated Python 3.10+ virtual environment, run this from the FightCheck checkout.

    python3 -m pip install '.[verify]'

Extract the certified ZIP. Open a terminal inside **Tavi-IKEMEN-GO**, the folder containing certificate.json. Substitute the 64-character fingerprint from the separate release message for the placeholder. Do not use a fingerprint supplied only by the download you are checking.

    fightcheck verify od_tavi --kit . --issuer-sha256 REPLACE_WITH_TRUSTED_FINGERPRINT

Look for a successful exit, **signature** set to **verified** and **evidenceChecked** set to **true**. Compare the returned **buildSha256** with this release's build digest.

    8f0e88036e5ea37ce5a2b7cdf6195c783ab9d77b8747a0c768aa192ef2a8b912

The issuer fingerprint identifies the signing key. The build digest identifies Tavi's files. The check covers six fighter files and 34 evidence files. It does not cover the ZIP wrapper or README. On failure, check your selected folder and trusted fingerprint, then obtain a clean copy before relying on the certificate.

For an independent review of the match results, use [Character Engine at dba4109](https://github.com/open-fighter-labs/character-engine/tree/dba4109fbca9c8888dd9d50c5aa38b179151a543) and run the following from that checkout.

    python3 -m benchmark verify /path/to/Tavi-IKEMEN-GO/evidence/benchmark

The benchmark report preserves the automated request for manual review. The signed certificate records the subsequent decision. The original opener is in **evidence/initial/round-01**. The remaining nine original matches are in **evidence/benchmark/round-02** through **round-10**.

To play, keep the extracted kit intact. Back up any existing copy, then copy only **od_tavi** into your test installation's **chars** directory. Add **od_tavi** under **[Characters]** in **data/select.def** if you use the standard select screen.

**For discussion** Which opponent or throw has exposed a missing reaction in your roster? Include the engine build, action number and first warning if you can. A redacted log is enough.
