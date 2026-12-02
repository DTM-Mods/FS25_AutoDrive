# Route check (CHECK)
The route check reads the whole route network and lists its problems, nearest first; some of them it can fix, one
undo step each. While the editor is on it also runs by itself and marks the problems where they are. Code:
`scripts/Manager/RouteCheck.lua`, `scripts/Gui/RouteCheckGUI.lua`, `scripts/Manager/RouteMarkers.lua`,
`scripts/Events/Graph/RouteFixEvent.lua`.

## Problems
- **CHECK-001** The check finds five kinds of problems: a loose waypoint (no connection at all), a dead end (no way
  on and no target on it), a trap (a part of the network that can be entered but not left; reported once at the
  waypoint where it is entered, with the number of its waypoints), a target that can not be reached from the main
  network (also marked when it has no way back) and a target with no way back to the main network. Debug targets
  of the road network debug markers are ignored.
- **CHECK-002** Waypoints on top of each other are not reported.
- **CHECK-003** A short stub off a junction where vehicles back up (at most 3 waypoints, 25 m) and the end of a
  reverse leg are no dead end; a long road that just ends still is.
- **CHECK-004** A target at the end of a one-way spur that lies at a field (the field check of the network around it)
  is no problem, it is a field entry; without a field there it is reported (trap and no way back); a target that can
  not be reached at all is reported also at a field.
- **CHECK-005** A clean network (a two-way ring with targets) has no problems, and a separate loop without targets
  (e.g. a field outline) is no problem.
- **CHECK-006** Every problem has a text without format characters; the list is sorted by distance from the player,
  and the problems are counted per kind.
- **CHECK-007** A network of 40,000 waypoints, also one long one-way chain, is checked without errors in a few
  seconds.

## Fixes
- **CHECK-010** Fix on a dead end connects it one-way to the nearest waypoint within 30 m (`CONNECT_RANGE`) that leads
  on, lies ahead (at most 60 degrees off the direction the road arrives in) and is not one of the last waypoints
  of the road behind it; a waypoint right on top of the dead end (under 0.5 m) is taken even behind it. Both
  waypoints flash for 20 seconds (`FIX_HIGHLIGHT_DURATION`), a log line says what was done, and it is one undo step.
- **CHECK-011** A dead end with no road ahead is not changed; the message says `No road ahead ...`.
- **CHECK-012** Fix on a loose waypoint deletes it; each fix is one undo step and one event to the clients, which apply
  the same fix and end up with the same network; undoing the fixes restores the network.
- **CHECK-013** A fix from a list that is out of date (the waypoint has moved since the check) changes nothing and
  says that the network has changed.

## The list
- **CHECK-020** Opening the route check screen runs the check; each row shows the problem's text and its distance
  (`Loose waypoint without any connection  (0 m)`). Show marks the chosen problem with a sphere and a beacon, plus a
  line and an arrow from the vehicle when it is far away, and says how far away it is; the mark goes after 2 minutes
  (`SHOW_DURATION`).

## Problems where they are
- **CHECK-030** While the editor is on and the setting "Route problems in the editor" is on, the check runs by itself
  once the network has not changed for 1.5 seconds (the game's own change marking still runs), not while a waypoint
  is dragged, and not again without a new change.
- **CHECK-031** Every problem gets a beacon 25 m tall: orange for dead ends and loose waypoints, red for the other
  kinds; the problems near the player get their text above the beacon, far ones not.
- **CHECK-032** Under the HUD a line on a dark box (as wide as its text) says
  `Route check: <n> problems, the nearest <d> m away`; it is drawn before the HUD, so the HUD's lists cover it.
- **CHECK-033** When the nearest problem is out of sight, an arrow from the vehicle points at it.
- **CHECK-034** On the big map every problem is a square with a black border.
- **CHECK-035** With the setting off or the editor off, nothing is drawn: no beacons, texts, line or squares.
- **CHECK-036** The markers are loaded after the route check and the fleet map, drawn by the vehicle, the setting is
  a row on the Overdrive tab, and its texts exist in every language.
