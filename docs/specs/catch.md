# Catching up with the combine (CATCH)
How a combine unloader gets to a harvester's pipe: why it waits, when it gives up planning for a while, how it
finds a way that never cuts through the crop, the longer run-up to the pipe, and the front-strip check that keeps it
out of the harvester's path on the way. Code: `scripts/Tasks/CatchCombinePipeTask.lua`,
`scripts/Modules/PathFinderModule.lua`, `scripts/Manager/UnloaderClear.lua` (approach check).

## Why it waits
- **CATCH-001** While catching up, the HUD says why it plans (again) instead of one catch-all text: starting, no path
  found, the combine moved on (more than 85 m), not lined up with the combine, the spot behind the combine is off the
  combine's field, the combine is almost full, paused; for the new paths the count of the 8 allowed is shown
  (`(2/8)`), while waiting behind the combine the count of its 20 tries (`(1/20)`). Every reason has an English text
  and the old catch-all text is gone.
- **CATCH-002** Every new path is written to the log with the vehicle, the combine, the reason and the count.
- **CATCH-003** After 8 new paths in a row without getting lined up, the unloader stands still for 30 seconds, says
  once why (the last reason, the tries) and which two settings to check (Restrict to field, Follow only on field),
  and shows a countdown; then it plans again. The count is kept on the vehicle across catch-up tasks and starts
  again once it is lined up. The texts exist in every language.

## Never through the crop
- **CATCH-010** Driving up to a combine's pipe with Avoid Fruit on, the path finder first searches with three times
  the step budget (also when it started small close to the combine, or with a longer path finder time), then may
  leave the field border (fallbacks 1 and 2; the new path finder only 1), but never gives up avoiding fruit
  (fallback 3); without a path it reports that there is no way around the crop. Without Restrict to field only the
  bigger search is done; with Avoid Fruit off it is not reported as crop.
- **CATCH-011** Chasing the combine uses no fallbacks, and paths that do not go to a pipe (e.g. to the network) are
  unchanged, fallback 3 included; the bigger search counts as one path finder state in the HUD; a new start clears
  the bigger search and the crop flag.
- **CATCH-012** With no way around the crop the catching unloader stands still with `No way around the crop to the
  combine` for 5 seconds (at a standing combine for the path finder's 10 seconds), plans again, writes it to the log
  once, does not count it as a new path and not as stuck; after 10 seconds without a way to the combine the search is
  stopped once and the unloader hands the job on or moves aside. The text exists in every language.

## Run-up to the pipe
- **CATCH-020** The straight run-up a combine unloader gets after its last turn before a combine's pipe is 1.5 times
  AutoDrive's: (half the combine's length + 0.765 x the tractor-and-trailer length) x 1.5, at least 1.5 x the path
  finder's target distance; for choppers with a fixed pipe 1.5 combine lengths; auto-aiming choppers and chasing
  straight behind a combine get no run-up.

## Front strip on the way
- **CATCH-030** On the way to the pipe the unloader is in danger when any of its units' footprints is in the strip in
  front of the harvester, or when the next stretch of its route (at least 15 m, more at higher speed to allow for
  braking) crosses the strip, also between two waypoints outside it; only the waypoints still ahead count, and the
  strip turns with the harvester.
- **CATCH-031** A danger is checked before driving, path planning, waiting to plan, reversing and the hand-over to
  the direct chase: the approach is canceled, the unloader lets go of the harvester and a move-aside task starts
  with the harvester's collisions on and no blind straight fallback; after moving clear it waits for a new call.
- **CATCH-032** Without a safe spot to move to, it brakes and searches again, and does not drive on along the old
  route; a safe approach still hands over to the chase directly.
- **CATCH-033** While catching up, the harvester is never excluded from the collision check.
- **CATCH-034** Only the server starts a move aside; a move without a destination, or whose route can not be found,
  never drives blindly straight ahead.
- **CATCH-035** Aborting the catch-up while it plans cancels the running path finder.
- **CATCH-036** For the harvester's own unloader (the one sent to it, also a second one sent after the first), a
  unit or a stretch of its route that lies wholly in the pipe lane, out beyond the harvester's half width on its pipe
  side (either side for a forage harvester), is not in the strip: a semi or a tractor and cart coming up or standing
  under a pipe 7 to 11 m out, beside a 12 to 14 m header, is never sent away. Across the harvester's front, on the
  side without the pipe, with the pipe side unknown and for every other vehicle the strip is as before.
- **CATCH-037** Inside the header's path (its half width plus 1 m) the pipe lane of CATCH-036 counts only while the
  unloader reaches back level with the harvester's body (its rearmost unit no further ahead than the body's front),
  as when it comes up beside it or stands under the pipe. Its own unloader standing, planning or routed ahead of the
  header in its path is in the strip and moves aside as before od.92; ahead of the harvester but out of the header's
  path it keeps the lane.

## Chasing straight away
- **CATCH-040** When the combine it is sent to drives with Active unloading on (a combine with a grain tank, not a
  forage harvester) and the unloader is on the same farmland as the combine, beside or behind it (not in front), the
  catch-up route is skipped: a running path search is canceled, the count of new paths starts again, and the unloader
  chases the pipe straight away; otherwise it plans its way as before.
- **CATCH-041** The hand-over to the chase without a catch-up route, which AutoDrive gives an unloader that is called
  while it is lined up behind the harvester, happens only when the unloader is on the side the chase runs on: with
  the harvester's Chase side on Auto anywhere behind it, with Chase side forced to left or right on that side or
  within the harvester's width, and anywhere behind it while Courseplay maneuvers (the chase then runs behind).
  Behind it on the other side of a forced Chase side, it plans its catch-up route to the chase position, like an
  unloader that is not lined up.
- **CATCH-042** An unloader that the chase turns away for being on the wrong side of a Courseplay harvester (the
  chase ends, the turn that follows has no turn data from Courseplay and gives up, the unloader waits for a call and
  is called again at once) plans a catch-up route on that call. It does not go round between waiting for a call and
  chasing without ever being told to drive, as it did every few frames behind a standing forage harvester with a
  forced Chase side, the harvester waiting for a trailer under its spout.
- **CATCH-043** Chase side forced to left on a Courseplay forage harvester that stands and waits to be unloaded, the
  unloader parked close behind it and to its right: the unloader drives round to the harvester's left side and the
  harvester starts working again. [manual]

## Every path search starts clean
- **CATCH-050** A new path search (the tasks reset the path finder before each one) starts with nothing left over
  from an aborted search, with either path finder (Settings, Pathfinder: A* or Custom), so a path the search finds is
  the path that gets driven. Before od.100, with Custom, one aborted search (no path, the 10 second timeout, a chase
  straight away, a move aside given up) left every path found after it empty until the game was loaded again: the
  unloader planned again and again (`No way to the combine found, trying again`) and leaving a field or driving to a
  destination could not calculate a path. With A*, a short path found close to the target (Dubins) is driven as found.
