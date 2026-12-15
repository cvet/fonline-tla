# Engine 2026.1.217 integration plan

**Goal:** Update the project checkout and adopt the incoming Engine range
`5add4ccd03` (2026.1.193-dev, the committed pin) to `53810ecb71` (`origin/master`,
2026.1.217-dev), adapting the project at coherent chunk boundaries.

**Requirements:** [integration procedure](../DocumentationMaintenance.md#engine-submodule-updates),
[verification route](../BuildAndLaunch.md#select-verification-by-the-change),
previous plan [2026-12-05-engine-update](2026-12-05-engine-update.md).
Idiom reference (same Engine tip, other project): `H:/lf-26`, its commit
`20f82bb89b` (game mechanics moved out of the Engine into the project).

## Constraints and decisions

- Root `master` was fast-forwarded `c4345921 -> bf824dc1c` (pin `5add4ccd03`,
  2026.1.193). Engine `master` was fast-forwarded `9a543c9d17 -> 5add4ccd03` to
  match the pin, then advances chunk by chunk toward `origin/master`.
- No Engine commit, no root commit, no push: gitlink and project edits stay in the
  working tree. No `Co-Authored-By`/attribution lines anywhere.
- Preserve Memory storage, `Server.SingleThreadedLogic=True`, AngelScript and the
  `TLA.fomain` layout. `VERSION` is generated, never hand-edited.
- Incoming changelog sections 2026.1.194 - 2026.1.217 are the migration source;
  compiler/baker errors confirm the list.

## Chunks (Engine commit boundaries)

| # | Target | Versions | Notable content |
| --- | --- | --- | --- |
| 1 | `8eeec9190e` | .195-.198 | `AddAnimCallback` removed, client data minimization (#259: client packs without server strings, `Baking.ExcludeContent`/`ServerTextCollections`, `ManagedScript.*` settings), sound loops |
| 2 | `1f551b424f` | .199-.205 | sprite geometry (#246, `Item.Dir`, `CheckPlaceForItem` removed), updater queue bounds, `SQLite` provider rename |
| 3 | `cc589ffa97` | .206-.211 | models IK, `Critter` persistent position (#266), property write authorization, pre-login admission defaults |
| 4 | `1f63ff4b73` | .212-.214 | remote call validation (#267 argument limits), particle wind |
| 5 | `6e8d7b9210` | .215 | move destination index (#270), text pack syntax (#264: `.fotxt` entries, `Baking.ProtoTextPacks`, `Baking.ClientTextCollections`) |
| 6 | `5c5a024fcc` | .216 | game mechanics removed from the Engine (#268): `CritterCondition`, critter actions, off-map renames, day time, `CritterFindType`, `EngineInfoMessage`, slot `Main`; project declares them |
| 7 | `53810ecb71` | .216-.217 | vertical slicing (#265), ground bands, example configs |

## Steps and acceptance

Per chunk: checkout/ff Engine, rebuild Baker first, build all targets, compile and
bake scripts, then migrate from the error list. Final: forced full bake, native unit
tests, script harness `COMPLETE`, static gates, docs links.

- [x] Chunk 1 (`8eeec9190e`): new settings added to `TLA.fomain` (Uninitialized-fatal at bake).
- [x] Chunks 2-3 (`cc589ffa97`, built together): `Map.CheckPlaceForItem` replaced by
  `Entrance::CheckPlaceForItem` (footprint based); admission settings.
- [x] Chunk 4 (`1f63ff4b73`): all 48 `RemoteCall Server` declarations moved to per-argument limits.
- [x] Chunk 5 (`6e8d7b9210`): 12 `Texts/*.fotxt` converted with `convert_fotxt_syntax.py`;
  `Baking.ClientTextCollections`/`ProtoTextPacks`; `SourceExt/Dialogs.cpp` no longer uses
  `TextPack::LoadFromString`.
- [x] Chunk 6 (`5c5a024fcc`): `CritterLife`, `CritterActionCalls`, `CritterDistTiers` modules; off-map
  renames; project-assigned `GlobalMapTripId`; day-time and `PicInv`/`NoHighlight` properties.
- [x] Chunk 7 (`53810ecb71`): no source change needed; verified by the full tip build.
- [x] Final verification and documentation (see record).

## Design decisions

- Engine condition/action API is re-declared in the project instead of shimmed:
  `Critter.Condition` (`Cond` renamed by a MigrationRule), `CritterLife::Find` replaces
  the removed `CritterFindType` dead/non-dead values, finders are wrapped
  (`CritterLife::GetCritters`, `GetCrittersInRadius`, `GetCrittersInPath`, `GetCritter`,
  `GetCritterOnHex`) and 400+ call sites were rewritten mechanically (never by `sed`: CRLF).
- `CritterActionCalls::Action` sends `ReceiveCritterAction` RemoteCall to the player and to
  observers; the client fires `Game.OnCritterAction`.
- Engine `ShowCritterDist1-3` are replaced by script `CritterDistTiers` (`VisionDist1-3`,
  `OnCritterAppearedDist1-3`); needs gameplay validation of mob aggro.
- RemoteCall argument limits were derived from the old whole-call budgets minus fixed parts;
  they are syntactically valid but not proven sufficient for every legitimate call.
- `Baking.ClientTextCollections` lists all collections, keeping the previous behavior of
  shipping every text pack to clients; hardening server-only texts is a separate decision.

## Verification record

| Check | Result |
| --- | --- |
| Chunks 1-6 Baker + ForceBakeResources, native targets, CompileAngelScript | exit 0, no warnings |
| Texts: old vs new parse, baked `Texts.*.fotxt-bin` | identical entries; only CRLF-in-multiline bytes differ (expected) |
| Nullable validator, script-quality ratchet, engine script checks, native layout, docs links | OK |
| `pytest Tools` | 219 passed, 1 failed: `test_english_text_surface` flags two pre-existing live entries `8105001`/`8103102` in `Texts/Quest.engl.fotxt` (old `#{...}` translator-note lines were live entries the old line scanner missed); baseline is read-only, owner decision pending |
| Engine tip `53810ecb71` (2026.1.217-dev): Baker, ForceBakeResources, ASCompiler, ServerHeadless, Server, Client, Mapper, UnitTests, CompileAngelScript | all exit 0, 0 warnings |
| `TLA_UnitTests.exe` | 1030 passed, 4 skipped (1034 cases), 2475041 assertions passed, exit 0 |
| Script harness (`TLA_ServerHeadless --ApplySubConfig LocalTest --Testing.Enabled True --Common.FatalOnReportedError True`) | `COMPLETE: 133 passed, 0 failed, 0 skipped`, exit 0, no exceptions in log |
| `format_project.py scripts/fomain` | rewrapped lines in 8 scripts; rebuilt/rebaked afterwards (see final bake line) |
| Quest inventory/transition generators vs new text syntax | text-derived columns identical; checked-in TSVs have only line-number drift from script edits (not regenerated) |

## Not covered / owner follow-ups

- No GUI/player session was run (Windows x64 only): `Game.OnCritterAction` client path,
  `CritterDistTiers` mob aggro and critter-condition visuals need a playtest.
- RemoteCall argument limits were derived, not measured; watch for rejected legitimate calls.
- `Tools/ContentQuality/english_text_baseline.json` is read-only; add or translate
  `Texts/Quest.engl.fotxt` `8103102`/`8105001` (formerly translator-note lines that were live
  entries) to make `test_english_text_surface` pass.
- `Tools/QuestInventory/*.tsv` were not regenerated.
- Nothing is committed; Engine stays on `master` at `53810ecb71` and the gitlink is modified.
- Long `\n` entries in `Game`/`Holo`/`Text` packs (137 per both languages) were wrapped with trailing ` \` at existing single spaces only; baked `Texts.*.fotxt-bin` are byte-identical before/after. `\n` boundaries without an adjacent space cannot become physical line breaks losslessly (the engine join inserts one space).

## MCP verification (2026-12-15, Engine 53810ecb71)

Static smoke and 119 `Tools/AiControlMcp` unit tests pass. Live (persistent server + windowed client,
`AllowQaCommands` on both): `smoke_ai_control_mcp.py` PASS; `tla_mechanics_playtest.py --teleport-map arroyo`
ok; quest runner PASS with `--require-exercised` for `cassidy_letter`, `arroyo_mynoc_oil`, `den_smitty_robot`,
`klam_vaccination`; `tla_gui_screenshot_test.py` 7/7 verified on a fresh character (a level-up Perk window
covered `Character` on a character that had just earned XP); `tla_context_gui_playtest.py` 3 passed, 6 skipped
for missing prerequisites. A real fight on Arroyo exercised combat messages, player death and respawn without
script exceptions. `Test_CritterDistTiers` (new) proves appeared events fire only inside the tier radius;
a live probe showed `Mob::ShowPlayer` firing for a player critter through the tier. Rat attack behavior was
not confirmed live (the QA teleport pocket has no path to the rats), and `Combat.russ.fotxt` has no key 1000-1109
for the hit-location text of `CrTypeAlias` 0-10, so the player's own hit message lacks the body part (data gap,
unchanged by this update). Script harness: 134 passed, 0 failed.
