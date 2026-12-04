"""DTM additions checked on the real Lua 5.1 code: sideways harvesters (Nexat), the trailer cover while unloading
combines, objects vehicles drive through (pass-through collisions), backing out of a bad spot, the route network a
joining player gets (folder colors and the action bits), and the target name box (rename from the list, a target on
the waypoint panel's waypoint)."""
import math
from pathlib import Path
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]


def src(name):
    return (ROOT / "scripts" / name).read_text(encoding="utf-8")


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
    AutoDrive = {MODE_UNLOAD = 4, MODE_DRIVETO = 1, DC_SENSORINFO = 1}
    AutoDrive.debugPrint = function() end
    Logging = {info = function() end, warning = function() end, error = function() end}
    ADInheritsFrom = function(base)
        local c = {}; c.__index = c; setmetatable(c, {__index = base})
        c.create = function() return setmetatable({}, c) end; return c
    end
    AbstractTask = {}
    MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end}
    function rot(h, x, z) return x * math.cos(h) + z * math.sin(h), -x * math.sin(h) + z * math.cos(h) end
    localDirectionToWorld = function(node, x, y, z) local wx, wz = rot(node.h or 0, x, z); return wx, y, wz end
    getWorldTranslation = function(node) return node.x or 0, 0, node.z or 0 end
    g_currentMission = {terrainRootNode = 1, nodeToObject = {}}
    table.count = table.count or function(t) local n = 0; for _ in pairs(t) do n = n + 1 end; return n end
    """)
    return lua


checks = 0


def check(lua, name, code):
    global checks
    lua.execute(code)
    checks += 1
    print("ok  " + name)


# ---------------------------------------------------------------------------------------------------------------------
# sideways harvesters (Nexat): Utils/CombineUtil.lua, Manager/UnloaderClear.lua
# ---------------------------------------------------------------------------------------------------------------------
lua = runtime()
lua.execute(src("Utils/CombineUtil.lua"))
lua.execute("""
    ADD_SENSORS = 0
    ADSensor = {addSensorsToVehicle = function(self, v)
        ADD_SENSORS = ADD_SENSORS + 1
        v.ad.sensors = {}
        for _, name in ipairs({"leftSensor", "leftSensorFruit", "leftSensorField", "rightSensor", "rightSensorFruit",
            "rightSensorField", "frontSensor"}) do
            v.ad.sensors[name] = {location = {x = 0, z = 5}, width = 2}
        end
    end}
    CARRIER_SENSORS = {leftSensor = {location = {x = 1}, width = 2}}
    SHARED = {sensors = CARRIER_SENSORS}
    CARRIER = {h = 0, size = {width = 3, length = 12}, ad = SHARED}
    CARRIER.components = {{node = CARRIER}}
    function module(h, extra)
        local m = {h = h, isTrailedHarvester = true, trailingVehicle = CARRIER, size = {width = 9, length = 4}, ad = SHARED}
        m.components = {{node = m}}
        for k, v in pairs(extra or {}) do m[k] = v end
        return m
    end
""")
# HARV-070 a module 90 degrees to its carrier is sideways; in line, reversed, reverse attached or not trailed it is not
check(lua, "Nexat: a module 90 degrees off its carrier is sideways", "assert(AutoDrive.isSidewaysHarvester(module(math.pi / 2)) == true)")
check(lua, "Nexat: 50 degrees off is sideways, 40 degrees is not", """
    assert(AutoDrive.isSidewaysHarvester(module(math.rad(50))) == true)
    assert(AutoDrive.isSidewaysHarvester(module(math.rad(40))) == false)
""")
check(lua, "Nexat: in line or turned round is not sideways", """
    assert(AutoDrive.isSidewaysHarvester(module(0)) == false)
    assert(AutoDrive.isSidewaysHarvester(module(math.pi)) == false)
""")
check(lua, "Nexat: reverse attached or not trailed is not sideways", """
    local m = module(math.pi / 2); m.ad = {isReverseAttached = true}
    assert(AutoDrive.isSidewaysHarvester(m) == false)
    assert(AutoDrive.isSidewaysHarvester(module(math.pi / 2, {isTrailedHarvester = false})) == false)
""")
# HARV-070 worked out once (until it is detached: Specialization clears adSideways)
check(lua, "Nexat: the answer is kept", """
    local m = module(math.pi / 2); assert(AutoDrive.isSidewaysHarvester(m)); m.h = 0
    assert(AutoDrive.isSidewaysHarvester(m) == true)
""")
assert "attachable.adSideways = nil" in src("Specialization.lua"), "HARV-070 detaching clears the sideways answer"

lua.execute("""
    NEXAT = module(math.pi / 2); SHARED.attachableCombine = NEXAT
    PLAIN = {h = 0, size = {width = 3, length = 10}, ad = {sensors = {own = true}}}
    PLAIN.components = {{node = PLAIN}}
""")
# HARV-071 the module (also found through its carrier) is the frame of travel; plain harvesters are their own frame
check(lua, "Nexat: the module is the frame, also through the carrier", """
    assert(AutoDrive.getSidewaysHarvester(CARRIER) == NEXAT and AutoDrive.getHarvesterFrameVehicle(CARRIER) == NEXAT)
    assert(AutoDrive.getHarvesterFrameVehicle(PLAIN) == PLAIN and AutoDrive.getSidewaysHarvester(PLAIN) == nil)
""")
# HARV-071 the rig's size: width = max(module width 9, carrier length 12), length = max(module length 4, carrier width 3)
check(lua, "Nexat: the whole rig's size", """
    local w, l = AutoDrive.getHarvesterHalfSize(NEXAT); assert(w == 6 and l == 2, w .. " " .. l)
    w, l = AutoDrive.getHarvesterHalfSize(PLAIN); assert(w == 1.5 and l == 5)
""")
# HARV-072 its own sensors, side ones moved out past the carrier: half width 6 + 1 + half the sensor 1 = 8
check(lua, "Nexat: own sensors, side sensors moved out, carrier keeps its own", """
    local s = AutoDrive.getCombineSensors(NEXAT, CARRIER)
    assert(s ~= CARRIER_SENSORS and SHARED.sensors == CARRIER_SENSORS)
    for _, name in ipairs({"leftSensor", "leftSensorFruit", "leftSensorField"}) do assert(s[name].location.x == 8, name) end
    for _, name in ipairs({"rightSensor", "rightSensorFruit", "rightSensorField"}) do assert(s[name].location.x == -8, name) end
    assert(s.frontSensor.location.x == 0)
    assert(AutoDrive.getCombineSensors(NEXAT, CARRIER) == s and ADD_SENSORS == 1)
    assert(AutoDrive.getCombineSensors(PLAIN, PLAIN) == PLAIN.ad.sensors)
""")
# HARV-071 the strip in front of a Nexat is at least as wide as the whole rig
lua.execute(src("Manager/UnloaderClear.lua"))
check(lua, "Nexat: the working width of its front strip is the rig's width", """
    AutoDrive.getFrontToolWidth = function() return 0 end
    assert(ADUnloaderClear.getWorkWidth(NEXAT, CARRIER) == 12)
    assert(ADUnloaderClear.getWorkWidth(PLAIN, PLAIN) == ADUnloaderClear.MIN_WORK_WIDTH)
""")

# ---------------------------------------------------------------------------------------------------------------------
# trailer cover while unloading combines: Utils/TrailerUtil.lua, Modes/CombineUnloaderMode.lua
# ---------------------------------------------------------------------------------------------------------------------
lua = runtime()
lua.execute("AbstractMode = {}")
lua.execute(src("Utils/TrailerUtil.lua"))
lua.execute(src("Modes/CombineUnloaderMode.lua"))
lua.execute("""
    SETTINGS = {autoTrailerCover = true}
    AutoDrive.getSetting = function(name) return SETTINGS[name] end
    DIST = 0
    AutoDrive.getDistanceBetween = function(a, b) return DIST end
    TRAILER = {spec_cover = {state = 0, covers = {1, 2}}}
    TRAILER.getIsNextCoverStateAllowed = function() return true end
    TRAILER.setCoverState = function(self, s) self.spec_cover.state = s end
    FREE = 1000
    AutoDrive.getAllUnits = function() return {TRAILER}, 1 end
    AutoDrive.getAllFillLevels = function() return 1000 - FREE, 1000, false, FREE end
    COMBINE = {}
    MODE_NOW = AutoDrive.MODE_UNLOAD
    VEHICLE = {ad = {stateModule = {getMode = function() return MODE_NOW end}}}
    M = setmetatable({vehicle = VEHICLE, combine = COMBINE}, {__index = CombineUnloaderMode})
    VEHICLE.ad.modes = {[AutoDrive.MODE_UNLOAD] = M}
    function cover() return TRAILER.spec_cover.state end
    function tick(state) M.state = state; M.coverCheckTimer = nil; M:keepCoverOpen(1000) end
""")
# DRIVE-040 working a combine: open only within 50 m of it
check(lua, "cover: shut further than 50 m from the combine, open within", """
    assert(AutoDrive.COVER_COMBINE_RANGE == 50)
    DIST = 80; tick(M.STATE_DRIVE_TO_COMBINE); assert(cover() == 0)
    DIST = 51; tick(M.STATE_DRIVE_TO_PIPE); assert(cover() == 0)
    DIST = 40; tick(M.STATE_DRIVE_TO_PIPE); assert(cover() == 2)
""")
check(lua, "cover: open in every state that works the combine", """
    DIST = 10
    for _, s in ipairs({M.STATE_DRIVE_TO_COMBINE, M.STATE_DRIVE_TO_PIPE, M.STATE_FOLLOW_COMBINE,
        M.STATE_ACTIVE_UNLOAD_COMBINE, M.STATE_REVERSE_FROM_BAD_LOCATION, M.STATE_ESCAPE}) do
        TRAILER.spec_cover.state = 0; tick(s); assert(cover() == 2)
    end
""")
# DRIVE-040 waiting, moving out of the way and leaving the crop shut it
check(lua, "cover: shut while waiting, moving aside or leaving the crop", """
    for _, s in ipairs({M.STATE_WAIT_TO_BE_CALLED, M.STATE_MOVE_CLEAR, M.STATE_LEAVE_CROP}) do
        TRAILER.spec_cover.state = 2; tick(s); assert(cover() == 0)
    end
""")
# DRIVE-040 moved clear of the harvester it was loading from: open while there is room, within 50 m
check(lua, "cover: moved clear of its harvester keeps it open until full", """
    M.combine = nil; M.moveClearCombine = COMBINE; DIST = 10; FREE = 500
    TRAILER.spec_cover.state = 0; tick(M.STATE_MOVE_CLEAR); assert(cover() == 2)
    DIST = 60; tick(M.STATE_MOVE_CLEAR); assert(cover() == 0)
    DIST = 10; FREE = 5; tick(M.STATE_MOVE_CLEAR); assert(cover() == 0)
    FREE = 1000; M.combine = COMBINE; M.moveClearCombine = nil
""")
# DRIVE-040 checked once a second
check(lua, "cover: checked once a second", """
    DIST = 10; TRAILER.spec_cover.state = 0; M.state = M.STATE_FOLLOW_COMBINE; M.coverCheckTimer = 0
    M:keepCoverOpen(600); assert(cover() == 0)
    M:keepCoverOpen(400); assert(cover() == 2)
""")
# DRIVE-040 other modes as before, the setting off touches nothing
check(lua, "cover: other modes open far away, setting off touches nothing", """
    MODE_NOW = AutoDrive.MODE_DRIVETO; DIST = 500; TRAILER.spec_cover.state = 0
    AutoDrive.setTrailerCoverOpen(VEHICLE, {TRAILER}, true); assert(cover() == 2)
    MODE_NOW = AutoDrive.MODE_UNLOAD
    SETTINGS.autoTrailerCover = false; DIST = 10; TRAILER.spec_cover.state = 0
    tick(M.STATE_FOLLOW_COMBINE); assert(cover() == 0)
    TRAILER.spec_cover.state = 2; tick(M.STATE_WAIT_TO_BE_CALLED); assert(cover() == 2)
    SETTINGS.autoTrailerCover = true
""")
# HARV-060 backing out of a bad spot leaves the cover as it is
lua.execute(src("Utils/AutoDriveTON.lua"))
lua.execute(src("Tasks/ReverseFromBadLocationTask.lua"))
lua.execute("""
    COVER_CALLS = 0
    local original = AutoDrive.setTrailerCoverOpen
    AutoDrive.setTrailerCoverOpen = function(...) COVER_CALLS = COVER_CALLS + 1; return original(...) end
    function sensor(on) return {pollInfo = function() return on end} end
    TRUCK = {x = 0, z = 0, h = 0}
    TRUCK.components = {{node = TRUCK}}
    REVERSES = 0; FORWARDS = 0; DONE = 0
    TRUCK.ad = {sensors = {}, taskModule = {setCurrentTaskFinished = function() DONE = DONE + 1 end},
        specialDrivingModule = {reverseToTargetLocation = function() REVERSES = REVERSES + 1 end,
            driveToPoint = function() FORWARDS = FORWARDS + 1 end}}
    AutoDrive.localToWorld = function(v, x, y, z) return v.x + x, y, v.z + z end
    function sensors(front, left, right, crop)
        local s = TRUCK.ad.sensors
        s.frontSensorLong = sensor(front); s.leftFrontSensor = sensor(left); s.rightFrontSensor = sensor(right)
        s.frontSensorLongFruit = sensor(crop); s.leftFrontSensorFruit = sensor(crop); s.rightFrontSensorFruit = sensor(crop)
    end
    function backOut()
        TRUCK.x = 0; TRUCK.z = 0; REVERSES = 0; FORWARDS = 0; DONE = 0
        local t = ReverseFromBadLocationTask:new(TRUCK); t:setUp(); return t
    end
""")
# HARV-060 crop is no object: with only crop ahead it reverses 4 s (front clear) and is done
check(lua, "back out: crop ahead is no reason to go on", """
    sensors(false, false, false, true); local t = backOut(); t:update(16)
    assert(REVERSES == 1 and DONE == 0)
    t:update(3900); assert(DONE == 0)
    t:update(100); assert(DONE == 1 and FORWARDS == 0 and COVER_CALLS == 0)
""")
# HARV-060 an object ahead keeps it reversing, at most 10 m from where it started
check(lua, "back out: an object ahead, at most 10 m", """
    assert(ReverseFromBadLocationTask.MAX_DISTANCE == 10)
    sensors(true, false, false, false); local t = backOut(); t:update(16); t:update(4000); t:update(4000)
    assert(REVERSES == 3 and DONE == 0)
    TRUCK.z = -9.5; t:update(16); assert(DONE == 0)
    TRUCK.z = -10.5; t:update(16); assert(DONE == 1)
    assert(COVER_CALLS == 0)
""")
# HARV-060 an object at a front corner: once the front is clear it turns away forward
check(lua, "back out: an object at a front corner turns away forward", """
    sensors(false, true, false, false); local t = backOut(); t:update(16); t:update(4000)
    assert(FORWARDS == 1 and DONE == 0)
""")
# HARV-060 20 s at most
check(lua, "back out: 20 s at most", """
    sensors(true, false, false, false); local t = backOut(); t:update(16); assert(DONE == 0)
    t:update(19000); assert(DONE == 0); t:update(1000); assert(DONE == 1)
""")
# HARV-061 front clear in the same update as the 10 m / 20 s limit: finished once, not twice
check(lua, "back out: finished once in one update", """
    sensors(false, false, false, false); local t = backOut(); t:update(16); assert(DONE == 0)
    TRUCK.z = -10.5; t:update(4000); assert(DONE == 1)
    t = backOut(); t:update(16); t:update(19984); assert(DONE == 1)
""")

# ---------------------------------------------------------------------------------------------------------------------
# objects vehicles drive through: Utils/CollisionDetectionUtils.lua, Sensors/CollSensor*.lua, PathFinderModule
# ---------------------------------------------------------------------------------------------------------------------
lua = runtime()
lua.execute("""
    CollisionFlag = {DEFAULT = 1, STATIC_OBJECT = 2, VEHICLE = 4, TRAFFIC_VEHICLE = 8, DYNAMIC_OBJECT = 16, TERRAIN_DELTA = 32,
        TREE = 64, BUILDING = 128, TRAFFIC_VEHICLE_BLOCKING = 256}
    SHAPES = {}
    getCollisionFilterGroup = function(node) return SHAPES[node] and SHAPES[node].group end
    getCollisionFilterMask = function(node) return SHAPES[node] and SHAPES[node].mask end
    getName = function(node) return "shape" .. tostring(node) end
    getParent = function() return nil end
    LOGGED = 0
    AutoDrive.debugPrint = function() LOGGED = LOGGED + 1 end
    Vehicle = {}
    VEHICLE_OBJECT = {isa = function(self, c) return c == Vehicle end}
    SHAPES[10] = {group = CollisionFlag.STATIC_OBJECT, mask = CollisionFlag.DEFAULT + CollisionFlag.DYNAMIC_OBJECT}  -- a rail
    SHAPES[11] = {group = CollisionFlag.STATIC_OBJECT, mask = CollisionFlag.DEFAULT + CollisionFlag.VEHICLE}         -- a wall
    SHAPES[12] = {group = CollisionFlag.VEHICLE, mask = CollisionFlag.DEFAULT}             -- a ghosted unloader
    SHAPES[13] = {group = CollisionFlag.TRAFFIC_VEHICLE, mask = CollisionFlag.DEFAULT}     -- traffic
    SHAPES[14] = {group = nil, mask = nil}
    function pass(node, object) return AutoDrive.isPassThroughCollision(node, nil, object) end
""")
lua.execute(src("Utils/CollisionDetectionUtils.lua"))
# DRIVE-050 no vehicle bit in its mask: vehicles drive through it
check(lua, "pass-through: a shape no vehicle can hit", "assert(pass(10) == true)")
check(lua, "pass-through: a shape vehicles hit is an obstacle", "assert(pass(11) == false)")
# DRIVE-050 never the terrain, vehicles, vehicle or traffic shapes, unknown shapes
check(lua, "pass-through: never the terrain, a vehicle, vehicle or traffic shapes, unknown shapes", """
    SHAPES[1] = SHAPES[10]; assert(pass(1) == false)
    assert(pass(10, VEHICLE_OBJECT) == false)
    assert(pass(12) == false and pass(13) == false and pass(14) == false)
    assert(pass(nil) == false and pass(0) == false)
""")
# DRIVE-050 written to the debug log once per object
check(lua, "pass-through: logged once per object", """
    AutoDrive.passThroughLogged = nil; LOGGED = 0; pass(10); pass(10); assert(LOGGED == 1)
    pass(11); assert(LOGGED == 1)
""")
# DRIVE-050 the collision sensors ignore it
lua.execute("""
    ADSensor = {}
    ADHarvestManager = {getAssignedUnloader = function() return nil end}
""")
for sensor_file, cls, callback in (("Sensors/CollSensor.lua", "ADCollSensor", "collisionTestCallback"),
                                   ("Sensors/CollSensorSplit.lua", "ADCollSensorSplit", "collisionTestCallbackSplit")):
    lua.execute(src(sensor_file))
    check(lua, "pass-through: %s ignores it, a wall still counts" % cls, """
        local s = setmetatable({vehicle = {ad = {}}, isElementBlockingVehicle = function() return true end}, {__index = %s})
        s.newHit = false; s:%s(10); assert(s.newHit == false)
        s:%s(11); assert(s.newHit == true)
    """ % (cls, callback, callback))
pathfinder = src("Modules/PathFinderModule.lua")
# DRIVE-050 the path finder ignores it too (its collision callback returns before the object counts)
assert "if AutoDrive.isPassThroughCollision(transformId, self.vehicle, collisionObject) then" in pathfinder, \
    "DRIVE-050 the path finder ignores pass-through objects"

# ---------------------------------------------------------------------------------------------------------------------
# the route network a joining player gets: Sync.lua
# ---------------------------------------------------------------------------------------------------------------------
lua = runtime()
lua.execute("""
    Class = function() return {} end; Object = {}; InitObjectClass = function() end
    STREAM = {}; READ = 0
    local function put(v) table.insert(STREAM, v) end
    local function get() READ = READ + 1; return STREAM[READ] end
    streamWriteUIntN = function(id, v, bits) put(v %% (2 ^ bits)) end
    streamReadUIntN = function(id, bits) return get() end
    streamWriteFloat32 = function(id, v) put(v) end; streamReadFloat32 = get
    streamWriteBool = function(id, v) put(v) end; streamReadBool = get
    streamGetWriteOffset = function() return #STREAM end; streamGetReadOffset = function() return READ end
    netGetTime = function() return 0 end
    NetworkUtil = {writeCompressedWorldPosition = function(id, v) put(v) end, readCompressedWorldPosition = get}
    AutoDrive.streamWriteStringOrEmpty = function(id, s) put(s or "") end
    AutoDrive.streamReadStringOrEmpty = get
    g_currentMission.vehicleXZPosCompressionParams = {}; g_currentMission.vehicleYPosCompressionParams = {}
""".replace("%%", "%"))
lua.execute(src("Sync.lua"))
lua.execute("""
    AutoDriveSync.print = function() end
    local FLAGS = 1 + 2 ^ 10 * 3 + 2 ^ 13 + 2 ^ 16 + 2 ^ 17 * 3  -- side road, wait, horn, unlock load, 50 km/h zone
    WPS = {{id = 1, x = 1, y = 2, z = 3, out = {2}, incoming = {2}, flags = FLAGS},
        {id = 2, x = 4, y = 5, z = 6, out = {1}, incoming = {1}, flags = 0}}
    MARKERS = {{id = 2, name = "Silo", group = "Farm/Silos"}}
    GROUPS = {["Farm"] = 1, ["Farm/Silos"] = 2}
    COLORS = {["Farm/Silos"] = {1, 0.5, 0}}
    AutoDriveSync.streamWriteGraph(1, WPS, MARKERS, GROUPS, COLORS)
    RWPS, RMARKERS, RGROUPS, RCOLORS = AutoDriveSync.streamReadGraph(1)
    SENT_FLAGS = FLAGS
""")
# ACT-004 a joining player gets every flag bit (actions and zones up to bit 18)
check(lua, "join: the waypoint flags arrive in full", """
    assert(AutoDriveSync.FLAG_SEND_NUM_BITS >= 19)
    assert(RWPS[1].flags == SENT_FLAGS and RWPS[2].flags == 0)
""")
# FOLDER-031 a joining player gets the folders with their colors
check(lua, "join: the folder colors arrive", """
    assert(RGROUPS["Farm/Silos"] == 2 and RGROUPS["Farm"] == 1 and RMARKERS[1].group == "Farm/Silos")
    local c = RCOLORS["Farm/Silos"]; assert(c[1] == 1 and c[2] == 0.5 and c[3] == 0)
    assert(RCOLORS["Farm"] == nil)
""")
check(lua, "join: no colors, none read", """
    STREAM = {}; READ = 0
    AutoDriveSync.streamWriteGraph(1, WPS, MARKERS, GROUPS, nil)
    local _, _, _, colors = AutoDriveSync.streamReadGraph(1)
    assert(next(colors) == nil and READ == #STREAM)
""")
# FOLDER-031 the client sets the colors it read
sync = src("Sync.lua")
assert "ADGraphManager:setGroupColors(groupColors)" in sync and \
    "ADGraphManager:getGroups(), ADGraphManager:getGroupColors())" in sync, "FOLDER-031 the join sync sends and sets the colors"

# ---------------------------------------------------------------------------------------------------------------------
# the target name box: Gui/EnterTargetNameGUI.lua
# ---------------------------------------------------------------------------------------------------------------------
lua = runtime()
lua.execute("""
    DialogElement = {new = function(target, mt) return setmetatable({include = function() end, debugMsg = function() end}, mt) end}
    Class = function(c, base) local mt = {__index = c}; c.superClass = function() return {onOpen = function() end} end; return mt end
    ADGuiDebugMixin = {}
    g_i18n = {getText = function(self, key) return key end}
    function element() local e = {visible = nil, text = nil}
        e.setText = function(self, t) self.text = t end
        e.setVisible = function(self, v) self.visible = v end
        e.onFocusActivate = function() end
        return e end
    MARKERS = {{id = 7, name = "Silo"}, {id = 9, name = "Field 1"}}
    CALLS = {}
    ADGraphManager = {
        getMapMarkerById = function(self, i) return MARKERS[i] end,
        getMapMarkers = function() return MARKERS end,
        getWayPointById = function(self, id) return {id = id} end,
        renameMapMarker = function(self, name, id) table.insert(CALLS, "rename " .. id .. " " .. name) end,
        createMapMarker = function(self, wp, name) table.insert(CALLS, "create " .. wp .. " " .. name) end,
        createMapMarkerOnClosest = function(self, v, name) table.insert(CALLS, "closest " .. name) end}
    CLOSEST = 9
    VEHICLE = {getClosestWayPoint = function() return CLOSEST end,
        ad = {stateModule = {getFirstMarkerId = function() return 1 end}}}
    AutoDrive.getControlledVehicle = function() return VEHICLE end
""")
lua.execute(src("Gui/EnterTargetNameGUI.lua"))
lua.execute("""
    function box()
        local g = ADEnterTargetNameGui.new()
        g.textInputElement = element(); g.titleElement = element()
        g.buttonsCreateElement = element(); g.buttonsEditElement = element()
        g.onClickBack = function() end
        return g
    end
""")
# FOLDER-011 the rename icon of a target in the list opens the box for that target, with its name
check(lua, "target name box: rename from the list", """
    AutoDrive.editMapMarkerId = 2; local g = box(); g:onOpen()
    assert(g.edit and g.editId == 2 and g.textInputElement.text == "Field 1" and AutoDrive.editMapMarkerId == nil)
    assert(g.buttonsEditElement.visible == true and g.buttonsCreateElement.visible == false)
    g.textInputElement.text = "Field One"; g:onClickOk(); assert(CALLS[#CALLS] == "rename 2 Field One")
""")
# PANEL-030 Add target on the panel's waypoint: a new target on that waypoint, not the closest one
check(lua, "target name box: a new target on the panel's waypoint", """
    CLOSEST = 7; AutoDrive.createMapMarkerWayPointId = 42; local g = box(); g:onOpen()
    assert(not g.edit and g.textInputElement.text == "" and AutoDrive.createMapMarkerWayPointId == nil)
    g.textInputElement.text = "Shed"; g:onClickOk(); assert(CALLS[#CALLS] == "create 42 Shed")
""")
check(lua, "target name box: without either, the closest waypoint's target as before", """
    CLOSEST = 7; local g = box(); g:onOpen(); assert(g.edit and g.editId == 1 and g.textInputElement.text == "Silo")
""")

print("OK: %d checks: Nexat (sideways, frame, size, own sensors, strip width), trailer cover within 50 m of the combine, "
      "backing out (crop no reason, 4 s clear, 10 m, 20 s, cover untouched), pass-through objects (sensors, path finder, log once), "
      "join sync (flag bits, folder colors), target name box (rename from the list, new target on the panel's waypoint)"
      % checks)
