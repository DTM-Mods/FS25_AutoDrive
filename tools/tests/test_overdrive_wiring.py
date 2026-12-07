"""Curtain-side trailers (opened at the pickup and the tip point, every move sent to every player, closed again after
leaving, back sections only on front/back trailers), the lights of a waypoint action kept until AutoDrive stops, and
where Overdrive hooks into upstream code: the work schedule's last round, best price and target rotation, the best
price reset, and the "no target" message of the modes."""
import os
import re
from lupa.lua51 import LuaRuntime

MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(*parts):
    return open(os.path.join(MOD, *parts), encoding="utf-8").read().replace("\r\n", "\n")


def function(source, header):
    start = source.index(header)
    return source[start:source.index("\nend\n", start) + 5]


s = LuaRuntime(unpack_returned_tuples=True)
s.execute("""
    AutoDrive = {}
    g_server = {}
    function AutoDrive:hasAL(t) return t.isAL == true end
    -- a curtain trailer: tip sides with animations; time 0 = shut, 1 = open
    function trailer(names)
        local t = {anim = {}, played = {}, spec_trailer = {tipSides = {}}}
        for _, n in ipairs(names) do
            t.anim[n] = 0
            table.insert(t.spec_trailer.tipSides, {manualTipToggle = true, animation = {name = n, speedScale = 1, closeSpeedScale = -1}})
        end
        function t:getAnimationTime(n) return self.anim[n] end
        function t:getIsAnimationPlaying(n) return false end
        function t:getAnimationDuration(n) return 3000 end
        function t:playAnimation(n, speed, time, noEventSend)
            table.insert(self.played, {n, speed, noEventSend})
            self.anim[n] = speed > 0 and 1 or 0
        end
        return t
    end
""")
utils = read("scripts", "Utils", "AutoDriveUtilFuncs.lua")
start = utils.index("AutoDrive.CURTAIN_WATCH_TIME")
s.execute(utils[start:utils.index("function AutoDrive.getAllCurtainsClosed", start)])

# --- curtains
s.execute("""
    PLAIN = trailer({"coverAnimationLeft", "coverAnimationRight"})
    UAL = trailer({"coverAnimationLeft"}); UAL.isAL = true
    AutoDrive.openAllCurtains({PLAIN, UAL}, false)
""")
# DRIVE-030 every curtain trailer opens, not only with Universal Autoload
assert s.eval("PLAIN.anim.coverAnimationLeft") == 1 and s.eval("PLAIN.anim.coverAnimationRight") == 1 and s.eval("UAL.anim.coverAnimationLeft") == 1
# DRIVE-030 every move is sent to every player (noEventSend false)
assert all(p[3] is False for p in s.eval("PLAIN.played").values())
# DRIVE-030 the pickup point and the tip point open them for every trailer
assert "AutoDrive.openAllCurtains(self.trailers, false)" in read("scripts", "Tasks", "LoadAtDestinationTask.lua")
assert "AutoDrive.openAllCurtains(self.trailers, false)" in read("scripts", "Tasks", "UnloadAtDestinationTask.lua")
s.execute("""
    STUCK = trailer({"coverAnimationLeft"}); STUCK.anim.coverAnimationLeft = 1
    STUCK.getIsAnimationPlaying = function() return true end   -- still moving: the close is skipped
    AutoDrive.closeAllCurtains({PLAIN, STUCK}, true)
""")
# DRIVE-030 leaving: closed, and tried again until shut, for at most 20 s
assert s.eval("PLAIN.anim.coverAnimationLeft") == 0 and s.eval("AutoDrive.curtainWatch[PLAIN]") is None
assert s.eval("AutoDrive.curtainWatch[STUCK]") == 20000
s.execute("STUCK.getIsAnimationPlaying = function() return false end; AutoDrive.updateCurtainWatch(100)")
assert s.eval("STUCK.anim.coverAnimationLeft") == 0
s.execute("AutoDrive.updateCurtainWatch(100)")
assert s.eval("AutoDrive.curtainWatch[STUCK]") is None
s.execute("STUCK.anim.coverAnimationLeft = 1; STUCK.getIsAnimationPlaying = function() return true end; AutoDrive.curtainWatch[STUCK] = 150; AutoDrive.updateCurtainWatch(200)")
assert s.eval("AutoDrive.curtainWatch[STUCK]") is None                     # given up after the time
assert "AutoDrive.updateCurtainWatch(dt)" in read("scripts", "AutoDrive.lua")
s.execute("""
    KRONE = trailer({"coverAnimationLeftFront", "coverAnimationLeftBack", "coverAnimationRightFront", "coverAnimationRightBack"})
    AutoDrive.openCurtain(KRONE)
""")
# DRIVE-030 opening only opens rear sections; closing shuts ALL open sections (including front)
assert s.eval("KRONE.anim.coverAnimationLeftBack") == 1 and s.eval("KRONE.anim.coverAnimationRightBack") == 1
assert s.eval("KRONE.anim.coverAnimationLeftFront") == 0 and s.eval("KRONE.anim.coverAnimationRightFront") == 0
s.execute("KRONE.anim.coverAnimationLeftFront = 1; KRONE.anim.coverAnimationRightFront = 1")
assert s.eval("AutoDrive.isCurtainClosed(KRONE)") is False
s.execute("AutoDrive.closeAllCurtains({KRONE}, false)")
assert s.eval("KRONE.anim.coverAnimationLeftBack") == 0 and s.eval("KRONE.anim.coverAnimationRightBack") == 0
assert s.eval("KRONE.anim.coverAnimationLeftFront") == 0 and s.eval("KRONE.anim.coverAnimationRightFront") == 0
assert s.eval("AutoDrive.isCurtainClosed(KRONE)") is True

# "rear" naming also limits to rear curtains only, and setTrailerCoverOpen skips curtain trailers with spec_cover
s.execute("""
    REAR_T = trailer({"curtainLeftFront", "curtainLeftRear", "curtainRightFront", "curtainRightRear"})
    AutoDrive.openCurtain(REAR_T)
""")
assert s.eval("REAR_T.anim.curtainLeftRear") == 1 and s.eval("REAR_T.anim.curtainRightRear") == 1
assert s.eval("REAR_T.anim.curtainLeftFront") == 0 and s.eval("REAR_T.anim.curtainRightFront") == 0
assert s.eval("AutoDrive.hasCurtainAnimations(KRONE)") is True
assert s.eval("AutoDrive.hasCurtainAnimations({})") is False

trailer_util = read("scripts", "Utils", "TrailerUtil.lua")
cover_fn = function(trailer_util, "function AutoDrive.setTrailerCoverOpen(vehicle, trailers, open)")
s.execute("""
    AutoDrive.getSetting = function(name) return name == "autoTrailerCover" end
    AutoDrive.isCombineFieldWork = function() return false end
""" + cover_fn + """
    KRONE.spec_cover = {state = 0, covers = {{}, {}, {}, {}}}
    KRONE.coverCalls = {}
    function KRONE:getIsNextCoverStateAllowed() return true end
    function KRONE:setCoverState(state, noEventSend)
        self.spec_cover.state = state
        table.insert(self.coverCalls, state)
    end
    GRAIN = {spec_cover = {state = 0, covers = {{}}}}
    function GRAIN:getIsNextCoverStateAllowed() return true end
    function GRAIN:setCoverState(state, noEventSend) self.spec_cover.state = state end
    AutoDrive.setTrailerCoverOpen({}, {KRONE, GRAIN}, true)
""")
assert s.eval("#KRONE.coverCalls") == 0 and s.eval("KRONE.spec_cover.state") == 0
assert s.eval("GRAIN.spec_cover.state") == 1

# --- the lights of a waypoint action stay until AutoDrive stops
spec = read("scripts", "Specialization.lua")
lights = spec[spec.index("if self.ad.actionLightsOverride ~= nil then"):]
lights = lights[:lights.index("        end\n", lights.index("updateAutomaticLights")) + 12]
# ACT-022 the automatic day and night lights are not used while an action's lights are set
assert re.search(r"if self\.ad\.actionLightsOverride ~= nil then\s+if self\.setLightsTypesMask ~= nil then\s+self:setLightsTypesMask\(self\.ad\.actionLightsOverride\)\s+end\s+elseif self\.updateAutomaticLights ~= nil then", lights), lights
# ACT-022 the action sets it, stopping AutoDrive clears it
assert "vehicle.ad.actionLightsOverride = mask" in read("scripts", "Manager", "WaypointActions.lua")
stop = function(spec, "function AutoDrive:stopAutoDrive()")
assert "self.ad.actionLightsOverride = nil" in stop

# --- best price: cleared when AutoDrive stops, only when the targets do not rotate
# PRICE-024 stopping AutoDrive clears the best price state
assert "ADBestPrice.reset(self)" in stop
bp = read("scripts", "Manager", "BestPrice.lua")
s.execute("ADBestPrice = {}; " + function(bp, "function ADBestPrice.reset(vehicle)"))
s.execute("V = {ad = {bestPriceActive = true, bestPriceProducts = {[1] = true}, bestPriceFillBefore = 900}}; ADBestPrice.reset(V)")
# PRICE-024 nothing of the last run is left
assert s.eval("V.ad.bestPriceActive") is None and s.eval("V.ad.bestPriceProducts") is None and s.eval("V.ad.bestPriceFillBefore") is None
may = function(bp, "function ADBestPrice.mayUnload(vehicle, trailer)")
# PRICE-024 a stale list from another mode does not hold back unloading: only pickup and deliver and deliver to use it
assert "if mode ~= AutoDrive.MODE_PICKUPANDDELIVER and mode ~= AutoDrive.MODE_DELIVERTO then" in may
pd = read("scripts", "Modes", "PickupAndDeliverMode.lua")
deliver = pd[pd.index("local setDeliverTarget = function()"):]
deliver = deliver[:deliver.index("\n    end\n")]
rotate, plain = deliver.split("\n        else\n", 1)
# PRICE-013 in pickup and deliver best price is only used while the unload targets do not rotate
assert "ADBestPrice.apply" not in rotate and "ADBestPrice.apply(self.vehicle, false)" in plain
assert "RT_ONLYDELIVER" in rotate
# PRICE-013 unload mode plans with the first target
assert "ADBestPrice.apply(self.vehicle, true)" in read("scripts", "Modes", "UnloadAtMode.lua")
# PRICE-020 pickup and deliver drives on to the next stop when best price wants one
assert "or ADBestPrice.wantsNextStop(self.vehicle, fillLevel)) then" in pd

# --- the work schedule's last round
# SCHED-011 pickup and deliver does not start another round once the stop hour asked it to finish
assert re.search(r"if \(self\.vehicle\.ad\.stateModule:getLoopCounter\(\) == 0 or self\.vehicle\.ad\.stateModule:getLoopsDone\(\) < "
                 r"self\.vehicle\.ad\.stateModule:getLoopCounter\(\)\) and not ADWorkSchedule\.isStopRequested\(self\.vehicle\) then", pd)

# --- a mode started without its targets says so (on the server)
for mode in ("DriveToMode.lua", "LoadMode.lua", "PickupAndDeliverMode.lua", "UnloadAtMode.lua"):
    src = read("scripts", "Modes", mode)
    body = src[src.index(":start(user)"):]
    body = body[:body.index("\nend\n")]
    # DIAG-014 the mode calls the message on the server before returning without targets
    assert re.search(r"if g_server ~= nil then\s+ADDiag\.noTarget\(self\.vehicle\)\s+end\s+return", body), mode

# --- opening the unload products and load products dialogs
im = read("scripts", "Manager", "InputManager.lua")
hb = read("scripts", "Hud", "HudButton.lua")
uf = read("scripts", "Gui", "UnloadFilterGUI.lua")
s.execute("""
    ADInputManager = {}; ADHudButton = {}
    OPENED = {}
    AutoDrive.onOpenUnloadFilter = function(vehicle, marker, isLoad) table.insert(OPENED, {vehicle = vehicle, marker = marker, isLoad = isLoad}) end
    AutoDrive.onOpenSendTo = function(vehicle) table.insert(OPENED, {sendTo = vehicle}) end
    EDITOR = false
    AutoDrive.isEditorModeEnabled = function() return EDITOR end
    MARKERS = {[7] = {name = "Mill"}, [8] = {name = "debug", isADDebug = true}}
    ADGraphManager = {getMapMarkerByWayPointId = function(self, id) return MARKERS[id] end, getWayPointById = function(self, id) return {x = 0, z = 0} end}
    AutoDrive.MODE_PICKUPANDDELIVER, AutoDrive.MODE_UNLOAD, AutoDrive.MODE_LOAD, AutoDrive.MODE_DRIVETO = 3, 4, 5, 1
    MODE = 3
    TRUCK = {ad = {stateModule = {getMode = function() return MODE end}}}
""")
s.execute(function(im, "function ADInputManager:input_unloadProducts(vehicle)") + function(im, "function ADInputManager:input_loadProducts(vehicle)")
          + function(hb, "function ADHudButton.opensUnloadProducts(button, vehicle)") + function(hb, "function ADHudButton.opensLoadProducts(button, vehicle)"))
s.execute("ADInputManager:input_unloadProducts(TRUCK); ADInputManager:input_loadProducts(TRUCK)")
# UNL-021 the key in the vehicle opens the vehicle's unload list; the load key the load list
assert s.eval("OPENED[1].vehicle == TRUCK and OPENED[1].marker == nil and not OPENED[1].isLoad")
assert s.eval("OPENED[2].isLoad") is True
s.execute("EDITOR = true; TRUCK.ad.hoveredNodeId = 7; OPENED = {}; ADInputManager:input_unloadProducts(TRUCK)")
# UNL-021 in the editor on a waypoint with a target: the target's list
assert s.eval("OPENED[1].marker.name") == "Mill"
s.execute("TRUCK.ad.hoveredNodeId = 8; OPENED = {}; ADInputManager:input_unloadProducts(TRUCK)")
# UNL-021 a debug target is no target for it: the vehicle's list
assert s.eval("OPENED[1].marker") is None
s.execute("BTN = {primaryAction = 'input_toggleAutomaticUnloadTarget'}; AutoDrive.automaticUnloadTarget = false")
# UNL-021 the HUD button left of the unload target list (pickup and deliver, unload), while automatic unload target is off
assert s.eval("ADHudButton.opensUnloadProducts(BTN, TRUCK)")
s.execute("MODE = 4")
assert s.eval("ADHudButton.opensUnloadProducts(BTN, TRUCK)")
s.execute("MODE = 1")
assert not s.eval("ADHudButton.opensUnloadProducts(BTN, TRUCK)")
s.execute("MODE = 3; AutoDrive.automaticUnloadTarget = true")
assert not s.eval("ADHudButton.opensUnloadProducts(BTN, TRUCK)")
s.execute("BTN2 = {primaryAction = 'input_toggleAutomaticPickupTarget'}; AutoDrive.automaticPickupTarget = false; MODE = 5")
# LOAD-004 the load list from the HUD's pickup target button (pickup and deliver, load), while automatic pickup is off
assert s.eval("ADHudButton.opensLoadProducts(BTN2, TRUCK)")
s.execute("ADVehicleMenuGui = {}\n" + function(uf, "function ADVehicleMenuGui:choose(index)"))
s.execute("""
    MENU = setmetatable({vehicle = TRUCK, onClickBack = function() end}, {__index = ADVehicleMenuGui})
    OPENED = {}; MENU:choose(1); MENU:choose(2); MENU:choose(3)
""")
# UNL-021 the fleet overview's vehicle menu: send to, load products, unload products
assert s.eval("OPENED[1].sendTo == TRUCK") and s.eval("OPENED[2].isLoad") is True and s.eval("OPENED[3].isLoad") is None
s.execute(read("scripts", "Manager", "UnloadFilter.lua"))
s.execute("""
    MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end}
    ADBestPrice = {getStationPosition = function(st) return st.x, st.z end}
    g_currentMission = {storageSystem = {getUnloadingStations = function() return {
        {x = 40, z = 0, supportedFillTypes = {[1] = true, [2] = false}}, {x = 100, z = 0, supportedFillTypes = {[3] = true}}} end}}
    CH = ADUnloadFilter.getTargetChoices({id = 7})
""")
# UNL-021 the target's list offers what the unloading points within 60 m take
assert s.eval("CH[1]") == 0 and s.eval("CH[2]") is None and s.eval("CH[3]") is None

print("OK: curtains (every trailer, sent to all, closed after leaving for 20 s, back sections only), action lights kept, "
      "best price reset and rotation, last round of the schedule, no-target message in the modes")
