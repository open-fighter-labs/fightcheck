# The Open Door · Six fighters, two runs

Every fighter reached a KO in both runs. Five builds lack standard reaction sprites. During the second run, Lumi won with 485 HP left while the engine logged four missing references. A win alone would have hidden a compatibility problem.

| Fighter | Static | Get-hit keys | First winner | Second winner | Final HP in run two, fighter / KFM |
| --- | --- | ---: | --- | --- | --- |
| Arin Vale, revised | Pass | 63/63 | Arin | Arin | 623 / 0 |
| Tavi Rook | Warn | 0/63 | KFM | Tavi | 305 / 0 |
| Vesper | Warn | 0/63 | KFM | KFM | 0 / 68 |
| Mara Quell | Warn | 0/63 | KFM | Mara | 165 / 0 |
| Oren Toll | Warn | 0/63 | Oren | Oren | 508 / 0 |
| Lumi Ash | Warn | 0/63 | Lumi | Lumi | 485 / 0 |

[Download the evidence](open-door.json). Each folder has a file inventory and build hash. The runtime object holds run two, with engine warnings. The firstRun object preserves the first outcomes before warning capture was added. Both runs used the Python adapter on Linux, Training Room, challenger on P1, Kung Fu Man on P2, AI 8 on both sides and a 99-second timer. Each engine process returned success with a fresh single-round result. The outer Xvfb helper could not start its server here and returned an error on cleanup. We separately confirmed a third Lumi round through the CLI with SDL_VIDEODRIVER=offscreen, which exited successfully. No visual assertions were made.

## What to fix first

1. For the five original builds, supply the 63 reaction keys with the intended positions for each axis. Test a controlled KFM throw and review the pose, release, fall and recovery. The AIR files reference existing sprites in all six cases. An opponent can ask for additional sprites when controlling the victim.
2. Lumi's second round reported missing sprites 5010,10, 5010,20 and 5030,0 in KFM action 1025, and 5010,0 in action 1027. All six second rounds also logged a KFM state 1027 controller parameter warning. Keep this separate from the fighter's static result.
3. Review the empty victory state 180 and P2Dist X range expression in each original build. Both patterns were present in an earlier Arin build. Use an explicit state controller and separate lower and upper comparisons, then retest in MUGEN 1.1.
4. Arin uses the later signed revision. The other five are the original playable builds. During this study the original six-character pack was left unchanged. These two runs do not measure balance or grant certification. MUGEN match completion remains untested here.

To reproduce, supply your own extracted roster and compatible game, then run the live command in the [README](../README.md) twice. Match outcomes can vary. Compare build hashes first. A different asset release, opponent or engine can change the result.
