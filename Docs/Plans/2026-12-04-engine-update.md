# Engine 2026.1.187 integration plan

**Goal:** Adopt the incoming Engine range `89d97c1bee` (2026.1.181-dev, the committed
pin) to `9a543c9d17` (`origin/master`, 2026.1.187-dev plus the UDP admission change)
and adapt the project to the breaking changes in it.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-03-engine-update](2026-12-03-engine-update.md).

## Constraints and decisions

- The Engine working tree is already at `origin/master` (`9a543c9d17`, a
  fast-forward of the committed pin `89d97c1bee`, Engine clean). Nothing is moved,
  committed or pushed in Engine; the gitlink change stays in the working tree and no
  project commit is made.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout. `VERSION` is generated, never hand-edited.
- No other build/bake process runs on the host at the start (checked by command
  line), so the Baker and the bake do not overlap another writer.

## Incoming range (9 Engine commits, 2026.1.182 - 2026.1.187)

`4ba6407e9b` FOFRM `Effect` + `Item.SpriteEffect` (#243), `efa4c27eec` baking tests,
`36ec39a59a` model cutting (#260: `.fo3d` `Cut` replaced by `CutVolume`/`Sever`),
`2fee950b54` doc-gate fixes, `8583efc091` empty `AngelScript.DebuggerBindHost` binds
loopback (#247), `eeb5746707` animation viewer sort/search, `2cee0fc4a9` starter
example smoke, `c7065a60bd` exception-safety annotations, `9a543c9d17` UDP
reachability cookie before session admission (#248).

Project-relevant items from the Engine changelog, checked against the source:

1. **Sprite resource version 4 / `MigrationRule Version` 93:** every image is
   rebaked, the baker, clients and tools are rebuilt together. No project change.
2. **FOFRM `Effect` now applies, `Game.SetEffect` rejects non-zero
   `GenericSprite`/`CritterSprite` subtypes:** no `.fofrm` in the project carries an
   `Effect` line, and the only `Game.SetEffect` callers (`ContourPipeline.fos`,
   `InputHandler.fos`) use `Offscreen`/`FlushMap`. No change.
3. **`.fo3d` `Cut` removed:** no project `.fo3d` uses `Cut`. No change.
4. **UDP packet version 2, compatibility marker raised:** client and server are
   rebuilt together; `ClientNetwork.UseUdp = False` keeps TCP. No change.
5. **`AngelScript.DebuggerBindHost`:** `TLA.fomain` sets `0.0.0.0` explicitly, so the
   behavior is unchanged; left as authored.
6. `Settings.inc` has no additions or removals; new core effect code only touches
   the 3D effects. A full rebake is still required.

## Steps and acceptance

- [x] `cmake --preset auto`; build Baker first, then ASCompiler, Server,
  ServerHeadless, Client, Mapper, UnitTests warning-free.
- [x] Force bake warning-free.
- [x] `TLA_UnitTests` full pass, script harness `COMPLETE` with exit 0.
- [x] Static gates, `pytest Tools`, `Check :: Docs Links`.
- [x] Record results below.

## Verification record

Evidence root: ignored `Workspace/engine-update-20261204/`. Engine
`89d97c1bee -> 9a543c9d17` (`origin/master`), fast-forward, Engine clean. No project
source, script or config change was needed: the only tracked change is the
generated `VERSION` 0.3.29 -> 0.3.30 (`Generate :: Version`).

- `cmake --preset auto`: exit 0. Baker, then ASCompiler, Server, ServerHeadless,
  Client, Mapper, UnitTests: exit 0, 0 warnings, 0 errors each.
- `ForceBakeResources`: exit 0, no warnings. `VERSION` is baked into the config, and
  the generator ran after that first bake, so the force bake, ServerHeadless and
  UnitTests were redone on 0.3.30 (log line `Version: 0.3.30`): exit 0, 0 warnings.
  Server/Client/Mapper binaries were not rebuilt after the bump; they only embed the
  version through the baked config.
- `TLA_UnitTests.exe` (project root): exit 0, 918 cases, 914 passed, 4 skipped,
  1 335 631 assertions passed.
- `TLA_ServerHeadless.exe --ApplySubConfig LocalTest --Testing.Enabled True
  --Common.FatalOnReportedError True`: exit 0,
  `COMPLETE: 133 passed, 0 failed, 0 skipped (of 133)`.
- Nullable validator test, native source layout, Engine script checks, script-quality
  ratchet, scenery and item-component validators, `Check :: Docs Links`: exit 0.
  `pytest Tools`: 220 passed, 89 subtests. `git diff --check` clean.

Qualification limits: Windows x64 MSVC only; no GUI run on this revision, so FOFRM
`Effect`/`Item.SpriteEffect`, model cutting (no project `.fo3d` uses it), the UDP
cookie handshake (`ClientNetwork.UseUdp = False`, so the project runs on TCP) and
the debugger bind are compiled and baked but not exercised by a player. The three
formatters and the nullable marker/placement/coverage generators were not run: no
script, prototype or config source changed. `Verify :: All` was run as individual
steps, not as the VS Code task. The root gitlink in the working tree names
`9a543c9d17`; the committed pin is still `89d97c1bee` until the owner commits. No
project or Engine commit, no push.
