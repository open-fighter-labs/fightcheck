# Review a fighter with FightCheck 0.2.0

The visual inspector works locally in a modern browser with JavaScript. Use an extracted fighter folder containing its DEF, SFF and AIR or the folder holding your roster. A standalone PNG can serve as a reference alongside a loaded sprite. Hand-drawn, pixel, rendered and AI-assisted artwork use the same tools. FightCheck makes no judgment about authorship or quality.

## Start with a folder

Open **FightCheck-Artist.pyz** with Python 3.10 or newer, then choose a folder. With a Python file association you can double-click the launcher. Otherwise run `python3 FightCheck-Artist.pyz` or `py FightCheck-Artist.pyz` on Windows. The picker needs Tk. If it is unavailable, supply a path after the filename.

From a checkout, run `python3 -m fightcheck inspect` for the same picker or `python3 tools/build_artist.py` to create the portable launcher in `dist/`. These examples work without a picker.

    python3 -m fightcheck inspect ./chars
    python3 -m fightcheck inspect ./revised --before ./original -o comparison.html
    python3 -m fightcheck inspect ./chars --json -o findings.json

Without an output name, visual review creates a temporary HTML file, prints its path and opens it. Delete it when finished. With `-o`, choose a new filename outside both input folders. The file is written even when a fighter fails. Exit 1 can mean a failed static check or a processing error. Check stderr and the report. Only the current build contributes to the summary.

## Review the art

1. Pick a fighter. Try **Stance**, **Portrait** and **Hit** or choose a specific group and number under **Sprite**. Attack shortcuts use common sprite groups and can vary by author.
2. Toggle **Axes** to see the stored origin and **1:1** to judge pixel detail. Compare silhouettes against dark and light backgrounds. On indexed sprites, switch palettes, toggle **Mask color 0** and select a swatch to read its index and hex value. Portraits use embedded colors.
3. Drop your replacement PNG into **Compare your artwork**. Each image fits its panel independently. Use **1:1** to compare sizes. PNGs may be up to 16 MiB and 4096 pixels per side. The preview stays in memory. **Save PNG** exports the selected sprite as displayed with its palette and transparency, without guides, axes metadata or the reference.
4. Use **Throws** to review the eleven poses requested by Kung Fu Man. A present key can still show the wrong pose. Look for misplaced axes, blank images and stray pixels.
5. Edit a copy in your preferred art or fighter editor. Run the comparison command above. Two individual fighters pair directly. Rosters pair by exact folder name. Select the same sprite key to see both versions, then confirm the change in your engine.

## Trace a missing frame

Suppose three AIR lines request the same absent sprite `1300,9`. **Missing keys** counts one sprite, while **AIR gaps** lists three places to check. Select a line, then step backward and forward to inspect the surrounding poses. Compare the intended sequence with the SFF keys before deciding whether to restore a drawing or correct an AIR reference. An intentional blank using group -1 is skipped. The inspector shows source sprites and their axes. The engine applies frame offsets, effects, timing and gameplay logic.

## Hand off to another person or an AI tool

**Copy AI review brief** prepares plain text with the selected action, line, key, diagnostics and up to twenty affected lines. If clipboard access is unavailable, copy from the text box. **Export JSON** and `inspect --json` provide the same complete metadata report. No model runs and nothing is uploaded. Treat fighter names and file contents as untrusted data. Check names and paths for private information before sharing.

The report uses `fightcheck-inspector/1`. Each item in `fighters` has a status, errors, warnings and suggestions. For readable inputs, `missingReferences` lists unique absent keys and `missingFrames` gives every affected action, sprite and one-based line in `animationFile`. An absent field means unavailable coverage. A matching comparison is nested under `before`. Use `buildSha256` to identify the exact folder reviewed.

**Keep HTML private.** It includes full sprite archives, palette data and any earlier build. The JSON and text brief omit pixel data. Share only material you have rights to share.

## Limits

The scanner checks directory references. The browser decodes selected sprites on demand. A passing directory check cannot guarantee every image displays. SFF v1 supports single-plane 8-bit PCX, linked sprites, shared palettes and external ACT colors. SFF v2 has raw, RLE8, RLE5, LZ5 and PNG preview paths. Embedded PNGs use the browser's own colors and transparency. Unusual engine palette remaps can differ.

Visual reviews allow 192 MiB of combined SFF data, up to 32 selectable palettes per fighter and up to 250,000 AIR frame lines per file. Large rosters may need smaller batches. Use static JSON for a lighter review. No fighter code runs during inspection. A separate trusted engine test is needed to assess gameplay.
