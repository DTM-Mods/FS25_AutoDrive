# Key bindings (KEY)
Overdrive's actions and their default keys. All of them can be changed in the game's control settings; like
AutoDrive's other keys they work in a vehicle, the fleet overview also on foot (see FLEET-007). Code: `modDesc.xml`,
`scripts/Manager/InputManager.lua`.

## Defaults
- **KEY-001** The default keys are: undo Ctrl+Z, redo Ctrl+Y, preview of the next undo Left Alt+Z, move waypoint
  Left Shift, even out Ctrl+Alt+J, straighten Ctrl+Alt+K, smooth Ctrl+Alt+U, route check Ctrl+Alt+N, fleet overview
  Ctrl+Alt+I, waypoint actions wait / horn / lights / unlock load Ctrl+Alt+W / H / L / B, speed zones 15 / 30 / 50 /
  off Ctrl+Alt+1 / 2 / 3 / 0, unload products Ctrl+Alt+F, load products Ctrl+Alt+G, route preview Ctrl+Alt+P.

## Wiring
- **KEY-010** Every one of these actions is declared in modDesc and has a name in the control settings in every
  language; move waypoint and the undo preview are registered as held keys on the vehicle, the others are handled by
  AutoDrive's input manager.
