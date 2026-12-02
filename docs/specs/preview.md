# Route preview (PREV)
Ctrl+Alt+P shows the route from the vehicle to its destination, and for pickup and deliver also on to the unload
target, in the world, on the minimap and on the big map, with distance and drive time. Code:
`scripts/Manager/RoutePreview.lua`.

## Preview
- **PREV-001** The preview has one leg to the destination and, in pickup and deliver, a second leg from there to the
  unload target, each with its length along the waypoints.
- **PREV-002** A message gives distance and estimated drive time for each leg, e.g.
  `To Field: 0.0 km, about 2 min  |  To Silo: 0.0 km, about 2 min`.
- **PREV-003** Pressing the key again hides the preview.
- **PREV-004** Long routes are simplified to at most the given number of points plus one, keeping the first and the
  last point.
- **PREV-005** On the big map, world positions are turned into map positions (the world's center is the map's
  center), and each line piece is drawn as a rotated overlay of the right length.
- **PREV-006** The line in the world, on the minimap and on the big map is readable and in its two colors. [manual]
