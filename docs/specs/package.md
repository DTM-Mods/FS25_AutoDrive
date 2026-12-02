# The mod package (PKG)
What Overdrive changes in the mod's package: its name, the version shown in the HUD, and the build that keeps the
zip within GIANTS' limits. Code: `modDesc.xml`, `register.lua`, `tools/build_mod.py`.

## modDesc
- **PKG-001** The mod is still `FS25_AutoDrive` (it replaces the official AutoDrive); its English title is
  `AutoDrive Overdrive` and its author `DTM Mods, Fennell (based on AutoDrive by the AutoDrive Team)`.
- **PKG-002** The English description starts with the Overdrive summary (undo and redo, sub folders and colors, the
  waypoint panel, route check, fleet overview, best price, work times, combine unloaders, the Overdrive tab) and keeps
  AutoDrive's own description and credits.
- **PKG-003** The modDesc version is the AutoDrive version Overdrive is based on (3.0.1.4); a build's full version is
  that version plus `-od.<build>`.

## Build
- **PKG-010** The build stamps the full version (`3.0.1.4-od.<build>`) into `AutoDrive.version`, which the HUD header
  shows (see HUD-002); a version that does not start with the modDesc version is refused.
- **PKG-011** The build joins the scripts `register.lua` loads into `scripts/OverdriveBundle<n>.lua` files, in the same
  order, each script in its own `do ... end` block, each bundle under 450 KB, and the zip's `register.lua` loads the
  bundles one after another; scripts the game loads itself as specializations stay separate. So the zip stays under
  128 files and every Lua file under 0.5 MB.
- **PKG-012** Every script `register.lua` loads exists, and the new scripts are loaded once.
