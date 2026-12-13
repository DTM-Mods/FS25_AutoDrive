# The harvester's way, leaving and finishing (HARV)
How a combine unloader keeps out of a harvester's path while it waits, gets out of the way when it blocks one,
drives clear when it is stuck, follows a standing combine that starts to move, chases with Active unloading, and
what happens when the harvester leaves or finishes. Code: `scripts/Manager/UnloaderClear.lua`,
`scripts/Manager/UnloaderEscape.lua`, `scripts/Tasks/MoveClearOfHarvesterTask.lua`,
`scripts/Tasks/EscapeToFieldEdgeTask.lua`, `scripts/Tasks/EmptyHarvesterTask.lua`,
`scripts/Manager/HarvestManager.lua`, `scripts/Modes/CombineUnloaderMode.lua`.

## Keep out of the harvester's way (waiting)
- **HARV-001** While it waits to be called, the unloader is in the way when one of its units stands in the strip in
  front of a moving harvester within 200 m: 50 m ahead (15 m for a forage harvester), the working width plus 5 m on
  each side; a harvester that has stood for 2 seconds has no strip.
- **HARV-002** It is also in the way in the turn zone: the headland band (20 m, or two working widths if that is
  more) at the end of the field the harvester heads to, from its own lane toward the side with standing crop; with
  crop on neither or both sides both ways count; without a field end ahead there is no turn zone.
- **HARV-003** It checks every second, only while standing (2 km/h at most) on a field; after 3 seconds in the way it
  moves to the nearest spot tried at 15, 25, 40, 60 and 80 m, directions away from the harvesters first, that is on
  the field, clear of the strips by 15 m and of the turn zones, with no other vehicle there, parked along the working
  direction; when there is none, 15 m outside the field edge.
- **HARV-004** While it moves it is not on the harvest manager's list of free unloaders and shows that it is moving out
  of the harvester's way; after a move it checks again after 15 seconds, and after three failed moves in a row it
  waits 60 seconds. While it plans a route to a harvester, a danger moves it at the first check and it lets go of
  the job.
- **HARV-005** While it plans a route to its own harvester, its units wholly in that harvester's pipe lane (see
  CATCH-036 and CATCH-037) are not in the way.

## Getting out of the way comes first
- **HARV-010** An unloader that stands in front of a standing harvester driven by a helper (AutoDrive's or
  Courseplay's), with nothing falling into it, for 4 seconds lets go of its job and moves to the nearest clear spot;
  in front means in the strip ahead, not beside it. A harvester stuck in a turn for 6 seconds also counts when the
  unloader is within 3 m of it.
- **HARV-011** Still blocking it 6 seconds after that, the unloader drives clear (when Drive clear when blocked is on)
  and says why with the harvester's name; while that runs the escape owns the vehicle; within 90 seconds of an
  escape it moves out of the way again instead.
- **HARV-012** A harvester driven by a person, or an unloader that is being filled, never triggers it.

## Drive clear when blocked
- **HARV-020** Driving clear switches off the unloader's collisions with vehicles for every shape of every unit (the
  ground, buildings and trees still count), tells every client to do the same, and switches them back on exactly as
  they were.
- **HARV-021** It drives to the nearest field edge and a few meters past it; off a field there is no edge.
- **HARV-022** Stuck against another vehicle also starts it (with a message); stuck against anything else AutoDrive
  reverses as before; with the setting off nothing happens.
- **HARV-023** At the edge it waits until no other vehicle overlaps it, then switches the collisions back on and
  carries on with its job; if AutoDrive was stopped meanwhile, a watcher switches them back on once nothing is near.

## Standing harvesters
- **HARV-030** When a combine the unloader was sent to has stood and then drives for half a second, the unloader
  switches to chasing it, whatever it is doing (planning, driving up, unloading).
- **HARV-031** With Active unloading on, an unloader reaching a standing combine goes straight into the chase and
  holds still under the pipe; the harvest manager sends an unloader as soon as the combine works on a field,
  without the pre-call level, the "almost full" cut-off or holding back the rear chase; the three "combine nearly
  full" give-ups are off.
- ~~**HARV-032**~~ Retired in od.103, replaced by HARV-033.
- **HARV-033** With Active unloading on, an unloader whose chase spot is behind a standing harvester holds still;
  after 10 seconds without anything falling in and not beside the pipe, it drives forward round the harvester (path
  finder kept to the field) to 25 m behind its tail. Beside the pipe with crop falling in it stays; beside the pipe
  with nothing falling, the trailer is moved along under the pipe first (after 8 seconds), and only when that does
  not help, or it is too far out, it goes round. The drive round has legs ahead, beside and behind the harvester,
  plans the next leg on arrival and gives up when the harvester rolls; it is done only when the whole rig is clear of
  the harvester, otherwise it counts as failed. The timer starts again when the harvester rolls.

  Wrong-side recovery (PIPE-053 and PIPE-054) takes priority over this ordinary rear waiting behavior.

## When the harvester leaves or finishes
- **HARV-040** When a harvester stops working (off to refuel or repair, helper off, pipe folded), its unloader and a
  queued second unloader stay switched on: at least 50 % full they drive off to unload (leaving the field first when
  they are on it and more than 30 m from the start target), otherwise they wait for the next call.
- **HARV-041** When a harvester's helper (the game's or Courseplay's) finishes its job, its unloaders (same first
  target) switch AutoDrive off: an empty one at once, one with grain on board after leaving the field and unloading,
  one already driving to unload after that drive. A player stopping the helper, another stop reason, another
  harvester on the same targets still working, a vehicle that is no harvester, and unloaders on other targets change
  nothing; a pulled forage harvester counts through its tractor; restarting clears it.
- **HARV-050** At the end of a row (every header raised) an unloader that has seen the header working stands where it
  is, also while the harvester calls for an unload or is full; once a header is lowered it chases again. It waits
  60 seconds at most, and not again before the header worked again; not for forage harvesters or harvesters without
  a header.

## Backing out of a bad spot
- **HARV-060** A stuck combine unloader backs out of its spot: it reverses until its front has been clear of objects
  for 4 seconds, and with an object at one front corner then turns away from it forward; it stops at the latest 10 m
  from where it started (`MAX_DISTANCE`, AutoDrive used 30 m) or after 20 seconds. Crop is no object: the fruit
  sensors are not asked, so crop ahead does not keep it reversing or turning. It leaves the trailer cover as it is.
- **HARV-061** Backing out ends once: when the front is clear in the same update as the 10 m or 20 second limit is
  reached, the task is finished (and the mode told) only once, not twice in one frame.

## Sideways harvesters (Nexat)
- **HARV-070** A trailed harvester module mounted more than 45 degrees off its carrier's direction (the Nexat, whose
  carrier drives crab-wise) counts as sideways; this is worked out once and cleared when the module is detached. A
  module in line with the carrier, one turned round, a reverse attached one and a harvester that is not trailed do
  not count.
- **HARV-071** For a sideways harvester the module (also when asked for its carrier) gives the direction of travel;
  the rig's width is the larger of the module's width and the carrier's length, its length the larger of the module's
  length and the carrier's width, and the strip in front of it is at least as wide as the rig.
- **HARV-072** A sideways harvester gets its own set of sensors, made once, with the side sensors moved out past the
  carrier's wheel units (half the rig's width + 1 m + half the sensor's width); the carrier keeps its own sensors. A
  harvester that is not sideways uses its own sensors.
