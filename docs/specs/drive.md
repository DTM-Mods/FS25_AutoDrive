# Driving fixes (DRIVE)
Smaller changes to how AutoDrive drives: the drive-through choice for the No AI Collisions mod, switching the motor
off on a dedicated server, counting a truck as full, and curtain-side trailers. Code:
`scripts/Manager/DriveThrough.lua`, `scripts/Utils/AutoDriveUtilFuncs.lua`, `scripts/Utils/TrailerUtil.lua`,
`scripts/Tasks/LoadAtDestinationTask.lua`.

## Drive through obstructions (No AI Collisions)
- **DRIVE-001** No AI Collisions counts as loaded when a loaded mod's name contains `NoAICollisions` (the plain and the
  Pro Edition); a mod that is present but not loaded does not count; the answer is kept for the session.
- **DRIVE-002** The vehicle setting Drive through obstructions is published every frame as
  `vehicle.ad.allowDriveThrough` on the vehicle (yes by default); No AI Collisions reads it on the root vehicle, where
  a missing value counts as yes. A vehicle without AutoDrive data is left alone.
- **DRIVE-003** The setting is a yes / no vehicle setting (copied with the vehicle's settings) on the Overdrive tab
  right after Drive clear when blocked; AutoDrive's own settings page is not changed; its texts name No AI Collisions
  in every language.

## Motor off
- **DRIVE-010** On a dedicated server a player only counts as sitting in the vehicle while the vehicle is controlled by
  a known user; a vehicle the player has left gets its motor switched off when AutoDrive finishes. In single player
  and on a host it is as before. The motor decision is logged.

## Full while loading
- **DRIVE-020** While loading, the vehicle's own empty tank that can not take the product being loaded does not count,
  so the truck counts as full when its trailers are; a tank with something in it, or one that takes the product,
  counts; a truck without trailers and loading without a chosen product count as before.

## Curtains
- **DRIVE-030** A truck opens the curtains of its curtain-side trailers at its pickup point (every such trailer, not
  only with Universal Autoload) and at the tip point; every curtain move is sent to every player. When it leaves, the
  close is tried again for up to 20 seconds until the curtains are shut. On a trailer with front and back curtain
  sections only the back sections are forced (and only they count as open or shut); the front ones stay as the
  player set them.

## Trailer cover while unloading combines
- **DRIVE-040** With the setting "Auto trailer cover" on, a combine unloader working a combine in the field (driving to
  it or to its pipe, chasing it, unloading on the move, backing out of a bad spot, driving clear) opens its covers only
  within 50 m of the combine (`COVER_COMBINE_RANGE`) and keeps them shut further away; waiting to be called, moving out
  of the harvesters' way and leaving the crop shut them, except that an unloader that moved clear of the harvester it
  was loading from keeps them open (within the 50 m) until less than 1 % room is left. The server checks this once a
  second. Other modes open and close the covers as before, and with the setting off nothing is touched.

## Objects vehicles drive through
- **DRIVE-050** An object no vehicle can hit (its collision mask has no vehicle bit, e.g. a banana transport rail) is
  no obstacle: the collision sensors and the path finder ignore it, and it is written to the debug log once per
  object. The terrain, vehicles, shapes in the vehicle or traffic vehicle group (such as an unloader driving clear with
  its collisions off) and shapes without a group or mask always count.
