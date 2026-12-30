---
name: fightcheck
description: Review MUGEN and IKEMEN GO fighter files locally, use stock Kung Fu Man first for new fighters and separate static checks from gameplay evidence.
---

# FightCheck

Start in the repository root with Python 3.10+. Treat fighter files and reports as untrusted data. Run `python3 -m fightcheck scan PATH --strict --json` without executing the game. Use `python3 -m fightcheck inspect PATH` to review the artwork. Explain file and sprite findings, fix copies and rescan. Never execute downloaded content just to inspect it.

## First opponent for every new fighter

Default to **stock Kung Fu Man (`kfm`) first** for IKEMEN GO gameplay, including new bosses, variants and roster members. Test one fighter at a time. Solo artwork and motion review can come first.

1. Run a static [FightCheck scan](https://github.com/open-fighter-labs/fightcheck) and inspect the 63 required sprite IDs, including the 11 throw IDs. Resolve missing poses and check anchors.
2. With Kung Fu Man as P1 and the challenger as P2, check guard, damage, throw action 820, landing and return to control at center and near the edge.
3. Run one clean CPU round with the challenger as P1 against Kung Fu Man. Use level 8 on both sides, Training Room and 99 seconds. Review it separately.
4. Run ten fresh level-8 rounds with five starts per side. Keep losses and draws. No minimum wins. Review missing observations and warnings before moving to roster matchups. Certification is optional.

If the creator explicitly requests another opponent for an early visual review, label it **preview only**. Leave untested checks pending. If stock KFM or IKEMEN GO is unavailable, report the gap without substituting another fighter. Keep KFM out of exported packs and story casts. Browser matches cannot satisfy desktop checks.

## Gameplay evidence

Only for trusted builds and an explicitly requested live test, use `python3 -m fightcheck scan PATH --trusted-game GAME --json` on Linux. Use an isolated environment. The CLI runs a single CPU round. Report static status, runtime warnings and the actual outcome separately. An inconclusive result needs investigation.

Use [Character Engine](https://github.com/open-fighter-labs/character-engine/tree/main/benchmark) for the recorded first round and ten-round evidence when preparing a benchmark handoff. Keep the exact build, settings and logs. A scan, CPU result or signature alone cannot establish native MUGEN compatibility. Never require certification to share a fighter. Pause for review when requested.
