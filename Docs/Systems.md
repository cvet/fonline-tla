# Game Systems

The map of TLA's own gameplay code — what the systems are, where they live, what they talk to, and what
covers them. The engine's equivalent is [its source tree](../Engine/Docs/en/contributing/source-tree/index.md); this file is the layer above it.

Read this before opening a `.fos`. Every module also carries a Russian header block describing itself, so
this map deliberately does not repeat those: it gives the shape, and the headers give the detail.

## How the code is wired

- **No includes.** Baking sees every `.fos`; cross-module calls are `Namespace::Function()`. A file's
  namespace matches its filename, apart from documented exceptions such as `ColorExt` → `Color`.
  Hand-written gameplay code is at the top of `Scripts/`;
  `Core/`, `Generated/`, `Tests/` and `Json/` are separate, and every directory is listed in `TLA.fomain`.
- **Three dispatchers, many subsystems.** `Main` (server), `ClientMain` (client) and `MapperMain` (mapper)
  subscribe to engine events in `ModuleInit` and delegate. Subsystems also register
  their own lifecycle/event handlers; trace their `ModuleInit` registrations.
- **The server is authoritative.** The client queues intent and renders; every state change that matters is
  server-side; client intents arrive through `[[ServerRemoteCall]]`, while
  server events and time events also mutate authoritative state.
- **One thread.** Since `Server.SingleThreadedLogic` was turned on, game logic runs on a single worker and
  scripts take no entity cover. See [the script contract](Scripts.md#single-threaded-logic-and-lifetime).

## The path of one player action

The most useful thing to trace first, because six systems appear in it in order:

1. **Input.** `ClientMain` turns a click into an intent and hands it to `ChosenActions`.
2. **Queue.** `ChosenActions` (client side) holds the action queue, regenerates action points, and sends
   the intent on as a remote call.
3. **Arrival.** `ChosenActions` (server side) receives it and validates the preconditions.
4. **Execution.** `CritterActions` spends AP and performs the real-time act — pick up, move item, use skill,
   reload, attack.
5. **Rules.** `Combat` resolves an attack: hit chance, damage, criticals; `Parameters` supplies every
   derived stat it reads.
6. **Reply.** The result travels back as a broadcast and `ClientMain` animates it via `Animation`.

## Systems

`S` = server, `C` = client, `M` = mapper. "Covered" names an existing harness suite,
not proof of its current pass or completeness. Line/content counts below are the
2026-09-02 routing snapshot, with later module additions; they are not live metrics.
Read the named implementation and tests before making coverage claims.

Deep-dive guides originated at `e2b5b90b0` on 2026-10-24 and were corrected in
the [2026-10-28 review](Plans/2026-10-28-documentation-review.md). They expand
the rows below into contracts, formulas and state machines, with static/runtime
limits and known implementation discrepancies stated explicitly:

| Domain | Deep dive |
| --- | --- |
| Attacks, AP, hit/damage/criticals, critter conditions | [Combat](Combat.md) |
| SPECIAL, skills, perks, experience/levels | [Character](Character.md) |
| Item protos, stacks, slots, containers, deterioration | [Items](Items.md) |
| Barter, caps, traders, FixBoy crafting, repair services | [Economy](Economy.md) |
| Locations, entrances, global-map groups, encounters, cars | [World](World.md) |
| Registration/login, death, replication, Purgatory | [PlayerLifecycle](PlayerLifecycle.md) |
| NPC planes, AI packets, patterns, guards, mercs | [NpcAI](NpcAI.md) |
| Dialog runtime and `.fodlg` format | [Dialogs](Dialogs.md) |
| Quest architecture and quest cards | [Quests](Quests.md) |

### World, travel and locations

| Module | Side | Lines | Entry point | Covered |
| ------ | ---- | ----: | ----------- | ------- |
| `Worldmap` | S | 11 587 | `WorldmapInit` builds the encounter tables | `Test_Worldmap` |
| `GlobalmapGroup` | S/C | 1 745 | `ModuleInit`; `GlobalProcess`, `GroupMove` | — |
| `GlobalMapLocations` | S/C | 220 | `ModuleInit`; known-location list per critter | — |
| `Location` | S | 338 | `ModuleInit`; creation, garbage collection | — |
| `Entrance` | S | 353 | `CritterTransferToMapEntry` | — |
| `MapPreview` | S/C | 156 | `Show`; bounded city/camera view and return to the controlled critter | — |

Random encounters are the heaviest system in the project and are almost entirely table data; see item 1 in
[AuditPlan.md](AuditPlan.md).

`Worldmap::GenerateEncounter` initializes every per-group critter list before population
or inter-group actions, including empty NPC groups. `Test_Worldmap` exercises the real
`desert_12` fixture with NPC/player ordering and an empty NPC group. Assertions distinguish
generated actors from map-authored NPCs; generated locations use the harness cleanup tracker
even when generation throws.

### Combat and critter rules

| Module | Side | Lines | Entry point | Covered |
| ------ | ---- | ----: | ----------- | ------- |
| `Combat` | S | 3 217 | `CombatAttack`, `ApplyDamage` | `Test_Combat` (formula subset) |
| `Parameters` | S/C | 1 626 | `ModuleInit` registers property getters/setters | `Test_Parameters` |
| `CritterActions` | S | 1 054 | called by `ChosenActions`; `ProcessAp` | `Test_CritterActions` |
| `CritterState` | S | 260 | `ModuleInit`; alive/knockout/dead transitions | — |
| `CritterLife` | S/C | 188 | `Critter.Condition` property, `IsAlive/IsKnockout/IsDead`, `SetCondition`, and `Find`-aware critter finders that replace the removed engine condition API | — |
| `CritterActionCalls` | S/C | 100 | `ReceiveCritterAction` RemoteCall, `Game.OnCritterAction`; replaces engine `Critter.Action` | — |
| `CritterDistTiers` | S | 223 | `VisionDist1-3` / `OnCritterAppearedDist1-3`; replaces engine `ShowCritterDist*` | `Test_CritterDistTiers` |
| `NpcPlanes` | S | 1 461 | `ModuleInit`; `ProcessAi` on critter idle | `Test_NpcPlanes` |
| `Animation` | C/M | 924 | `ModuleInit`; `ProcessTactics` | `Test_FalloutAnimation` (client QA) |
| `FalloutAnimation` | S/C/M | 535 | `MapAnimation`; client/mapper `Resolve`, frame selection and splices | `Test_FalloutAnimation` (client QA) |
| `CritterPresentation` | S/M | 67 | `InitPresentation`; condition/property setters, restored entities and mapper views | `Test_CritterPresentation` |

The 2026-09-02 audit identified `Combat` as uncovered. A focused formula suite
now exists; full attack/critical/animation behavior still needs broader tests
and player checks. Items 2 and 7 in the historical plan discuss that module.

### Player intent and lifecycle

| Module | Side | Lines | Entry point | Covered |
| ------ | ---- | ----: | ----------- | ------- |
| `ChosenActions` | S/C | 1 343 | `ModuleInit`; `ChosenProcess` | — |
| `Main` | S | 1 584 | `ModuleInit` — the server event dispatcher | — |
| `ClientMain` | C | 1 734 | `ModuleInit` — the client event dispatcher | — |
| `PlayerRegistration` | S/C | 560 | `ModuleInit`; login and registration | `Test_PlayerRegistration` |
| `Replication` | S | 519 | death, respawn, permanent death | — |
| `MoveCursor` | C | 182 | `ModuleInit`; the move hex under the mouse | `Test_MoveCursor` |

The cursor is spread over several places. The right button cycles `Gui::Cursor` (`GuiScreensExt::NextCursor`:
move, attack when a weapon is active and no battle timeout runs, action); the left button acts by mode in
`GameLMouseDown` of `Gui/Game.fogui`. `MoveCursor` draws the move hex in two parts around the map sprites, a
cross on an unreachable hex and the step count while Shift is held; the `Cursor` screen (`Gui/Cursor.fogui`)
draws the arrow cursors and, in attack mode, the hit chance from `ClientMain::ToHit`. The action cursor opens
the `DropMenuHandler` menu over a critter or item when the left button is held (`Core/FixedDropMenu`).

### Interaction

| Module | Side | Lines | Entry point | Covered |
| ------ | ---- | ----: | ----------- | ------- |
| `Dialogs` | S/C | 951 | `RunDialog`, `SpeechAnswer`, `CloseDialog` | — |
| `Dialog` | S | 1 293 | `DialogDemand` / `DialogResult` handlers | — |
| `NpcDialog` | S | 376 | per-NPC dialog helpers | — |
| `Barter` | S | 404 | `ProcessBarterNpcOffer` | `Test_Barter` |
| `FixBoy` | S/C | 1 548 | `InitFixBoy` builds the recipes; `Rpc_CraftItem` | — |
| `ClientItems` | S/C | 649 | `ModuleInit`; inventory and container UI | `Test_ClientItems` |
| `Item` / `ItemMovement` | S | 244 / 312 | doors, holodisks, deferred destroy, moves | — |

`Dialogs` is the engine-facing core (contexts, demands, results); `Dialog` is the library of authored
demand/result handlers that content calls by name. Content lives in `Dialogs/*.fodlg`.
`Dialogs::GetTalkDistance` is the single talk-range rule: the addressed NPC's `TalkDistance` (or
`Dialog.TalkDistance`) plus the initiator's `Multihex`. The client approach in
`ChosenActions::ChosenTalkNpc`, the server check in `Dialogs::IsCrittersCanTalk` and the QA talk
diagnostic in `DropMenuHandler::StartDialog` all use it.

Held-item use goes through `Parameters::UseMainItem` and `CritterItem::GetActiveMode`: a non-weapon
derives its use mode from `IsCanUse`/`IsCanUseOnSmth` (`CritterItem::GetItemActiveMode`), so the default
weapon `Mode` zero does not hide the use action and only weapons and empty hands switch modes. The
main-hand panel draws the same mode; with an empty hand it shows the unarmed attack from
`HandsProtoItemId`/`HandsItemMode`. `CritterActions::IsUseItemCapabilityAllowed` admits a self target
for `IsCanUse` or `IsCanUseOnSmth` (drugs and medical kits target the user too); an external target
needs `IsCanUseOnSmth`. `Main::CritterUseItem` routes medical kits through the ordinary First Aid/Doctor
event after the item-use notifications; the item-use AP cost is charged once and the skill handler owns
kit bonuses, consumption, healing and cooldowns.

### Infrastructure

| Module | Side | Lines | Entry point | Covered |
| ------ | ---- | ----: | ----------- | ------- |
| `Tla` | S/C | 670 | shared enums, action codes, small helpers | — |
| `Stdlib` | S | 404 | string and array helpers | `Test_Stdlib` |
| `Messaging` / `MsgStr` | S/C | 450 / 1 176 | player-facing text and text-pack keys | — |
| `Testing` | S | 298 | the script harness; `Testing.Enabled` turns it on | — |
| `Json` / `JsonTokenizer` / `JsonMisc` | S/C/M | 1 355 / 378 / 123 | JSON values, parser and serializer (resource configs, agent tool arguments) | `Test_Json` |
| `AiControl` | S/C | 2 477 | the automation bridge over the Engine agent host; see [AiControl.md](AiControl.md) | — |
| `MapperMain` | M | 1 824 | `ModuleInit`; editor tabs and tools | — |

## Where the content lives

| Kind | Path | Count | Convention |
| ---- | ---- | ----: | ---------- |
| Dialogs | `Dialogs/*.fodlg` | 859 | location prefix — `arroyo_`, `den_`, `ncr_`, `vc_`, `nr_`, `sf_`, `redd_`, `klam_`, `bh_` |
| Items | `Items/*.foitem` | 813 | plus `Items/Static/` (3 848 scenery), `Custom/`, `Explode/`, `Flying/` |
| Critters | `Critters/*.focr` | 531 | |
| Maps | `Maps/*.fomap` | 275 | |
| Texts | `Texts/*.{russ,engl}.fotxt` | 6 packs | parity guarded by `Tools/ContentQuality` |
| GUI | `Gui/*.fogui` | 32 screens | generates `Scripts/Generated/GuiScreens.fos` |

Location and quest scripts follow the same prefixes as the dialogs — `MapModoc.fos`, `NcrPoliceman.fos`,
`KlamCowboy.fos` — 91 modules in all. They are content, not systems: each one drives one place.

## Where to start reading

- Changing a rule (damage, skills, AP): `Parameters` first, then `Combat` or `CritterActions`; contracts and formulas in [Combat](Combat.md) and [Character](Character.md).
- Changing what a player can do: `ChosenActions` on both sides, then `CritterActions`.
- Adding to a place: find the location module by prefix, and its dialogs by the same prefix; quest wiring in [Quests](Quests.md).
- Adding an NPC behaviour: `NpcPlanes`, then the pattern modules (`Pattern*`); the plane model in [NpcAI](NpcAI.md).
- Adding a check or effect callable from a dialog: `Dialog`, which is the authored handler library; format and runtime in [Dialogs](Dialogs.md).
- Items, inventory, crafting or trade changes: [Items](Items.md) and [Economy](Economy.md) first.
- Death, respawn, or account flow: [PlayerLifecycle](PlayerLifecycle.md).
- Verification: [BuildAndLaunch](BuildAndLaunch.md#select-verification-by-the-change)
  selects focused checks or `Verify :: All` for broad integration.
