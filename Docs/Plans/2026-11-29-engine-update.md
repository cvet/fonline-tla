# Engine 2026.1.144 integration plan

**Goal:** Adopt the incoming Engine commits `7b8121d1a8` (#241) and
`5881e8bf35` (2026.1.144-dev) on top of the Engine revision the project was
tested on, `3e2b72c5d2` (2026.1.142-dev).

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plans [2026-11-28-engine-update](2026-11-28-engine-update.md) and
[2026-11-28-mcp-playtest](2026-11-28-mcp-playtest.md).

## Constraints and decisions

- Owner instruction for the 2026-11-28 session: the Engine is not committed by
  the agent; the project is. This update only moves the submodule. No push.
- Local Engine `master` carried an unpushed commit `0c240ce3f2` by the owner
  (the `FO_ENABLE_3D` guard in `AnimationViewer.cpp`, the same four lines as the
  agent's earlier uncommitted patch, which this replaced). It does not fast-forward
  with `origin/master`, so it was rebased (no conflict) onto `5881e8bf35` as
  `6ac3c6c0ec`; the old tip is kept as the local branch `backup-local-0c240ce3f2`.
  The root gitlink therefore names `6ac3c6c0ec`, an Engine commit that exists
  only locally until the owner pushes the Engine.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and
  the `TLA.fomain` layout.

## Incoming range

1. `7b8121d1a8` release managed entity references at backend shutdown: managed
   backend, `Entity` script reference counters under `FO_MANAGED_SCRIPTING`, the
   managed baker, tests; plus a behavior-preserving rewrite of the peer search in
   `Map::VerifyTrigger` and a managed-only call in `ServerEngine::Shutdown`.
2. `5881e8bf35` version 2026.1.144-dev and changelog fixes.

Migration records: "regenerate and compile all managed roles"; save data,
network, resource format unchanged. TLA builds with `FO_MANAGED_SCRIPTING OFF`,
so every managed hunk is compiled out; the `Map::VerifyTrigger` refactor and the
new `ManagedEntityReferences` sources in `EngineSources.cmake` (managed only)
are the sole possibly relevant changes. No `TLA.fomain` setting, binding or
script change is required (no `Settings.inc` change).

## Steps and acceptance

- [x] Rebase the local Engine commit onto `origin/master`; Engine clean.
- [x] `cmake --preset auto`; build ASCompiler, Server, ServerHeadless, Client,
  Mapper and UnitTests warning-free.
- [x] Force bake warning-free.
- [x] `TLA_UnitTests` full pass, script harness `COMPLETE`.
- [x] Static gates, `pytest Tools`, formatters change nothing.
- [x] Record results. The project commit (gitlink, plan) was not requested for
  this update and is left to the owner.

## Verification record

Evidence root: ignored `Workspace/engine-update-20261129/`. Engine
`3e2b72c5d2 -> 6ac3c6c0ec` (`origin/master` `5881e8bf35` plus the owner's
unpushed `FO_ENABLE_3D` guard); `VERSION` stays 0.3.26 (generated once against
`origin/master`).

- `cmake --preset auto`: exit 0. ASCompiler, Server, ServerHeadless, Client,
  **Mapper** and UnitTests: exit 0, 0 warnings, 0 errors each.
- `ForceBakeResources`: exit 0, no warnings.
- `TLA_UnitTests.exe` (idle host): exit 0, 903 cases, 899 passed, 4 skipped,
  1 335 146 assertions passed, no failures.
- `TLA_ServerHeadless.exe --ApplySubConfig LocalTest --Testing.Enabled True`:
  exit 0, `COMPLETE: 133 passed, 0 failed, 0 skipped (of 133)`. This is also the
  first harness run after the client-side script fixes of the MCP playtest.
- Script-quality ratchet, nullable markers/placement, native source layout,
  Engine script checks, `Check :: Docs Links`: exit 0. `pytest Tools`: 220
  passed, 89 subtests. The three formatters changed no files.

Qualification limits: Windows x64 MSVC only; no GUI run on this revision (the
managed-only changes are compiled out, and the trigger peer-search refactor is
covered by the Engine `ServerMapOperations` tests inside `TLA_UnitTests`). The
`TLA_Mapper` start-up abort found in the playtest was not rechecked. The
working-tree gitlink names `6ac3c6c0ec`, a local-only Engine commit until the
Engine is pushed.
