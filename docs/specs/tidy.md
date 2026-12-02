# Tidy-up tools (TIDY)
Three tools that move the waypoints between two waypoints of a route: even out the spacing, straighten, smooth.
Each tidy-up is one undo step and reaches every player as one event. Code: `scripts/Utils/TidyTools.lua`,
`scripts/Events/Graph/MoveWayPointsEvent.lua` (keys: see KEY-010, the waypoint panel: see PANEL-025).

## Tools
- **TIDY-001** Straighten lines up the waypoints between the two end waypoints on the straight line between them, at
  equal distances; both ends stay where they are.
- **TIDY-002** Even keeps the waypoints on the route's path and spaces them at equal distances along it; a corner of
  the path (an L-shaped route) stays on the path.
- **TIDY-003** Smooth rounds off a kink: a single spike gets flatter and both ends stay. Waypoints only move sideways
  out of a kink and never slide along the route, also next to a long connection; a straight route with uneven
  spacing gets no moves at all.
- **TIDY-004** The new heights follow the ground: a surface close to the waypoint's old height (a bridge) wins,
  otherwise the ground below it.
- **TIDY-005** A route that is already straight gives no moves; a route of fewer than three waypoints gives nothing
  to do.

## Route and undo
- **TIDY-010** The route between the two waypoints is the shortest by distance (not by the number of waypoints), over
  connections in both directions, also against a one-way direction; there is none when the two are not connected.
- **TIDY-011** A tidy-up is one undo step (`3 waypoints moved`); undo restores the network exactly, redo moves them
  again.
- **TIDY-012** A client sends the moves to the server in one event (ids, positions and flags through the stream); the
  server applies them as one undo step and passes them on to every player.
