# Specs

What AutoDrive Overdrive adds to AutoDrive, as numbered requirements. This repository is a fork: only the changes DTM
made on top of the upstream mod (Stephan-S/FS25_AutoDrive) are specified here, not AutoDrive itself. The offline
tests in `tools/tests/` name the IDs they check (`python tools/tests/run_all.py`); `spec_coverage.py` lists the
requirements no test covers (DTM-Mods/.github, `ci/README.md`, section "Specs"), and the CI build runs it with
`spec-check: report` and `spec-tests: tools/tests`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**UNDO-012**~~ Retired in od.92, replaced by UNDO-080.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [undo.md](undo.md) | Undo and redo in the route editor | `UNDO-` |
| [folders.md](folders.md) | Target sub folders, folder rename and colors | `FOLDER-` |
| [edit.md](edit.md) | Dragging waypoints, selecting several, deleting, the construction screen | `EDIT-` |
| [panel.md](panel.md) | The waypoint panel | `PANEL-` |
| [tidy.md](tidy.md) | Tidy-up tools: even, straighten, smooth | `TIDY-` |
| [check.md](check.md) | Route check, its fixes and the problem markers in the editor | `CHECK-` |
| [actions.md](actions.md) | Waypoint actions and speed zones | `ACT-` |
| [preview.md](preview.md) | Route preview | `PREV-` |
| [fleet.md](fleet.md) | Fleet overview, send to, fleet on the map | `FLEET-` |
| [stats.md](stats.md) | Driver statistics | `STATS-` |
| [schedule.md](schedule.md) | Work schedule | `SCHED-` |
| [price.md](price.md) | Best price unloading | `PRICE-` |
| [unload.md](unload.md) | Unload products per vehicle and per target | `UNL-` |
| [load.md](load.md) | Load products, strapped load, pallet areas | `LOAD-` |
| [refuel.md](refuel.md) | Refuel at | `REFUEL-` |
| [ticker.md](ticker.md) | Ticker at the bottom | `TICK-` |
| [diagnostics.md](diagnostics.md) | Error messages that say what to check | `DIAG-` |
| [hud.md](hud.md) | The HUD's look | `HUD-` |
| [settings.md](settings.md) | The Overdrive tab, setting values and defaults | `SET-` |
| [catch.md](catch.md) | Catching up with the combine | `CATCH-` |
| [pipe.md](pipe.md) | Staying under the pipe | `PIPE-` |
| [harvester.md](harvester.md) | The harvester's way, standing harvesters, leaving and finishing | `HARV-` |
| [tipping.md](tipping.md) | While tipping | `TIP-` |
| [drive.md](drive.md) | Driving fixes: drive through, motor off, full while loading, curtains | `DRIVE-` |
| [keys.md](keys.md) | Key bindings | `KEY-` |
| [package.md](package.md) | modDesc, version and the bundled build | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, liter; cover crop, not `catch crop`):
the spec check reports British spellings and terms. Upstream's own texts are left as they are, so that upstream
merges stay clean.
