# Engine 2026.1.181 integration plan

**Goal:** Adopt the incoming Engine range `6ac3c6c0ec` (2026.1.144-dev plus the
owner's `FO_ENABLE_3D` guard, now published) to `89d97c1bee` (2026.1.181-dev) and
adapt the project to the breaking changes in it.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-11-29-engine-update](2026-11-29-engine-update.md).

## Constraints and decisions

- The Engine is moved by a fast-forward of its local `master` to `origin/master`
  (`6ac3c6c0ec` is an ancestor of `origin/master`; the owner's guard commit was
  published as part of it, nothing local is lost). No Engine commit, no push, no
  project commit: the gitlink change is left in the working tree.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout. `VERSION` is generated, never hand-edited.
- Other `cmake`/`MSBuild` processes seen on the host belong to sibling checkouts
  (`LF_ServerHeadless`, `lf-9`); they do not touch this checkout's `Build/Auto`.

## Incoming range (9 Engine commits, 2026.1.145 - 2026.1.181)

`8328ffc073` soft shadows (#242), `0fb0dc1bf3` rendering settings/finalizer
collection (2026.1.146), `3c908390b3` third-party update (#244: zlib 1.4, SDL,
ImGui 1.93, LibreSSL, SQLite, Tracy, vkd3d, glslang, unordered_dense, FreeType,
Effekseer, ...), `e8eabe21b0` mouse grab (#245), `e2b4bd059f` database panic
handling, `c408589478` zero-alpha map sprites, `bd39da53b5` buildtools regression
CI, `cc0f6591fb` `Map.ManualScroll`/`ManualScrollSpeed` (2026.1.180),
`89d97c1bee` unattended process keeps running after a non-fatal reported error
(`Common.FatalOnReportedError`, 2026.1.181).

Project-relevant items from the migration records:

1. **Removed script API:** `Map.GetManualScroll()` / `Map.SetManualScroll()` are
   replaced by the client/Mapper property `Map.ManualScroll` (and the new
   `Map.ManualScrollSpeed`, default `Hex.ScrollSpeed`). Consumer:
   `Scripts/InputHandler.fos` (`PushManualScroll`), mentioned in
   `Docs/Scripts.md`.
2. **New required settings:** `Common.FatalOnReportedError` (the config baker
   rejects a config that leaves it uninitialized) and `Render.ModelShadowBlur`
   (new exported setting, default `0`). Both go into `TLA.fomain`.
3. **Behavior change:** an unattended process no longer exits on every reported
   error. The automated script harness (`Launch :: TLA_Tests`) keeps its strict
   behavior by passing `--Common.FatalOnReportedError True`.
4. New `Core` effect `ModelShadow_Blur.fofx`, atlas border fix, zlib/Effekseer/
   other third-party updates: need a full rebake and rebuild, no project change.
5. No `Settings.inc` removals, no `MigrationRule`, no network marker change
   (`Common.h` only changes the API contract digest).

## Steps and acceptance

- [x] Fast-forward `Engine` to `origin/master` (`89d97c1bee`); Engine clean.
- [x] `Scripts/InputHandler.fos`: use `CurMap.ManualScroll`; refresh the header.
- [x] `Docs/Scripts.md`: `Map.ManualScroll` instead of `Map.SetManualScroll`.
- [x] `TLA.fomain`: add `Common.FatalOnReportedError`, `Render.ModelShadowBlur`.
- [x] `.vscode/tasks.json` + `Docs/BuildAndLaunch.md`: harness run sets
  `Common.FatalOnReportedError True`.
- [x] `cmake --preset auto`; build ASCompiler, Server, ServerHeadless, Client,
  Mapper, UnitTests warning-free.
- [x] Force bake warning-free.
- [x] `TLA_UnitTests` full pass, script harness `COMPLETE` with exit 0.
- [x] Static gates, `pytest Tools`, formatters change nothing, `Check :: Docs Links`.
- [x] Record results below.

## Verification record

Evidence root: ignored `Workspace/engine-update-20261203/`. Engine
`6ac3c6c0ec -> 89d97c1bee` (`origin/master`, 2026.1.181-dev), fast-forward, Engine
clean. `VERSION` 0.3.27 -> 0.3.28 by `Generate :: Version`.

- `cmake --preset auto`: exit 0. ASCompiler, Server, ServerHeadless, Client,
  Mapper, UnitTests: exit 0, 0 warnings, 0 errors each.
- `ForceBakeResources`: exit 0, no warnings.
- `VERSION` is baked into the config (`Common.GameVersion = $FILE{VERSION}`), and
  the generator ran after the first build. The first results (on 0.3.27) were
  therefore discarded: force bake, ServerHeadless and UnitTests were rebuilt and
  everything below ran on 0.3.28 (log line `Version: 0.3.28`). Both rebuilds and
  the second force bake: exit 0, 0 warnings. Client/Mapper/Server binaries were
  not rebuilt after the bump; they only embed the version through the baked config.
- `TLA_UnitTests.exe` (run from the project root): exit 0, 911 cases, 907 passed,
  4 skipped, 1 335 532 assertions passed, no failures.
- `TLA_ServerHeadless.exe --ApplySubConfig LocalTest --Testing.Enabled True
  --Common.FatalOnReportedError True`: exit 0,
  `COMPLETE: 133 passed, 0 failed, 0 skipped (of 133)`.
- Script-quality ratchet, nullable markers/placement/validator, native source
  layout, Engine script checks, scenery and item-component validators,
  `Check :: Docs Links`: exit 0. `pytest Tools`: 220 passed, 89 subtests. The three
  formatters changed nothing; `git diff --check` clean.

Qualification limits: Windows x64 MSVC only; no GUI run on this revision, so the
`Map.ManualScroll` edge/keyboard scroll in `InputHandler`, soft-shadow rendering
(default `0`, off) and mouse grab are compiled and baked but not exercised by a
player; `Verify :: All` was run as its individual steps, not as the VS Code task.
The harness without `Common.FatalOnReportedError` was not run, so the behavior
change itself (a reported non-fatal error no longer ends the process) is unverified
here. The root gitlink in the working tree names `89d97c1bee`; the committed pin
is still `6ac3c6c0ec` until the owner commits. No project or Engine commit, no push.
