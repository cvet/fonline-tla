# Engine 2026.1.304 integration plan

**Goal:** Update the project checkout and adopt the incoming Engine range
`cf15431547` (2026.1.248-dev, the committed pin) to `ec8d56fa41` (`origin/master`,
2026.1.304-dev, 49 commits). The first pass on 2026-12-28 stopped at `f3b42dc1bf`
(2026.1.296-dev) before any native build; 2026-12-30 added the last 8 commits.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-20-engine-update](2026-12-20-engine-update.md), Engine
changelog sections 2026.1.248 - 2026.1.304 (`Engine/Docs/en/reference/changelog.md`).

## Constraints and decisions

- Engine `master` has no local commits and is fast-forwarded to `origin/master`.
- No Engine commit, no root commit and no push without the owner's request.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout.
- One jump to the tip: the migration notes of every version were read (checklist below);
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
| .271, .282, .293 | Compatibility markers and generated bindings | rebuild and rebake everything |

## Steps and acceptance

- [x] Fast-forward Engine, convert texts, add settings.
- [ ] Build all native targets without warnings.
- [ ] Bake without warnings; baked texts identical to the previous bake.
- [ ] `TLA_UnitTests` executed; script harness `COMPLETE` without failures.
- [ ] Static gates: ratchet, nullable, engine script checks, native layout, pytest, formatters, docs links.
- [ ] Live client smoke against ServerHeadless.
- [ ] Owning documentation updated.

## Verification record

Logs are in `Workspace/2026-12-28-engine-update/`.

The first native build (2026-12-28) was stopped at the owner's request during code
generation and gave no result. The build of 2026-12-30 runs on the final revision.

| Check | Result |
| --- | --- |
| Text baseline | the old Baker (2026.1.248) baked the old sources into `baking-old`: 22 text files, exit 0 |
| `convert_fotxt_syntax.py --check Texts` | exit 0 after the conversion (one section line in each of 12 files) |
| `pytest Tools` (two parts) | 101 passed, 13 subtests; `AiControlMcp` 128 passed, 76 subtests |
| Ratchet, nullable validator, engine script checks, native source layout | exit 0, nothing above the baselines |
