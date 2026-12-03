# Target folders (FOLDER)
Folders of targets can contain folders, can be renamed and get a color; targets can be renamed from the list. The
folders and their colors are saved with the savegame, exported with the routes and synced to every player. Code:
`scripts/Manager/GraphManager.lua`, `scripts/Hud/PullDownList.lua`, `scripts/Gui/EnterGroupNameGUI.lua`,
`scripts/Events/GroupsEvent.lua`, `scripts/XML.lua`.

## Sub folders
- **FOLDER-001** A sub folder is stored as a path (`Farm/Silos` is the folder `Silos` inside `Farm`); the list shows
  its last part, indented one step per level; a name typed with spaces or empty parts around the separators is
  cleaned (`Farm / /Silos/` becomes `Farm/Silos`).
- **FOLDER-002** Adding a sub folder also adds its parent folders when they are missing.
- **FOLDER-003** A sub folder is only listed while all its parent folders are expanded.
- **FOLDER-004** A sub folder can be added to every folder in editor mode, but not to "All" or the debug folder.

## Rename
- **FOLDER-010** Renaming a folder renames its sub folders and moves their targets along; "All", the debug folder, a
  missing folder, an empty or unchanged name, renaming a folder into itself and a rename that clashes with another
  folder are refused.
- **FOLDER-011** In editor mode, a target in the opened list has a rename icon; it opens the target name box for that
  target with its name filled in, and OK renames it.

## Colors
- **FOLDER-020** Clicking a folder's color square cycles through 12 colors (red, orange, yellow, lime, green, cyan,
  light blue, blue, purple, pink, brown, white) and then back to the default; a color that is not in the list (from
  imported routes) starts the cycle again; the folder's name is shown in its color.
- **FOLDER-021** Folder colors are saved with the savegame (`AutoDrive.groupColors`, as `r g b`) and read back; a
  colored folder is kept even when it is empty; only colors of existing folders are saved; a broken color is
  ignored.
- **FOLDER-022** Route exports of the routes manager include the folder colors (`#c` on the folder), and loading
  routes brings them back.

## Sync
- **FOLDER-030** Adding, removing, renaming and coloring a folder go to every player as one folder event (the rename
  with its new name, the color with its three values or none for the default) and are applied the same everywhere.
- **FOLDER-031** A player who joins gets the folders with their colors along with the route network (only folders
  that have a color are sent), and the colors are set on the client.
