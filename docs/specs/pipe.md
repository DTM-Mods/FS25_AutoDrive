# Staying under the pipe (PIPE)
Where a combine unloader places itself at a harvester: on which side the pipe is, the front/back pipe offset, how
hard it chases to stay under the pipe, how it steers with a trailer, what it does on the wrong side and how it never
reverses into the harvester's front. Code: `scripts/Utils/CombineUtil.lua`, `scripts/Modes/CombineUnloaderMode.lua`,
`scripts/Tasks/FollowCombineTask.lua`, `scripts/Tasks/EmptyHarvesterTask.lua`,
`scripts/Modules/SpecialDrivingModule.lua`.

## Pipe side
- **PIPE-001** The pipe side comes from where the pipe really is in the harvester's direction of travel (also when
  its pipe node points another way), not from an old cached side, and not from the rear waypoint AutoDrive picked; a
  folded or folding pipe keeps the side.
- ~~**PIPE-002**~~ Retired in od.92, replaced by PIPE-008 and PIPE-009 (a side not learned yet no longer stays
  unknown).
- ~~**PIPE-003**~~ Retired in od.92, replaced by PIPE-040 (1 to 2 m off the center line behind the harvester
  counted as a side).
- ~~**PIPE-004**~~ Retired in od.92, replaced by PIPE-041 (a standing harvester with a folded pipe is now approached
  on its pipe side).
- **PIPE-005** With the pipe side unknown the unloader stops instead of running to the pipe or chasing, but the
  front-strip check still comes first.
- **PIPE-006** Approaching beside the pipe joint (before the 10 m lock-on, or with the pipe folded), the unloader aims
  so that the trailer's fill point, not the cab, lines up with the joint: joint Z plus the cab-to-fill-point offset
  plus half the unloader's length.
- **PIPE-007** At a Courseplay combine the unloader waits while the pipe still moves, and once it has settled hands
  over to unloading after 3 seconds even when nothing flows yet, so it never waits for ever.
- **PIPE-008** The harvester is split into three equal side strips (its width plus 1 m on each side): the strip of
  the pipe joint decides, even with the pipe folded and the outlet on the other side; with the joint in the center
  strip the side the pipe unfolds to decides, else a deployed, settled outlet outside the center strip; that side is
  remembered (folding keeps it). An outlet in the center strip teaches nothing.
- **PIPE-009** Until a side is known that way (after a server restart, a pipe never seen out, a harvester without a
  pipe joint such as the Lexion, X9, S7 or CR11), the side the outlet is on right now counts, folded or moving, in the
  harvester's direction of travel (AutoDrive's own rule), when it is more than 0.5 m off the center line; it is not
  remembered, so a deployed outlet still decides once seen. An outlet within 0.5 m of the center line gives no side.

## Pipe offset front/back
- **PIPE-010** The setting Pipe Offset Front/Back (`pipeZOffset`, -5 m to +5 m in 0.25 m, shown as `-5.0m` ...
  `0m` ... `+5.0m`, default 0, vehicle setting) moves the unloader's place beside the combine forward (+) or back
  (-): the side chase, the dynamic chase and the place from the discharge node, and so the planning target; 0
  changes nothing. It also applies to choppers with a fixed pipe, but not to auto-aiming choppers, sugarcane
  harvesters or the place straight behind the combine.
- **PIPE-011** The setting is on the vehicle tab right after Pipe Offset and on the Overdrive tab, one tab shows a
  change made on the other, it is saved, loaded and synced like every vehicle setting, and its texts exist in every
  language.

## Chasing and steering
- **PIPE-020** Chasing a combine's pipe, the unloader drives the combine's speed within 1 m of its place; further
  back (up to 20 m) the combine's speed + 1 km/h + 3 km/h for every meter beyond 1 m; past its place it drops back
  by 3 km/h a meter; just past the place of a standing combine (under 3 m) it stops, and further past (under 20 m)
  it swings round at 8 km/h; the field speed and the caller's limit still cap it. Other callers drive as before.
- **PIPE-021** Chasing with a trailer of 4 m or more, it never steers tighter than a 12 m radius: the angle to the
  spot is capped at asin(distance / 24 m). When the cab is more than 75 degrees off the trailer it drives with the
  wheels straight until it is back under 60 degrees.

## Safety beside the harvester
- **PIPE-030** In a driving simulation of the real tasks (a harvester driving, turning and standing; a truck with an
  articulated trailer) the unloader reaches the pipe on the pipe side, from behind on either side and from beside on
  the wrong side (it lets the harvester pass), keeps its distance to the harvester also when the chase spot is too
  close, when the harvester veers toward it or when it starts too close, stays under the pipe through lane changes
  and U-turns, holds at a forward pipe spot without a stop loop for small and large tractors, and does not swerve
  when the chase line still holds the previous row's heading.
- **PIPE-031** A combine unloader never reverses into the area in front of the harvester it unloads: it stops and
  holds; behind the harvester, and in every other mode, it reverses as before.
- **PIPE-032** An unloader that holds on the wrong side remembers that side for the same harvester across new
  approaches, so it crosses behind the tail (outside a 12 m tail clearance) onto the pipe side; the memory is cleared
  once unloading starts and is not taken over by another harvester. A wait to let the harvester pass, or on the
  wrong side, inside the front strip starts a move aside instead.
- **PIPE-033** Backing off at a corner stops after 15 m and stays stopped, also when the vehicle drifts back a little.

## Which side the unloader takes
- **PIPE-040** The unloader is on a side of the harvester only when its center is outside the harvester's half width
  (as in AutoDrive); within it, for example behind the harvester 1 to 2 m off its center line, it is on neither side:
  it is not on the wrong side, is not remembered as on the wrong side and keeps its side chase. Beside the
  harvester it is on that side as before.
- **PIPE-041** Behind the harvester the unloader waits offset to the pipe side (half the harvester's width plus half
  its own plus 1 m), or straight behind the center when that lane is blocked or the side is unknown. Planning its way
  to a standing harvester it aims beside the pipe on the pipe side, also with the pipe folded (PIPE-009); only with
  the side unknown does it aim behind the center.

## Pulling up under the pipe
- **PIPE-050** Close to a combine (10 m) whose pipe is still moving, the unloader waits only while the combine
  stands, at most 6 seconds per approach, and that wait never starts a move aside; behind or beside a combine that
  drives it keeps chasing (beside the pipe joint until the pipe is fully out), so a pipe that folds and unfolds
  again never makes it stop and go.
- **PIPE-051** Once a combine's pipe is fully out and the unloader is within 10 m, it aims at the pipe tip and stays
  on the tip until it is more than 15 m away or the pipe is no longer fully out; it does not switch between the
  joint and the tip around 10 m.
- **PIPE-052** With the wrong side remembered and too close behind the tail to cross at the 12 m clearance, the
  unloader stops and lets a moving harvester pull away until it can cross (that stop in the front strip moves it
  aside instead, as in PIPE-032); only at a standing harvester does it drive round behind it (25 m behind its tail).
