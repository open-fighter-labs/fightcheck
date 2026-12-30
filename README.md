# FightCheck

Find which MUGEN or IKEMEN GO fighters need attention before adding them to a roster. Check a single extracted folder or a whole roster locally. The scanner reads files without changing them or sending them anywhere. No account, certificate, engine or Character Engine installation is needed.

**[Scan a fighter in your browser](https://open-fighter-labs.github.io/fightcheck/)** · [Download v0.2.0](https://github.com/open-fighter-labs/fightcheck/releases/tag/v0.2.0) · [Community tutorials](https://open-fighter-labs.github.io/fightcheck/#tutorials) · [Report a compatibility issue](https://github.com/open-fighter-labs/fightcheck/issues/new?template=compatibility.md)

**Testing a new playable fighter?** Use [stock Kung Fu Man first](SKILL.md#first-opponent-for-every-new-fighter). After the static scan, manually check guard, damage, the throw and recovery. Run one CPU round, then the separate [ten-round benchmark](https://github.com/open-fighter-labs/character-engine/tree/main/benchmark) before testing roster matchups. There is no win threshold.

The scan’s `validation` fields describe the first opponent and checks performed in this invocation. Only an opt-in trusted game run can change `smoke` from `untested`. Controlled throws and the series need separate evidence. Existing static badges still describe file checks only.

## Visual inspector · v0.2.0

[Open the artist and AI guide](docs/inspector.md). Select a fighter, inspect a pose, switch palettes and compare your own PNG. Jump from a missing sprite to the exact AIR line. Export the findings for a teammate or an AI assistant. No uploads or model access are required.

Choose **How to use FightCheck** in the inspector to open the built-in guide. Link directly to a section by adding `#guide`, `#cli` or `#ai` to the scanner URL. You can switch sections without losing your current fighter or frame.

### Scan in a browser

Open the standalone FightCheck HTML in a modern desktop browser. Drop an extracted fighter folder, several folders together, or a roster. **Choose folder** keeps subfolders intact. For a quick art review, drop a single SFF v1 or v2. A loose archive gets a warning because FightCheck needs the full folder to check animation and file references. The browser scanner works locally with no installation, server-side processing, or account.

To build a blank copy from this checkout for offline use or an HTTPS static site, run the following once with Python 3.10 or newer.

    python3 -m fightcheck browser -o index.html

The standalone page contains no fighters. See [browser instructions and limits](docs/inspector.md#scan-in-the-browser).

### Scan from Python

The first command opens a folder picker on desktops with Tk.

    python3 -m fightcheck inspect
    python3 -m fightcheck inspect ./chars -o review.html
    python3 -m fightcheck inspect ./chars --json -o review.json

Keep preloaded HTML reports from `inspect` private. They embed the fighters’ sprite archives. The JSON omits artwork.

## Try the scanner

Open a terminal in the extracted source folder. Replace the example paths with your own. On Windows, replace `python3` with `py`.

    python3 -m fightcheck scan /path/to/chars
    python3 -m fightcheck scan /path/to/chars/kfm
    python3 -m fightcheck scan /path/to/chars --html > review.html
    python3 -m fightcheck scan /path/to/chars --json > review.json

Keep redirected output outside the input. For a permanent command, install with
`python3 -m pip install .` in a virtual environment, then run `fightcheck scan ./chars`.

| Result | What to do |
| --- | --- |
| PASS | Static checks found no problems in the supported checks. Try the fighter in your engine. |
| WARN | Review the messages, especially reaction sprites that opponents may use during a throw. |
| FAIL | Look at the specific file or reference first. Shared resources and nonstandard layouts may require manual review. |

Exit codes are 0 for a successful check, 1 for failures or inconclusive requested rounds, and 2 for CLI usage errors. Add --strict to fail on warnings, including runtime warnings from the opponent.

## Community tutorials

Open **Community tutorials** in the scanner, or append `#tavi` or `#genpaku` to the scanner URL. You can save both comparisons as JSON. No fighter packages are included in the blank scanner.

- [Tavi Rook · The invisible throw](docs/tutorials/tavi.md) shows the recorded IKEMEN GO lift before and after adding the missing reaction sprites.
- [Ogata Genpaku · One sprite, three gaps](docs/tutorials/genpaku.md) shows how a two-tick hold changes three effects in IKEMEN GO. [Watch the three effects side by side](https://open-fighter-labs.github.io/fightcheck/#genpaku).

[![Kung Fu Man throws Tavi in IKEMEN GO. She disappears in the original and stays visible after the repair.](docs/tutorials/tavi-throw.jpg)](docs/tutorials/tavi.md)

[Why does Tavi disappear during a throw?](docs/tutorials/tavi.md) follows a real IKEMEN GO failure from the first missing sprite through the repair, ten-match benchmark and optional signed release. Learn how to check the exact files you received and what the certificate covers.

## Scope

Each immediate subfolder is one candidate. Use a matching folder/folder.def or one unambiguous DEF with a Files section. Keep unrelated folders out of the roster. No archive extraction. Symlinks, special files and parent directory references are refused. Snapshot folders before scanning and do not modify them mid-scan.

- Checks required DEF entries, common file references, filename case, localcoord syntax, empty files and SHA-256 file identities. The engine may supply common1.cns.
- Reads SFF v1 and v2 directory keys, checks for 63 standard get-hit sprites, an 11-key KFM throw subset, both portraits and missing AIR references. Pixel data and axis placement need visual review.
- Checks action 0, duplicate actions and two MUGEN 1.1 portability patterns seen in The Open Door. These are review hints. Full CNS/CMD parsing, custom engine extensions, balance and safety are outside scope.
- Limits text inputs to 32 MiB per file and SFF directories to 500,000 entries. Use isolation for untrusted downloads. Never execute untrusted games or fighters.

## Optional live round

For trusted, stock-style Linux installations with Ikemen_GO_Linux, chars/kfm, stage0, a working display and OpenGL, run

    python3 -m fightcheck scan ./chars --trusted-game /path/to/game --json > match.json

The program executes one match per eligible challenger in a temporary copy. A copy prevents accidental changes to originals. It provides no security sandbox. Use a disposable environment. A simple challenger folder name with a matching DEF is required. The probe uses P1 versus Kung Fu Man, AI 8 on both sides, 99 seconds and a 180-second wall timeout. It expects the tested Linux build's result.txt format. Other builds may report inconclusive. For headless Linux try SDL_VIDEODRIVER=offscreen with a compatible build or xvfb-run -a before the command.

A completed round can contain warnings. Results include both players, final HP, result, engine and configuration hashes, command arguments, and up to 100 distinct warning messages. A loss is a valid completed test. Review logs for private information before sharing.

See the [six-fighter example](examples/open-door.md), [optional signature verification](docs/verification.md), [community topics](docs/community.md) and [contribution guide](CONTRIBUTING.md).

FightCheck code is MIT licensed. The example footage illustrates gameplay. Game assets and fighters are outside the software license. No engine binaries are included. Independent project with no vendor endorsement.
