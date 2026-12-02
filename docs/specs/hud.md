# HUD look (HUD)
The AutoDrive HUD in CourseCorrect's look: a dark rounded panel with a soft shadow and a line along the top, a title
bar, buttons on chips and lists as rounded fields. Everything works as before; it only draws differently and
works out texts and images only when they change. Code: `scripts/Hud/HudStyle.lua`, `scripts/Hud/*.lua`,
`scripts/Hud.lua`.

## Panel and header
- **HUD-001** The panel is a shadow, a rounded body in the HUD's background color and a line along the top in the
  header color; the old square background is not drawn.
- **HUD-002** The header is a title bar: `AutoDrive Overdrive` large and bold at the top, and below it in gray the
  version and the mode (and task), split by dots; the old header bar is not drawn.
- **HUD-003** The header buttons sit on the title's middle line.
- **HUD-004** The header text is wrapped again only when it changes; with more lines the title and the header
  buttons move up together, the details go down line by line, and the panel grows upwards by the extra height.
- **HUD-005** The title ends before the leftmost header button shown: with less room the full title gets a little
  smaller (down to 80 %), with far less room it becomes `AutoDrive`, smaller if needed; it is measured again only
  when the room changes.
- **HUD-006** A wrapped header can be grabbed (to move the HUD) on all its lines; only the header grows.
- **HUD-007** In editor mode the header has undo and redo icons; they are grayed out when there is nothing to undo
  or redo, and a right click on the undo icon shows the preview (see UNDO-040, UNDO-042).

## Buttons and lists
- **HUD-010** A button is drawn on a chip with its image inside it: lighter under the mouse (not while the mouse is
  not shown), green when it is on (start / stop, editor, recording); its image is switched only when its state
  changes.
- **HUD-011** The small header buttons are flat, with a round spot only under the mouse.
- **HUD-012** A yes / no setting on the HUD is a green chip when yes; the speed and the loop counter are on chips, the
  counter green while it counts.
- **HUD-013** A drop-down list is a rounded field, lighter under the mouse; an opened list is a panel with a shadow and
  the row under the mouse highlighted in the hover text color. List names are shortened once and then taken from a
  cache.

## Colors and wiring
- **HUD-020** A HUD color saved in the player's settings that is still at the old default is replaced by the new
  default; a color the player changed is kept.
- **HUD-021** The style script is loaded right after the generic HUD element, the header buttons are flat, the header
  is 0.046 high, the round corner texture ships with the mod, and the waypoint panel, the selection menu and the
  route check count use the same style.
