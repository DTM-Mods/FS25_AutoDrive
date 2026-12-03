# Waypoint actions and speed zones (ACT)
Waypoints can carry actions that drivers perform when they reach them (wait, horn, lights, unlock load) and a speed
zone (15, 30 or 50 km/h). They are stored in spare bits of the waypoint's flags, so they are saved, exported and
synced with the routes; the official AutoDrive ignores them. Code: `scripts/Manager/WaypointActions.lua`.

## Storage
- **ACT-001** Actions are independent fields in the flag bits from bit 10 on (wait, horn, lights, unlock load, zone);
  the low flag bits (side road) are never touched. Wait, horn and lights stay below bit 16, unlock load below bit 17,
  the zone below bit 19.
- **ACT-002** Setting a waypoint or a section to side road or back keeps its actions and its zone.
- **ACT-003** Network events that carry waypoint flags send them in full 32 bits, so the action and zone bits reach
  the other players: moving waypoints (`MoveWayPointsEvent`) and routes added by placeables (`CreatePlaceableEvent`).
- **ACT-004** A player who joins gets the route network with every flag bit up to bit 18 (19 bits instead of
  AutoDrive's 5), so the actions and zones arrive with it.

## Actions
- **ACT-010** Wait cycles through 5, 10, 20, 30, 60, 120 and 300 seconds and back to off, one step per press.
- **ACT-011** Horn is on or off; lights cycle through on, off and unchanged; unlock load is on or off.
- **ACT-012** The actions are described as a text, e.g. `wait 10 s, horn, lights on`, `horn, unlock load`,
  `15 km/h zone`; a waypoint without actions has no text.
- **ACT-013** The action keys change the waypoint under the mouse (or the selected one) in the editor, as one undo
  step (`waypoint action changed`); without a waypoint the message asks to point the mouse at a waypoint.
- **ACT-014** In the editor, a waypoint with actions gets an orange marker and its actions written above it; a zone
  waypoint gets a small ball in the zone's color (15 red, 30 orange, 50 blue), and the zone's speed is written above
  the first waypoint of a zone only.

## Driving
- **ACT-020** A driver that reaches a waypoint with actions sounds the horn for 0.8 seconds, switches the lights on
  (or off), and stops and waits for the wait time before driving on; a waypoint without actions changes nothing.
- **ACT-021** Unlock load opens the tension belts of the vehicle's units there; they stay open while the vehicle
  stands at the target or goes on along the same route from that waypoint, and are closed once, before it drives off
  on a new route or, after a wait, when it moves on to the next waypoint.
- **ACT-022** The lights a waypoint action switches stay as set until AutoDrive stops: AutoDrive's automatic day and
  night lights do not overwrite them meanwhile.

## Speed zones
- **ACT-030** Zones are 15 km/h (1), 30 km/h (2) and 50 km/h (3).
- **ACT-031** The zone keys put the zone on every waypoint of the route between the selected and the pointed waypoint
  (or on the one waypoint pointed at), keeping side road flags, as one undo step
  (`speed zone changed on <n> waypoints`); zone 0 removes it (`removed from <n> waypoints`).
- **ACT-032** A vehicle never drives faster than the zone on the waypoint it is on, and brakes in time before a zone:
  the allowed speed before a zone is the speed from which it can slow down to the zone speed at 1.5 m/s² over the
  distance left; zones further than the look-ahead (200 m) do not limit it.
