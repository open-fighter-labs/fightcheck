# Community questions and content ideas

These are drafts. Check each forum's posting and self-promotion rules, disclose involvement, and ask for permission before quoting members or redistributing assets. Follow up with the findings, including false positives. Avoid reviving resolved bug reports to promote the tool.

## Start with a practical demo

**How can a fighter win with missing sprites?**

Show the final HP from [Lumi's match](../examples/open-door.md) beside the four warnings. Compare her own AIR references with the IDs requested by KFM. Show an aligned throw and an affected one when both clips have been checked. End with the smallest test a creator can run on their own build.

**Draft for a creator forum**

> I'm working on an open-source roster checker. One of our fighters beat Kung Fu Man with 485 HP left, but IKEMEN GO reported four missing sprite references during the match. Her own AIR references all resolved. Which throws or custom states do you use to catch this before a release? I'd like to compare our checks with your workflow. A description or a redacted log is enough.

## Questions worth investigating

| Source and concern | Useful walkthrough | Discussion question |
| --- | --- | --- |
| [#2020](https://github.com/ikemen-engine/Ikemen-GO/issues/2020) · A pack of characters showed similar errors with different causes | Compare two diagnoses behind a generic parser message. Explain when to retest on a newer build before editing. | What information saves the most time when several fighters fail at once? |
| [#3231](https://github.com/ikemen-engine/Ikemen-GO/issues/3231) · A player tried sprite conversion before a duplicated localcoord assignment was identified | Show a synthetic broken DEF, the reported line, and a corrected scan. | Which messages have sent you looking in the wrong file? |
| [#4099](https://github.com/ikemen-engine/Ikemen-GO/issues/4099) · Reproduction depended on the other fighter | Compare the same build against KFM and the reported opponent. | What belongs in a useful matchup report? |
| [#1943](https://github.com/ikemen-engine/Ikemen-GO/issues/1943) · A later nightly changed the reproduction result | Compare stable and nightly using the same files and record both builds. | How do you decide which engine versions to support? |
| [Roster Lock](https://github.com/Roster-Lock/roster-lock) · Identifying file changes | Explain a hash, a signed report and a local edit with a harmless example. | When has a build mismatch actually disrupted a tournament or shared roster? |

## Draft for roster builders

> When a character works in MUGEN and fails in IKEMEN GO, what do you check first? I'm testing a read-only tool and want to understand where it could save time. If you have an example, please include the engine build, opponent, first error and what eventually fixed it. Please leave out personal file paths and private downloads.

## Keep a record

Use the [issue form](../.github/ISSUE_TEMPLATE/compatibility.md) for new examples. Track the public source, date, symptom, build, reproduction status, eventual correction and permission for any media. Link related discussions and mark resolved reports as historical. Never identify a creator as responsible from a symptom alone.

The initial [syntax issue review](https://github.com/ikemen-engine/Ikemen-GO/issues?q=is%3Aissue%20label%3A%22group%3A%20syntax%22) included 26 issues. Eighteen from 15 accounts involved fighter errors, crashes or missing characters. Sixteen of those were already closed. This targeted sample documents examples and cannot estimate demand.

For a pilot, invite five roster builders and five creators to diagnose matched cases with their usual workflow and FightCheck in alternating order. Record time to a correct diagnosis, false alarms and voluntary reuse over two weeks. Consider expanding if median time drops 30% with no accuracy loss and five people reuse it. Treat this as a proposed threshold. Ask about signing separately.
