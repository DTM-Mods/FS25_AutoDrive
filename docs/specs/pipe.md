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
- **PIPE-002** The harvester is split into three equal side strips (its width plus 1 m on each side): the strip of
  the pipe joint decides, even with the pipe folded and the outlet on the other side; with the joint in the center
  strip the outlet decides; an outlet on the center line or an unknown side gives no side (and no side is learned).
- **PIPE-003** The unloader's own side is the strip it is in; in the center strip it is on neither side.
- **PIPE-004** Behind the harvester the unloader waits offset to the pipe side (half the harvester's width plus half
  its own plus 1 m), or straight behind the center when that lane is blocked or the side is unknown; a standing
  harvester with a folded pipe is approached from behind its center while planning.
- **PIPE-005** With the pipe side unknown the unloader stops instead of running to the pipe or chasing, but the
  front-strip check still comes first.
- **PIPE-006** Approaching beside the pipe joint (before the 10 m lock-on, or with the pipe folded), the unloader aims
  so that the trailer's fill point, not the cab, lines up with the joint: joint Z plus the cab-to-fill-point offset
  plus half the unloader's length.
- **PIPE-007** At a Courseplay combine the unloader waits while the pipe still moves, and once it has settled hands
  over to unloading after 3 seconds even when nothing flows yet, so it never waits for ever.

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
