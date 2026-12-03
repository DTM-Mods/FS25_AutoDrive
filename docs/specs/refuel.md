# Refuel at (REFUEL)
A per-vehicle choice where it refuels: Nearest (default) or one of the targets at a refuel point for its fuels. It
is used for the refuel button, auto refuel during AutoDrive's jobs and Courseplay's refuel hand-over. Code:
`scripts/Manager/RefuelChoice.lua`, `scripts/Gui/RefuelChoiceRow.lua`, `scripts/Events/RefuelDestinationEvent.lua`.

## Choosing the refuel point
- **REFUEL-001** The upstream function that finds the refuel destination is replaced, so every caller gets the choice.
- **REFUEL-002** Nearest is measured along the routes from the vehicle's closest waypoint; without a route (the
  vehicle off the network) in a straight line.
- **REFUEL-003** A refuel point of the vehicle's own farm wins over the nearest one when it is at most 1.5 times as
  far.
- **REFUEL-004** A chosen target (stored by its name) is used when it has a refuel point the vehicle can use.
- **REFUEL-005** When the chosen target is gone, or has no usable refuel point (empty, no access, wrong fuel), the
  vehicle refuels at the nearest one and a message says why, at most once a minute for the same vehicle and name; nothing is said when
  the vehicle needs no fuel. With no refuel point at all there is no destination, as before.
- **REFUEL-006** The choices are the names of the targets at refuel points for the vehicle's fuels, sorted.

## Saving, syncing, API
- **REFUEL-010** Only a chosen target is saved with the vehicle (`refuelDestination`), and it is read back.
- **REFUEL-011** On the server a change is applied and sent to every client; a client sends it to the server and
  only applies it when the server sends it back; a joining player gets it with the vehicle's data (last in the
  stream).
- **REFUEL-012** Other mods can read the choice (`AutoDrive.getRefuelDestination`, `""` = Nearest), set it
  (`AutoDrive.setRefuelDestination`, synced) and list the names (`AutoDrive.getRefuelDestinationChoices`).

## The row
- **REFUEL-020** The row "Refuel at" on the Overdrive tab and on the vehicle tab (between Auto Refuel and Auto
  Repair) lists Nearest and the choices with the current one selected; a chosen target that is not in the list any
  more is still shown.
- **REFUEL-021** A change is only sent on OK; the other tab shows the pending choice, Back throws it away, reset and
  restore defaults go back to the saved choice or to Nearest; the row is hidden without a vehicle.
- **REFUEL-022** The texts of the row and the messages exist in every language, without format characters.
