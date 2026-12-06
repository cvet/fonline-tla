# Engine 2026.1.193 integration plan

**Goal:** Adopt the incoming Engine range `9a543c9d17` (2026.1.187-dev, the committed
pin) to `5add4ccd03` (`origin/master`, 2026.1.193-dev plus a formatting/test fix) and
adapt the project to the changes in it.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-04-engine-update](2026-12-04-engine-update.md).

## Constraints and decisions

- Root `master` was fast-forwarded to `origin/master` (`c4345921`, the .187 bump), then
  Engine `master` fast-forwarded `9a543c9d17 -> 5add4ccd03`. No Engine commit, no
  push, no project commit: the gitlink change stays in the working tree.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout. `VERSION` is generated, never hand-edited.
- `AGENTS.md` also gained the owner's rule: no `Co-Authored-By`/attribution lines in
  commits or PRs (unrelated to the Engine range).

## Incoming range (8 Engine commits, 2026.1.188 - 2026.1.193)

`574006fa18` Ogg logical stream bound (#249), `8eefe53d71` exception-safety baseline
and UDP session fix (2026.1.190), `eb2d76e90f` pinned doc-deployment actions (#250),
`a67b2911bf` CI token restricted on redirects (#251), `d3fd74153a` updater splash
layout (`Client.UpdaterSplashLayout`, 2026.1.193), `afebfe051e` and `5add4ccd03`
formatting, UDP parsing and unit test fixes.

Project-relevant items:

1. **New setting `Client.UpdaterSplashLayout`** (`Fit` default; `Stretch`, `Fill`,
   `Center`). Engine example configs were regenerated with it, so it is added to
   `TLA.fomain` with the default `Fit` (behavior unchanged).
2. Ogg stream bound, UDP parsing, CI/doc-pin and exception-safety baseline changes:
   no project migration (changelog states none). `MigrationRule Version` stays 93.

## Steps and acceptance

- [x] Fast-forward root and Engine.
- [x] `TLA.fomain`: add `Client.UpdaterSplashLayout = Fit`.
- [x] `cmake --preset auto`; build Baker, ASCompiler, Server, ServerHeadless, Client,
  Mapper, UnitTests warning-free.
- [x] Force bake warning-free.
- [x] `TLA_UnitTests` full pass, script harness `COMPLETE` with exit 0.
- [x] Static gates, `pytest Tools`, `Check :: Docs Links`.
- [x] Record results below.

## Verification record

Evidence root: ignored `Workspace/engine-update-20261205/`. Engine
`9a543c9d17 -> 5add4ccd03` (`origin/master`), fast-forward, Engine clean. Tracked
changes: `TLA.fomain` (`Client.UpdaterSplashLayout = Fit`), generated `VERSION`
0.3.30 -> 0.3.31 (`Generate :: Version` ran first, so everything below is on 0.3.31).

- `cmake --preset auto`: exit 0. Baker, ASCompiler, Server, ServerHeadless, Client,
  Mapper, UnitTests: exit 0, 0 warnings. `ForceBakeResources`: exit 0, no warnings.
- `TLA_UnitTests.exe` (project root), first run: exit 42, 922 cases, 917 passed,
  1 failed, 4 skipped. The failure is `Threading` / `CoarseSleepLandsWithinHalfAMillisecond`
  (`Test_Threading.cpp:53` and `:61`: best sleep 18.9 ms against a limit of 8 ms and
  8.1 ms against 6 ms), a host-timer-precision test unrelated to the Engine range.
  Controlled reruns, kept separate: `Threading*` alone exit 0; the full suite exit 0,
  922 cases, 918 passed, 4 skipped, 1 335 623 assertions. The flake was not
  root-caused beyond that (host was building/baking just before); it may recur.
- `TLA_ServerHeadless.exe --ApplySubConfig LocalTest --Testing.Enabled True
  --Common.FatalOnReportedError True`: exit 0,
  `COMPLETE: 133 passed, 0 failed, 0 skipped (of 133)`.
- Nullable markers/validator test/placement/coverage, native source layout, Engine
  script checks, script-quality ratchet, scenery and item-component validators,
  `Check :: Docs Links`: exit 0. `pytest Tools`: 220 passed, 89 subtests. The three
  formatters changed nothing; `git diff --check` clean.

Qualification limits: Windows x64 MSVC only; no GUI run on this revision, so the
updater splash layout (default `Fit`), the UDP parsing fix (`ClientNetwork.UseUdp =
False`, TCP in use) and the Ogg bound are compiled and baked but not exercised by a
player. `Verify :: All` was run as individual steps, not as the VS Code task. The
root gitlink in the working tree names `5add4ccd03`; the committed pin is still
`9a543c9d17` until the owner commits. No project or Engine commit, no push.
