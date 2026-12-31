# Engine 2026.1.306 integration plan

**Goal:** Update the project checkout and adopt the incoming Engine range
`cf15431547` (2026.1.248-dev) to `8428e8c677` (`origin/master`, 2026.1.306-dev).
The first pass on 2026-12-28 stopped at `f3b42dc1bf` (2026.1.296-dev) before any native
build; 2026-12-30 went through `ec8d56fa41` (2026.1.304-dev, stage 1) to the tip.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-20-engine-update](2026-12-20-engine-update.md), Engine
changelog sections 2026.1.248 - 2026.1.306 (`Engine/Docs/en/reference/changelog.md`).

## Constraints and decisions

- Engine `master` has no local commits and is fast-forwarded to `origin/master`.
- No Engine commit, no root commit and no push without the owner's request.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout.
- Two stages, because .305 needs a script migration and .304 does not: the migration notes of every version were read (checklist below);
  the compiler and the baker confirm them.

## Incoming migration checklist

| Version | Change | Project action |
| --- | --- | --- |
| .248 | `Render.ModelQuality`, `Render.ModelDisableShadows` required by the config bake | `TLA.fomain`: `0` / `False` (fixed rendering; TLA builds without 3D) |
| .249, .256 | `Game.GetFrameRateCap` / `SetFrameRateCap` | none (new optional API) |
| .256, .261 | `Application` main loop, `BeginFrame`/`EndFrame` private | none (`SourceExt` has no loop) |
| .259 | `ManagedScript.InterpreterOnly`; Web needs native WebAssembly exceptions | the config bake requires it: `TLA.fomain` sets `False`; CI builds a Web client with the Engine toolchain, not checked locally |
| .263 | Every compiler warning in an Engine target is an error, also in `AddEngineSources` files | build `SourceExt`; fix what the compiler reports |
| .271 | `Game.SetUserConfig` throws when the write fails | review `UserOptions::Save` |
| .271 | Client `Map.GetPathLength` returns 0 for the same hex with `cut <= 0`; the server method did not change | review the client callers |
| .271 | No post-setters on engine ID lists; `Server_Game_Get*` native return types; text fallback for prototypes | none: no such callbacks or native calls; `russ engl` has no fallback |
| .282 | Only the Engine fires an `ExportEvent` (native API); `UnsubscribeEvent` owner | none (`SourceExt` does not use them) |
| .285 | `Network.UdpWindowSize` default 65536 -> 1048576 | `TLA.fomain` carried the old default: set 1048576 (below 1024 packets of 1200 bytes) |
| .288 | `Server.MoveBridgeCatchUpMaxMs` | `TLA.fomain`: 2000 (Engine default) |
| .290 | `.fotxt` entries name their collection and language through a section | convert `Texts/*.fotxt` with the Engine converter; baked texts must stay identical; check the project text tools |
| .292 | AngelScript, SPARK, WebSocket++ from engine-maintained forks | none |
| .297, .298, .302, .303 | Client map rendering and movement of other critters | rebuild; visible client check |
| .299 | Client `Map.GetItemsOnHex` no longer returns fading items | none: every caller is server code |
| .300 | The client restarts itself after an update; optional `Updater` texts | none required; without the texts the messages stay English, as before |
| .305 | Equipment slots, container sections and inventory visibility move to the project | see [Equipment slots](#equipment-slots-20261305) |
| .306 | Documentation only | none |
| .271, .282, .293, .305 | Compatibility markers and generated bindings | rebuild and rebake everything |

## Steps and acceptance

- [x] Fast-forward Engine, convert texts, add settings.

Stage 1, Engine `ec8d56fa41` (2026.1.304-dev, pinned by the owner's commit `a5bcc959f`
before any build or bake):

- [x] Build all native targets without warnings.
- [x] Bake without warnings; baked texts identical to the previous bake.
- [x] `TLA_UnitTests` executed; script harness `COMPLETE` without failures.
- [x] Static gates: ratchet, nullable, engine script checks, native layout, pytest, formatters, docs links.
- [x] Live client smoke against ServerHeadless.

Stage 2, Engine `8428e8c677` (2026.1.306-dev, equipment slots move to the project):

- [x] Apply the slot migration, rebuild, rebake, repeat the checks of stage 1.
- [x] Owning documentation updated (Items, Scripts, NativeExtensions, ContentWorkflow, BuildAndLaunch).

## Equipment slots (2026.1.305)

- New module `Scripts/Equipment.fos` owns `Item.CritterSlot` (same name, values and
  legacy rename rules, `PublicSync Persistent`), `ChangeItemSlot` with the former swap
  and event order, and the project event `Game.OnCritterItemMoved(cr, item, fromSlot)`,
  so `ItemMovement` keeps its handler.
- `ItemStacks` owns `Item.ContainerStack` (same name, `Server`, `Persistent`; the `Common`
  declaration from the Engine migration notes is rejected by the metadata baker: "common
  mutable property must have sync type", and only the server reads it), section lookup
  `GetItems(cont, stackId)` and `FindItem(cr, pid)` in place of `cr.GetItem(pid)`.
- `SourceExt/ServerExtension.cpp` claims the inventory visibility rule: every slot except
  `Inventory` is public, as `Critter.CritterSlotSendData` said. The three
  `Critter.CritterSlot*` settings are removed.
- Observers get the slot change through the existing `ReceiveCritterAction` call with
  `CritterAction::MoveItem`. The owner never animated it, so no call goes to the owner.
- Maps arm their NPCs (owner's decision, 2026-12-31). `Maps/*.fomap` author
  `CritterSlot = Main/Secondary` on 431 items, but the old Engine reset the slot while
  generating a map, so they were never equipped. Now the 270 weapons in critter
  inventories go into the authored hand; the other 100 inventory items are ammo, keys and
  the like, which would leave the NPC unable to attack, and 61 items lie in containers.
  `Item.HomeSlot` keeps the hand on the item instead of `FavoriteItemPid`, because
  `FavoriteItem` enforces favorites in combat and on dead critters, which would swap
  weapons mid-fight and hide them from looting. NPCs with bags are unaffected. Critters
  already saved in a persistent world get the weapons only when their map is regenerated.
- Known and unchanged: `ItemMovement::OnCritterItemMoved` returns when `Ownership` is
  `Nowhere`, and an item leaving a critter always is, so `OnDropItem`,
  `OnSomeCritterDropItem`, `OnCritterItemOut` and `OnCritterDrop` never fire. The old
  Engine called the handler in the same state. Not part of this update.

## Verification record

Logs are in `Workspace/2026-12-28-engine-update/`.

The first native build (2026-12-28) was stopped at the owner's request during code
generation and gave no result. The next one (2026-12-30) made no
progress for five hours: the Engine enables `EnforceProcessCountAcrossBuilds`, whose
machine-wide counter was held by stalled builds of other checkouts. Local builds pass
`-p:UseMultiToolTask=false -p:EnforceProcessCountAcrossBuilds=false` with an explicit
thread limit.

| Check | Result |
| --- | --- |
| Text baseline | the old Baker (2026.1.248) baked the old sources into `baking-old`: 22 text files, exit 0 |
| `convert_fotxt_syntax.py --check Texts` | exit 0 after the conversion (one section line in each of 12 files) |
| `pytest Tools` (two parts) | 101 passed, 13 subtests; `AiControlMcp` 128 passed, 76 subtests |
| Ratchet, nullable validator, engine script checks, native source layout | exit 0, nothing above the baselines |
| Native build of 8 targets on `ec8d56fa41` | exit 0, no warnings; `TLA_UnitTests` first failed with "The paging file is too small" (machine out of commit memory), the retry with `CL_MPCount=3` passed |
| Bake on `ec8d56fa41` (separate output directory) | exit 0, no warnings; 22 text files identical to the baseline |
| Script harness on `ec8d56fa41` | `COMPLETE: 137 passed, 0 failed, 0 skipped`, exit 0, no exceptions |
| Static gates and `pytest Tools` on `ec8d56fa41` | exit 0, nothing above the baselines; 101 and 128 passed; docs links 0 findings |
| `TLA_UnitTests` on `ec8d56fa41`, 4 shards, `--order decl` | 1156 cases: 1151 passed, 4 skipped, 1 failed: `ClientUpdaterReconnectsAndResumesWhenTheServerComesBack` missed its 40 s deadline while other builds held the CPU at 100 %; 3 isolated reruns passed |
| Live smoke on `ec8d56fa41` | run 1: the playtest did not enter the game because the server rejected the generated name (`Up658187`); run 2 with a letters-only name: `smoke_ai_control_mcp.py`, `tla_mechanics_playtest.py --register`, `tla_gui_screenshot_test.py` (7 screens) exit 0; client and server exit 0 |
| Script compilation on `8428e8c677` | exit 0, no warnings |
| Forced bake on `8428e8c677` | exit 0, no warnings; 22 text files identical to the baseline |
| Static gates and `pytest Tools` with the slot migration | exit 0, nothing above the baselines; 101 and 128 passed; changed files formatted |
| Native build of 8 targets on `8428e8c677` | exit 0, no warnings |
| `TLA_UnitTests` on `8428e8c677`, 4 shards, `--order decl` | 1158 cases: 1154 passed, 4 skipped, 0 failed; exit 0 |
| Script harness on `8428e8c677` | run 1: server start failed with "Highest callback already added" (`Equipment` and `ItemStacks` both claimed `Highest` on `OnItemInit`; `Equipment` now uses `High`); run 2 after the rebake: `COMPLETE: 142 passed, 0 failed, 0 skipped` with 5 new `equipment.*`, exit 0, no exceptions |
| Live smoke on `8428e8c677` | the same three tools exit 0; client and server exit 0 |
| Two clients on `8428e8c677`, one changes equipment, one watches | runs 1 and 2 never reached the check: both clients share one session file, the Engine reported it in a modal dialog, and the client waited for an answer; run 3 with `Common.ReportedErrorDialog=False`: PASS. Pistol, armor, displaced and swapped weapons, drop and undressing: slots right for the owner, model and weapon right in screenshots of both clients; all processes exit 0 |
| NPC weapons from maps, scripts only (after the rows above) | compiled and baked without warnings; harness `COMPLETE: 145 passed, 0 failed, 0 skipped` with 3 more `equipment.*` (one on the generated map `q_warehouse5`), exit 0; static gates and `pytest Tools` exit 0; temporary diagnostics showed 35 weapons taken in hand in a test run, no rejection by model and no later removal; in the client on `arroyo_temple_entrance` a guard holds the flamer and a warrior the 10mm SMG |
| Not checked | NPC combat with these weapons and its balance; Web client, Linux and Android builds, packages, Mapper by hand, upgrade of a persistent database saved by the old Engine |
