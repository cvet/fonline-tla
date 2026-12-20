# Engine 2026.1.247 integration plan

**Goal:** Update the project checkout and adopt the incoming Engine range
`53810ecb71` (2026.1.217-dev, the committed pin) to `5469504a5f` (`origin/master`,
2026.1.247-dev), including the AiControl to agent interface migration and the move of
the visibility hooks to `ServerEngine::Hooks`. The first pass stopped at `64437d1311`
(2026.1.236-dev); the second pass (2026-12-21) added `.237` and `.238`; the third pass
(2026-12-22) added `.239` - `.245`; the fourth pass (2026-12-22 to 2026-12-23) added `.246` and
`.247`.
Every later pass amends the same unpublished root commit.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-14-engine-update](2026-12-14-engine-update.md), Engine
changelog sections 2026.1.218 - 2026.1.247 (`Engine/Docs/en/reference/changelog.md`),
[agent host guide](../../Engine/Docs/en/how-to/project/agent-host.md) and
[agent protocol](../../Engine/Docs/en/how-to/agent-protocol.md).

## Constraints and decisions

- Root `master` was fast-forwarded `bf824dc1 -> b9fecbe8` (`origin/master`, pin
  `53810ecb71`). Engine `master` held one unpublished owner commit `492080c496`
  (AGENTS.md attribution rule) on top of `5add4ccd03`; it was rebased onto
  `origin/master` as `0367e0fe04` (Engine rule: rebase unpublished work). Upstream
  did not touch `AGENTS.md` in the range, so the content is unchanged. On the second
  pass it was rebased again onto `ef2af06686` as `ebae6e7cdd`, on the third onto
  `4ec26003bf` as `b75ee5fb5f`, on the fourth onto `5469504a5f` as `984d8de825`.
- No new Engine commit and no push. The root commit was made on the owner's request
  and amended on every later pass (unpublished). No `Co-Authored-By`/attribution lines
  anywhere.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout. `VERSION` is generated, never hand-edited.
- One jump to the tip instead of per-chunk builds: every version's migration notes
  were read (checklist below) and the baker/compiler error list confirms them.

## Incoming migration checklist

| Version | Change | Project action |
| --- | --- | --- |
| .218 | AiControl listener removed; agent interface (`FO_AGENT_INTERFACE_ROLES`, `Agent.*`, `Game.Agent*`, `fonline-agent/1`) | CMake option, `TLA.fomain`, `Scripts/AiControl.fos`, `Tools/AiControlMcp` transport, docs |
| .218 | WebSocket handshake requires the `binary` subprotocol | none (Engine client) |
| .219-.221 | agent fixes | none |
| .222 | `View.DepartedMapRetainTime`, `View.MapArrivalFrameBudget` (default 0 keeps behavior); `MapView::LoadStaticData` replaced | the config bake requires both: `TLA.fomain` sets `0`/`0`; `SourceExt` does not call `LoadStaticData` |
| .223-.225 | language fallback, ping during arrival, updater pacing | none |
| .226 | `Network.UdpResendTimeout` -> `Network.UdpResendMargin` + `Network.UdpMaxResendTimeout` | `TLA.fomain`: margin 150, max 5000 |
| .227-.229 | tests/Xcode | none |
| .230 | overrun log aggregation, log line formats | check project log parsers |
| .231 | `Common.ReportedErrorDialog` | `TLA.fomain` after `Common.FatalOnReportedError` |
| .232 | `Agent.MaxRunningOperations`, agent resource waits, mapper export | `TLA.fomain` |
| .233 | `Critter.LeaveOffMapGroup()` | none (new optional API) |
| .234-.236 | agent slots, Mono, Clang TSA | none |
| .237 | Optional Native scripting backend (`FO_NATIVE_SCRIPTING`, default `OFF`); `NativeScript.*` settings required by the config bake | `TLA.fomain`: the seven `NativeScript.*` settings with the Engine example values; backend stays off |
| .237 | `Check*VisibilityHook` engine hooks removed; `ServerEngine::Hooks` (`ServerHooks`) with one owner per rule, unowned = everything visible | `SourceExt/ServerExtension.cpp` registers its critter and item rules in `ServerInitHook`; TLA never implemented the map-view hooks, whose old stubs also admitted everything |
| .237 | `SetRemoteCallHandler(name, handler, replace)` -> `RemoteCallHandlerMode`; ground-band sprite drawing fix | none (`SourceExt` does not call it) |
| .238 | Item `TriggerPolicy` (default `GroupBoundary` keeps behavior); compatibility marker `0 0 99` | rebuild and rebake |
| .239-.241, .244 | CI, unity build, audit baselines; revert of the `.237` ground bands | none |
| .242 | `Render.ModelDirectDraw` removed: any assignment fails settings load; standing multihex critters are cut into body strips, flattened models into ground bands | `TLA.fomain` drops `Render.ModelDirectDraw = False` (the only use; `False` had the current behavior) |
| .243 | `NetMessage::AddCritter` carries the master ID; compatibility marker `0 0 100` | rebuild and rebake; no project decoder of that message |
| .245 | OpenGL sampler units, flat sprites drawn once, top-down effect coordinates | none; visible client check |
| .246 | `Game.DrawMountedCritter3d`; endless Effekseer emitters advance by one prewarm interval after a long pause | none: no Effekseer effects and no 3D critter preview in TLA; rebuild and rebake |
| .247 | The client map takes every whole `Hex.ScrollFixedDt` step of a frame, so scrolling and zoom keep their configured speed below 100 FPS; `Hex.ScrollFixedDt` must be positive | none: `Hex.ScrollFixedDt = 10`; `Hex.ScrollSpeed`/`Hex.ZoomSpeed` stay as configured (owner decision if they feel fast) |
| .247 | `Map.MoveScreenToHex` centers on the visual center of the hex and adds `HexOffset` instead of subtracting it | none: `InputHandler` (Home, Scroll Lock), `GuiScreensExt::OnMapView` and the mapper test pass plain hex and `HexOffset` without a workaround |
| .247 | `MapView::GetCenterRawHex` removed; `FO_TEST_SHARD_COUNT` for `RunUnitTests` | none (`SourceExt` does not call it; CI keeps one process) |

## Agent interface design

- CMake: the project option `TLA_AI_CONTROL` (kept, default `ON`) now selects
  `FO_AGENT_INTERFACE_ROLES "Client Mapper"`, the translation the migration record
  gives for `FO_AI_CONTROL=ON`; `OFF` selects an empty list. Keeping the project name
  avoids a stale `-DTLA_AI_CONTROL=OFF` release configuration silently turning the
  host on. The server role is a separate future choice.
- Settings: project `AiControl.Enabled/Host/Port/PortStride/Token/MaxQueuedCommands/
  MaxEvents` are removed in favor of the Engine `Agent` group with the same values
  (`Agent.Port = 43011`, `Agent.MaxQueuedOperations = 64`, `Agent.MaxEvents = 512`).
  Project-owned `AiControl.ObservationInterval`, `MaxObservedEntities`,
  `SkipRosterOnLogin`, `ProfileObservationThresholdMs`, `CaptureRawInputEvents` and
  `AllowQaCommands` remain.
- Script: the observation becomes the resource `tla://observation`; each event becomes
  topic `tla.<type>` with the unchanged event object as data; every command type
  becomes a tool `tla.<type>` (`qa_*` in scope `develop`, `environment_query` in
  `observe`, the rest `control`). One shared handler reads the tool name from
  `Game.AgentGetCallInfo`, decodes the former command slots from the arguments and
  runs the unchanged `ExecuteCommand`; it then pushes the former `command_completed`
  event (the old Engine listener emitted it) and finishes the operation.
- Python: one shared transport module speaks `fonline-agent/1` and returns the
  former result shapes (`observe`, `events`, `act`, `status`, `ping`) so the MCP
  adapter, runners and tests keep their logic. Embedded client ports follow the
  Engine rule `Agent.Port + index * Agent.PortStride`.

## Additional findings

- `Scripts/Json/Json.fos` did not consume the `}` of an empty nested object, so the
  enclosing object ended there and lost every later key. `Game.AgentGetCallInfo` of a
  call without arguments is exactly that shape (`"arguments":{}` sorts before `"tool"`),
  so every command tool read an empty type and failed with `no_chosen`; the first live
  smoke (`smoke-live-run1.log`) shows it. The parser now consumes the brace; the
  harness suite `Scripts/Tests/Test_Json.fos` pins it. No shipped JSON resource
  (`CritterTypes`, `CraftRecipes`, `BagsConfig`, `TraderTable`) contains an empty
  object, so their parse results do not change. The module header now states the
  lifetime of its only global (`undefined`), as `MutableGlobalsAllowedNamespaces`
  requires for a touched namespace.
- `Format :: Prototypes` moves `PicInv` in 509 `Items/*.foitem` files to the
  declaration order of `Scripts/ItemProps.fos`, where `10de461e` (Engine 2026.1.217
  update) moved the property without reformatting the prototypes. The change is a pure
  line move (509 insertions, 509 deletions, all `PicInv`); `Verify :: All` includes
  this formatter, so the result is kept.
- `ident` has no script constructor from `int64`; the identifier reader assigns
  `ident.value`, as `ConsoleCommands` does.
- Engine unit test `DataBaseStopRequestOutrunsThePanicOfAFailureMetWhileCommitsAreInactive`
  (from `e2b4bd059f`, already in the old pin; the range only changed two log levels in
  `DataBase.cpp`) is timing-sensitive: it needs a 1 ms sleep plus the destructor to beat
  a 10 ms poll. On this machine at 100 % CPU load (other processes) it failed 11 of 20
  isolated runs. Engine-owned; not changed here.
- Engine unit test `ClientUpdaterKeepsASlowUdpDownloadAliveAcrossPingIntervals` (`.225`)
  fails intermittently at the same load with a ping timeout: it passed in the first pass
  and failed in the second and third. In the fourth pass it passed 5 of 14 runs, with
  failures also alone and at high process priority. The machine never was idle, so load is
  the likely but unproven cause. The range
  `ef2af06686..5469504a5f` does not change the updater, UDP or client connection sources,
  and no project change reaches them. Engine-owned; not changed here.
- Engine unit test `MapViewItemHitTestingCanSelectTransparentEggOccluders`, section
  `BoundedViewCanScrollWithoutMovingVisibility`, became sensitive to the frame time in
  `.247`: its ten frames now scroll up to 120 px each instead of 12 px, and beyond about
  300 px (frames longer than about 26 ms) the camera reaches the scroll area edge, so the
  later resize to 480 px moves it. It failed in parallel shards and passed 16 of 16 alone.
  Engine-owned; not changed here.
- Catch2 shuffles tests by default, and shards with different seeds overlap and miss tests.
  The third-pass shard script had this defect; it now uses `--order decl` and compares the
  test names of the shards with the full list. The Engine's new `FO_TEST_SHARD_COUNT` path
  (`BuildTools/cmake/RunTestExecutable.cmake`, `.247`) passes neither `--order` nor
  `--rng-seed` and has the same defect. Engine-owned; TLA does not set the variable.
- `frontend.capture` fails inline for a 1024x768 map frame: the PNG is about 1 MB and the
  Engine limit is 600 KiB. `maxSide` 640 or `path` works; `AiControlProtocol` says so.
- The `.242` critter strips do not reach TLA: no script, prototype or map assigns a
  non-zero critter `Multihex` (`CritterTypes.json` only stores the value), and no critter
  prototype uses an `.fo3d` model.
- Starting the server from a path with another drive-letter case (`C:/` against `c:/`)
  makes the baker see a changed content selection and rebake everything. Test runs use
  one spelling of the working directory and `--Baking.PrebakeOnStartup False` on a
  finished bake; the harness then takes under a minute.

## Steps and acceptance

- [x] CMake option, `TLA.fomain` settings; configure.
- [x] `Scripts/AiControl.fos` agent port; compile scripts.
- [x] Python transport port and unit tests.
- [x] Engine tip: Baker, BakeResources, all native targets, script compile, warning-free.
- [x] `TLA_UnitTests`, script harness `COMPLETE`, static gates (ratchet, nullable, engine script checks, layout, pytest, docs links).
- [x] Live agent smoke: client with `Agent.Enabled`, `smoke_ai_control_mcp.py`, mechanics playtest, GUI screenshot matrix.
- [x] Documentation: AiControl, AiControlProtocol, Systems; BuildAndLaunch needs no change.
- [x] Second pass: Engine `ef2af06686` (2026.1.238-dev), `NativeScript.*` settings,
  visibility rules moved to `ServerEngine::Hooks`, rebuild, rebake, harness, live smoke.
- [x] Third pass: Engine `4ec26003bf` (2026.1.245-dev), `Render.ModelDirectDraw` removed,
  rebuild, rebake, native tests, harness, static gates, live smoke.
- [x] Fourth pass: Engine `5469504a5f` (2026.1.247-dev), no script or setting changes,
  rebuild, rebake, native tests, harness, static gates, live smoke with camera and OpenGL.
- [x] Root commit (owner-authorized; no push), amended by every later pass. The
  gitlink points at the local Engine commit `984d8de825`, which exists only in this clone:
  push Engine `master` before the root commit.

## Verification record

Logs are in `Workspace/2026-12-20-engine-update/`.

| Check | Result |
| --- | --- |
| `cmake --preset auto` | exit 0; `Agent interface: Client with scope mask 15`, `Mapper with scope mask 15` |
| Native build `TLA_Baker TLA_ASCompiler TLA_ServerHeadless TLA_Server TLA_Client TLA_Mapper TLA_UnitTests` | exit 0, no warnings |
| `BakeResources` | first run: `Uninitialized client setting View.MapArrivalFrameBudget` / `View.DepartedMapRetainTime`; second: `No matching signatures to 'ident(int64)'` in `AiControl.fos`; after both fixes and the Json fix: exit 0, no warnings or unknown settings |
| `TLA_UnitTests.exe` | run 1 (cwd `Binaries/Tests-Windows-win64`): 1049 passed, 4 skipped (1053), 2506776 assertions, exit 0. Run 2 (cwd repository root): fatal `Database panic shutdown timed out` in the DataBase test above, exit 1; 20 isolated reruns of that case: 9 passed, 11 failed |
| Script harness (`--ApplySubConfig LocalTest --Testing.Enabled True --Common.FatalOnReportedError True`) | before the Json fix `COMPLETE: 134 passed, 0 failed, 0 skipped`, exit 0; after it `COMPLETE: 137 passed, 0 failed, 0 skipped` (3 new `json.*`), exit 0, no exceptions |
| `pytest Tools -q` | 229 passed, 89 subtests passed |
| `pytest Tools/AiControlMcp -q` | 128 passed, 76 subtests passed |
| Script quality ratchet, nullable markers/validator/placement/coverage, engine script checks, native source layout, docs links | all exit 0, no findings above baselines; docs: 79 files, 0 findings |
| `Format :: All` | idempotent after the `PicInv` move above; `git diff --check` clean |
| `smoke_ai_control_mcp.py --static-only` | PASS |
| Live smoke, run 1 (persistent ServerHeadless + windowed client, `--Agent.Enabled True`) | transport, observe, events, status OK; `clear_actions` failed with `no_chosen` (Json bug) |
| Live smoke, run 2 (same setup, fixed bake) | PASS, including `command_completed` |
| `tla_mechanics_playtest.py --register` | `ok: true`: register, enter game, observe (5 critters, 6 items), reachability probe 3/11 through `environment_query` with string identifiers (map id `10000000004`), navigation moved; no findings |
| `tla_gui_screenshot_test.py` | verified: Options, Inventory, Character, PipBoy, FixBoy, Menu, Credits; `tla.save_screenshot` calls appear in the `develop` audit |
| Session end | client `app.quit` -> exit 0 (both runs); server Ctrl+Break -> `Server stopped!`, exit 0 (both runs) |
| Project log parsers | no tool reads the `.230` overrun summary lines |

### Second pass (Engine `ebae6e7cdd` on `ef2af06686`, 2026.1.238-dev)

The machine ran at 100 % CPU throughout (another agent baking an unrelated checkout),
so timing-sensitive native tests were unreliable; their reruns are listed separately.

| Check | Result |
| --- | --- |
| `cmake --preset auto`; native build of the same seven targets | exit 0, no warnings |
| `BakeResources` (full rebake, build hash changed) | exit 0, no errors, warnings or uninitialized settings |
| Script harness | `COMPLETE: 137 passed, 0 failed, 0 skipped`, exit 0, no exceptions (includes `critter_actions.item_visibility`) |
| `TLA_UnitTests.exe`, full run (cwd repository root) | first attempt killed by a 25-minute timeout (exit 124) after `ClientUpdaterKeepsASlowUdpDownloadAliveAcrossPingIntervals` failed; second attempt ended in the fatal of the DataBase timing test above (exit 1) with no `FAILED` before it |
| `TLA_UnitTests.exe "~DataBaseStopRequestOutrunsThePanicOfAFailureMetWhileCommitsAreInactive"` | 1048 passed, 1 failed, 4 skipped (1053), exit 42; the failure is `ClientUpdaterKeepsASlowUdpDownloadAliveAcrossPingIntervals` (`ping timeout` during a paced UDP download; test from `6c5c26e596`, `.225`, passed in pass 1); 3 isolated reruns: 2 passed, 1 failed |
| `pytest Tools -q` | 229 passed, 89 subtests passed |
| Ratchet, nullable, engine script checks, native layout, docs links, `Format :: All`, `git diff --check` | all clean |
| Live smoke (persistent ServerHeadless + windowed client) | `smoke_ai_control_mcp.py` PASS; `tla_mechanics_playtest.py --register` `ok: true` (6 critters, 8 items visible under the TLA visibility rules); client `app.quit` exit 0, server Ctrl+Break `Server stopped!` exit 0 |

### Third pass (Engine `b75ee5fb5f` on `4ec26003bf`, 2026.1.245-dev)

The machine again ran at 100 % CPU because of unrelated checkouts.

| Check | Result |
| --- | --- |
| `cmake --preset auto`; native build of the same seven targets | exit 0, no warnings |
| `BakeResources` (full rebake, build hash changed) | exit 0, no errors, warnings, uninitialized or unknown settings |
| Script harness (`--Baking.PrebakeOnStartup False`) | `COMPLETE: 137 passed, 0 failed, 0 skipped`, exit 0, no exceptions |
| `TLA_UnitTests.exe`, three parallel shards plus the two timing tests alone | incomplete: the two `rest` shards used different random orders, so some tests ran twice and others not at all (see the findings); the 175 network tests passed. `ClientUpdaterKeepsASlowUdpDownloadAliveAcrossPingIntervals` failed (`ping timeout`); 3 isolated reruns: 1 passed, 2 failed. The fourth pass has the full run |
| `pytest Tools` (run in two parts) | 229 passed, 89 subtests passed |
| Ratchet, nullable, engine script checks, native layout, docs links, the three formatters, `git diff --check` | all clean |
| `smoke_ai_control_mcp.py` (ServerHeadless + windowed client) | PASS |
| `tla_mechanics_playtest.py --register` | `ok: true`, no findings (6 critters, 8 items) |
| `tla_gui_screenshot_test.py` | verified: Options, Inventory, Character, PipBoy, FixBoy, Menu, Credits; map, walls and critters look unchanged |
| Engine tool `frontend.capture` (1024x768 client) | status `failed`, no image; the fourth pass found the cause (inline size limit). The project tool `tla.save_screenshot` works |
| Session end | client `app.quit` exit 0; server Ctrl+Break exit 0; no exceptions in the logs |

### Fourth pass (Engine `984d8de825` on `5469504a5f`, 2026.1.247-dev)

The machine again ran at 100 % CPU because of unrelated checkouts.

| Check | Result |
| --- | --- |
| `cmake --preset auto`; native build of the same seven targets | exit 0, no warnings |
| `BakeResources` (full rebake, build hash changed) | exit 0, no errors, warnings, uninitialized or unknown settings |
| Script harness (`--Baking.PrebakeOnStartup False`) | `COMPLETE: 137 passed, 0 failed, 0 skipped`, exit 0, no exceptions |
| `TLA_UnitTests.exe`, three disjoint parallel shards plus the two timing tests alone; coverage of all 1060 cases proven by name | exit 0 in every part: 1056 passed, 4 skipped (they need wide map coordinates or square geometry), 0 failed |
| Unstable native tests outside that run | `ClientUpdaterKeepsASlowUdpDownloadAliveAcrossPingIntervals`: 4 of 13 passed; `MapViewItemHitTestingCanSelectTransparentEggOccluders`: 16 of 16 passed alone, failed in both shards of the discarded first run |
| `pytest Tools` (run in two parts) | 229 passed, 89 subtests passed |
| Ratchet, nullable, engine script checks, native layout, docs links, the three formatters, `git diff --check` | all clean |
| `smoke_ai_control_mcp.py`; `tla_mechanics_playtest.py --register`; `tla_gui_screenshot_test.py` | PASS; `ok: true` without findings (6 critters, 8 items); seven screens verified |
| Home key (`Map.MoveScreenToHex`), default renderer | at hex 85:53 the view moves and Chosen stands in the middle of the 1024x768 frame |
| Windowed client with `Render.ForceOpenGL True` | `Used OpenGL rendering`; map, walls, critters and GUI look the same as on the default renderer. At hex 82:31 Home does not move the view, because `ScrollAxialArea` of `repl1` already limits it |
| Session end | both clients `app.quit` exit 0; server Ctrl+Break exit 0; no exceptions in the logs |

Not verified in the fourth pass: how the full-speed scrolling and zoom feel to a player below
100 FPS.

Not verified in any pass: quest runner and context GUI playtests, restart persistence, the server
role of the agent host (not compiled by design), Linux/Web builds.
