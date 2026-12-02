"""Speed zones (flags, editor keys as one undo step, braking before a zone), load products for Universal
Autoload (hook, material, choices), Universal Autoload found through the trailer, and the fleet on the map."""
import os
import run_undo_test as t

s = t.make_runtime(True)
s.execute("""
    Class = function(c, super) local mt = {__index = c}; setmetatable(c, {__index = super}); return mt end
    Event = {new = function(mt) return setmetatable({}, mt) end}
    InitEventClass = function() end
    FillType = {UNKNOWN = 0}
    NAMES = {[1] = "WHEAT", [2] = "MILK", [3] = "CHEESE"}
    g_fillTypeManager = {getFillTypeNameByIndex = function(self, i) return NAMES[i] end,
        getFillTypeTitleByIndex = function(self, i) return NAMES[i] end, getFillTypeIndexByName = function(self, n) for i, v in pairs(NAMES) do if v == n then return i end end end}
    MESSAGES = {}
    ADMessagesManager = {messageTypes = {INFO = 1, WARN = 2}, addMessage = function(self, v, t, text) table.insert(MESSAGES, text) end}
    LOCAL_CONNECTION = {getIsServer = function() return true end}
    local captureUndo = g_server.broadcastEvent
    g_server.broadcastEvent = function(self, ev, sendLocal)
        if ev.eventType ~= nil then return captureUndo(self, ev, sendLocal) end
        if sendLocal then ev:run(LOCAL_CONNECTION) end
    end
""")
for f in [("Utils", "TidyTools.lua"), ("Events", "Graph", "MoveWayPointsEvent.lua")]:
    s.execute(t.read(os.path.join(t.MOD, "scripts", *f)))
s.globals().setupNetwork(10, 2)
s.execute("ADUndoManager:clear()")

# --- zone bits: next to the actions, kept by side road changes
s.execute("""
    A = ADWaypointActions
    F = A.setZone(A.toggleHorn(1), 2)
""")
# ACT-030 ACT-001 zone 2 is 30 km/h, next to the horn, side road bit kept
assert s.eval("A.getZone(F)") == 2 and s.eval("A.getZoneSpeed(F)") == 30 and s.eval("A.hasHorn(F)") and s.eval("F % 1024") == 1
# ACT-002 side road changes keep the zone
assert s.eval("A.getZone(A.keepActions(F, 0))") == 2
# ACT-001 the zone is no other action, but an action
assert s.eval("A.getOtherActionBits(A.setZone(0, 3))") == 0 and s.eval("A.hasActions(A.setZone(0, 3))")
# ACT-012 ACT-030 the zone text, zone 1 is 15 km/h
assert s.eval("A.getText(A.setZone(0, 1))") == "15 km/h zone"
# ACT-001 below bit 19
assert s.eval("F < 2^19")

# --- editor: zone on the route between the selected and the pointed waypoint, one undo step
s.execute("""
    ADGraphManager.wayPoints = {}
    for i = 1, 6 do
        ADGraphManager.wayPoints[i] = {id = i, x = i * 10, y = 0, z = 0, out = i < 6 and {i + 1} or {}, incoming = i > 1 and {i - 1} or {}, flags = (i == 3) and 1 or 0}
    end
    ADGraphManager.mapMarkers = {}
    ADUndoManager:clear()
    BEFORE = snapshot()
    AutoDrive.isEditorModeEnabled = function() return true end
    V = {ad = {selectedNodeId = 2, hoveredNodeId = 5}}
    A.setZoneOnRoute(V, 2)
""")
zones = [s.eval("A.getZone(ADGraphManager.wayPoints[%d].flags)" % i) for i in range(1, 7)]
# ACT-031 the zone on the route between the two waypoints
assert zones == [0, 2, 2, 2, 2, 0], zones
# ACT-031 side road kept
assert s.eval("ADGraphManager.wayPoints[3].flags % 1024") == 1  # side road kept
# ACT-031 one undo step
assert s.eval("#ADUndoManager.undoStack") == 1
s.execute("ADUndoManager:undo(nil)")
# ACT-031 the undo text
assert s.eval("LAST_TEXT").startswith("Undone: speed zone changed on 4 waypoints"), s.eval("LAST_TEXT")
# ACT-031 undone exactly
assert s.globals().snapshot() == s.eval("BEFORE")
s.execute("ADUndoManager:redo(nil); MESSAGES = {}; A.setZoneOnRoute(V, 0)")
# ACT-031 zone 0 removes it
assert all(s.eval("A.getZone(ADGraphManager.wayPoints[%d].flags)" % i) == 0 for i in range(1, 7))
# ACT-031 the message
assert "removed from 4 waypoints" in s.eval("MESSAGES[1]")
# only one waypoint pointed at
s.execute("V.ad.selectedNodeId = nil; V.ad.hoveredNodeId = 6; A.setZoneOnRoute(V, 1)")
# ACT-031 only the one waypoint pointed at
assert s.eval("A.getZone(ADGraphManager.wayPoints[6].flags)") == 1 and s.eval("A.getZone(ADGraphManager.wayPoints[5].flags)") == 0
# the zone event carries the flags over the network
s.execute("""
    STREAM = {}; POS = 0
    local function w(id, v) table.insert(STREAM, v) end
    local function r() POS = POS + 1; return STREAM[POS] end
    streamWriteUIntN = w; streamWriteFloat32 = w; streamWriteInt32 = w
    streamReadUIntN = r; streamReadFloat32 = r; streamReadInt32 = r
    AutoDriveMoveWayPointsEvent.new({{id = 2, x = 20, y = 0, z = 0, flags = 2 ^ 18}, {id = 3, x = 31, y = 0, z = 0}}):writeStream(1, nil)
    RECEIVED = AutoDriveMoveWayPointsEvent.emptyNew()
    RECEIVED.run = function() end
    RECEIVED:readStream(1, nil)
""")
# ACT-003 the move event carries the flags in full
assert s.eval("RECEIVED.moves[1].flags") == 2 ** 18 and s.eval("RECEIVED.moves[2].flags") is None

# --- driving: brake before a zone, the zone speed on it
s.execute("""
    getWorldTranslation = function() return 0, 0, 0 end
    function wp(x, zone) return {x = x, y = 0, z = 0, flags = zone and A.setZone(0, zone) or 0} end
    -- a 30 km/h zone starting 100 m ahead
    DPM = {vehicle = {components = {{node = 1}}}, currentWayPoint = 2,
        wayPoints = {wp(-10), wp(20), wp(60), wp(100, 2), wp(140, 2), {x = 180, y = 0, z = 0}}}
    FAR = A.getZoneSpeedLimit(DPM)
    DPM.currentWayPoint = 4   -- on the zone
    ON = A.getZoneSpeedLimit(DPM)
    DPM.wayPoints = {wp(0), wp(500), wp(900, 1)}; DPM.currentWayPoint = 2
    NONE = A.getZoneSpeedLimit(DPM)
""")
far = s.eval("FAR")
expected = ((30 / 3.6) ** 2 + 2 * 1.5 * 100) ** 0.5 * 3.6
# ACT-032 about 72 km/h allowed 100 m before a 30 km/h zone
assert abs(far - expected) < 0.01, (far, expected)   # about 72 km/h allowed 100 m before the zone
# ACT-032 the zone speed on the zone
assert s.eval("ON") == 30
# ACT-032 beyond the look-ahead: no limit
assert s.eval("NONE") == float("inf")   # the zone is 900 m away, beyond the look ahead

# --- Universal Autoload found through the trailer's specializations, not a global name
s.execute("""
    UniversalAutoload = nil
    UALCLASS = {buildObjectsToUnloadTable = function() end, isValidForLoading = function(self, object) return object.loadable end}
    TRAILER = {specializations = {{}, UALCLASS}, spec_universalAutoload = {loadedObjects = {}, autoLoadingObjects = {}}}
""")
# LOAD-010 Universal Autoload is found through the trailer's specializations
assert s.eval("ADUnloadFilter.getUAL(TRAILER) == UALCLASS")

# --- load products: Universal Autoload loads "all", AutoDrive's check chooses the pallets
s.execute("""
    UF = ADUnloadFilter
    function pallet(fillType) return {loadable = true, getFillUnits = function() return {{}} end, getFillUnitFillType = function() return fillType end,
        getFillUnitFillLevel = function() return 1000 end} end
    ACTIVE = true
    TRUCK = {ad = {stateModule = {isActive = function() return ACTIVE end}}}
    TRAILER.getRootVehicle = function() return TRUCK end
    AutoDrive.UAL_FILLTYPE_ALL = 1
""")
# LOAD-001 no list: AutoDrive's own fill type, no hook
assert s.eval("UF.getLoadMaterial(TRAILER, TRUCK, 7)") == 7   # no list: AutoDrive's own fill type, no hook
# LOAD-001 no hook without a list
assert s.eval("UALCLASS.adLoadFilterInstalled") is None
s.execute("UF.setVehicleLoadFilter(TRUCK, {CHEESE = true}); MATERIAL = UF.getLoadMaterial(TRAILER, TRUCK, 7)")
# LOAD-001 with a list Universal Autoload loads all, the hook is installed
assert s.eval("MATERIAL") == 1 and s.eval("UALCLASS.adLoadFilterInstalled") is True
# LOAD-002 a pallet of a chosen product is accepted
assert s.eval("UALCLASS.isValidForLoading(TRAILER, pallet(3))") is True
# LOAD-002 others are refused
assert s.eval("UALCLASS.isValidForLoading(TRAILER, pallet(2))") is False
s.execute("NOTLOADABLE = pallet(3); NOTLOADABLE.loadable = false")
# LOAD-002 Universal Autoload's own checks first
assert s.eval("UALCLASS.isValidForLoading(TRAILER, NOTLOADABLE)") is False   # Universal Autoload's own checks first
s.execute("FORKLIFT = pallet(2); TRAILER.spec_universalAutoload.autoLoadingObjects[FORKLIFT] = true")
# LOAD-003 pallets put on by hand or forklift are always accepted
assert s.eval("UALCLASS.isValidForLoading(TRAILER, FORKLIFT)") is True       # put on by hand or forklift
s.execute("ACTIVE = false")
# LOAD-003 only while AutoDrive drives
assert s.eval("UALCLASS.isValidForLoading(TRAILER, pallet(2))") is True      # only while AutoDrive drives
s.execute("ACTIVE = true; UF.installLoadHook(TRAILER)")                     # installed once
# LOAD-001 the hook is installed once
assert s.eval("UALCLASS.isValidForLoading(TRAILER, pallet(2))") is False

# --- choices: pallets near the vehicle or its load target, counted per product
s.execute("""
    P1, P2, P3, FAR = pallet(3), pallet(3), pallet(2), pallet(2)
    for i, p in ipairs({P1, P2, P3, FAR}) do p.isPallet = true; p.rootNode = i end
    POS = {[1] = {10, 0, 0}, [2] = {15, 0, 0}, [3] = {500, 0, 0}, [4] = {2000, 0, 0}, [99] = {0, 0, 0}}
    getWorldTranslation = function(node) return unpack(POS[node]) end
    AutoDrive.getAllVehicles = function() return {P1, P2, P3, FAR} end
    AutoDrive.getAllUnits = function() return {} end
    ADGraphManager.wayPoints = {{id = 1, x = 510, y = 0, z = 0}}
    LV = {components = {{node = 99}}, ad = {stateModule = {getFirstMarker = function() return {id = 1} end}}}
    CHOICES = UF.getLoadChoices(LV)
""")
# LOAD-004 pallets near the vehicle or its load target, counted per product, far ones left out
assert s.eval("CHOICES[3].count") == 2 and s.eval("CHOICES[2].count") == 1   # far pallet left out
s.execute("ROWS = UF.getRows(CHOICES, {})")
# LOAD-004 the rows carry the count
assert s.eval("ROWS[1].count") is not None

# --- ACT-030 zone 3 is 50 km/h
assert s.eval("A.getZoneSpeed(A.setZone(0, 3))") == 50 and s.eval("A.getZoneSpeed(A.setZone(0, 1))") == 15

# --- the editor drawing: an orange marker and the text for other actions, a ball in the zone's color, the zone's
# speed only above the first waypoint of a zone
s.execute("""
    SPHERES, LABELS = {}, {}
    ADDrawingManager = {addSphereTask = function(_, x, y, z, size, r, g, b) table.insert(SPHERES, {x = x, c = r .. "," .. g .. "," .. b}) end}
    project = function(x, y, z) return 0.5, 0.5, 0.5 end
    renderText = function(x, y, size, text) table.insert(LABELS, text) end
    setTextAlignment = function() end; setTextBold = function() end; setTextColor = function() end
    RenderText = {ALIGN_CENTER = 1, ALIGN_LEFT = 0}
    AutoDrive.isEditorShowEnabled = function() return false end
    local function w(id, flags, incoming) return {id = id, x = id, y = 0, z = 0, flags = flags, incoming = incoming, out = {}} end
    ADGraphManager.wayPoints = {w(1, A.setZone(0, 1), {}), w(2, A.setZone(0, 1), {1}), w(3, A.setZone(0, 2), {2}),
        w(4, A.setZone(0, 3), {}), w(5, A.toggleHorn(0), {}), w(6, 0, {})}
    AutoDrive.getWayPointsDistance = function() return ADGraphManager.wayPoints end
    ADWaypointActions.drawEditor({ad = {}})
""")
spheres = {sp["x"]: sp["c"] for sp in s.eval("SPHERES").values()}
# ACT-014 zone balls: 15 red, 30 orange, 50 blue; the horn waypoint gets the orange marker; no action, nothing
assert spheres[1] == "1,0.2,0.2" and spheres[2] == "1,0.2,0.2" and spheres[3] == "1,0.75,0.1" and spheres[4] == "0.3,0.6,1", spheres
assert spheres[5] == "1,0.6,0.1" and 6 not in spheres, spheres
labels = list(s.eval("LABELS").values())
# ACT-014 the zone's speed above the first waypoint of each zone only (1, 3 and 4), the actions above the horn
assert sorted(labels) == sorted(["15 km/h zone", "30 km/h zone", "50 km/h zone", "horn"]), labels

# --- routes of placeables: flags in 32 bits through the stream, added as one undo step
s.execute(t.read(os.path.join(t.MOD, "scripts", "Events", "Graph", "CreatePlaceableEvent.lua")))
s.execute("""
    TYPED, TPOS = {}, 0
    local function w(kind) return function(id, v) table.insert(TYPED, {kind, v}) end end
    local function r() TPOS = TPOS + 1; return TYPED[TPOS][2] end
    streamWriteUInt32, streamWriteUInt8, streamWriteInt32 = w("u32"), w("u8"), w("i32")
    streamReadUInt32, streamReadUInt8, streamReadInt32 = r, r, r
    NetworkUtil = {writeCompressedWorldPosition = function(id, v) table.insert(TYPED, {"pos", v}) end, readCompressedWorldPosition = r}
    g_currentMission = g_currentMission or {}
    AutoDrive.streamWriteStringOrEmpty = function(id, v) table.insert(TYPED, {"str", v}) end
    AutoDrive.streamReadStringOrEmpty = r
    local zoned = A.setZone(A.toggleHorn(1), 3)
    ZONED = zoned
    CreatePlaceableEvent.new({{x = 1, y = 2, z = 3, out = {2}, incoming = {}, flags = zoned}, {x = 4, y = 2, z = 3, out = {}, incoming = {1}, flags = 0}}, {}):writeStream(1, nil)
    GOT = CreatePlaceableEvent.emptyNew()
    GOT.run = function() end
    GOT:readStream(1, nil)
""")
kinds = [e[1] for e in s.eval("TYPED").values()]
# ACT-003 the flags go as a 32 bit value, so the zone bits (bit 17, 18) survive
assert kinds.count("i32") == 2 and "u8" in kinds, kinds
assert s.eval("GOT.wayPoints[1].flags") == s.eval("ZONED") and s.eval("A.getZone(GOT.wayPoints[1].flags)") == 3
s.execute("""
    ADGraphManager.wayPoints = {}; ADGraphManager.mapMarkers = {}; ADUndoManager:clear()
    AutoDrivePlaceableData = {createPlaceable = function(self, wps, markers)
        for _, wp in ipairs(wps) do ADGraphManager:createWayPointWithConnections(wp.x, wp.y, wp.z, {}, {}, 0, false, false, false, nil, false) end
    end}
    CreatePlaceableEvent.new({{x = 1, y = 2, z = 3}, {x = 4, y = 2, z = 3}}, {}):run({getIsServer = function() return true end})
""")
# UNDO-009 a placeable's routes are added as one undo step
assert s.eval("#ADGraphManager.wayPoints") == 2 and s.eval("#ADUndoManager.undoStack") == 1

# --- fleet on the map
s.execute(t.read(os.path.join(t.MOD, "scripts", "Gui", "FleetMap.lua")))
s.execute("""
    ADFleetGui = {getLastProblem = function(v) return v.problem end}
    function mv(active, speed, problem) return {problem = problem, getLastSpeed = function() return speed end,
        ad = {stateModule = {isActive = function() return active end, getName = function() return "T" end}}} end
""")
# FLEET-040 driving
assert s.eval("ADFleetMap.getState(mv(true, 30))") == s.eval("ADFleetMap.DRIVING")
# FLEET-040 switched on, standing
assert s.eval("ADFleetMap.getState(mv(true, 0))") == s.eval("ADFleetMap.WAITING")
# FLEET-040 stopped with a problem
assert s.eval("ADFleetMap.getState(mv(false, 0, {}))") == s.eval("ADFleetMap.PROBLEM")
# FLEET-040 idle
assert s.eval("ADFleetMap.getState(mv(false, 0))") == s.eval("ADFleetMap.IDLE")
s.execute("""
    g_screenWidth, g_screenHeight = 1920, 1080
    SQUARES, TEXTS = 0, {}
    createImageOverlay = function() return 1 end
    setOverlayColor = function() end; setOverlayRotation = function() end
    renderOverlay = function() SQUARES = SQUARES + 1 end
    renderText = function(x, y, size, text) table.insert(TEXTS, text) end
    setTextAlignment = function() end; setTextBold = function() end; setTextColor = function() end
    RenderText = {ALIGN_CENTER = 1, ALIGN_LEFT = 0}
    ADRoutePreview = {mapPosition = function(map, x, z) return 0.5, 0.5 end}
    SETTINGS = {showFleetOnMap = true}
    AutoDrive.getSetting = function(name) return SETTINGS[name] end
    g_localPlayer = {getFarmId = function() return 1 end}
    M1 = mv(true, 30); M1.components = {{node = 99}}; M1.getOwnerFarmId = function() return 1 end
    M2 = mv(true, 30); M2.components = {{node = 99}}; M2.getOwnerFarmId = function() return 2 end
    AutoDrive.getAllVehicles = function() return {M1, M2} end
    ADFleetMap.safeDraw({})
""")
# FLEET-041 one vehicle of the own farm: border, square, shadow, name
assert s.eval("SQUARES") == 2 and s.eval("#TEXTS") == 2   # one vehicle (other farm left out): border + square, shadow + name
s.execute("SETTINGS.showFleetOnMap = false; SQUARES = 0; ADFleetMap.safeDraw({})")
# FLEET-041 nothing with the setting off
assert s.eval("SQUARES") == 0

print("OK: speed zones (flags, editor, undo, network, braking), load products (hook, material, choices), Universal Autoload through the trailer, fleet on the map")
