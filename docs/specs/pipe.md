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
- **PIPE-012** On an articulated harvester whose pipe sits on another part than the front one (Ropa Tiger: pipe on
  the rear half), the pipe joint, the unfold side and the outlet are measured from the part that carries the pipe,
  so steering or crab steering never moves the pipe to the other side or into the center strip. Harvesters with the
  pipe on the front part, trailed harvesters and reverse-attached ones are measured as before.
- **PIPE-013** Each time the unloader's side, the harvester's pipe side or the chase side changes, one line goes into
  the game log: `[AD] <unloader> side check: truck <side>, pipe <side>, local x <m> z <m>, chase <side>`.
- **PIPE-014** At a bunker harvester, each time the chase choice or one of its inputs changes, one line goes into the
  game log: `[AD] <unloader> chase choice: pipe <side>, chase <side>, left blocked <yes/no>, right blocked <yes/no>,
  on pipe side <yes/no>, planning <yes/no>, pipe out <yes/no>, joint x <m>`.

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
- ~~**PIPE-032**~~ Retired in od.103, replaced by PIPE-053 and PIPE-054.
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
- ~~**PIPE-052**~~ Retired in od.103, replaced by PIPE-054.
- **PIPE-053** On the first detection of a bunker unloader clearly on the side without the pipe, it remembers that
  side immediately in both the current chase and the unloader mode. The same harvester keeps that memory across
  replacement approach tasks until unloading starts; another harvester or restarting the job clears it. Before
  another approach alongside, recovery must line up on the pipe side behind the tail. A rear-follow target, a folded
  pipe, a stationary harvester or the ordinary far-distance chase must not bypass recovery. Centered trucks and
  unloaders already on the pipe side do not start this recovery; forage harvesters keep their existing behavior.
- **PIPE-054** During wrong-side recovery the cab must clear the tail by at least 12 m before crossing. Too close to
  a moving harvester, the unloader holds and lets it pull away; a hold in the front strip moves aside first. Too close
  to a standing harvester, it uses the existing route around the harvester (behind it when already behind the tail).
  Once clear it crosses toward a lane on the actual pipe side, independent of the rear chase target, at no more than
  the harvester's speed or 4 km/h, whichever is greater. It does not cross into a blocked pipe lane. Recovery ends only
  within 1.5 m of the pipe lane, outside the harvester's half width and facing within 30 degrees of its heading; merely
  crossing the center line does not end recovery. A new wrong-side detection reopens recovery even after alignment.
- **PIPE-055** Changes between recovery holding, routing around, crossing, blocked-lane waiting and alignment write
  one game-log line naming the truck, its side, the pipe side and its position; unchanged states do not repeat it.
- **PIPE-056** During recovery, a crossing steer point temporarily behind an angled cab must not make the
  ordinary under-pipe speed calculation stop the truck. Crossing keeps its bounded positive speed and the existing
  trailer steering and jackknife protection until it lines up.
