# MCP playtest of all game mechanics

**Goal:** Drive a real standalone TLA client through the AI-control MCP bridge,
look at the screenshots of every mechanic, and fix the defects found in the
project (scripts/content) or, when the cause lies there, in the Engine.

**Requirements:** [AiControl](../AiControl.md), [protocol](../AiControlProtocol.md),
[BuildAndLaunch](../BuildAndLaunch.md#select-verification-by-the-change),
[the Engine update plan](2026-11-28-engine-update.md) (fonts migrated there are
visually unverified until this run).

## Constraints and decisions

- Owner authorization for this task: run the full playtest, fix findings in the
  project or Engine at my discretion, **commit the project myself**, **do not
  commit the Engine**, and update the Engine during the run. No push.
- A fix that needs an Engine change is made as an uncommitted Engine edit only
  when no project-side fix exists; it is listed below as an Engine finding and
  never committed (the submodule is only fast-forwarded to upstream).
- QA-gated commands (`qa_*`) are fixtures: they prove the path after injection,
  not ordinary player acceptance. Restart persistence is out of scope (default
  Memory DB).
- Host: Windows x64 MSVC, windowed client over RDP, one persistent
  `TLA_ServerHeadless` (`LocalTest`, QA on, no inactivity disconnect), Russian
  client text. Screenshots are TGA in ignored `Workspace/mcp-playtest-20261128/`,
  viewed as PNG.
- The MCP adapter is not registered in this session; the same adapter is driven
  over stdio from private scripts in the workspace (`pt.py`), which call the
  adapter's `tla_*` tools.

## Coverage (checklist, filled in as the run proceeds)

Pending.

## Findings and fixes

Pending.

## Verification record

Pending.
