"""od.95: the hand-over from the catch-up to the chase needs the side the chase runs on (CATCH-041, CATCH-042).

The scene of 2026-12-05 (a 9900 forage harvester under Courseplay, standing and waiting for a trailer; a Phoenix semi
close behind it and to its right; the harvester's Chase side forced to left): every few frames the truck was called,
handed to the chase without a route, turned away by the chase for the wrong side, given up on by the turn task (no
turn data from Courseplay) and sent back to wait for a call. It never got a drive command.

REAL code: CombineUnloaderMode, ADTaskModule, ADHarvestManager, WaitForCallTask, CatchCombinePipeTask,
FollowCombineTask, HandleHarvesterTurnTask, Queue, AutoDriveTON. Mocked: the game API, flat 2D geometry, the
harvester's sensors, the driving and path finder modules (calls recorded), and the two "in the harvester's way"
monitors (ADUnloaderClear, ADUnloaderEscape: nothing in the way; they have their own tests).

usage: python tools/tests/test_catch_chase_side.py [-v]
"""
import os
import sys

import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
VERBOSE = "-v" in sys.argv


def read(*p):
    with open(os.path.join(MOD, *p), encoding="utf-8") as f:
        return f.read()


HARNESS = r"""
Logging = {info = function() end, error = function(f, ...) error(string.format(f, ...)) end, warning = function() end}
MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end,
            vector3Length = function(x, y, z) return math.sqrt(x * x + y * y + z * z) end}
g_server = {}; g_time = 0; g_updateLoopIndex = 0
g_currentMission = {nodeToObject = setmetatable({}, {__index = function() return true end}), terrainRootNode = {}}
g_farmlandManager = {getFarmlandIdAtWorldPosition = function() return 1 end}
Dischargeable = {DISCHARGE_STATE_OFF = 0, DISCHARGE_STATE_OBJECT = 1, DISCHARGE_STATE_GROUND = 2}
ADDiag = {name = function(v) return v and v.name or "?" end, noTarget = function() end, catchPaused = function() end}
function entityExists() return true end
function getTerrainHeightAtWorldPos() return 0 end
function getTerrainNormalAtWorldPos() return 0, 1, 0 end
function table.contains(t, v) for _, x in pairs(t) do if x == v then return true end end return false end
function table.indexOf(t, v) for i, x in pairs(t) do if x == v then return i end end return nil end
function table.removeValue(t, v) for i, x in pairs(t) do if x == v then table.remove(t, i) return true end end return false end

AutoDrive = {PERF_FRAMES = 20, MODE_UNLOAD = 5, CHASEPOS_UNKNOWN = 0, CHASEPOS_AUTO = 5, CHASEPOS_LEFT = 1,
  CHASEPOS_RIGHT = -1, CHASEPOS_REAR = 3, CHASEPOS_FRONT = 4, DC_VEHICLEINFO = 1, DC_PATHINFO = 2, DC_COMBINEINFO = 3,
  DC_TRAILERINFO = 4, DC_EXTERNALINTERFACEINFO = 5, RT_NONE = 1, RT_ONLYPICKUP = 2, RT_ONLYDELIVER = 3,
  RT_PICKUPANDDELIVER = 4, dynamicChaseDistance = true, shownErrors = {}}
AutoDrive.debugPrint = function() end
AutoDrive.debugMsg = function() end
AutoDrive.getDebugChannelIsSet = function() return false end

-- flat world: an object has x, z and a heading h; local x is to the left (as in the game), local z ahead
local function fwd(o) return math.sin(o.h), math.cos(o.h) end
local function left(o) return math.cos(o.h), -math.sin(o.h) end
function toLocal(o, x, z)
  local dx, dz = x - o.x, z - o.z; local fx, fz = fwd(o); local lx, lz = left(o)
  return dx * lx + dz * lz, dx * fx + dz * fz
end
function toWorld(o, a, b)
  local fx, fz = fwd(o); local lx, lz = left(o)
  return o.x + a * lx + b * fx, o.z + a * lz + b * fz
end
-- a node is {obj = <object>} or {parent = node, lx =, lz =} (a point fixed to its parent)
local function nodeObj(node)
  if node.obj ~= nil then return node.obj end
  local p = nodeObj(node.parent)
  local x, z = toWorld(p, node.lx, node.lz)
  return {x = x, z = z, h = p.h}
end
function getWorldTranslation(node) local o = nodeObj(node); return o.x, 0, o.z end
function worldToLocal(node, x, y, z) local a, b = toLocal(nodeObj(node), x, z); return a, y, b end
function localToWorld(node, x, y, z) local a, b = toWorld(nodeObj(node), x, z); return a, y, b end
function localToLocal(a, b, x, y, z) local wx, wy, wz = localToWorld(a, x, y, z); return worldToLocal(b, wx, wy, wz) end
function localDirectionToWorld(node, x, y, z)
  local o = nodeObj(node); local fx, fz = fwd(o); local lx, lz = left(o)
  return x * lx + z * fx, y, x * lz + z * fz
end
function worldDirectionToLocal(node, x, y, z)
  local o = nodeObj(node); local fx, fz = fwd(o); local lx, lz = left(o)
  return x * lx + z * lz, y, x * fx + z * fz
end
AutoDrive.worldToLocal = function(v, x, y, z, node) return worldToLocal(node or v.components[1].node, x, y, z) end
AutoDrive.localToWorld = function(v, x, y, z, node) return localToWorld(node or v.components[1].node, x, y, z) end
AutoDrive.localDirectionToWorld = function(v, x, y, z, node) return localDirectionToWorld(node or v.components[1].node, x, y, z) end
AutoDrive.worldDirectionToLocal = function(v, x, y, z, node) return worldDirectionToLocal(node or v.components[1].node, x, y, z) end
-- as scripts/Utils/UtilFuncs.lua
AutoDrive.angleBetween = function(vec1, vec2)
  local angle = math.atan2(vec2.z, vec2.x) - math.atan2(vec1.z, vec1.x)
  while angle > math.pi do angle = angle - 2 * math.pi end
  while angle < -math.pi do angle = angle + 2 * math.pi end
  return math.deg(angle)
end
AutoDrive.sign = function(x) if x > 0 then return 1 elseif x < 0 then return -1 end return 0 end
AutoDrive.getDistanceBetween = function(a, b)
  local x1, _, z1 = getWorldTranslation(a.components[1].node); local x2, _, z2 = getWorldTranslation(b.components[1].node)
  return math.sqrt((x2 - x1) ^ 2 + (z2 - z1) ^ 2)
end
-- as scripts/Utils/AutoDriveUtilFuncs.lua
AutoDrive.createWayPointRelativeToVehicle = function(vehicle, offsetX, offsetZ)
  local wayPoint = {}
  wayPoint.x, wayPoint.y, wayPoint.z = AutoDrive.localToWorld(vehicle, offsetX, 0, offsetZ, vehicle.ad.ADRootNode)
  return wayPoint
end
-- AutoDrive.combineIsTurning for a standing forage harvester: only Courseplay's maneuver flag counts
AutoDrive.combineIsTurning = function(combine) return AutoDrive:getIsCPTurning(combine) end
function AutoDrive:getIsCPTurning() return CFG.cpManeuver == true end
function AutoDrive:getIsCPActive() return true end
function AutoDrive:holdCPCombine() end
function AutoDrive:getIsEntered() return false end
function AutoDrive:hasAL() return false end
AutoDrive.getControlledVehicle = function() return nil end
SETTINGS = {chaseSide = AutoDrive.CHASEPOS_AUTO, avoidFruit = true, detectSwath = false, followOnlyOnField = false,
  pipeOffset = 0, followDistance = 1, activeUnloading = false, parkInField = true, unloadFillLevel = 0.85,
  callSecondUnloader = false, preCallLevel = 0.5, rotateTargets = 1, useFolders = false, autoRefuel = false,
  autoRepair = false, pipeZOffset = 0}
AutoDrive.getSetting = function(name) return SETTINGS[name] end
AutoDrive.getAllUnits = function(v) return {v, v.trailer}, 2 end
AutoDrive.getAllDischargeableUnits = function() return {} end
AutoDrive.getTractorTrainLength = function() return 20 end
AutoDrive.getObjectFillLevels = function() return 0, math.huge, false, math.huge end -- a forage harvester has no tank
AutoDrive.getAllFillLevels = function() return 82078, 120703, false, 38625 end       -- the trailer of the video, 68 %
AutoDrive.setTrailerCoverOpen = function() end
AutoDrive.validateCachedPipeData = function() end
AutoDrive.isPipeOut = function() return true end
AutoDrive.checkIsOnField = function() return true end
AutoDrive.isVehicleOrTrailerInCrop = function() return false end
AutoDrive.getHarvesterHalfSize = function(c) return c.size.width / 2, c.size.length / 2 end
AutoDrive.getSidewaysHarvester = function() return nil end
AutoDrive.getCombineSensors = function(c) return c.ad.sensors end
AutoDrive.getPipeSide = function() return 0 end
AutoDrive.getFrontToolWidth = function() return 3 end
AutoDrive.getFrontToolLength = function() return 2 end
AutoDrive.getPipeLength = function() return 5 end
AutoDrive.getDischargeNode = function(c) return c.spout end
AutoDrive.getPipeRoot = function(c) return c.components[1].node end
AutoDrive.getNextFreeDischargeableUnit = function(v) return {}, v.trailer.fillNode, v.trailer.fillNode end
ADGraphManager = {getWayPointById = function() return {x = 5000, y = 0, z = 5000} end,
  getDistanceFromNetwork = function() return 0 end}
ADUnloaderEscape = {monitor = function() return false end}
ADUnloaderClear = {monitor = function() return false end, clearApproach = function() return false end}

function ADInheritsFrom(base)
  local c = {}; local mt = {__index = c}
  function c:create() return setmetatable({}, mt) end
  if base then setmetatable(c, {__index = base}) end
  return c
end
AbstractTask = {}
"""

WORLD = r"""
MARKER = {id = 1}
COUNT = {waits = 0, chases = 0, turns = 0, plans = 0, drives = 0, catches = 0}
-- count what the real classes do (the originals still run)
local function counted(class, name, key)
  local original = class[name]
  class[name] = function(...) COUNT[key] = COUNT[key] + 1; return original(...) end
end
counted(WaitForCallTask, "setUp", "waits")
counted(FollowCombineTask, "new", "chases")
counted(HandleHarvesterTurnTask, "new", "turns")
counted(CatchCombinePipeTask, "new", "catches")

local function newObj(name, x, z, h, w, l)
  local o = {name = name, x = x, z = z, h = h, size = {width = w, length = l}, lastSpeedReal = 0, movingDirection = 1, ad = {}}
  o.components = {{node = {obj = o}}}
  o.getRootVehicle = function(self) return self end
  o.getName = function(self) return self.name end
  return o
end

function setup()
  local comb = newObj("9900", 0, 0, 0, 3.5, 9)
  comb.ad.isChopper = true; comb.ad.isAutoAimingChopper = true; comb.ad.isHarvester = false
  comb.ad.noMovementTimer = AutoDriveTON:new(); comb.ad.noMovementTimer.elapsedTime = 120000 -- stands for 2 minutes
  comb.ad.driveForwardTimer = AutoDriveTON:new()
  comb.ad.stateModule = {getFirstMarker = function() return MARKER end}
  comb.getIsAIActive = function() return true end
  comb.getDischargeState = function() return Dischargeable.DISCHARGE_STATE_OFF end
  comb.spec_combine = {isFilling = false}
  comb.spec_aiFieldWorker = {} -- Courseplay drives it: no turn strategy of the game's helper
  comb.ad.sensors = {}
  for _, k in ipairs({"leftSensorFruit", "leftSensor", "leftSensorField", "leftFrontSensorFruit", "leftFrontSensor",
      "rightSensorFruit", "rightSensor", "rightSensorField", "rightFrontSensorFruit", "rightFrontSensor", "frontSensorFruit"}) do
    comb.ad.sensors[k] = {pollInfo = function() return CFG.blocked[k] == true end, setSwathDetection = function() end}
  end
  comb.spout = {parent = comb.components[1].node, lx = 0, lz = -4} -- aimed back at the trailer behind

  local truck = newObj("PHOENIX", 0, 0, 0, 2.6, 7)
  truck.x, truck.z = toWorld(comb, CFG.truckX, CFG.truckZ)
  truck.h = comb.h + math.rad(CFG.truckH)
  local trailer = newObj("trailer", 0, 0, truck.h, 2.6, 13)
  truck.trailer = trailer
  trailer.fillNode = {parent = truck.components[1].node, lx = 0, lz = -9}
  truck.ad.stateModule = {getFirstMarker = function() return MARKER end, getSecondMarker = function() return {id = 2} end,
    isActive = function() return true end, getMode = function() return AutoDrive.MODE_UNLOAD end,
    getCurrentMode = function() return truck.ad.modes[AutoDrive.MODE_UNLOAD] end,
    setCurrentTaskInfo = function(self, text) self.info = text end, getFieldSpeedLimit = function() return 40 end,
    getName = function() return "PHOENIX" end, info = ""}
  truck.ad.trailerModule = {reset = function() end, canBeHandledInReverse = function() return false end}
  -- the path finder: asked for a route to the pipe (counted), still searching
  truck.ad.pathFinderModule = {completelyBlocked = false, noWayAroundCrop = false, delayTime = 6000,
    abort = function() end, reset = function() end, update = function() end, addDelayTimer = function() end,
    hasFinished = function() return false end, getCurrentState = function() return 1, 3, 10, 500 end,
    startPathPlanningToPipe = function(self, combine)
      COUNT.plans = COUNT.plans + 1
      local _, side = truck.ad.modes[AutoDrive.MODE_UNLOAD]:getPipeChasePosition(true)
      PLANNED_SIDE = side
    end}
  local sdm = {stoppedTimer = AutoDriveTON:new(), isBlocked = false}
  sdm.stopVehicle = function() end
  sdm.update = function() end
  sdm.releaseVehicle = function() end
  sdm.shouldStopMotor = function() return false end
  sdm.driveToPoint = function(self, dt, p)
    COUNT.drives = COUNT.drives + 1
    DRIVE_X, DRIVE_Z = toLocal(comb, p.x, p.z) -- where it is sent, in the harvester's frame
  end
  sdm.driveReverse = function() COUNT.drives = COUNT.drives + 1 end
  truck.ad.specialDrivingModule = sdm
  truck.ad.taskModule = ADTaskModule:new(truck)
  truck.ad.modes = {}
  ADHarvestManager:load()
  truck.ad.modes[AutoDrive.MODE_UNLOAD] = CombineUnloaderMode:new(truck)
  ADHarvestManager:registerHarvester(comb)
  W = {comb = comb, truck = truck, mode = truck.ad.modes[AutoDrive.MODE_UNLOAD]}
  truck.ad.modes[AutoDrive.MODE_UNLOAD]:start() -- on the field, not full: waits for a call
end

function taskName(t)
  if t == nil then return "none" end
  local class = getmetatable(t) ~= nil and getmetatable(t).__index or nil
  if class == WaitForCallTask then return "WaitForCall" end
  if class == CatchCombinePipeTask then return "CatchCombinePipe" end
  if class == FollowCombineTask then return "FollowCombine" end
  if class == HandleHarvesterTurnTask then return "HandleHarvesterTurn" end
  return "other"
end

-- one game frame; managerFirst: the harvest manager (mod update) before the vehicle's update, or after it
function frame(dt, managerFirst)
  g_time = g_time + dt; g_updateLoopIndex = g_updateLoopIndex + 1
  if managerFirst then ADHarvestManager:update(dt) end
  W.truck.ad.taskModule:update(dt)
  if not managerFirst then ADHarvestManager:update(dt) end
  local t = W.truck.ad.taskModule:getActiveTask()
  return taskName(t), W.truck.ad.stateModule.info, (t ~= nil and t.getStateName ~= nil) and t:getStateName() or ""
end
"""

SIDES = {"auto": 5, "left": 1, "right": -1}
SCRIPTS = (("scripts", "Utils", "AutoDriveTON.lua"), ("scripts", "Utils", "Queue.lua"), ("scripts", "Modules", "TaskModule.lua"),
           ("scripts", "Modes", "AbstractMode.lua"), ("scripts", "Manager", "HarvestManager.lua"),
           ("scripts", "Tasks", "WaitForCallTask.lua"), ("scripts", "Tasks", "CatchCombinePipeTask.lua"),
           ("scripts", "Tasks", "FollowCombineTask.lua"), ("scripts", "Tasks", "HandleHarvesterTurnTask.lua"),
           ("scripts", "Modes", "CombineUnloaderMode.lua"))


class Scene:
    """A standing Courseplay forage harvester at 0/0 heading +z; the truck's cab at truck_x (left +), truck_z."""

    def __init__(self, chase_side="auto", truck_x=0.0, truck_z=-12.0, truck_h=25.0, maneuver=False, blocked=(),
                 manager_first=True):
        self.lua = L.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(HARNESS)
        self.lua.execute("CFG = {blocked = {}}")
        cfg = self.lua.globals().CFG
        cfg.truckX, cfg.truckZ, cfg.truckH, cfg.cpManeuver = truck_x, truck_z, truck_h, maneuver
        for key in blocked:
            cfg.blocked[key] = True
        self.lua.execute("SETTINGS.chaseSide = %d" % SIDES[chase_side])
        for p in SCRIPTS:
            self.lua.execute(read(*p))
        self.lua.execute(WORLD)
        self.lua.globals().setup()
        self.manager_first = manager_first
        self.tasks, self.infos = [], []
        self.task = self.state = None

    def run(self, frames, dt=16):
        for _ in range(frames):
            self.task, info, self.state = self.lua.globals().frame(dt, self.manager_first)
            self.tasks.append(self.task)
            self.infos.append(info)
        return self

    def set_maneuver(self, on):
        self.lua.globals().CFG.cpManeuver = on

    def count(self, key):
        return int(self.lua.globals().COUNT[key])

    def planned_side(self):
        return self.lua.eval("PLANNED_SIDE")

    def drive_target(self):
        return self.lua.eval("DRIVE_X"), self.lua.eval("DRIVE_Z")

    def describe(self):
        return "task %s %s, waits %d, catches %d, chases %d, turns %d, plans %d, drives %d" % (
            self.task, self.state, self.count("waits"), self.count("catches"), self.count("chases"), self.count("turns"),
            self.count("plans"), self.count("drives"))


CHECKS = 0


def check(ok, message, scene=None):
    global CHECKS
    CHECKS += 1
    if VERBOSE:
        print(("ok   " if ok else "FAIL ") + message)
    assert ok, message + (" [" + scene.describe() + "]" if scene is not None else "")


FRAMES = 150  # 2.4 s: the catch-up's 1 s wait before it plans is over, the 10 s path timeout is not

# --- CATCH-041: lined up behind the harvester, the hand-over without a route needs the side the chase runs on -------

# Chase side on Auto: anywhere behind it the chase picks a side the truck is on, as in AutoDrive
for x, expected in ((0.0, 1), (3.0, 1), (-3.0, -1)):
    s = Scene("auto", truck_x=x).run(FRAMES)
    check(s.task == "FollowCombine" and s.count("chases") == 1 and s.count("plans") == 0,
          "CATCH-041 Chase side Auto, the truck %.0f m off the harvester's line behind it: handed to the chase without a route" % x, s)
    check(s.count("drives") > 0 and s.drive_target()[0] * expected > 0,
          "CATCH-041 Chase side Auto, the truck %.0f m off the line: the chase drives it up its own side" % x, s)
    check(s.count("waits") == 1 and s.count("turns") == 0,
          "CATCH-041 Chase side Auto, the truck %.0f m off the line: it is called once and the chase keeps it" % x, s)

# Auto, the truck on the right, the right side blocked by crop: the chase runs behind the harvester, still no route
s = Scene("auto", truck_x=-3.0, blocked=("rightSensorFruit",)).run(FRAMES)
check(s.task == "FollowCombine" and s.count("plans") == 0 and abs(s.drive_target()[0]) < 0.01 and s.drive_target()[1] < 0,
      "CATCH-041 Chase side Auto, the truck's side blocked by crop: handed to the chase, which runs behind the harvester", s)

# forced side, the truck on that side or within the harvester's width (3.5 m wide: 1.75 m each way)
for side, x in (("left", 3.0), ("left", 1.0), ("left", -1.5), ("right", -3.0), ("right", 1.5)):
    s = Scene(side, truck_x=x).run(FRAMES)
    check(s.task == "FollowCombine" and s.count("chases") == 1 and s.count("plans") == 0 and s.count("drives") > 0,
          "CATCH-041 Chase side forced %s, the truck at %.1f m (that side or behind the harvester's body): handed to the "
          "chase without a route" % (side, x), s)
    check(s.drive_target()[0] * SIDES[side] > 0,
          "CATCH-041 Chase side forced %s, the truck at %.1f m: the chase drives it to the %s side" % (side, x, side), s)

# forced side, the truck behind the harvester on the OTHER side: a catch-up route to the forced side
for side, x in (("left", -3.0), ("left", -1.8), ("right", 3.0), ("right", 1.8)):
    s = Scene(side, truck_x=x).run(FRAMES)
    check(s.count("chases") == 0,
          "CATCH-041 Chase side forced %s, the truck at %.1f m on the other side: not handed to the chase" % (side, x), s)
    check(s.task == "CatchCombinePipe" and s.state == "STATE_PATHPLANNING" and s.count("plans") == 1,
          "CATCH-041 Chase side forced %s, the truck at %.1f m on the other side: the catch-up plans one route" % (side, x), s)
    check(s.planned_side() == SIDES[side],
          "CATCH-041 Chase side forced %s, the truck on the other side: the route goes to the %s chase position" % (side, side), s)

# not lined up (60 degrees off the harvester's heading): a catch-up route as before, also on the chase side
for side, x in (("auto", 0.0), ("left", 3.0)):
    s = Scene(side, truck_x=x, truck_h=60.0).run(FRAMES)
    check(s.count("chases") == 0 and s.task == "CatchCombinePipe" and s.count("plans") == 1,
          "CATCH-041 Chase side %s, on the chase side but not lined up: no hand-over, the catch-up plans a route" % side, s)

# Courseplay maneuvers: the chase runs behind the harvester whatever the setting, so the hand-over stays
s = Scene("left", truck_x=-3.0, maneuver=True).run(FRAMES)
check(s.task == "FollowCombine" and s.count("chases") == 1 and s.count("plans") == 0,
      "CATCH-041 Chase side forced left, the truck on the right, Courseplay maneuvering: handed to the chase (it runs behind)", s)
check(s.count("drives") > 0 and abs(s.drive_target()[0]) < 0.01 and s.drive_target()[1] < 0,
      "CATCH-041 while Courseplay maneuvers the chase sends the truck behind the harvester", s)

# --- CATCH-042: turned away by the chase, it plans a route on the next call; no waiting <-> chasing round and round --

# the scene of the video, both orders of the mod's update and the vehicle's update within a frame
for manager_first in (True, False):
    order = "manager first" if manager_first else "vehicle first"
    s = Scene("left", truck_x=-3.0, manager_first=manager_first).run(FRAMES)
    check(s.count("catches") == 1 and s.count("waits") == 1,
          "CATCH-042 forced left, the truck behind on the right (%s): called once, never sent back to wait for a call" % order, s)
    check(s.count("chases") == 0 and s.count("turns") == 0,
          "CATCH-042 forced left, the truck behind on the right (%s): no chase that turns it away, no turn that gives up" % order, s)
    waiting_after_call = [i for i, t in enumerate(s.tasks) if t == "WaitForCall" and i > 2]
    check(len(waiting_after_call) == 0 and s.tasks[-1] == "CatchCombinePipe",
          "CATCH-042 forced left, the truck behind on the right (%s): after the call it stays in the catch-up" % order, s)
    check(any("AD_task_pathfinding" in i for i in s.infos) and not any("AD_task_chasing_combine" in i for i in s.infos),
          "CATCH-042 forced left, the truck behind on the right (%s): the HUD shows the route search, never the chase" % order, s)

# it chased from behind while Courseplay maneuvered (a corner); the maneuver ends with the truck on the wrong side:
# the chase turns it away, the turn task has no turn data (Courseplay) and gives up, it waits and is called again
s = Scene("left", truck_x=-3.0, maneuver=True).run(40)
check(s.task == "FollowCombine" and s.count("chases") == 1, "CATCH-042 set-up: chasing from behind during the maneuver", s)
s.set_maneuver(False)
s.run(FRAMES)
check(s.count("turns") == 1 and s.count("waits") == 2,
      "CATCH-042 the maneuver over, the truck on the wrong side: the chase ends, the turn gives up once, it waits for a call once", s)
check(s.count("catches") == 2 and s.count("chases") == 1,
      "CATCH-042 the maneuver over, the truck on the wrong side: called again once, not handed back to the chase", s)
check(s.task == "CatchCombinePipe" and s.state == "STATE_PATHPLANNING" and s.count("plans") == 1 and s.planned_side() == SIDES["left"],
      "CATCH-042 the maneuver over, the truck on the wrong side: on that call it plans a route to the left chase position", s)
last = s.tasks[-100:]
check(last.count("CatchCombinePipe") == 100,
      "CATCH-042 the maneuver over: it stays in the catch-up, no going round between waiting and chasing", s)

print("OK: catch-up hand-over needs the chase side, %d checks" % CHECKS)
