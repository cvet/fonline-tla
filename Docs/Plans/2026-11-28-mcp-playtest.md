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

## Coverage

Engine under test: `3e2b72c5d2` (2026.1.142-dev), with one uncommitted local
Engine patch (see Engine findings). Character names `PlayBot1..3`; the Memory
DB is wiped on every server restart.

| Mechanic | Route | Result |
| --- | --- | --- |
| Login, registration, options, credits screens | real clicks on the Login buttons; `show_screen` for Registration | Pass. Only the 19×19 red button is clickable, not its label. |
| Registration (MCP `register`) and login (`login`, Play button) | MCP, real click | Pass. A loaded critter returns to its start location by design (`PlacePlayerAfterInitialization`). |
| HUD, map, walking, mouse click-to-move, cursor cycling | MCP + screenshots | Pass |
| Character, Inventory, Options, PipBoy, FixBoy, Menu, Credits | `tla_gui_screenshot_test.py` | Pass (7/7), fonts verified visually |
| Dialog, NPC barter, three-state barter | `tla_barter_playtest.py` | Pass |
| SkillBox, Aim, Split, Use, PickUp, Timer, Radio, DialogBox | `tla_context_gui_playtest.py` | Pass (8/8) |
| Elevator (trigger hex 101,43, new Engine trigger semantics) | context runner | Pass after teleporting to a reachable hex (the QA spawn hex 75,78 is an enclosed pocket) |
| Quests: `cassidy_letter`, `arroyo_mynoc_oil`, `den_smitty_robot`, `klam_vaccination` | `tla_quest_runner.py --require-exercised` | Pass (all stages) |
| Equip, reload, stimpak, First Aid, drop/pick, doors, containers, lockpick | MCP | Pass (a keyed fridge answers "Закрыто", lockpick "Попытка взлома безуспешна": by design) |
| Combat vs NPC and mobs, combat messages, death and replication, loot corpse | MCP + screenshots | Pass after the message/HUD fixes below |
| FixBoy craft (recipe 1) | MCP | Pass (items consumed, armor created) |
| Global map travel by real click, zone discovery XP, irradiation indicator | MCP | Pass |
| Perk, TownView, Say screens | `show_screen` | Render. GmTown needs a town context. |
| Sneak | MCP | Stubbed in the game (`sneak_not_implemented_in_game`), as documented |
| Mapper | direct launch | **Fails at startup**, see Engine findings |

Not covered: sound/music (no audio capture), restart persistence (Memory DB),
multi-client play, random encounters entered through the global map, every one
of the 59 trigger handlers.

## Findings and fixes

Project (committed):

1. **DialogBox prompts and answers were empty.** The text lives under
   `[Game, "DialogBoxType::<Name>"]` (answers under a second key); the lookup
   used the decimal hash. New `Dialogbox::GetDialogText/GetDialogAnswerText`;
   `.fogui`, paired `GuiScreens.fos` and the AiControl observation use them.
   Verified: "Вы готовы следовать за QA в пустошь?" with "Да"/"Нет".
2. **HUD weapon wear showed "182%".** `item.Deterioration` is in hundredths of a
   percent; the cell now shows `Parameters::GetDeteriorationProc`.
3. **"Вы были ранены в Вы на 7 жизней".** `Game.ReplaceText` replaces every
   `%s`, so the name filled the hit-location slot too. `ReplaceFirstText`
   fills only the first; verified "ранены в голову на 34 жизней".
4. **`close_screen` with no modal hid the `Game` root** and left a black
   frame. `close_screen`/`hide_screen` now refuse `Login`, `Game`, `GlobalMap`
   and `Wait` (`state_owned_screen`); documented in `AiControlProtocol.md`.
5. `TLA.fomain` additions from the Engine update (see
   [the update plan](2026-11-28-engine-update.md)).

Open, not fixed:

- The combat text "на 34 жизней" is the shipped text key's plural form
  (`{512}`): a text-pack plural issue, left alone.
- Aggro: attacking an Arroyo citizen makes the plasma turret and the group kill
  a level 1 character in two exchanges; treated as design.
- The Global map screen is laid out for 800x600 in the corner of a 1024x768
  window (design, not changed).

Engine (never committed):

- **`Source/Tools/AnimationViewer.cpp` does not compile without `FO_ENABLE_3D`**
  (TLA sets it OFF): the `add_axes` lambda uses `ModelAxisTips`, which exists
  only under `FO_ENABLE_3D`. It breaks `TLA_Mapper` and `TLA_UnitTests` on
  `eac3369a51..3e2b72c5d2`. Local, uncommitted patch: wrap the `AXIS_*`/`ARROW_*`
  constants and the `add_arrow`/`add_axes` lambdas in `#if FO_ENABLE_3D`.
  With it both targets build warning-free. It must go upstream.
- **`TLA_Mapper` aborts at startup** (`VerificationException: Baked output file
  write time is not available`, `BakerDataSource::ResolveFilePath` from
  `ReadAnimationInfo`): an input file (probably from the `.dat` data packs)
  has write time 0. Not investigated further and not proven to be a regression.

## Verification record

- Native: all roles build warning-free with the local Engine patch;
  `TLA_UnitTests.exe` on an idle host: exit 0, 903 cases, 899 passed,
  4 skipped, 1 335 035 assertions passed.
- Bake after the fixes: exit 0, no warnings.
- Static gates (ratchet, nullable, native layout, Engine script checks,
  `Check :: Docs Links`), formatters and `pytest Tools` (220 passed): exit 0.
- Script harness (`LocalTest`) was not rerun after the Dialogbox/ClientMain/
  AiControl edits: they are client-side; the earlier 133/133 predates them.

Qualification limits: Windows x64 MSVC only, one windowed client over RDP,
no audio, no restart persistence, trigger handlers other than the Elevator
were not exercised.
