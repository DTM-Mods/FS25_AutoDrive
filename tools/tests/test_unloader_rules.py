"""Combine unloader rules run on the real Lua 5.1 code: the run-up to the pipe, the catch-up speed and the semi steering
while chasing, keeping out of a harvester's way while waiting (strip, turn zone, the spot it moves to, timing),
following a standing combine that drives off, Active unloading in the harvest manager, and what an unloader does when
its harvester leaves."""
import math
import re
from pathlib import Path
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]


def src(name):
    return (ROOT / "scripts" / name).read_text(encoding="utf-8")


lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
AutoDrive = {MODE_UNLOAD = 4, CHASEPOS_LEFT = 1, CHASEPOS_RIGHT = -1, CHASEPOS_REAR = 3, CHASEPOS_FRONT = 4, CHASEPOS_UNKNOWN = 0,
    DC_PATHINFO = 1, DC_COMBINEINFO = 2, DC_VEHICLEINFO = 4}
NetworkNode = {}; Sprayer = {}; Utils = {overwrittenFunction = function(original) return original end}
MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end}
ADInheritsFrom = function(base)
    local c = {}; c.__index = c; setmetatable(c, {__index = base})
    c.create = function() return setmetatable({}, c) end; return c
end
AbstractTask = {}
getWorldTranslation = function(node) return node.x, 0, node.z end
entityExists = function() return true end
function rot(h, x, z) return x * math.cos(h) + z * math.sin(h), -x * math.sin(h) + z * math.cos(h) end
AutoDrive.localDirectionToWorld = function(v, x, y, z) local wx, wz = rot(v.h or 0, x, z); return wx, y, wz end
localDirectionToWorld = function(node, x, y, z) local wx, wz = rot(node.h or 0, x, z); return wx, y, wz end
AutoDrive.getVehicleDimensions = function(v) return v.size.width, v.size.length end
AutoDrive.getAllImplements = function(v) return v.units or {v} end
AutoDrive.getAllUnits = function(v) return v.units or {v}, 1 end
AutoDrive.getHarvesterHalfSize = function(v) return v.size.width / 2, v.size.length / 2 end
AutoDrive.getHarvesterFrameVehicle = function(v) return v end
AutoDrive.getSidewaysHarvester = function() return nil end
AutoDrive.debugPrint = function() end
AutoDrive.getTractorTrainLength = function() return TRAIN_LENGTH end
TRAIN_LENGTH = 6
Logging = {info = function() end, warning = function() end}
ADDiag = {name = function(v) return v.name or "?" end}
g_server = {}; g_time = 0
g_currentMission = {terrainRootNode = 1, nodeToObject = {}}
getTerrainHeightAtWorldPos = function() return 0 end
-- a field from x 0..200, z 0..400
FIELD = {x0 = 0, x1 = 200, z0 = 0, z1 = 400}
AutoDrive.checkIsOnField = function(x, y, z) return x >= FIELD.x0 and x <= FIELD.x1 and z >= FIELD.z0 and z <= FIELD.z1 end
CROP = function(x, z) return false end
AutoDrive.checkForUnknownFruitInArea = function(corners) local c = corners[1]; local d = corners[3]
    return CROP((c.x + d.x) / 2, (c.z + d.z) / 2) end
VEHICLES_IN_BOX = false
AutoDrive.checkForVehiclesInBox = function() return VEHICLES_IN_BOX end
SETTINGS = {}
AutoDrive.getSetting = function(name, vehicle) return SETTINGS[name] end
function obj(name, x, z, h, w, l)
    local v = {name = name, x = x, z = z, h = h or 0, size = {width = w or 3, length = l or 8, lengthOffset = 0}, ad = {}, lastSpeedReal = 0}
    v.components = {{node = v}}; v.ad.ADRootNode = v
    v.getRootVehicle = function(s) return s end
    v.getName = function() return name end
    return v
end
""")
for name in ("Utils/UtilFuncs.lua", "Utils/CollisionDetectionUtils.lua", "Utils/AutoDriveTON.lua", "Manager/UnloaderEscape.lua",
             "Manager/UnloaderClear.lua", "Tasks/MoveClearOfHarvesterTask.lua", "Modules/SpecialDrivingModule.lua",
             "Modules/PathFinderModule.lua"):
    lua.execute(src(name))
# the scripts define some of these helpers themselves: the stand-ins win
lua.execute("""
AutoDrive.localDirectionToWorld = function(v, x, y, z) local wx, wz = rot(v.h or 0, x, z); return wx, y, wz end
AutoDrive.getVehicleDimensions = function(v) return v.size.width, v.size.length end
AutoDrive.getAllImplements = function(v) return v.units or {v} end
AutoDrive.getAllUnits = function(v) return v.units or {v}, 1 end
AutoDrive.getHarvesterHalfSize = function(v) return v.size.width / 2, v.size.length / 2 end
AutoDrive.getHarvesterFrameVehicle = function(v) return v end
AutoDrive.getSidewaysHarvester = function() return nil end
AutoDrive.debugPrint = function() end
AutoDrive.getDebugChannelIsSet = function() return false end
AutoDrive.getTractorTrainLength = function() return TRAIN_LENGTH end
AutoDrive.getSetting = function(name, vehicle) return SETTINGS[name] end
AutoDrive.checkIsOnField = function(x, y, z) return x >= FIELD.x0 and x <= FIELD.x1 and z >= FIELD.z0 and z <= FIELD.z1 end
AutoDrive.checkForUnknownFruitInArea = function(corners) local c = corners[1]; local d = corners[3]
    return CROP((c.x + d.x) / 2, (c.z + d.z) / 2) end
AutoDrive.checkForVehiclesInBox = function() return VEHICLES_IN_BOX end
""")
L = lua.eval

# --- the run-up to the pipe (PathFinderModule:startPathPlanningToPipe)
lua.execute("""
    PathFinderModule.debugMsg = function() end; PathFinderModule.debugVehicleMsg = function() end
    COMBINE = obj("Combine", 0, 0, 0, 4, 12); COMBINE.ad.isHarvester = true
    UNLOADER = obj("Truck", 0, -60, 0, 3, 8)
    CHASE_SIDE = AutoDrive.CHASEPOS_LEFT
    UNLOADER.ad.modes = {[4] = {getPipeChasePosition = function() return {x = 0, y = 0, z = 0}, CHASE_SIDE end}}
    function runUp()
        local pf = setmetatable({vehicle = UNLOADER, appendWayPoints = {}}, {__index = PathFinderModule})
        pf.startPathPlanningTo = function(self, target) TARGET = target end
        pf:startPathPlanningToPipe(COMBINE, false)
        return -TARGET.z
    end
""")
lua.globals().TRAIN_LENGTH = 18
# CATCH-020 a combine: (half its length + 0.765 x the rig's length) x 1.5 straight before the pipe (12 m and 18 m: 29.7 m)
assert abs(L("runUp()") - (6 + 18 * 2 * math.sin(math.pi / 8)) * 1.5) < 1e-6, L("runUp()")
assert abs(L("runUp()") - 29.66) < 0.01
lua.execute("TRAIN_LENGTH = 0; COMBINE.size.length = 2")
# CATCH-020 at least 1.5 x the path finder's target distance (7 m): 10.5 m
assert abs(L("runUp()") - 10.5) < 1e-9, L("runUp()")
lua.execute("COMBINE.size.length = 12; COMBINE.ad.isHarvester = false; COMBINE.ad.isFixedPipeChopper = true")
# CATCH-020 a chopper with a fixed pipe: 1.5 combine lengths
assert abs(L("runUp()") - 18) < 1e-9, L("runUp()")
lua.execute("COMBINE.ad.isFixedPipeChopper = false; COMBINE.ad.isAutoAimingChopper = true")
# CATCH-020 an auto-aiming chopper: no run-up
assert abs(L("runUp()")) < 1e-9
lua.execute("COMBINE.ad.isAutoAimingChopper = false; COMBINE.ad.isHarvester = true; CHASE_SIDE = AutoDrive.CHASEPOS_REAR; TRAIN_LENGTH = 18")
# CATCH-020 straight behind the combine: no run-up
assert abs(L("runUp()")) < 1e-9

# --- the catch-up speed while chasing the pipe (driveToPoint with chaseCatchUp)
lua.execute("""
    TRUCK = obj("Truck", 0, 0, 0, 3, 8)
    TRUCK.ad.stateModule = {getFieldSpeedLimit = function() return FIELD_LIMIT end}
    FIELD_LIMIT = 40
    TRUCK.ad.trailerModule = {handleTrailerReversing = function() end}
    TRUCK.getAttachedImplements = function() return ATTACHED end
    ATTACHED = {}
    AutoDrive.worldToLocal = function(v, x, y, z) return x - v.x, y, z - v.z end
    AutoDrive.getDriveDirection = function(v, x, y, z) local dx, dz = x - v.x, z - v.z; local l = math.sqrt(dx * dx + dz * dz); if l < 1e-9 then return 0, 1 end; return dx / l, dz / l end
    AutoDrive.driveInDirection = function(v, dt, steer, acc, a, b, c, d, lx, lz, speed) DROVE = {lx = lx, lz = lz, speed = speed} end
    SDM = ADSpecialDrivingModule:new(TRUCK)
    -- the spot ahead (+z) or behind (-z) of the truck; the combine drives 10 km/h
    function speedAt(dz, combineSpeed, maxSpeed, catchUp)
        SDM:driveToPoint(16, {x = 0, y = 0, z = dz}, combineSpeed or 10, false, 1, maxSpeed or 50, catchUp ~= false)
        return DROVE.speed
    end
""")
# PIPE-020 within 1 m of its place: the combine's speed, no faster
assert L("speedAt(0.5)") == 10
# PIPE-020 further back: the combine's speed + 1 km/h + 3 km/h a meter beyond 1 m
assert abs(L("speedAt(5)") - (10 + 1 + 4 * 3)) < 1e-9 and abs(L("speedAt(2)") - (10 + 1 + 3)) < 1e-9
# PIPE-020 past its place it drops back by 3 km/h a meter
assert abs(L("speedAt(-3)") - (10 - 2 * 3)) < 1e-9 and L("speedAt(-10)") == 0
# PIPE-020 a standing combine: just past (under 3 m) stop, further past (under 20 m) swing round at 8 km/h
assert L("speedAt(-2, 0)") == 0 and L("speedAt(-10, 0)") == 8
# PIPE-020 the field speed and the caller's limit still cap it
assert L("speedAt(15, 10, 20)") == 20
lua.execute("FIELD_LIMIT = 18")
assert L("speedAt(15)") == 18
lua.execute("FIELD_LIMIT = 40")
# PIPE-020 other callers drive as before (combine speed + 1.4 km/h a meter under 7 m)
assert abs(L("speedAt(5, 10, 50, false)") - (10 + 5 * 1.4)) < 1e-9

# --- steering like a semi (limitTrailerSteering)
lua.execute("""
    function hitch(angleDeg, length)
        local t = obj("Trailer", 0, -8, math.rad(angleDeg), 3, length or 10)
        ATTACHED = {{object = t}}
        TRUCK.components[1].node.h = 0
    end
""")
lua.execute("hitch(0)")
lua.execute("SDM.straighteningTrailer = false; LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
# PIPE-021 the angle to the spot is capped at asin(distance / 24 m): a spot 4 m away at 90 degrees
assert abs(math.degrees(math.atan2(L("LX"), L("LZ"))) - math.degrees(math.asin(4 / 24))) < 1e-6
lua.execute("LX, LZ = SDM:limitTrailerSteering(math.sin(0.05), math.cos(0.05), 20)")
# PIPE-021 a gentle angle is left alone
assert abs(L("LX") - math.sin(0.05)) < 1e-12
lua.execute("hitch(0, 3); LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
# PIPE-021 a trailer shorter than 4 m does not count
assert L("LX") == 1 and L("LZ") == 0
lua.execute("hitch(70); SDM.straighteningTrailer = false; LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
# PIPE-021 70 degrees is no fold yet: still steered (capped)
assert L("LX") > 0 and not L("SDM.straighteningTrailer")
lua.execute("hitch(80); LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
# PIPE-021 folded more than 75 degrees: wheels straight, until under 60 degrees again
assert L("LX") == 0 and L("LZ") == 1 and L("SDM.straighteningTrailer")
lua.execute("hitch(65); LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
assert L("LX") == 0 and L("LZ") == 1
lua.execute("hitch(55); LX, LZ = SDM:limitTrailerSteering(1, 0, 4)")
assert L("LX") > 0 and not L("SDM.straighteningTrailer")
lua.execute("hitch(0); DROVE = nil; SDM:driveToPoint(16, {x = 10, y = 0, z = 1}, 10, false, 1, 50, false)")
# PIPE-021 only the pipe chase uses it
assert abs(L("DROVE.lx") - 10 / math.sqrt(101)) < 1e-9
lua.execute("ATTACHED = {}")

# --- keeping out of a harvester's way while waiting (ADUnloaderClear)
lua.execute("""
    H = obj("Combine", 100, 100, 0, 4, 10); H.ad.isHarvester = true; H.lastSpeedReal = 10 / 3600
    ADHarvestManager = {harvesters = {H}, unregisterAsUnloader = function(self, v) UNREGISTERED = v end}
    AutoDrive.getDistanceBetween = function(a, b) return MathUtil.vector2Length(a.x - b.x, a.z - b.z) end
    V = obj("Truck", 100, 130, 0, 3, 8)
    function danger(x, z, h)
        V.x, V.z, V.h = x, z, h or 0
        local hs = ADUnloaderClear.getHarvesters(V)
        return ADUnloaderClear.getDanger(V, hs, ADUnloaderClear.getFruits(hs))
    end
""")
# HARV-001 in the strip ahead of a moving harvester: 50 m from its front, the working width (6 m at least) + 5 m a side
assert L("danger(100, 130)") == "ahead" and L("danger(108.5, 150)") == "ahead"
assert L("danger(100, 160)") is None and L("danger(111, 130)") is None
# HARV-001 behind the harvester or beside it is fine
assert L("danger(100, 80)") is None and L("danger(115, 100)") is None
lua.execute("H.ad.isChopper = true")
# HARV-001 a forage harvester's strip is 15 m
assert L("danger(100, 118)") == "ahead" and L("danger(100, 125)") is None
lua.execute("H.ad.isChopper = false")
lua.execute("H.lastSpeedReal = 0; g_time = 1000; danger(100, 130); g_time = 1400")
# HARV-001 a harvester standing for 2 seconds has no strip
assert L("danger(100, 130)") == "ahead"
lua.execute("for t = 1800, 3000, 400 do g_time = t; danger(100, 130) end; g_time = 3400")
assert L("danger(100, 130)") is None
lua.execute("H.lastSpeedReal = 10 / 3600; g_time = 10000")
lua.execute("H.x = 100; H.z = 100")
# HARV-001 a harvester further than 200 m away is not looked at
assert L("#ADUnloaderClear.getHarvesters(obj('Far', 100, 350))") == 0
lua.execute("H.z = 300")
lua.execute("CROP = function(x, z) return x < 100 end")
# HARV-002 the turn zone: the headland band at the field end ahead (z 400), toward the side with crop (-x here)
assert L("danger(90, 390)") == "turn" and L("danger(130, 390)") is None
# HARV-002 the band is 20 m deep (or two working widths): inside the field before it, nothing
assert L("danger(90, 360)") is None
lua.execute("CROP = function() return false end")
# HARV-002 crop on neither side: both ways
assert L("danger(130, 390)") == "turn" and L("danger(70, 390)") == "turn"
lua.execute("CROP = function() return true end")
# HARV-002 crop on both sides: both ways
assert L("danger(130, 390)") == "turn"
lua.execute("CROP = function() return false end; H.size.width = 14")
# HARV-002 two working widths when that is more than 20 m
assert L("ADUnloaderClear.getHeadland(ADUnloaderClear.getHarvesters(V))") == 28
lua.execute("H.size.width = 4")
lua.execute("FIELD.z1 = 900")
# HARV-002 no field end ahead within the scan: no turn zone
assert L("danger(130, 390)") is None
lua.execute("FIELD.z1 = 400; H.z = 100")

# --- the spot it moves to
lua.execute("""
    function spot(minDistance)
        V.x, V.z, V.h = 100, 130, 0
        local hs = ADUnloaderClear.getHarvesters(V)
        local x, z, dx, dz = ADUnloaderClear.findSafeSpot(V, hs, ADUnloaderClear.getFruits(hs), minDistance)
        return x, z, dx, dz
    end
    SX, SZ, SDX, SDZ = spot()
""")
d = math.hypot(L("SX") - 100, L("SZ") - 130)
# HARV-003 a spot at one of the rings 15, 25, 40, 60, 80 m, parked along the working direction, away from the harvester
assert any(abs(d - r) < 1e-6 for r in (15, 25, 40, 60, 80)), d
assert abs(L("SDX")) < 1e-9 and abs(L("SDZ") - 1) < 1e-9
# HARV-003 on the field, clear of the strip by 15 m (the strip: x 92..108; 15 m more on each side)
assert L("ADUnloaderClear.isSafeSpot(V, SX, SZ, SDX, SDZ, ADUnloaderClear.getHarvesters(V), ADUnloaderClear.getTurnZones(ADUnloaderClear.getHarvesters(V), nil), 3)")
assert not L("ADUnloaderClear.isSafeSpot(V, 100, 145, 0, 1, ADUnloaderClear.getHarvesters(V), {}, 3)")
assert not L("ADUnloaderClear.isSafeSpot(V, 120, 130, 0, 1, ADUnloaderClear.getHarvesters(V), {}, 3)")
assert L("ADUnloaderClear.isSafeSpot(V, 130, 130, 0, 1, ADUnloaderClear.getHarvesters(V), {}, 3)")
lua.execute("VEHICLES_IN_BOX = true")
# HARV-003 another vehicle there, or off the field: not a spot
assert not L("ADUnloaderClear.isSafeSpot(V, 130, 130, 0, 1, ADUnloaderClear.getHarvesters(V), {}, 3)")
assert not L("ADUnloaderClear.isSafeSpot(V, 199, 130, 0, 1, ADUnloaderClear.getHarvesters(V), {}, 3)")
lua.execute("SX, SZ = spot()")
# HARV-003 no clear spot on the field: 15 m outside the nearest field edge
assert (abs(L("SX") + 15) < 1.0 or abs(L("SX") - 215) < 1.0), (L("SX"), L("SZ"))
lua.execute("VEHICLES_IN_BOX = false")

# --- timing: checked every second while standing on a field; after 3 s in the way it moves
lua.execute("""
    function newMode()
        local m = {vehicle = V, state = 1, STATE_WAIT_TO_BE_CALLED = 1, STATE_MOVE_CLEAR = 9}
        V.ad.modes = {[4] = m}
        V.ad.specialDrivingModule = {releaseVehicle = function() end}
        TASKS = {}
        V.ad.taskModule = {abortAllTasks = function() TASKS = {} end, addTask = function(self, t) table.insert(TASKS, t) end,
            getActiveTask = function() return ACTIVE_TASK end}
        return m
    end
    ACTIVE_TASK = nil
    M = newMode(); V.x, V.z = 100, 130; V.lastSpeedReal = 0; UNREGISTERED = nil; g_time = 20000
""")
# HARV-003 not before a check is due
assert not L("ADUnloaderClear.monitor(M, 500)")
# HARV-003 in the way: not before 3 s
assert not L("ADUnloaderClear.monitor(M, 500)") and not L("ADUnloaderClear.monitor(M, 1000)")
# HARV-003 HARV-004 after 3 s: moves, off the list of free unloaders
assert L("ADUnloaderClear.monitor(M, 1000)") and L("M.state") == 9 and L("UNREGISTERED == V")
assert L("TASKS[1].getI18nInfo ~= nil and TASKS[1]:getI18nInfo()") == "$l10n_AD_task_move_clear;"
lua.execute("M = newMode(); V.lastSpeedReal = 3 / 3600")
# HARV-003 only while standing (2 km/h at most), only on a field
assert not any(L("ADUnloaderClear.monitor(M, 1000)") for _ in range(5))
lua.execute("M = newMode(); V.lastSpeedReal = 0; FIELD.x1 = 50")
assert not any(L("ADUnloaderClear.monitor(M, 1000)") for _ in range(5))
lua.execute("FIELD.x1 = 200")
lua.execute("M = newMode(); ADUnloaderClear.onMoveDone(V)")
# HARV-004 after a move: the next check after 15 s
assert L("M.clearCooldownUntil") == L("g_time") + 15000
lua.execute("ADUnloaderClear.onMoveFailed(V); ADUnloaderClear.onMoveFailed(V)")
# HARV-004 three failed moves in a row: 60 s
assert L("M.clearCooldownUntil") == L("g_time") + 15000
lua.execute("ADUnloaderClear.onMoveFailed(V)")
assert L("M.clearCooldownUntil") == L("g_time") + 60000 and L("M.clearFails") == 0
assert not any(L("ADUnloaderClear.monitor(M, 1000)") for _ in range(5))
lua.execute("""
    g_time = 200000
    M = newMode(); M.state = 5; M.combine = H
    CatchCombinePipeTask = {STATE_PATHPLANNING = 1, STATE_DELAY_PATHPLANNING = 2}
    ACTIVE_TASK = {taskType = "CatchCombinePipeTask", state = 1}
""")
# HARV-004 planning a route to a harvester: moves at the first check and lets go of the job
assert L("ADUnloaderClear.monitor(M, 1000)") and L("M.combine") is None and L("M.state") == 9
lua.execute("ACTIVE_TASK = nil")

# --- a standing combine that drives off (EmptyHarvesterTask), Active unloading, the harvester leaving
mode_src = src("Modes/CombineUnloaderMode.lua")
ehs = src("Tasks/EmptyHarvesterTask.lua")
hm = src("Manager/HarvestManager.lua")
lua.execute(src("Tasks/EmptyHarvesterTask.lua"))
lua.execute("""
    CombineUnloaderMode = {PATH_TIMEOUT = 10000}
    EmptyHarvesterTask.debugMsg = function() end
    FOLLOWED = 0
    function standing(state)
        local c = obj("Combine", 0, 0); c.ad.isHarvester = true
        c.ad.noMovementTimer = {elapsedTime = 0}; c.ad.driveForwardTimer = {elapsedTime = 0}
        local v = obj("Truck", 5, -20)
        v.ad.pathFinderModule = {abort = function() ABORTED = true end, update = function() end, isTargetBlocked = function() return false end,
            hasFinished = function() return false end, getCurrentState = function() return 1, 1, 1, 1 end}
        v.ad.drivePathModule = {update = function() end, isTargetReached = function() return false end}
        v.ad.specialDrivingModule = {update = function() end, stopVehicle = function() end}
        g_currentMission.nodeToObject[c] = c
        v.ad.taskModule = {setCurrentTaskFinished = function() end}
        local tk = setmetatable({vehicle = v, combine = c, state = state, lastState = state, stuckTimer = AutoDriveTON:new()}, {__index = EmptyHarvesterTask})
        tk.switchToFollow = function() FOLLOWED = FOLLOWED + 1 end
        tk.getStateName = function() return "state" end
        return tk, c
    end
""")
lua.execute("TK, C = standing(EmptyHarvesterTask.STATE_PATHPLANNING); C.ad.driveForwardTimer.elapsedTime = 600; FOLLOWED = 0; TK:update(16)")
# HARV-030 a combine never seen standing: no switch (a moving combine that is nearly full is also sent this way)
assert L("FOLLOWED") == 0
lua.execute("TK, C = standing(EmptyHarvesterTask.STATE_PATHPLANNING); C.ad.noMovementTimer.elapsedTime = 600; ABORTED = false; TK:update(16)")
lua.execute("C.ad.noMovementTimer.elapsedTime = 0; C.ad.driveForwardTimer.elapsedTime = 400; TK:update(16)")
# HARV-030 seen standing, driving for less than half a second: not yet
assert L("FOLLOWED") == 0
lua.execute("C.ad.driveForwardTimer.elapsedTime = 600; TK:update(16)")
# HARV-030 driving for half a second: chases it, the path finding is stopped
assert L("FOLLOWED") == 1 and L("ABORTED")
assert L("EmptyHarvesterTask.FOLLOW_AFTER") == 500
# HARV-030 also while driving up and while unloading
assert "self.state == EmptyHarvesterTask.STATE_PATHPLANNING or self.state == EmptyHarvesterTask.STATE_DRIVING" in ehs
assert "or self.state == EmptyHarvesterTask.STATE_UNLOADING) then" in ehs

# HARV-031 Active unloading: a standing call goes straight into the chase, and holds under the pipe while the combine stands
assert "followTask.standingCall = true" in ehs
assert re.search(r"if self\.activeUnloading and self\.combine\.ad\.isHarvester and nearPipe and self\.combine\.lastSpeedReal <= 0\.0004 then", src("Tasks/FollowCombineTask.lua"))
# HARV-031 the three "nearly full" give-ups are off with Active unloading
assert "(not self.activeUnloading and self.combineFillPercent > 90" in src("Tasks/FollowCombineTask.lua")
assert "if (cFillRatio > 0.91 or cfillFreeCapacity < 0.1) and not activeUnloadingOn then" in src("Tasks/CatchCombinePipeTask.lua")
assert 'cFillRatio > 0.945) and AutoDrive.getSetting("activeUnloading", self.combine:getRootVehicle()) ~= true' in mode_src
lua.execute(hm)
lua.execute("""
    ADHarvestManager.MAX_PREDRIVE_LEVEL = ADHarvestManager.MAX_PREDRIVE_LEVEL or 0.9
    function harvester(fill)
        local h = obj("Combine", 100, 100); h.ad.isHarvester = true; h.ad.isChopper = false
        h.getIsAIActive = function() return true end
        FILL = fill
        return h
    end
    AutoDrive.getObjectFillLevels = function() return FILL * 1000, 1000, nil, (1 - FILL) * 1000 end
    AutoDrive.getPipeSide = function() return AutoDrive.CHASEPOS_LEFT end
    local sensor = {pollInfo = function() return false end}
    AutoDrive.getCombineSensors = function() return setmetatable({}, {__index = function() return sensor end}) end
    AutoDrive.getIsEntered = function() return false end
    AutoDrive.isPipeOut = function() return false end
""")
lua.execute("SETTINGS = {preCallLevel = 0.5, activeUnloading = false}")
# HARV-031 without Active unloading: only from the pre-call level, not when almost full
assert not L("ADHarvestManager.isHarvesterActive(harvester(0.1))") and L("ADHarvestManager.isHarvesterActive(harvester(0.6))")
assert not L("ADHarvestManager.isHarvesterActive(harvester(0.95))")
lua.execute("SETTINGS.activeUnloading = true")
# HARV-031 with Active unloading: from the start, also almost full, but only on a field
assert L("ADHarvestManager.isHarvesterActive(harvester(0.1))") and L("ADHarvestManager.isHarvesterActive(harvester(0.95))")
assert not L("(function() local h = harvester(0.5); h.x = 500; return ADHarvestManager.isHarvesterActive(h) end)()")

# queued second unloader)
fire = hm[hm.index("function ADHarvestManager:fireUnloader"):]
fire = fire[:fire.index("\nend\n")]
# HARV-040 the harvester leaves: the unloader is not switched off (fireUnloader hands it to onHarvesterLeft, also a
assert "follower.ad.modes[AutoDrive.MODE_UNLOAD]:onHarvesterLeft()" in fire and "mode:onHarvesterLeft()" in fire
lua.execute("AbstractMode = ADInheritsFrom({})")
lua.execute(mode_src)
lua.execute("""
    CombineUnloaderMode.debugMsg = function() end
    ExitFieldTask = {new = function() return {kind = "exitField"} end}
    UnloadAtDestinationTask = {new = function() return {kind = "unload"} end}
    WaitForCallTask = {new = function() return {kind = "wait"} end}
    ADGraphManager = {getWayPointById = function() return {x = START_X, z = START_Z} end}
    START_Z = 0
    START_X = 0
    function leaving(fill, x)
        local u = obj("Truck", x or 100, 100)
        u.ad.taskModule = {abortAllTasks = function() u.tasks = {} end, addTask = function(self, t) table.insert(u.tasks, t) end}
        u.ad.stateModule = {getFirstMarker = function() return {id = 1} end, getSecondMarker = function() return {id = 2} end}
        u.tasks = {"chase"}
        AutoDrive.getAllFillLevels = function() return fill, 0, false, 1000 - fill end
        local m = setmetatable({vehicle = u, combine = H}, {__index = CombineUnloaderMode})
        m:onHarvesterLeft()
        return u.tasks[1] and u.tasks[1].kind, m
    end
""")
# HARV-040 at least 50 % full: off the field first (on it, more than 30 m from the start target), then unloading
assert L("(leaving(500))") == "exitField"
assert L("(leaving(600, 300))") == "unload"
lua.execute("START_X, START_Z = 90, 95")
assert L("(leaving(600))") == "unload"
# HARV-040 under 50 %: waits for the next call, not switched off
assert L("(leaving(400))") == "wait"
assert L("CombineUnloaderMode.LEAVE_UNLOAD_LEVEL") == 0.5

print("OK: unloader rules (run-up x1.5, catch-up speed, semi steering, keep out of the harvester's way: strip, turn zone, "
      "spot, timing; standing combine drives off, Active unloading, the harvester leaves)")
