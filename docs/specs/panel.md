# Waypoint panel (PANEL)
In the editor, the selected waypoint gets a panel next to the AutoDrive HUD with everything about it as buttons:
target, height, delete, vehicles, park here, side road, connections, actions, speed zone, and the road it is on.
Every change is one undo step. Code: `scripts/Gui/WaypointPanel.lua`, `scripts/Events/Graph/RoadEvent.lua`.

## When and where it shows
- **PANEL-001** The panel shows for the selected waypoint while the editor is on, the HUD is shown and the setting
  "Waypoint panel" is on; it does not show with the editor off, the setting off, the HUD hidden, for a waypoint that
  was just created, with no waypoint selected, or for an id that does not exist.
- **PANEL-002** Its title is `Waypoint <id>`; the target comes first, right under it: `No target` with
  `Add target...`, or `Target: <name>` with Rename and Remove.
- **PANEL-003** The panel is placed right of the HUD, or left of it when there is no room on the right.
- **PANEL-004** A panel taller than the room below the HUD's top is moved up, but never below the bottom of the
  screen and, with the ticker on, never behind the ticker.
- **PANEL-005** Waypoint numbers with 5 digits fit into the title and the connection rows.
- **PANEL-006** A mouse event over the panel is used by it; one outside it is not.
- **PANEL-007** An error while building the panel switches the panel off and writes it to the log, instead of
  breaking the HUD.

## Connections and road
- **PANEL-010** The panel lists every neighboring waypoint with the kind of connection (out, in, both ways, reverse
  out, reverse in), also a reverse connection into the waypoint that only the other waypoint knows, with a summary
  such as `Connections: 2 in, 1 out`.
- **PANEL-011** The road is the stretch the waypoint is on, up to the next junction in both directions (a junction is
  a road of its own), shown as `Road: <n> waypoints`, in driving order with the junction at its end.
- **PANEL-012** Clicking a connection switches it to the next kind (out becomes in); X removes the connection in both
  directions; pointing at a connection row draws a line to that waypoint.

## Buttons
- **PANEL-020** Every button that changes the network is exactly one undo step, and undoing all of them gives back
  the network before; a button that is already lit does nothing.
- **PANEL-021** The action rows set the waypoint actions: horn, wait (each click the next time: off, 5 s, ...; shown
  as `5 s  >`), lights and unlock load; side road yes / no for the waypoint keeps its actions.
- **PANEL-022** Speed zone for the waypoint or for the whole road (not the junction); the road's zone button is lit
  only while the whole road has that zone.
- **PANEL-023** Side road yes / no for the whole road sets every waypoint of the road but not the junction, and keeps
  their actions.
- **PANEL-024** Direction for the whole road: Two-way, One-way (the way most of it already goes) or Flip, including
  the connection into the junction; the junction's other roads stay as they are.
- **PANEL-025** Tidy up the road (Even, Straight, Smooth) like the tidy-up keys; a road that is already tidy gives
  `This route is already tidy` and no undo step.
- **PANEL-026** Height +0.5 / -0.5 moves the waypoint up or down by half a meter a click, only the height changes,
  the panel shows `Height <h> m`, and undo puts it back.
- **PANEL-027** Delete waypoint deletes the waypoint with its target and connections, closes the panel, is one undo
  step, and one undo brings it all back.
- **PANEL-028** The road event carries its list of connections to set or remove through the network stream.

## Target, vehicles, parking
- **PANEL-030** Add target opens the text box for a new target on this waypoint (not the closest one); Rename opens it
  for the waypoint's target.
- **PANEL-031** Drive here sends the vehicle the player sits in to this target; Send vehicle opens the list of the
  farm's vehicles for this target (see FLEET-030); neither is an undo step.
- **PANEL-032** Park here Yes makes the target the parking place of the vehicle, or of its selected implement, with
  the message `<name> parks at <target> when its job is done`; No removes it (`<name>: no parking place any more`);
  the lit button does nothing; no undo step.
- **PANEL-033** Park here on a waypoint without a target creates a target named `Park <vehicle name>` (numbered when
  the name is taken, e.g. `Park Fendt 2`) and makes it the parking place as soon as the target exists; the target is
  undone like any new target; when it never arrives, the panel gives up after a while (`PARK_WAIT`) and sets
  nothing later.

## Mouse and closing
- **PANEL-040** X closes the panel and deselects the waypoint.
- **PANEL-041** Moving the mouse onto the panel and clicking its buttons keeps the waypoint selected and the panel
  open; a click used by another HUD element still clears the selection, as in AutoDrive.
