# Fleet overview, send to and fleet on the map (FLEET)
Ctrl+Alt+I lists every AutoDrive vehicle of the player's farm with what it is doing; from there a vehicle can be
entered, started or stopped, sent to a destination or given products to load and unload. The big map shows the
same vehicles as colored squares. Code: `scripts/Gui/FleetGUI.lua`, `scripts/Gui/SendToGUI.lua`,
`scripts/Events/SendToEvent.lua`, `scripts/Gui/FleetMap.lua`.

## The list
- **FLEET-001** The list has one row per AutoDrive vehicle of the player's farm (vehicles of other farms are left
  out), sorted by name so the selected row stays on its vehicle when the list refreshes.
- **FLEET-002** A row reads `<name>  |  <mode>  |  <destination>  |  load <n>%  |  fuel <n>%  |  <work times>  |
  <task>`: the destination is `first > second` in pickup and deliver, load and fuel are rounded percent, the fuel is
  the lowest of the vehicle's own consumables, and the task is the driver's current task.
- **FLEET-003** A vehicle that is switched off shows `stopped`, with the newest warning or error of the notification
  history for it (`stopped: is stuck`) and that message's icon.
- **FLEET-004** A vehicle with an unload list shows its products in the row (see UNL-001).
- **FLEET-005** The list is refreshed every second (`REFRESH_INTERVAL`).
- **FLEET-006** Enter vehicle closes the list and enters the selected vehicle; Start / stop starts or stops its job;
  a double click on a row opens the vehicle menu (Send to, Load products, Unload products, Enter vehicle).
- **FLEET-007** The fleet key also works on foot: it is registered for the player (not again in a vehicle) and opens
  the list.

## Statistics view
- **FLEET-010** The view button switches the list to the driver statistics (total), then today, then the last 7
  in-game days and back to the state; the button shows the next view and the title the current one.
- **FLEET-011** In a statistics view the action button is Reset statistics and resets the selected vehicle (see
  STATS-031); a multiplayer client asks the server for the statistics when a statistics view opens and every
  2 seconds while it shows (`STATS_REQUEST_INTERVAL`).

## Send to
- **FLEET-020** Send to lists every target except debug targets, by folder and then name, as `<folder> > <name>`
  with the distance from the vehicle in km.
- **FLEET-021** Sending switches the vehicle to "drive to" with the chosen destination and starts it, on the server;
  a vehicle that is running is stopped first and started again, Courseplay is stopped; the message says
  `Driver of <name> drives to <target>`.

## Vehicles for a target
- **FLEET-030** From the waypoint panel (Send vehicle), the list shows the AutoDrive vehicles of the farm nearest to
  the target first, with the distance in km and `busy` for a running vehicle; picking one sends it to the target and
  closes the list.

## Fleet on the map
- **FLEET-040** On the big map every AutoDrive vehicle of the player's farm is a square: green while driving (faster
  than 1 km/h), yellow switched on but standing, red switched off with a problem, gray idle.
- **FLEET-041** Each square has a black border and the driver's name with a shadow; vehicles of other farms are left
  out, and nothing is drawn with the setting "Fleet on the map" off.
- **FLEET-042** An error while drawing on the map stops the fleet drawing and writes one warning to the log, instead
  of breaking the map.
