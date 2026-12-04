# Error messages that say what to check (DIAG)
AutoDrive's error and warning messages say what happened, with what, and what to look at. They are built from text
keys so every player reads them in their language, shown for 12 seconds, and the server writes each one to its log.
Code: `scripts/Manager/Diagnostics.lua` (`ADDiag`), called where AutoDrive used to show its short message.

## Every message
- **DIAG-001** Every message is an error (or a warning where noted) shown for 12 seconds, made of text keys and at
  most 31 text arguments, has a hint on what to check, reads complete in every language (no key or `%s` left), and
  the server writes it to its log.
- **DIAG-002** The server's log line is the whole message with its arguments filled in (`[AD] ` and the text); when
  the arguments don't fit the text (too few, or a number format given something else than a number) the bare text is
  logged instead, without an error.

## Driving
- **DIAG-010** Can't calculate a path: names the vehicle, the target and how far the vehicle is from the network
  (`42 m`); when the nearest waypoint has no route to the target it names that waypoint and suggests the route
  check, otherwise it says that buildings, fences, trees, vehicles or steep ground are in the way; a target without a
  name is shown by its waypoint (`#9`).
- **DIAG-011** Can't reach a target: names the waypoint it starts from and that it may be on the other lane of a
  one-way road.
- **DIAG-012** Got stuck: the next waypoint, its distance and the speed (`next waypoint 120, 50 m, 0 km/h`), after
  8 seconds, and what blocks it (the other vehicle's name) when known.
- **DIAG-013** Leaving the field without a route to the unload target says from where to which target.
- **DIAG-014** A mode started without its targets says that no target is set, instead of doing nothing; the drive to,
  load, pickup and deliver and unload modes call it on the server.

## Refuel, repair, park
- **DIAG-020** No refuel station: each fuel it needs with its tank level and how many stations with that fuel were
  found, and that a target has to be within 15 m of the pump; a vehicle that needs no fuel gets a warning that it
  only refuels below 90 %.
- **DIAG-021** No workshop: the damaged units with their damage (undamaged ones are left out) and how many workshops
  were found, and the Auto repair setting.
- **DIAG-022** No park destination: names the tool it is missing for (`?` without one) and how to set it.

## Helpers, recording, bunker silo
- **DIAG-030** Wrong mode to take over from Courseplay or the helper: the current mode and which modes work; AI
  helper still active: whether Courseplay or the game's helper drives it; can't start the helper: not on a field
  (within 30 m), or the game's reason.
- **DIAG-031** Recording two roads stopped: both offsets the same (with the offsets), or reversing.
- **DIAG-032** Bunker silo: no shovel lists what is attached; no bunker in reach (100 m); nothing to load names the
  product (`?` when unknown); no trailer says what a trailer needs (within 50 m).
- **DIAG-033** An unknown Universal Autoload version gives one warning per session.

## Texts
- **DIAG-040** Every diagnostic, hint and Courseplay hint text exists in every language, is not empty and has no
  percent sign; every key the diagnostics, the ticker and the escape messages use exists in every language, and
  there is a Courseplay hint for each Courseplay info the ticker shows.
