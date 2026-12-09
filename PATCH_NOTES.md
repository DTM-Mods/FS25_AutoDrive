# AutoDrive Overdrive: PropaineX edits, patch notes

Changes made on top of AutoDrive Overdrive (by chrisdfennell, based on AutoDrive by the AutoDrive Team).
Newest first. "Untested" means it has not been tried in the game yet.

## 3.0.1.4-od.104 (2026-12-14): unloaders with the Custom pathfinder no longer replan after one failed search
*Untested in the game. Offline tests (`test_pathfinder_clean_start.py`, full `run_all.py` suite) passed. TEST BUILD, not in /FTPness.*

- Fixed: with the Pathfinder setting on Custom, one failed or canceled path search (no path, the 10 second
  timeout, chasing the combine straight away, a move aside given up) made every later search come back empty
  until the game was loaded again. Unloaders kept re-planning ("No way to the combine found, trying again"),
  and leaving a field or driving to a destination could not calculate a path. Every new search now starts
  clean, with either pathfinder (CATCH-050).

## 3.0.1.4-od.103 (2026-12-13, PropaineX): enforce wrong-side recovery before another approach
*Untested in the game. Full offline suite, 79 real approach checks, 60 turn simulations, Lua 5.1 syntax and
local CI checks passed. All 363 requirements are accounted for; shared strict checks retain existing findings in
AD_HANDOFF.md and ModHub metadata. Uploaded to the FTP server at /FTPness and /FarmingSimulator2025/mods on
2026-12-13 (88 files, SHA-256 cef4d05880f06d1b98b48a3379c1462ab2fadf7a28d8b761c3ad464d51a9e072;
previous copies archived).*

- A bunker unloader that finds itself on the side without the pipe now activates its existing recovery memory
  immediately. Rear-follow, a folded pipe and a standing harvester cannot send it into another wrong-side approach.
- Recovery holds until the cab has 12 m of clearance behind the tail, crosses into the pipe-side lane, and hands back
  to the normal approach after lining up. A blocked pipe lane makes it wait; too close to a standing harvester, it
  uses the existing route around the harvester. Replacement approach tasks keep the recovery memory.
- Crossover speed stays capped at the harvester's speed or 4 km/h, whichever is greater. An angled truck keeps moving
  through its crossover instead of stopping because the steering target temporarily lies behind its cab.
- Recovery changes are written to the server log, including holding, crossing, routing and alignment.
- Requirements: PIPE-053, PIPE-054, PIPE-055, PIPE-056 and HARV-033.

## 3.0.1.4-od.102 (2026-12-13, PropaineX): unloader on the pipe side of articulated harvesters (Ropa Tiger)
*Untested in the game. Diagnostic build. Offline tests (`test_pipe_side.py`, full `run_all.py` suite), spec check
(PIPE-012, PIPE-013, PIPE-014) and CI checks passed. Uploaded to /FTPness 2026-12-13 (88 files, SHA-256
2d9eaa0d...a855; od.101 archived 20261213-023245). Does not yet fix the unloader running up the Tiger's right lane on
field 42: the log lines are there to find out why.*

- Fixed: the pipe side of an articulated harvester was measured from its front half, but the Ropa Tiger's pipe
  joint sits on the rear half (1.33 m left, 6 m behind the articulation joint). Steering the rear half 20 degrees or
  more put the joint on the right in AutoDrive's eyes, so the unloader chased the Tiger on the side without the pipe.
  `AutoDrive.getPipeSideFrame` now measures the joint, the unfold side and the outlet from the part that carries the
  pipe (PIPE-012). Harvesters with the pipe on the front part, trailed and reverse-attached ones are unchanged.
- Diagnostics: the unloader's side check (truck side, pipe side, position beside the harvester, chase side) is
  written to the game log on every change, so a wrong side can be read straight from the server log (PIPE-013).
- Diagnostics: at a bunker harvester every input of the chase choice (pipe side, chase side, left/right lane blocked,
  on the pipe side, planning, pipe out, joint x) is written to the game log once per change (PIPE-014).

## 3.0.1.4-od.101 (2026-12-07, PropaineX): fix loadside="none" on Universal Autoload trailers + expanded pickup diagnostics
*Untested in the game. Offline tests (`test_al_load.py`, `test_overdrive_wiring.py`, `test_keys_package.py`, full `run_all.py` suite) and CI checks passed. Uploaded to /FTPness and local mods 2026-12-07 (88 files, SHA-256 aef89bdc...0268; od.100 archived 20261207-115719; diagnostic build).*

- Fixed: `AutoDrive:setALOn` now checks `AutoDrive.ensureALLoadside(object)` so a Universal Autoload trailer
  saved or reset with `loadside="none"` (like `Profi Liner` `vehicle48f70cf` in `savegame1/vehicles.xml`) is
  switched to `"both"` before `ualStartLoad()` runs, instead of leaving `isValidForLoading` returning `false` for
  all pallets (`valid=0`), while preserving explicit `"left"` or `"right"` choices.
- Diagnostics: expanded `AutoDrive.logALPickup` to log `mount0`, up to 4 distinct `availableObjects` samples
  (`fillType`, validity, `mount`), `currentState` side/filter/material, and `ual*` methods on the trailer if
  `valid == 0` with pallets present.

## 3.0.1.4-od.100 (2026-12-07, PropaineX): close all curtain sections on departure + deeper UAL pickup logs
*Untested in the game. Offline tests (`test_overdrive_wiring.py`, `test_al_load.py`, `test_keys_package.py`, full `run_all.py` suite) and CI checks passed. Uploaded to /FTPness 2026-12-07 (88 files, SHA-256 799c3362...ed04; od.99 archived 20261207-113421).*

- Fixed: `AutoDrive.closeCurtain`, `AutoDrive.isCurtainClosed`, and `ADTrailerModule:reset` now check and close
  all curtain sections (including `LeftFront` and `RightFront`) so any front curtain already left open in a
  savegame or opened during loading is shut cleanly and never stays bunched up on the road, while
  `AutoDrive.openCurtain` still opens only the rear sections.
- Diagnostics: `AutoDrive.logALPickup` now also records `mat`, `side`, `filter`, `validCount`, and a sample
  available pallet's validity/mount state on pickup start/retrigger/finish (and fixes `curtainsReady` scope on
  retrigger logs).

## 3.0.1.4-od.99 (2026-12-07, PropaineX): rear-only curtains on curtainsiders (no spec_cover conflict)
*Untested in the game. Offline tests (`test_overdrive_wiring.py`, `test_field_extras.py`, full `run_all.py` suite) and CI checks passed. Uploaded to /FTPness 2026-12-07 (88 files, SHA-256 af5404d1...2720; od.98 archived 20261207-105842).*

- Fixed: `AutoDrive.setTrailerCoverOpen` called `trailer:setCoverState(#covers, false)` / `(0, false)` even on
  curtain-side trailers that are controlled by `openAllCurtains` / `closeAllCurtains`, opening all four
  curtains when pulling up to a trigger and fighting `playAnimation` so closed and open curtain meshes could
  stick overlapping. `setTrailerCoverOpen` now skips trailers with `AutoDrive.hasCurtainAnimations(trailer)`.
- Fixed: `forEachCurtain` now also matches `"rear"` names and excludes `"front"` sections when only front
  names are tagged, ensuring only the rear curtains open and close (logged once per trailer as `[AD] Curtains`).

## 3.0.1.4-od.98 (2026-12-07, PropaineX): cycle tension belts after sales and every 5 s Shift-R pickup watchdog
*Untested in the game. Offline tests (`test_al_load.py`, `test_strapped_load.py`, full `run_all.py` suite) and CI checks passed. Uploaded to /FTPness 2026-12-07 (88 files, SHA-256 2072980d...d705; od.97 archived 20261207-102229).*

- Fixed: after every sale (`ADStrappedLoad.relock` and `UnloadAtDestinationTask:finished` for UAL trailers),
  AutoDrive now cycles the tension belts (`off -> on`, leaving empty Universal Autoload decks unfastened) via
  `AutoDrive.cycleTensionBeltsAfterSale` so Universal Autoload refreshes what remains on the trailer instead
  of carrying locked straps or stale object tracking onto the next stop or back to pickup.
- Fixed: at a pickup point, `LoadAtDestinationTask` no longer stalls forever waiting for `getAllCurtainsOpen`
  (caps curtain wait at 3.5 s) and runs a 5-second stall watchdog (`AL_RETRIGGER_TIME = 5000`) while
  `fillLevel` is unchanged: every 5 s without pallet movement it forces a fresh Shift-R retrigger
  (`AutoDrive.retriggerALTrailers`, stopping any stuck `spec.isLoading == true`, cycling straps via
  `AutoDrive.cycleEmptyTensionBelts` if the trailer is empty, and calling `ualStartLoad()`), until full.

## 3.0.1.4-od.97 (2026-12-07, PropaineX): Universal Autoload pickup waits for curtains, retries loading, and continues
*Untested in the game. Offline tests (`test_al_load.py`, full `run_all.py` suite) and CI checks passed. Uploaded to /FTPness 2026-12-07 (88 files, SHA-256 03e6f497...6fb8; od.96 archived 20261207-094002).*

- Fixed: `LoadAtDestinationTask` checked only the cached `vehicle.ad.hasAL` flag instead of also checking
  `trailerModule:getHasAL()`, so trailers where `vehicle.ad.hasAL` was stale never triggered Universal Autoload
  at the pickup point.
- Fixed: `LoadAtDestinationTask` triggered `activateALTrailers` on the first stopped frame while curtains on
  curtainsiders (e.g. Krone Profi Liner) were still opening, and never retried afterwards. It now waits for
  `AutoDrive.getAllCurtainsOpen` before activating Universal Autoload, retries on the 3 s retry timer whenever
  UAL is not actively loading (`AutoDrive.isALLoading`) and the trailer isn't full yet (including after cycling
  multiple selected fill types), and continues to the delivery target once loaded.

## 3.0.1.4-od.96 (2026-12-07, PropaineX): strapped/pallet loads start selling sooner on approach and stay unlocked until clear of the trigger
*Untested in the game. Offline tests (`test_strapped_load.py`, `test_bestprice.py`, `test_unloadfilter.py`) and CI checks passed. Uploaded to /FTPness 2026-12-07 (88 files, SHA-256 de6494f5...a077; od.95 archived 20261207-091128).*

- Fixed: long pallet trailers (e.g. Krone Profi Liner) drove the front of the trailer past shorter sell triggers
  before `isTargetReached()` finally unlocked the pallets, leaving the front stack unsold and the truck parked
  waiting. `ADStrappedLoad.updateApproach` now unlocks sellable pallets 25 m before the unload target (keeping
  belts visually closed while rolling in) so the front of the trailer sells as soon as it enters the trigger.
- Fixed: the settle window resets on arrival at the target, and any leftover pallets stay unlocked while the
  truck pulls away (`ADStrappedLoad.updatePendingRelocks`) until 25 m clear of the trigger (or all sold / 30 s
  max / AutoDrive stopped), so the rear of the trailer can also finish selling as it rolls through.
- Fixed: `ADStrappedLoad.stopFinished` no longer traps trucks with `ALUnload = 0` at a trigger if a station does
  not buy part of a UAL-tracked pallet load, and `UnloadAtDestinationTask:abort()` / `continue()` now re-lock
  any released pallets cleanly.

## 3.0.1.4-od.95 (2026-12-05): a truck behind the harvester on the wrong side drives round instead of freezing
*Untested in the game. Full release, live in /FTPness since 2026-12-05 (the server loads it after a restart).
Offline suite (new: 49 checks on the hand-over to the chase, with the real unloader mode, task queue, harvest
manager and tasks), spec check and CI checks passed.*

- Fixed: a truck that was called while it stood lined up behind the harvester was handed straight to the chase, also
  when it stood on the wrong side for the harvester's "Chase side" setting (forced to left or right, the truck
  behind it on the other side). The chase turned it away at once. At a Courseplay harvester the truck was then sent
  back to wait for a call and called again, every few frames, without ever being told to drive: its status flickered
  between "Waiting for call" and "Chasing combine", and a forage harvester waiting for a trailer under its spout
  ("Needs to be unloaded") stood there with it for good. This happened after a Courseplay corner, where the truck
  follows behind the harvester and can end up on the other side. On the wrong side the truck now plans a route round
  to the chase side, as it does when it is not lined up. With Chase side on Auto, and on the forced side or straight
  behind the harvester, nothing changes.

## 3.0.1.4-od.94 (2026-12-03): fixes from the specs review
*Untested in the game. TEST BUILD, not in /FTPness. Offline suite, spec check and CI checks passed. Everything in
od.93 and od.92 below is in this build too.*

- Fixed: backing out of a bad spot could finish twice in one frame (front clear in the same update as the 10 m or
  20 second limit), so the mode was told twice that the task was done.
- Fixed: with two chosen refuel targets that can't be used, taking turns, the "refuels at the nearest instead"
  message came every time instead of once a minute per name.
- Changed: Overdrive's own code no longer catches errors with pcall. Calls to functions another mod or the game may
  not have check that they exist instead. The ticker, the fleet on the map, the waypoint panel, the waypoint
  selection, the route problem markers and the route preview no longer switch themselves off after an error: an
  error now shows in the log every time it happens, so it can be found and fixed. **Please check the log after
  playing with this build.**
- The server's log line of a diagnostic message is the bare text when its arguments don't fit (no error).
- Removed: taller pallet areas at selling points. It was switched off (it moved some pallet triggers and rope pallets
  stopped selling), so nothing changes in the game.
- Text: the key binding names say "Neighbor"; the README's route check and jackknife guard describe what the code
  does.

## 3.0.1.4-od.93 (2026-12-02): od.92 review: a truck parked ahead of the header still moves aside
*Untested in the game. TEST BUILD (GitHub pre-release), not in /FTPness. Offline suite (65 checks on the unloader
approach, 9 new), CI checks and Lua 5.1 compile passed. Everything in od.92 below is in this build too.*

- Fixed (od.92): the truck sent to a harvester was never "in front" anywhere out beside the harvester's body on the
  pipe side, also standing or planning a route 20 m ahead of the harvester right in the header's path, where the
  header would drive into it. Inside the header's path (plus 1 m) the pipe side now only counts while the truck
  reaches back level with the harvester's body, as when it comes up beside it or stands under the pipe; ahead of the
  header in its path it moves aside as before od.92. Under the pipe and coming up the pipe side nothing changes.
- Fixed (od.92): the new stop that lets a moving harvester pull away before the truck crosses behind its tail did
  not check the strip in front of the harvester first, as every other stop on the wrong side does; in the strip
  (for example ahead of the harvester after a headland turn) the truck now moves aside.

## 3.0.1.4-od.92 (2026-12-02): unloaders come up on the pipe side, pull all the way up under the pipe and stay there
*Untested in the game. TEST BUILD (GitHub pre-release), not in /FTPness. Offline suite (new: 56 checks on the real
pipe side, front strip and move-aside code), CI checks and Lua 5.1 compile passed.*

- Fixed: a truck pulling up under the pipe, or already under it, was sent away with "moving clear of harvester
  approach (in front)" or "(route crosses front)". The strip in front of a moving harvester (header width plus 5 m
  each side) also covered the pipe lane: a pipe reaching 7 to 11 m out sits inside it with a 12 to 14 m header.
  The truck sent to a harvester is no longer "in front" while it is (or drives) wholly out beside the harvester on
  its pipe side, either side of a forage harvester. Across the front, on the side without the pipe, and for every
  other truck the strip works as before. A second unloader coming up after the first is treated the same way.
- Fixed: after a server restart the pipe side of a Lexion, X9, S7, CR11 and other combines without pipe nodes was
  unknown until the server had seen that combine's pipe out. Meanwhile trucks waited behind the combine's center,
  45 m back, or stopped dead with Active unloading on. The side now comes from where the folded pipe sits, as in
  AutoDrive (more than 0.5 m off the center line); the pipe seen out still decides once it has been.
- Fixed: a truck behind the harvester 1 to 2 m toward the side without the pipe counted as "on the wrong side"
  (od.89's strips), was sent behind the harvester again, or stopped and crossed behind the tail. As in AutoDrive,
  only a truck outside the harvester's width is on a side now.
- Fixed: stop and go at the pipe. Within 10 m of a combine whose pipe was still moving the truck stopped, also
  behind a moving combine: it fell back, the pipe folded, unfolded again, and round it went. It now waits for the
  pipe only beside a standing combine, at most 6 seconds, and never moves aside from that wait.
- Changed: once a pipe-node harvester's pipe is out and the truck is within 10 m, it stays on the pipe tip until it
  is more than 15 m away (it switched between the joint and the tip around 10 m).
- Changed: a truck that remembered being on the wrong side and is too close behind the tail to cross now stops and
  lets a moving harvester pull away; only at a standing harvester does it drive round behind it. It used to let go
  of the job and drive off, for example after a headland turn.

## 3.0.1.4-od.91 (2026-11-30, PropaineX): fix Overdrive vs base AutoDrive clashes (pipe-lock wait, MP flags, lights, best-price reset)
*Untested in the game. Offline suite, CI checks and Lua 5.1 compile passed. Uploaded to /FTPness 2026-11-30 (88 files, SHA-256 7db32d98...5b7f; od.90 archived 20261130-115516).*

- Fixed: `od.87`'s "wait beside the pipe joint while the pipe swings out" check was unreachable whenever Active
  Unloading / Pipe Lock was enabled (`FollowCombineTask:updatePipeLock` returned earlier in `update()`). It now
  runs inside `updatePipeLock` with front-strip clearance still taking priority.
- Fixed: multiplayer waypoint creation (`CreateWayPointEvent` and `CreatePlaceableEvent`) still serialized
  waypoint flags as 16-bit / 8-bit integers, silently truncating Overdrive's unlock-load and speed-zone bits
  (bits 16-18). Both events now use `Int32`.
- Fixed: waypoint-action lights (`LIGHTS_ON` / `LIGHTS_OFF`) were immediately overwritten on the same frame by
  base AutoDrive's `updateAutoDriveLights()` automatic day/night check. `actionLightsOverride` now preserves the
  waypoint action until AutoDrive stops.
- Fixed: `bestPriceActive` / `bestPriceProducts` were not cleared on `stopAutoDrive()` and were not gated by
  active mode in `ADBestPrice.mayUnload()`, allowing stale Best Price state to block unloading after switching
  a truck to Combine Unloader or BGA.

## 3.0.1.4-od.90 (2026-11-30, PropaineX): trailer Z offset on joint approach, CP pipe-wait timeout, wrong-side memory
*Untested in the game. Offline suite, CI checks and Lua 5.1 compile passed. Uploaded to /FTPness 2026-11-30 (88 files, SHA-256 d5db3fed...3874; od.89 archived 20261130-100310).*

- Fixed: when aiming beside a harvester's pipe joint (before the 10 m tip lock or while the pipe is folded),
  the approach target used the raw joint Z coordinate without the trailer's cab-to-fill-point offset, parking
  the cab at the harvester's rear axle with the trailer 8-12 m behind the pipe. Joint approaches now apply
  the same trailer Z offset (`getDynamicSideChaseOffsetZ_fromDischargeNode`) as the pipe-tip approach.
- Fixed: on a Courseplay combine, `EmptyHarvesterTask` ("Drive to combine pipe") sat indefinitely with the
  parking brake on after reaching its waypoint if grain was not already flowing. It now still waits while the
  pipe is actively swinging out, but hands off to unloading / chase mode after 3 seconds once the pipe is
  settled so the truck pulls cleanly under the pipe.
- Fixed: when an unloader holds on the wrong side or triggers a standing go-around, it now always remembers
  that wrong side (`odWrongSide`) so the re-approach crosses behind the tail onto the pipe side. If stuck
  holding on the wrong side beside a stationary or reversing harvester for over 3 seconds, it actively drives
  round the harvester instead of waiting indefinitely.

## 3.0.1.4-od.89 (2026-11-30, PropaineX): three side strips, pipe side from the joint, tip at 10 m, choppers favor left
*Untested in the game. Offline suite, CI checks and Lua 5.1 compile passed. Uploaded to /FTPness 2026-11-30 (88 files, SHA-256 ead844db...6d66; od.88 archived 20261130-082547).*

- New: AutoDrive splits each harvester into three strips: the harvester's width plus 1 m on each side, cut
  into three equal parts (left, center, right). A 4 m harvester gives three 2 m strips. Every left / right /
  center decision now uses them: the pipe side, which side the truck is on (two places), and when a truck
  crossing behind the harvester counts as out in the pipe lane (the old 1 m border, now the strips' outer edge).
- Changed: a combine, beet or potato harvester's pipe side comes from the pipe's JOINT, not its tip. Joint in
  the left or right strip: that side. Joint in the center strip: the side the pipe unfolds to (read from the
  pipe's unloading position in the game's pipe data). The side is known even with the pipe still folded,
  and a swinging pipe can't change it. If neither works, it learns from the unfolded outlet as before.
- Changed: the truck aims beside the joint until it is within 10 m (was 20 m) and the pipe is fully out,
  then locks on to the tip.
- Changed: forage harvesters favor the left side (harvesting from the middle of lands keeps crop and
  windrows on the right). Right only when left is blocked or not reachable. Replaces od.87's "side with the
  most open field".

## 3.0.1.4-od.88 (2026-11-25, PropaineX): truck no longer pulled away at the chopper; cover stays open
*Untested in the game. Offline suite, CI checks and Lua 5.1 compile passed. Uploaded to /FTPness 2026-11-25 (88 files, SHA-256 60eb94fa...304c; od.87 archived 20261125-202816).*

- Fixed: next to a working forage harvester the truck replanned ("not lined up"), drove in, and a few
  seconds later was sent away with "moving clear of harvester approach (route crosses front)". The
  look-ahead on its route ran past its target into the 15 m strip in front of the chopper. Within 20 m
  of a forage harvester the route is no longer checked against the strip. The truck itself standing
  in the strip still counts ("in front").
- Fixed: the trailer cover shut the moment the truck was sent to move clear, just before the chopper
  would have started unloading. While moving clear of a harvester it was loading from, the cover now
  stays open unless the trailer is full. It still shuts when the truck is more than 50 m from that
  harvester, waits to be called, or leaves the field.

## 3.0.1.4-od.87 (2026-11-25, PropaineX): forage harvester front strip, pipe joint approach, roomier chopper side
*Untested in the game. Offline suite, CI checks and Lua 5.1 compile passed. Uploaded to /FTPness 2026-11-25 (88 files, SHA-256 aa94dffc...da75; od.78 archived 20261125-185234).*
*Built on od.78 (od.79-od.86 were rolled back on 2026-11-25).*

- Fixed: on field 50 the truck looped "moving clear of harvester approach (route crosses front)" every
  20-30 s beside a standing forage harvester. Every route touched the 50 m strip in front of it.
- A harvester standing still (under 1 km/h for 2 s) has no front strip for the "in the way" checks.
  Safe parking spots still keep clear of it.
- Forage harvesters: the front strip is 15 m long (was 50 m). Combines keep 50 m.
- Combines: while driving in, the truck aims beside the pipe joint (the first moving pipe node), on the
  pipe side. Within 20 m it waits while the pipe is still moving out ("waiting for the pipe to finish
  moving out" in the log), then aims at the pipe tip and pulls in under it.
- Forage harvesters: when planning the route, the truck tries the left side first. It takes the right
  only when the right has more open, harvested field: standing crop and off-field count as no room
  (checked out to 40 m, level with the harvester and 10 m behind it). A side set in the chase side
  setting still wins. Only combines wait for the pipe; the chopper's spout never counts as "moving out".

## 3.0.1.4-od.78 (2026-11-21, PropaineX): distinguish the physical pipe side from the approach target
*Untested in the game. Offline checks passed.*

- Identify a bunker harvester's pipe side from the deployed outlet in its direction of travel. Keep that
  measurement while the pipe folds; ignore an outlet within the harvester's half-width plus 0.25 m.
- Judge the truck's side in that same frame, regardless of which way the truck faces. Its center inside
  the harvester's half-width plus 0.25 m counts as center/crossing rather than confidently left or right.
- A temporary rear-follow target no longer defines the physical pipe side or the wrong-side stop check.
- Rear waiting targets use the pipe side when clear, or the center when blocked or unknown. They no longer
  choose the opposite side just because it is free. An unknown side cannot become a side-approach target.
- Until a deployed outlet has established the side, the pipe chase waits instead of guessing. It still
  moves aside if that wait would obstruct the harvester's front strip. First-use automatic pipe opening
  and recovery from this wait need testing with Courseplay and the Ropa on the server.
- Optional combine debug reports changes in measured truck side, pipe side and chase side with local
  coordinates. Offline rotation, folding, rear-target and approach-safety regressions pass; real driving
  remains untested.

## 3.0.1.4-od.77 (2026-11-21, PropaineX): clear the harvester's approach; finish the wrong-side and corner fixes
*Untested in the game. Source changes only; not packaged or installed.*

- **Catching up:** before driving or switching into chasing, check the truck and every trailer against the
  harvester's front strip (50 m ahead, working width plus 5 m on each side). Also check the next 15 m of the
  route, or further at higher speeds to allow for braking. A crossing route switches to the existing move-aside
  task and then waits for a fresh call. This check also runs during approach planning, waits and reversing.
- **Approach collisions:** the assigned harvester now counts as an obstacle during catch-up.
- **Waiting in front during the pipe chase:** the wrong-side and let-it-pass holds use the same move-aside
  check, so they do not deliberately park a truck in the harvester's front strip.
- **No blind escape:** approach clearance disables the straight-ahead fallback. If no safe destination exists,
  brake and retry the search; if no route can be found, return to the normal waiting/call cycle.
- **Wrong-side loop:** retain od.76's remembered side and 4 km/h minimum crossing speed. The 12 m rear clearance
  can no longer be overridden by the steering look-ahead. If too close to cross, use the existing route behind
  the harvester instead of steering a U-turn at its tail. Clear the remembered side when changing harvesters or
  resetting the unloader mode.
- **Corner back-off:** retain the 15 m limit behind the harvester and latch it until the chase resumes, so drifting
  inside the limit does not start another reverse. Outside-turn handling stays as before.
- **Diagnostics:** od.76's temporary console prints now use AutoDrive's optional combine debug channel.
- Code: `scripts/Manager/UnloaderClear.lua`, `scripts/Tasks/CatchCombinePipeTask.lua`,
  `scripts/Tasks/FollowCombineTask.lua`, `scripts/Tasks/MoveClearOfHarvesterTask.lua`,
  `scripts/Modes/CombineUnloaderMode.lua`.

## 3.0.1.4-od.76 (2026-11-21, PropaineX): unloader stops looping on the wrong side; 15 m back-off at a corner
*Untested in the game. TEST BUILD: temporary `[OD76 diag]` lines in log.txt, remove before release.*

- **Wrong side loop (beet harvester):** the truck came up the side without the pipe, reached the back of the
  harvester, backed off, and came straight back up the same side, over and over. Two causes:
  - The od.59 "pushed out on the side without the pipe" note was cleared every frame (`updateStates`), so it never
    worked. It now lasts until the truck is in the pipe lane.
  - Backing off ended the chase task, and the new task forgot the side. The unloader now remembers "backed off on
    the wrong side of this harvester" until grain goes in. The next chase crosses to the pipe side 12 m behind the
    tail (clear of it) instead of 4 m.
- **Crossing behind a standing harvester:** the follow speed while crossing to the pipe side is at least 4 km/h
  (it could be 0 and the truck stood until it backed off).
- **Corner turn, truck behind the harvester:** backs up 15 m, then stands until the turn is over (it used to back up
  the whole turn). Outside of the turn: unchanged.
- Code: `scripts/Tasks/FollowCombineTask.lua`.

## 3.0.1.4-od.75 (2026-11-21, PropaineX): release clean-up, test diagnostics removed
*No change to how anything drives. All checks and tests pass.*

- **Unloader recorder removed:** the test recorder (od.68) that wrote CSV files of every unloader run to
  `modSettings/FS25_AutoDrive/recorder/` is gone (`scripts/Utils/ADRecorder.lua` deleted, no longer loaded).
- **holdReason tags removed:** the per-tick "which rule drove the truck" tags (od.65), only read by the LogSeek test
  mod, are gone.
- **Unloader test logging removed:** 44 `[AD] <truck>: ...` lines that narrated the unloader's moves for bug hunting
  (lane released, end of row, let it pass, pointing into, backing up, harvester finished ...) no longer go to
  log.txt, along with their log-once flags. AutoDrive's own log lines and the error and warning messages players see
  (also written to the log) stay.
- Tests: the checks that only looked for those log lines were removed; the behavior checks stay.

## 3.0.1.4-od.74 (2026-11-20, PropaineX): only the back curtains are forced
*Untested in the game.*

- **Back curtains only:** on a trailer with front and back curtain sections (Krone Profiliner: left/right front and
  left/right back), AutoDrive now forces only the two back sections open and shut. The front sections stay the way
  the player set them, and an open front section no longer counts as "curtains not closed". Trailers without
  front/back sections behave as in od.73.
- Code: `scripts/Utils/AutoDriveUtilFuncs.lua` (forEachCurtain, isCurtainClosed).

## 3.0.1.4-od.73 (2026-11-20, PropaineX): curtains forced open and shut, synced on a dedicated server
*Untested in the game.*

- **Closing sent to every player:** closing the curtains ran on the server only (noEventSend true), so on a dedicated
  server players saw them stay open and the state drifted. Closing is now sent to everyone, like opening since od.71.
- **Forced close after leaving:** the close was tried once when the truck left, and skipped if a curtain was still
  moving. Now a watcher keeps closing every open side until all are shut (up to 20 s, AutoDrive.CURTAIN_WATCH_TIME).
- **Forced open per side:** opening only ran when every side was shut; now each side that is not fully open opens.
- **Tip point:** trucks also force their curtains open on arriving at the unload point and shut when they leave.
- Code: `scripts/Utils/AutoDriveUtilFuncs.lua` (closeCurtain, openCurtain, closeAllCurtains, updateCurtainWatch),
  `scripts/AutoDrive.lua` (update), `scripts/Tasks/UnloadAtDestinationTask.lua`.

## 3.0.1.4-od.72 (2026-11-20): no touching the tail when the harvester turns away
*Untested in the game; unloader simulator: sweep 14 now has no contact (od.64 to od.71: 2 of 60).*

- **Catching up behind the tail:** od.64 let a truck that had crossed to the pipe side catch up again, so it pulls up
  alongside. But "crossed" counted from the harvester's center line: a truck still behind the tail, inside the
  harvester's width, sped up too, and when the harvester turned away its tail swung into the truck (sweep 14: start
  behind on the wrong side, 8 deg/s turn away, gap -1.25 m). The crossing speed limit now holds until the truck is
  1 m out beyond the harvester's side (LANE_CROSS_CLEAR); from there it catches up as in od.64.

## 3.0.1.4-od.71 (2026-11-18, PropaineX): curtains open for everyone on a dedicated server
*Untested in the game.*

- **Curtains on a dedicated server:** od.70 opened the curtains at the pickup point, but only on the machine AutoDrive
  runs on (the animation was started without being sent to the players). In single player that is you, so it worked;
  on a dedicated server the curtains opened on the server and the players still saw them shut. Opening the curtains is
  now sent to every player (AutoDrive.openCurtain). Closing after loading is unchanged.

## 3.0.1.4-od.70 (2026-11-18, PropaineX): curtains open at the pickup point
*Untested in the game.*

- **Curtains at loading:** a truck that reaches its pickup point now opens the curtains of its curtain-side trailers
  (LoadAtDestinationTask). Before, AutoDrive closed every curtain trailer after loading but only opened the ones with
  UniversalAutoload's autoload active, so the others arrived shut. Closing after loading is unchanged.

## 3.0.1.4-od.69 (2026-11-18, PropaineX): no swerving behind the harvester (cause found with the recorder)
*Untested in the game; unloader simulator: new test 16 fails on od.68 and passes now (sweep 14 as before, the same 2
known turn-away contacts).*

- **Swerving behind the harvester, the real cause:** the chase steers at a point ahead along a smoothed copy of the
  harvester's heading, but that copy was only updated while the chase itself drove. After the end-of-row wait it still
  held the previous row's heading: reversed (the server recording showed the steer point 14 m BEHIND the pipe spot)
  or swinging round slowly through sideways (steer point up to 14 m out to the side). The truck drove past that point
  and swerved toward or away from the harvester ("pointing into", "lane released 3.0 m" every 4-5 s, touching AF11).
  The heading copy is now reset to the real heading whenever it is more than 45 deg off.
- **Recorder:** still on (see od.68).

## 3.0.1.4-od.68 (2026-11-18, PropaineX): unloader recorder (test build)
*Driving unchanged from od.67. Untested in the game.*

- **Unloader recorder:** on the server, while a truck unloads a harvester, 4 rows a second go to
  `modSettings/FS25_AutoDrive/recorder/rec_<date>_<time>_<part>.csv` (a new part every 10 s, at most 4 h per session):
  truck, trailers and harvester positions, headings, speeds, the wheels' steering, what the driving code asked for
  (target, steer point, speed, forward / reverse / stop), the pipe spot and which rule drove. It only records; it is for
  rebuilding the unloader simulator from real game data. On in this test build, to be switched off before a release.
- **Log:** "lane released" also says whether the truck drifted in (toward the harvester) or out.

## 3.0.1.4-od.67 (2026-11-18, PropaineX): no swerving behind the harvester on a straight row
*Untested in the game; unloader simulator as before (the same 2 known turn-away contacts in sweep 14).*

- **Swerving behind the harvester:** on a straight row the truck kept swinging in and out behind it ("lining up on its
  pipe side" every 5-10 s in the server log, a whole row long). Lining up aimed at the raw spot under the pipe, but the
  chase keeps the truck a safe distance off the harvester's side (header included). When the pipe spot lies inside that
  distance, lining up pulled the truck in, the chase pushed it back out until it counted as off the lane, and round
  again. Lining up now uses the same line the chase keeps to: the pipe spot, never closer than the safe distance.
- **New log line** when the truck stops counting as lined up: "lane released behind <harvester>: X m off (pipe spot,
  lane, turning deg/s)", so the next server log shows what released it if it still happens.

## 3.0.1.4-od.66 (2026-11-17, PropaineX): truck waits whenever the header is up; no wiggle behind the harvester
*Untested in the game; unloader simulator as before (the same 2 known turn-away contacts in sweep 14).*

- **Header raised = the truck waits** (user's rule): only the header's height counts now, switched on or off. Nothing
  ends the wait early any more: od.65 let it go 0.3 s after the header went up because the harvester "called for an
  unload", so the truck chased it into its turn (server log: 0.0 m from its side, rules fighting). Still at most 60 s.
- **No wiggle when coming up behind:** it flipped between lining up on the pipe side and chasing whenever it was
  about 1.5 m off the lane (15 swaps in 40 s in the server log). Once lined up it now keeps chasing until it is more
  than 3 m off the lane, or the harvester really turns.
- **No backing up 30 m after a turn:** while it waited at the end of a row its turn tracking stood still; when the
  header went down, the old turn plus the harvester's last pivot looked like a tight turn at the truck and it backed
  up 30 m. The tracking now starts fresh after the wait, and a harvester turning on the spot (under 0.5 m/s) never
  makes it back off.
- **No jerking at the let-it-pass stop:** it flicked on and off 15 times in 9 s; once it stops it now holds at least 2 s.

## 3.0.1.4-od.65 (2026-11-17, PropaineX): never parked at a standing harvester
*Untested in the game.*

- od.64 test: harvester standing with its pipe out, truck parked ahead of the spout, doing nothing. Now: harvester
  standing, pipe out, grain in it, nothing falling in and the truck standing still for 6 s, whatever stopped it: it
  drives round the harvester and comes in again from behind, and the od.64 pipe run takes it up under the spout.
- **Pipe run used a guessed trailer length** (14 m behind the cab). Server log of the od.64 test: with the Phoenix and
  its belly-dump trailer it thought the trailer was still short of the spout and drove it past; then the creep tried to
  back up and the "never reverse into the front of the harvester" rule held it "until it has passed", which a standing
  harvester never does. The pipe run now uses the real trailer and stops once the spout is over its middle.
- **Can't back up under the pipe:** when backing up to the pipe would put the truck in front of a standing harvester,
  it now drives round the harvester at once and comes in from behind, instead of waiting for it to pass.
- Why it sat: parked ahead of the spout at a standing harvester, two rules held it with no time limit: "ahead of the
  pipe spot, ease off to half the harvester's speed" (half of zero = stand still), and the creep along the trailer,
  which waited for good when the truck didn't actually move. The 6 s catch-all comes before both.
- Each unloader now keeps a note of which rule is driving or holding it (`holdReason`, e.g. "ease-off ahead of
  spot", "creep back", "wrong-side stop"). Nothing is logged by AutoDrive itself; the separate FS25_LogSeek mod reads it.
- End-of-row wait: a harvester standing with its pipe out and grain in it now counts as calling for an unload, so the
  truck no longer stands up to 60 s waiting for its header to go down.

## 3.0.1.4-od.64 (2026-11-17, PropaineX): the unloader never sits behind the pipe
*Untested in the game.*

- **Sitting short of the pipe:** od.63 test, harvester standing with its pipe out: the truck pulled up behind it on
  the pipe side, sat short of the spout until the harvester folded its pipe, then looped round. Now, pipe out, grain
  in the harvester, nothing falling in, truck in the spout's line (within 3 m) with its trailer short of the spout,
  standing for 2 s: it drives straight up the spout's line (harvester's speed + 5 km/h) until grain falls in. This
  comes before every stop rule. It ends when grain falls in, the pipe folds, the trailer is past the spout or the
  truck leaves the spout's line.
- **Pipe side behind a moving harvester:** the od.63 "no faster than the harvester" limit while crossing behind its
  tail now only applies before the truck reaches the pipe side; on the pipe side it catches up again.

## 3.0.1.4-od.63 (2026-11-17, PropaineX): tractors stop looping at the pipe; trucks stop going back up the wrong side
*Untested in the game; tested in the unloader simulator (new tractor and Case Quadtrac runs fail without these fixes).*

- **Tractors** (small tractor and big ones like a Case Quadtrac): with a short cart under a pipe far forward, e.g. a
  Tiger, the tractor's nose sticks out past the harvester's front at the pipe spot itself. That counted as "ahead of
  the harvester, stop and let it pass": it stopped, fell back, came up and stopped again, round and round (55-64
  times a minute in the simulator). Now it only counts as ahead once the tractor is more than 3 m past the pipe spot.
- **Trucks on the wrong side** (e.g. right side, pipe on the left): the stop that lets the harvester pass used to let
  go just 4 m behind its tail, before the truck had crossed over, so it drove straight back up the wrong side and
  stopped again. Now it only stands while it is beside the harvester (or within 4 m behind its tail); once the
  harvester has driven past, it drives across behind the tail to the pipe side. While it crosses it goes no faster
  than the harvester (at least 4 km/h), so it drops back as it crosses instead of running up level with it. If it
  does get up beside it on the wrong side again before it has crossed, it stops at once (it used to drive on for 1 s).

## 3.0.1.4-od.62 (2026-11-14, PropaineX): no grain falling in at a standing harvester: reposition, never sit forever
*Untested in the game; tested with stubs (go-around tests and the unloader simulator pass).*

With the harvester standing, grain in its tank and nothing falling into the trailer:
- **Ahead of the pipe** (lined up with it, too far forward): after 8 s it backs up until the trailer is under the pipe.
- **Behind the pipe / behind the harvester in its pipe lane**: after 8 s it pulls forward slowly until the trailer is
  under the pipe. (Both move at 6 km/h while the pipe is off the trailer's ends, 3 km/h along the trailer.)
- **Too far out (or in) to the side**, so the pipe end isn't over the trailer, even if it thinks it's at the pipe:
  after 8 s it drives round the harvester and comes in again. It used to sit there for good.
- Moved the whole trailer past the pipe and still nothing: drives round the harvester too.
- **Driving round** goes past the harvester's front, down its other side, round behind its tail, then the normal
  approach up the pipe lane. Forward only, field only, never a loop out away from the harvester (into the forest at a
  field edge). If the harvester starts moving meanwhile, it stops and the normal chase takes over.
- Once grain falls in, it stops and fills as usual; full enough, it leaves to unload.

## 3.0.1.4-od.61 (2026-11-14, PropaineX): unloaders stop swerving beside the harvester
*Untested in the game.*

- Trucks coming up beside a harvester no longer jerk away and swerve left and right next to it. They aimed at a
  spot 0.4 m from its side, closer in than their own 0.5 m steer-away line, so reaching their target set off the
  steer-away every time.
- The spot a truck aims at is now always 0.3 m outside the steer-away line (0.8 m from the harvester on the pipe side,
  1.3 m on the other side).
- Steering away now depends on how far in it is: a few cm in gets a small nudge, 1 m or more in still gets the full
  2 m. It eases off as the truck clears (released 0.2 m clear, was 0.5 m), so it doesn't snap back and overshoot.
- Works the same with left and right pipes. On short-pipe harvesters the trailer may sit up to 0.4 m further out
  than before.

## 3.0.1.4-od.60 (2026-11-14): drive through banana transport rails
*Untested in the game; tested with stubs.*

- Vehicles no longer stop in front of the Beans & Alpacas **Banana Transport Rails**. The game lets vehicles drive
  through them, but AutoDrive's collision sensors still saw them as an obstacle.
- In general: anything whose collision vehicles can't hit (no "vehicle" bit in its collision mask) is no longer an
  obstacle for the collision sensors or the path finder. Vehicles always still count, also an unloader that
  "Unloader escape" has made passable for a moment.
- With the sensor debug channel on, the log names each such object once ("ignoring pass-through collision ...").
- Also in this build: Steve's (PropaineX) thin keep-out strip on the pipe side (see his od.59 below), which was
  already live but not yet in main.

## 3.0.1.4-od.59 (2026-11-13, main): author name, HUD above the ticker bar

- The author now shows as **DTM Mods, Fennell** in the mod list, with credit to the AutoDrive Team, who made the original mod.
- The HUD, the waypoint panel and the selection menu stay above the ticker bar when it is on.
- The English mod description lists what Overdrive adds.

## 3.0.1.4-od.59 (2026-11-11, PropaineX, branch unloader-pipe-side-gap): thin keep-out strip on the pipe side, no second try up the same line
*Untested in the game; unloader simulator sweep passes (60 runs, no contact).*

- The keep-out strip round the harvester is now thin (0.5 m) on its PIPE side, so a truck gets in under the pipe
  instead of turning away before it gets there. The other side, the front and the back keep the wide strip (1 m).
  The pipe side is taken from the spot under the pipe, so left or right pipes both work.
- While the harvester turns in toward the pipe side (more than about 2 deg/s), the pipe side gets the full gap again.
- A truck pushed out of the strip on the side WITHOUT the pipe remembers it. Next time it is beside the harvester on
  that side it stops at once, lets the harvester pass, then comes up the pipe side from behind the tail. No more
  coming up the same line again and again. Forgotten once it is under the pipe. Logged: "pushed out on the side of
  <harvester> without the pipe, next try comes up its pipe side".

## 3.0.1.4-od.58 (2026-11-11): unloader waits at the end of a row
*Untested in the game; tested with mock vehicles (tools/tests/test_end_of_row_wait.py).*

- At the end of a row the harvester raises its header or switches it off. The unloader now stops right where it is
  and waits: it doesn't follow the turn, pull forward or back up. Once every header is lowered and switched on again
  (the harvester is ready to harvest), it starts chasing again.
- A rounded headland corner is harvested with the header down, so the unloader chases through it as before.
- This comes before the pipe lock (Active unloading) and the old turn handling. It only starts after the header has
  been seen working, never while the harvester calls for an unload or is 99 % full, and lasts at most 60 s. Not for
  forage harvesters, nor for harvesters where no header is found.
- Logged: "end of row: <harvester> header up, standing here until it is harvesting again", "... header down and on
  again, chasing again", "end of row: stop waiting for ... (it calls for an unload / waited too long)".

## 3.0.1.4-od.57 (2026-11-11): unloaders get out of a harvester's way first
*Untested in the game.*

- Getting out of the way now comes before everything else, for every combine unloader (setting on or off). Standing
  in the way of a standing harvester for 4 s with nothing falling in, it lets go of the job and drives, collisions
  on, to the nearest clear spot. There it waits to be called and the chase starts over. Logged: "in the way of
  standing ..., getting out of its way first".
- Still in its way after that (the move stands still 10 s, or it blocks the harvester again within 2 minutes): with
  "Drive clear when blocked" on, collisions off and to the field edge; with it off, it moves out of the way again.

- Drive clear when blocked (vehicle setting): a Courseplay harvester stuck in a headland turn counted as "turning"
  for ever, so the harvester check never looked at it. The truck sat beside its header for an hour ("standing still:
  no known reason", Courseplay "Blocked by an object"). Now a turning harvester that has stood still 6 s counts as
  stuck, and the truck in front of it OR within 3 m of it (header included) counts as in its way. After the usual
  6 s with nothing falling in, the truck switches its vehicle collisions off and drives to the field edge.

## 3.0.1.4-od.56 (2026-11-10): unloader never steers into the harvester, never reverses into its front
*Untested in the game; tested in the driving simulation (tools/tests/test_unloader_sim.py: 13 scenarios plus a sweep of
60 runs with headland U-turns of 8 to 20 m radius, toward and away, both pipe sides).*

- Keep-out gap: while chasing the pipe, no point the truck drives or steers at may lie closer to the harvester than
  its side + the truck's half width + 1 m (never further out than the pipe spot, so the trailer stays under the pipe).
  A corner of the truck or a trailer closer than 1.5 m to the harvester's side: it steers away. A trailer corner too
  close: it drops back to half the harvester's speed.
- The cab's own path runs into the harvester within its braking distance (e.g. the jackknife guard straightening the
  wheels): it stops.
- Close to the harvester (within 15 m) and coming in at an angle: at most 8 km/h faster than the harvester.
- Wrong side: beside the harvester on the side without the pipe it stops and lets the harvester drive past (it used to
  aim at a spot behind and swing round in an arc into the harvester). Behind its tail and off the pipe side: it lines
  up on the pipe side BEHIND the tail first, then comes straight up it.
- Never in front: a combine unloader may reverse, but never into the area in front of its harvester (its path ahead,
  30 m, its width + 6 m each side, turning with it). It stops at the edge and holds until the harvester has passed.
  Ahead of the harvester, or facing against it after a headland turn: it stops and lets it pass instead of turning
  round in its path.
- Headland turn AWAY from the truck: the harvester's tail swings out at it, so it pulls ahead out of the swing.
- Inside of a turn: "too tight for a semi" now counts the truck's own radius (the harvester's minus how far inside it
  is), so it backs off in time instead of folding the trailer; the back-off ends as soon as the harvester has come round.
- Fixed: the maximum speed given to the chase (e.g. "ease off when ahead of the pipe", 3.9.1.4) was overridden by the
  catch-up math and never applied.
- Logged: "steering away", "trailer close to ..., dropping back", "pointing into ..., stopping", "on the wrong side
  ..., stopping to let it pass", "lining up on its pipe side", "reversing would put it in front of ..., stopping until
  it has passed", "turns away, its tail swings at us: pulling ahead", "ahead of / facing ..., stopping to let it pass".

## 3.0.1.4-od.55 (2026-11-10): unloader no longer sits behind a standing harvester
*Untested in the game; tested with mock vehicles (15 cases).*

- With Active unloading, an unloader whose chase spot was BEHIND a standing harvester (pipe not out, e.g. a beet
  harvester waiting for "needs to be unloaded") counted that spot as "at the pipe" and sat there for good, while the
  harvester waited for a truck under its pipe.
- Now only beside the harvester on its pipe side (front level with its tail or further forward) counts as at the pipe.
  Behind it, the unloader holds still instead of chasing a spot behind it.
- Standing still, grain in the harvester, nothing falling in and not beside the pipe for 10 s: the unloader drives
  FORWARD round the harvester (path finder, the harvester is an obstacle, held to the field whatever the setting, no
  fallback that leaves the field, never reverses) to 25 m behind its tail, then starts the approach over (a fresh
  approach to a standing harvester goes to the pipe side). It only counts as done when the truck and every trailer are
  at least 5 m outside the harvester's outline. No way round on the field: it waits for the next call.
- Beside the pipe nothing changes: the creep along the trailer still handles a heaped-full spot.
- Logged: "nothing falling in for 10 s at standing ..., driving round it", and when there is no way round.

## 3.0.1.4-od.54 (2026-11-09): unloaders switch off when the harvester is finished
*Untested in the game; tested with mock vehicles (13 cases).*

- When a harvester or forage harvester's helper (the game's helper or Courseplay) finishes the field by itself
  ("finished job"), the AutoDrive unloaders working for it switch AutoDrive off, so they stop costing helper wages.
- Empty unloaders switch off where they are. An unloader with grain on board drives off and unloads first (leaving
  the field first, as for a full trailer), then switches off instead of driving back to the field. One already on its
  way to unload finishes that trip, then switches off.
- "Working for it" means set to the same field pins (first target) as the harvester. If another harvester on the same
  pins is still working, the unloaders stay on for that one.
- Nothing changes when you stop the harvester yourself, take it over, or it stops for another reason (fuel, broken,
  full, ...): the unloaders keep working as before.
- Logged: "[AD] Combine finished its job: 2 unloader(s) switching AutoDrive off", and one line per unloader.

## 3.10.0.0 (2026-11-07): Nexat harvester fix
*Untested in the game; Lua syntax checked, helpers tested with mock vehicles.*

- The Nexat's harvester module (nexco) sits on its carrier turned 90 degrees: the module faces the way it harvests,
  the carrier drives sideways. AutoDrive read the harvester's direction, size and side sensors from the carrier, so
  all of it was 90 degrees off. A harvester module mounted 45-135 degrees to its carrier now counts as sideways, and
  then the module's own heading is used, with the carrier's length as the rig's width. Logged once when found.
- Fixed with that: the strip in front of the harvester that waiting unloaders keep out of (and the turn zones and
  parking direction), the "unloader stuck in front of the harvester" escape check, the side sensors that pick the
  chase side, the turn-finished check, the rear-chase offset, the harvest manager's "side blocked" check and the
  clear-crop task. The Nexat gets its own sensor set facing its working direction, the side ones placed outside
  the carrier's wheel units.
- The pipe-lock tail check, wrong-side check, back-off and the gap to the combine use the Nexat's full width
  (carrier wheel units), not just the module.
- Every other harvester (self-propelled, pulled, reverse-mounted) is unchanged.

## 3.9.2.0 (2026-11-06): parking spot can be set from the map / helper screen
*Untested in the game.*

- Ctrl + right-click on the park button (P) did nothing unless you were sitting in the vehicle: the action was
  marked "own vehicle only", so from the map / helper screen or on foot the click was silently dropped (while the
  left-click "go park" was allowed and said "No parking destination assigned"). It now works from anywhere, like P.

## 3.9.1.4 (2026-11-05): no lazy arcs, cover at the combine, backing off only on tight inside corners
*Untested in the game; tested in a simulator (108 of 116 cases pass).*

- The slow, long arcs: the trailer guard straightened the wheels and held 8 km/h whenever the cab was 45 degrees off
  the trailer, i.e. in every hard turn. It now only steps in at a real fold (75 degrees) and no longer slows it.
- Trailer cover: shut until the unloader is within 50 m of the combine it unloads (it opened the moment the harvester
  called it). Road and silo trips unchanged.
- Reverse, the only time while chasing: on the inside of a real corner (the combine has turned more than 47 degrees
  toward its side, tighter than a semi can follow, and it is within 15 m) it backs straight up until there are 30 m
  between it and the combine, then goes forward at once. Logged each time. Never on lane changes.
- "Wrong side" only when actually beside the combine on the other side; from behind its tail it comes up the pipe
  side directly (no long arc).
- Ahead of the pipe spot and facing the combine's way: it eases off and lets the combine come up, instead of driving
  on and turning round through its path.

## 3.9.0.4 (2026-11-05): pipe lock: under the pipe and stay there
*Untested in the game; tested in a simulator.*

- Active unloading on a combine (not forage harvesters): the unloader now does one thing only, stay under the pipe at
  the pipe's speed. It no longer waits for turns, waits for the combine to pass, backs up, pulls forward or gives up
  because it is on the wrong side. It steers for where the pipe will be in 1.5 s (from the combine's speed and turn
  rate), so it follows lane changes and curves instead of lagging behind.
- Farther than 50 m from the combine it just drives straight to it; the pipe tracking starts inside 50 m. Its speed is
  only capped by your field speed limit setting (AutoDrive's own hidden 40 km/h chase cap is gone); it slows as it
  reaches the pipe.
- It steers at a point 12 m ahead along the combine's line (not at the spot beside it), following a smoothed
  straight line: small wobbles of the combine (under 4 deg/s) don't reach its wheels, so it drives straight instead of
  weaving; real turns are followed at once.
- On the wrong side of the combine it never cuts across it: it drops back behind the tail and comes round.
- Combine standing: it holds still under the pipe; nothing going in for 2 s -> it creeps along the trailer.
- Trailer full: it leaves to unload. Something physically in its way: it stops.
- On the inside of a corner tighter than a semi can turn it drops off and comes round forward, no reversing.
- Also: the trailer cover is only open while working a combine; shut while waiting to be called.
- Simulator (114 cases, real AutoDrive steering/speed code, bending trailer): 104 pass, never reverses. Straight,
  wobbling combine (0 steering flips/min), lane changes 10-45 deg, stop-go, speed changes, field speed limits: all pass.
  Not passing: tight inside corners (a semi can't turn that sharp: it loops round and comes back), +-30 deg S-curves
  at 6 km/h (up to 2.7 m off at the peaks), starting beside the combine facing the other way (long loop first).
  Staying under the pipe through corners lets the combine's tail touch the trailer in the simulator.

## 3.8.5.4 (2026-11-05): corners without the veer (not zipped)
*Untested in the game; tested in a simulator only.*

- Pulling forward no longer happens while chasing, so lane changes don't set it off (that veered the truck away).
  It drives straight ahead, no longer steering away from the combine.
- While the combine is flagged as turning (also about 9 s before a headland corner) the unloader drops back behind the
  combine's tail on its side, then moves back under the pipe when the flag clears.
- Pull forward only on the outside of a turn while the combine is still turning; on the inside it stands and lets
  the combine turn away. Chasing from behind: never pulls forward.
- Simulator: lane changes 10-45 deg never pull forward; outside corners stay 2.5-3.2 m clear. Still failing there:
  inside corners (clips the combine when chasing again after the turn) and lane changes of 30 deg and more.

## 3.8.4.4 (2026-11-05): pulls forward at corners, every time
*Untested.*

- The "pull forward out of the combine's tail" check only ran while chasing. At a corner the unloader had usually
  already switched to waiting for the turn (stop, or back up when close) or quit chasing because it was in front, so
  it got pinned beside the combine. Now the check runs while chasing, waiting for the turn and waiting for the
  combine to pass, and it fires at 3 m instead of 1.5 m.
- Waiting for a turn close beside the combine: it pulls forward (once per turn) instead of backing a semi up. Straight
  behind the combine it still backs up as before.
- While pulling forward the combine now counts as something in the way: if it can't move for 3 seconds it backs up.
- The game log now says each time it pulls forward (and how close the tail was) or has to back up instead.

## 3.8.3.4 (2026-11-05): lane changes followed again
*Untested.*

- 3.8.0.4 made the unloader pull forward and away as soon as the combine turned 15 degrees away from its side. A
  lane change does that too, so it drove off on lane changes. Now it doesn't look at the angle: it only pulls
  forward when the combine's rear corner on its side actually comes within 1.5 m of the truck or trailer (a corner
  swinging its tail into it). Otherwise it follows, lane changes included; past 47 degrees the normal turn handling.

## 3.8.2.4 (2026-11-05): fills the whole trailer at a standing combine
*Untested.*

- At a standing combine (Active unloading) the unloader held completely still under the pipe, even when the part of
  the trailer under the pipe was heaped full and nothing was going in. The combine waited for the trailer ("Needs to
  be unloaded") and the trailer waited for the combine.
- Now it only holds still while grain is going in. If the combine has grain, the trailer has room and nothing has
  gone in for 2 seconds, it creeps at walking pace (3 km/h) to move the emptier end of the trailer under the pipe:
  forward if the pipe is over the front half, back if it is over the rear half. It stops as soon as grain flows
  again. At the end of the trailer it tries the other way once, then waits.
- Just past its spot beside a standing combine (under 3 m), it stops instead of swinging round.

## 3.8.1.4 (2026-11-05): no more long reversing across the field
*Untested.*

- When an unloader is "stuck" it backs out. It aimed 100 m straight back and kept going (up to 30 m or 20 seconds) as
  long as its front looked blocked, and crop in front counted as blocked, so it reversed far across open field.
  Now crop doesn't count (only real objects), and it backs up 10 m at most.
- The usual way it got "stuck": it had passed the spot beside a standing combine and stood still to drop back, which
  after 15 seconds counts as stuck. Now, with the combine standing, it drives on slowly (8 km/h) and swings round to
  the spot. With the combine moving it still drops back and lets the combine come up to it.
- Backing out no longer closes the trailer cover; the cover still closes on the road as before.
- Every time it backs out, the game log now says why (failed path searches or blocked) and what it was doing.

## 3.8.0.4 (2026-11-05): out of the way at corners, cover stays open
*Untested.*

- A combine steers with its rear wheels, so in a turn its tail swings out the other way. When the combine turns away
  from the unloader's side by more than 15 degrees, the unloader beside it now pulls forward (straight on and a little
  away) by the combine's length plus 6 m, then waits for the turn and chases again. Before, it kept chasing to 47
  degrees and then tried to back a semi out, after the tail had already swung into it.
- If it can't move forward for 3 seconds (something in the way) it backs out as before.
- The combine turning toward the unloader's side (tail swings away), and an unloader straight behind: unchanged, so
  lane changes are still followed.
- Trailer cover: while working combines in the field (waiting for a call, driving to and chasing the combine, moving
  aside), the cover is kept open, checked every second. It used to be opened only when a task started, and some tasks
  (backing out of a bad spot and others) closed it, so it stayed shut partway through a field. Still only with the
  'auto trailer cover' setting on.

## 3.7.1.4 (2026-11-05): no more catch-up stops behind a moving combine
*Untested.*

- With Active unloading, a moving combine and the unloader on the same field beside or behind it, the unloader now
  goes straight into chasing. Before, it planned a route to where the pipe was (standing about 7 s each time), drove
  it, and by then the combine had moved on, so it stood and planned again: in one test 8 times in under 3 minutes,
  then a 30 second wait.
- While chasing a moving combine from the wrong side it keeps driving round to its side instead of giving up.
- Ahead of the combine, or not on its field, it still plans a route as before (chasing from in front would aim at
  the header).
- The 30 second wait after too many new routes no longer sets off the "no path within 10 s, moving aside" check (it
  did, 11 s into the wait, which stopped it once more).

## 3.7.0.4 (2026-11-05): the combine moves, the unloader moves
*Untested.*

- While chasing a combine that is moving, the unloader no longer stops because the spot behind or beside the combine
  is off to its side or behind it, or because it is far away. Before, it stood still once the spot was more than 50
  degrees off for 3 seconds or behind it, then backed away after 15 seconds, waited 8 more and only then planned a new
  route. Now it keeps driving and swings round to the spot (no tighter than a semi can turn), whether it is on the
  field, on the edge or just off it.
- A spot far behind it (20 m or more) used to set its speed to 0. Now it drives on and turns round to it; only close
  to the spot does it still drop back to line up under the pipe.
- It still stops for something in its way (collision check), and if it stands still for 60 seconds while chasing it
  backs out as before.
- A combine with Active unloading that is standing still: the unloader now drives up to the pipe and waits there,
  however far off it is. Before, a truck that had once been called to it standing counted as "at the pipe" for the
  rest of the job, so if it fell behind and the combine stopped again it waited where it was (80 s and more). That
  now only counts until the combine first drives off; after that it has to really be within 3 m of the pipe.
- Forage harvesters: unchanged.

- While chasing, the unloader used to stop and wait (or back away, for a Courseplay maneuver) the moment the combine
  was flagged as turning: any Courseplay maneuver, the game's AI turning, or the combine getting within 20 m of the
  field edge. A small veer stopped it the same as a headland turn.
- Now it notes which way the combine was pointing when that flag came on and keeps chasing. Only once the combine has
  swung more than 47 degrees from that heading does it count as a turn and use the old turn handling (stop and wait,
  back away if too close), so a 45-degree turn is still followed. If the flag clears before 47 degrees, it just keeps
  chasing.
- Only the chase is changed; the wait-for-turn handling itself is as before.

## 3.6.1.4 (2026-11-05): getting out of the way comes before planning
*Untested.*

- An unloader that is standing still planning (or waiting to plan) a route to a harvester is now also checked for being
  in a harvester's way (the 50 m strip ahead or where it turns). It used to be checked only while waiting for a call,
  so it could sit in the way while it planned.
- If it's in the way, moving out comes first, at once (no 3 second wait): it lets go of the job (the next free
  unloader on the same pins is sent, or it is called again once it's clear), drives to a clear spot, or 25 m straight
  if there is none, and waits there.
- While it drives along a route, nothing changes. Waiting for a call: still moves after 3 seconds in the way.

## 3.6.0.4 (2026-11-05): no more sitting there looking for a path
*Untested.*

When an unloader is sent to a harvester and can't find a way there within **10 seconds** (every time it plans), it
stops searching:
- **Another unloader is free on the same pins** (same first marker, e.g. both on "50 West"): it hands the job to the
  closest of them. Then, with **50% or more** in its trailer it goes to unload; with less it moves aside and waits on
  the field to be called again.
- **It's the only one:** it moves aside and plans again from there.
- "Moves aside" means: to the closest safe spot (out of the harvesters' strip and turn zones) **at least 25 m away**;
  if there's none, or no path to it within 10 seconds, it drives **25 m straight ahead** (in reverse if it can't move
  forward).
- The 10 seconds count the searching and the waits after a failed search, not the planned pauses (harvester almost
  full, not lined up, the short start delay).
- Moving out of a harvester's way (keep clear) now also gives its search 10 seconds instead of 30.

## 3.5.0.4 (2026-11-05): unloaders drive like semis when chasing
*Untested.*

Semi trucks chasing a harvester's pipe used to aim the cab straight at the spot under the pipe and steer as hard as
needed. With the spot right beside the cab or just behind it (inside the truck's turning circle) they drove in circles
or folded the trailer up (jackknifed) and got stuck. Now, while chasing with a trailer attached:
- It never steers tighter than a semi can turn (12 m radius). A spot it can't reach is no longer chased at full
  lock: it stays nearly straight, lets the harvester come by, and lines up from behind.
- Jackknife guard: if the cab gets more than 45 degrees off the trailer, it straightens the wheels and drives on at
  8 km/h or less until the trailer is back within 15 degrees.
- Driving on roads and AutoDrive routes, and rigs without a trailer: unchanged.

## 3.4.1.4 (2026-11-05): "in the harvester's way" made tighter and smarter
*Untested.*

A waiting unloader now only counts as in a harvester's way when it's:
- in the strip in front of the harvester: **50 m** ahead (was 80 m), the header width plus **5 m** on each side (was
  10 m), or
- in the headland **where the harvester is going to turn**: at the end of the field it's heading to, from its own lane
  toward the side with standing crop (it turns into the next pass). With crop on neither side, or both, both
  directions count.

No longer in the way:
- parked next to standing crop (the "within 10 m of crop" rule is gone),
- parked in the headland on the side the harvester turns away from.

When it does move, its new spot no longer has to keep away from crop or from the whole headland, only from the strip
(by 15 m) and from where the harvester turns.

## 3.4.0.4 (2026-11-05): unloader stays on when its harvester leaves
*Untested.*

- When a harvester stops working (it drives off to refuel or get repaired, its helper is switched off, or you fold
  the pipe), its unloader no longer stops where it is with AutoDrive switched off. Instead:
  - trailer 50% full or more: it drives off to unload, as with a full trailer (leaving the field first);
  - under 50%: it stays on, waits for the next call, and keeps out of the harvester's way as usual. When the
    harvester comes back and starts working, an unloader is sent again.
- A second unloader queued behind it does the same, based on its own trailer.
- With Active unloading on, an unloader is now only sent while the harvester is on a field. A Courseplay harvester
  driving on the road to or from a field doesn't get chased down the road.

## 3.3.0.4 (2026-11-05): Active unloading: chase from the start
*Untested.*

- With Active unloading on, a combine no longer waits until it reaches the "Call unloader at" (pre-call) level before
  it gets an unloader. As soon as it is working, the closest free unloader is sent to chase it, even at 0% full.
- It also keeps calling one when it is over 90% full, so a nearly full combine is chased too.
- Nothing holds it back because the pipe would be over standing crop any more (AI crop damage is off on our server).
  Before, an unloader that would chase from behind wasn't sent above 70% full, and one already coming in from behind
  waited above 85%.
- Active unloading off: unchanged, it still waits for the pre-call level.

## 3.2.1.4 (2026-11-05): no backing away from a nearly full combine (Active unloading)
*Untested.*

- 3.2.0.4 only stopped the "combine over 90% full and I'm within 25 m, back away" rule for an unloader called to a
  standing combine. A combine still driving and over 90% full still made it back away. With Active unloading on, that
  rule is now off completely.
- With Active unloading on, an unloader chasing a combine no longer gives up and goes back to waiting when the combine
  gets past 91% full. It keeps chasing, so it's under the pipe when the combine stops.
- With Active unloading on, a combine that is still driving but over 94.5% full now gets an unloader that chases it.
  Before, the unloader drove to the spot where the pipe was, as if the combine were standing.
- When a combine with Active unloading on stops and the unloader is at the pipe (within 3 m), the unloader holds still
  there, ready, and moves the moment the combine does.
- Active unloading off: unchanged.

## 3.2.0.4 (2026-11-05): Active unloading means always chasing
*Untested.*

- With Active unloading on, an unloader that reaches a standing combine no longer does a "standing unload". It goes
  straight into chase mode and holds still under the pipe while the combine stands. The moment the combine rolls, it
  rolls with it. There is no switch-over any more, so it can't miss the combine driving off (in 3.1.3.4 it sat there,
  gave up once the combine was 30 m away, looped round and came back).
- While it waits under a standing combine like this, it doesn't count as stuck, and it no longer backs away because
  the combine is over 90% full and close by.
- If the combine starts driving while the unloader is still on its way, it still switches to chasing after half a
  second (as in 3.1.3.4).
- Active unloading off, forage harvesters, a combine that is turning, and a Courseplay combine in a pocket: unchanged,
  standing unload as before.

## 3.1.3.4 (2026-11-05): chase a standing combine the moment it moves
*Untested.*

- When the unloader is sent to a combine that is standing still and the combine starts to drive, the unloader now
  switches to chasing it after half a second, whatever it is doing: still planning its way there, driving up,
  waiting for the pipe, or already unloading. It used to notice only once it had stopped under the pipe, so if the
  combine pulled away while it was coming in, it first drove to the empty spot where the pipe had been.
- It only does this once it has seen the combine standing. A combine that is still moving but nearly full is also
  sent an unloader the "standing" way (it is about to stop); that one is not chased straight away.

## 3.1.2.4 (2026-11-05): unloader stays with the combine
*Untested.*

- Under the pipe the unloader now drives at exactly the combine's speed, no faster. "Under the pipe" means within
  1 m of its place. Further back it still catches up: the combine's speed plus 1 km/h, plus 3 km/h for every meter
  beyond that 1 m.
- When it has driven up to a combine that is standing still, and the combine drives off, the unloader now starts
  following it after half a second. It used to stand still for 4 seconds first, so the combine was already several
  meters away.
- In that moment it now always follows. It used to give up and go back to waiting if its tractor or trailer was near
  standing crop.
- If a combine set to Active unloading is emptied while standing still, and the unloader still has room, it now
  stays with the combine and follows it, so it is already under the pipe when the combine fills again. It used to
  leave and wait for the next call. A full unloader still drives off to unload as before, and nothing changes for
  forage harvesters or for combines with Active unloading off.

## 3.1.1.4 (2026-11-05): unloader stays under the pipe
*Untested.*

- When the unloader chases a combine that unloads on the move, it now pushes harder to get back under the pipe.
  It aims for the combine's speed plus 1 km/h, plus 3 km/h for every meter it is short of its place (it used to be
  only 1.4 to 2 km/h per meter, so it crept up slowly and the combine kept getting away from it).
  For example, 3 m short: combine + 10 km/h (was combine + 4 km/h).
- If it gets ahead of its place, it now drops below the combine's speed and slides back, instead of overshooting.
- Your Field speed setting is still its top speed.
- Only the pipe chase works this way. Bale unloading, reversing out of a bad spot and driving clear to the field edge
  are unchanged.

## 3.1.0.4 (2026-11-05): unloader keeps out of the harvester's way
*Untested.*

- While an unloader waits on the field to be called, it checks every second whether it is standing where a harvester
  is going to drive. This counts combines and forage harvesters alike. It is in the way when it is:
  - in the strip in front of the harvester (80 m ahead, the header width plus 10 m on each side),
  - within 10 m of standing crop (where the next passes go), or
  - in the headland along the field edge where the harvester turns (20 m, or two header widths if that is more).
- If it is still in the way after 3 seconds, it drives to the nearest spot on harvested ground that is at least 15 m
  clear of all of that (it looks up to 80 m away, away from the harvester first). If there is no such spot, it goes
  15 m outside the field edge. Then it waits for a call again.
- While it moves it shows "Moving out of the harvester's way", and no harvester can call it until it has stopped.
- If it cannot get clear three times in a row, it waits 60 seconds before trying again.
- Not checked while it is driving to a combine, unloading or on its way to unload. A second unloader queued behind the
  one being filled is not checked either (the existing "Drive clear when blocked" setting still covers it).

## 3.0.2.4 (2026-11-05): longer run-up to the pipe
*Untested.*

- When the unloader drives up to a combine's pipe, the straight stretch it gets after its last turn is now 50% longer.
  The trailer has more time to line up behind the tractor instead of coming in at an angle.
  Example: a 12 m combine with an 18 m tractor and trailer: 19.8 m becomes 29.7 m. The shortest run-up goes from 7 m
  to 10.5 m.
- Forage harvesters with a fixed spout: 1.5 combine lengths instead of 1.
- Unchanged: forage harvesters that aim their spout themselves, and chasing straight behind a combine (neither has a
  run-up).
- On tight headlands the unloader may have to swing out a little further before it comes in.
