# Engine 2026.1.140 integration plan

**Goal:** Adopt the fetched Engine update `eac3369a51` (2026.1.135-dev) →
`531ad0ce60` (2026.1.140-dev), including the TrueType-only font pipeline.

**Architecture:** Keep the project on `master`, fast-forward the Engine
submodule's `master` to the fetched tip, migrate the project's font binding to
the shipped TrueType faces, align `TLA.fomain`, regenerate nothing by hand, force
a complete bake and run the local `Verify :: All` chain.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
[previous plan](2026-11-25-engine-update.md) (its commit `23485811` is local and
unpushed; this update stacks on it).

## Constraints and review focus

- The owner asked to support the Engine update. No commit or push is
  authorized for this update: the result is a reviewable local diff.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and
  the `TLA.fomain` layout.
- Fonts change player-visible text rendering. Native and script checks cannot
  prove it: a visible client check of every bound font slot is still owed.
- No bake writer overlaps a consumer; check process ownership first.
- Require warning-free builds and bake, terminal native/script results.

## Baseline and incoming range

Project: `23485811` (local, ahead of `origin/master` `3ae34e45`), `master`,
clean, `VERSION` 0.3.26. Engine HEAD and committed gitlink: `eac3369a51`
(`2026.1.135-dev`). Target: `531ad0ce60` (`2026.1.140-dev`), seven commits:

1. `33e2cc46d6` [136] default of `ServerNetwork.MaxPropertyDataSize` drops from
   65536 to 8 bytes (a larger client property write is refused as malformed).
2. `26245dffbb` [137] the server settles the hex offset of a stopped critter.
3. `784b25f3b6` [138] documentation checker option, ConfigBaker test fixture,
   comment, exception-safety baseline, example configs.
4. `7c69d05554` [139] map triggers fire for the whole critter footprint and
   identical touching triggers count as one.
5. `e76197dfa1` Animation Viewer joint axes; `ModelAttachPoint` gains
   `SpriteAxes` before `ParentIndex`.
6. `c26bfe6d6c` [new] `ManagedScript.DisableAnalyzers` (default `False`).
7. `531ad0ce60` [140] FreeType: TrueType-only fonts; `.fofnt`/`.fnt`/`.bmfc`
   loaders and the `Game.BindFont(font, path, scale)` overload removed; shipped
   `FOnline-*.ttf` faces; default font bound by the Engine; default
   `Baking.RawCopyFileExtensions` and `FO_EMBEDDED_DATA_CAPACITY` changed.

Compatibility: the `BindFont` removal and the `RawCopyFileExtensions` default
are hashed into the compatibility version, so client, server and resources must
come from one bake. `MigrationRule Version`, network, save, Managed ABI and
resource schema are unchanged.

## Project consumer analysis

- **Fonts (breaking).** `Scripts/ClientMain.fos` binds nine `.fofnt` slots and
  `Scripts/MapperMain.fos` one; the new API has no such overload, so script
  compilation fails until migrated. The project's `Resources/FOnline/fonts`
  `.fofnt` files are byte-identical to the Engine's removed `Core/Fonts` ones
  (checked with `git hash-object` against the previous Engine revision), so
  the Engine's shipped faces replace them at their native pixel sizes:
  Default→Regular 10 (bound by the Engine, bind deleted), OldFo→Old 12,
  Num→Numbers 17, BigNum→BigNumbers 24, SandNum→SandNumbers 13,
  Special 12, Thin 28, Fat 20, Big 26. The `Core` pack already takes
  `Engine/Resources/Core` and `Engine/Resources/Embedded` as inputs.
  `Fallout.fofnt`, `CourierNewSmall` and `DefaultExt` are referenced by no
  script, `.fogui`, text or tool.
- `Baking.RawCopyFileExtensions` in `TLA.fomain` lists `fofnt bmfc fnt ogv json
  ini` without `ttf`; the faces would not be delivered. Decision: `ttf ogv json
  ini`.
- `FO_EMBEDDED_DATA_CAPACITY` is cached as 200000 in `Build/Auto`; the Embedded
  pack now holds the default face (~290 KB compressed). Decision: reconfigure
  with 400000 (the new Engine default; CI configures fresh).
- **`ServerNetwork.MaxPropertyDataSize`.** The setting the previous plan added
  at the old default 65536 now differs from the Engine default 8. The only
  `ModifiableByClient` properties are `HandsProtoItemId` (hstring),
  `HandsItemMode` (uint8), `Mode` (uint8) and `SortValue` (int16), all scalars of
  at most 8 bytes, so TLA takes the Engine default `8`; no client may push bulk
  data through a writable property.
- **`ManagedScript.DisableAnalyzers`.** The baker rejects a main config that
  omits the new setting (`Uninitialized server/client setting`). Decision: add
  `ManagedScript.DisableAnalyzers = False` after `AnalysisMode`, the Engine
  default; TLA has Managed scripting disabled, so nothing else changes.
- **Trigger semantics (gameplay review).** 59 trigger handlers
  (`bool entered, mdir dir`) now fire per trigger, not per hex, and for the
  whole `Multihex` footprint. Handlers that count entries per hex or assume
  `cr.Hex` lies on the trigger need review; the result is recorded below.
- Hex offset settle, `ModelAttachPoint.SpriteAxes`, `DisableAnalyzers`:
  no `SourceExt` or script consumer (`SourceExt` has no reference to
  `FontManager`, `ModelAttachPoint`, `StopCritterMoving` or `VerifyTrigger`).

## Steps and acceptance

- [x] Fast-forward the Engine submodule to `531ad0ce60`.
- [x] Migrate font binds in `ClientMain.fos` and `MapperMain.fos`.
- [x] Move the dead bitmap font sources out of the `FOnline` pack input
  (`Resources/FOnline/fonts` → `Resources/FontSources`, no pack lists it).
- [x] `TLA.fomain`: `RawCopyFileExtensions`, `MaxPropertyDataSize`,
  `ManagedScript.DisableAnalyzers`.
- [x] Review trigger handlers against the new semantics (static review only).
- [x] Build all roles warning-free. Engine advanced further to `3e2b72c5d2`
  (2026.1.142-dev) during the MCP playtest; Mapper and UnitTests still failed in
  Engine code and build only with an uncommitted local patch (below).
- [x] Force bake warning-free; script harness `COMPLETE`.
- [x] `TLA_UnitTests` full pass on an idle host: 903 cases, 899 passed,
  4 skipped, exit 0 (with the local Engine patch).
- [x] Static gates, `pytest Tools`, formatters change nothing.
- [x] Update affected docs; record results and qualification limits.

## Verification record

Evidence root: ignored `Workspace/engine-update-20261128/`.

Engine advanced `eac3369a51 → 531ad0ce60` (fast-forward on `master`); `VERSION`
stays 0.3.26 (it is bumped once relative to `origin/master` 0.3.25 and the
previous local commit is still unpushed).

- `cmake --preset auto -DFO_EMBEDDED_DATA_CAPACITY=400000`: exit 0, cache value
  confirmed. ASCompiler, Server, ServerHeadless, Client: exit 0, 0 warnings.
- **Blocker, Engine defect.** `TLA_Mapper` and `TLA_UnitTests` fail to compile
  `Engine/Source/Tools/AnimationViewer.cpp(772-775)` (`C2228`, `C2064` in the
  `add_axes` lambda added by Engine `e76197dfa1`, MSVC 14.44 toolset). The file
  is the unmodified Engine revision; `origin/master` has no later commit. The
  project did not patch Engine. Neither Mapper nor the native tests were built
  or run on this Engine, so Mapper font binding and native results are
  unqualified.
- Force bake: first run failed on `Uninitialized ... ManagedScript.DisableAnalyzers`
  (kept as `force-bake-1-disableanalyzers.log`); after the `TLA.fomain` fix exit
  0, "Baking complete!", no warnings. The baked report lists all nine
  `Fonts/FOnline-*.ttf` faces plus `Embedded/Fonts/FOnline-Regular.ttf`; the
  migrated scripts compile against the new `BindFont` signature.
- `TLA_ServerHeadless.exe --ApplySubConfig LocalTest --Testing.Enabled True`:
  exit 0, `COMPLETE: 133 passed, 0 failed, 0 skipped (of 133)`.
- Script-quality ratchet, nullable markers/validator/placement, native source
  layout, Engine script checks, `Check :: Docs Links`: exit 0, no new findings.
  `pytest Tools`: 220 passed, 89 subtests. The three formatters: exit 0, changed
  no files.
- Trigger review: 42 `[[ItemTrigger]]` handlers read statically; none counts
  entries per hex. `GameEventReplicator.Attack` uses `player.Hex`;
  `HubLab.Attack` and `NpcDialog.NpcDialog` use `trigger.Hex` as the centre of a
  radius search (which hex of a merged identical trigger is reported is not
  proven); `ReplicationHell.Electro` reads `dir`. No gameplay run.

Qualification limits: local verification is Windows x64 MSVC only. No client
or Mapper was built or started, so font drawing (regular, colored numbers,
Cyrillic) and the trigger behavior need a visible player check. The previous
plan's open `TLA_UnitTests` result on a loaded host is still open. CI has not
run for either local change set.

## Update 2026-11-28: Engine 3e2b72c5d2 (2026.1.142-dev)

Two more Engine commits (`9f687af1b0` [141], `3e2b72c5d2` [142]) arrived during
the MCP playtest ([plan](2026-11-28-mcp-playtest.md)). Both are test, baseline
and documentation changes plus a font-handling fix; no project migration. The
`AnimationViewer.cpp` change in [141] only shortened a comment, so
`TLA_Mapper` and `TLA_UnitTests` still failed to compile with
`FO_ENABLE_3D=OFF`. A local, uncommitted Engine patch (guard the 3D-only
overlay code with `#if FO_ENABLE_3D`) fixes it; the root gitlink bump to
`3e2b72c5d2` is therefore **not committed**: pin and patch go together once the
guard lands upstream. Evidence: ignored `Workspace/mcp-playtest-20261128/`.
