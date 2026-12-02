# Waypoint editing (EDIT)
Overdrive's additions to the route editor itself: dragging a waypoint onto the ground, selecting several waypoints
with a menu of actions, the construction screen, and deleting a waypoint completely. Code: `scripts/Hud.lua`,
`scripts/Manager/NodeSelection.lua`, `scripts/Manager/GraphManager.lua`.

## Dragging a waypoint
- **EDIT-001** A waypoint dragged with the move key (Left Shift) and the left mouse button goes to the point of the
  ground (or road) under the mouse, at the ground's height, also up and down a hill; with the engine's raycast and
  without it (terrain height along the mouse ray).
- **EDIT-002** The ray starts at the camera whichever way round the game's depth runs.
- **EDIT-003** The upstream drag that keeps the height (Shift with the right or middle button) keeps the waypoint's
  height.
- **EDIT-004** With the mouse pointing at the sky (no ground under it), no ground point is found and the old way of
  moving is used.

## Selecting several waypoints
- **EDIT-010** Ctrl + Shift and dragging a box with the left mouse button selects every waypoint inside the box; the
  press itself is left to the editor, the drag and the release are used by the selection.
- **EDIT-011** Ctrl + Shift + click on a waypoint adds it to the selection or takes it out; while something is
  selected, Ctrl + click does the same.
- **EDIT-012** The menu does not open while keys are held; once all keys are let go it opens at the mouse, stays on
  the screen, and shows the number of selected waypoints.
- **EDIT-013** The menu offers Move, Put on the ground, Side road on and off, Two-way and Flip when selected
  waypoints are connected to each other, One-way and the tidy tools only when the selection is one unbranched line,
  Delete and Deselect, in that order.
- **EDIT-014** Two-way and Flip change every connection between two selected waypoints; Side road on / off is set on
  all selected waypoints; the menu stays open after an action.
- **EDIT-015** A selection that is one unbranched line is ordered in its driving direction (a line driven the other
  way is turned round); One-way and the tidy tools (Even, Straight, Smooth) work on that line; a branch is no line.
- **EDIT-016** Move: the selected waypoints follow the ground under the mouse, keeping their offsets, with a hint to
  click; a click puts them down with one move for all of them, and the menu comes back.
- **EDIT-017** Put on the ground moves only the selected waypoints above the ground down to it, with one move.
- **EDIT-018** Leaving the editor while moving puts the waypoints back where they were and clears the selection.
- **EDIT-019** A click without keys outside the menu closes it and clears the selection and does nothing else.
  Deselect clears the selection; Delete deletes the selected waypoints (highest id first) with one event.
- **EDIT-020** Dragging one of the selected waypoints (move key + left drag, or right / middle drag) moves all of
  them by the same offset, the menu stays closed meanwhile, and letting go sends one move for all of them; dragging a
  waypoint that is not selected moves only that one.
- **EDIT-021** Alt + click on a selected waypoint deletes all selected waypoints (highest id first); Alt + click on
  another waypoint is left to the editor.
- **EDIT-022** With nothing selected, Ctrl + click on a waypoint and Ctrl + Shift + click on the ground keep their
  old meaning in the editor; a plain click clears the selection and is left to the editor.
- **EDIT-023** When waypoints are added or deleted (the ids shift), the selection is cleared.
- **EDIT-024** The selection is wired into the HUD's mouse handling, drag and draw, selected waypoints are marked by
  the vehicle's waypoint drawing, the script is loaded once, and the menu texts exist in every language.

## Deleting and game screens
- **EDIT-030** Deleting a waypoint removes every target on it, not only the first, and every connection pointing to
  it (see UNDO-022).
- **EDIT-031** While a game screen such as the construction (landscaping) screen is open, the left mouse button does
  not drag, select or connect waypoints, also when the move key counts as held since the screen was opened; back in
  the game, clicks in the editor work as before.
