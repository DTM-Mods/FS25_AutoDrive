"""Universal Autoload pickup: stale vehicle.ad.hasAL, waiting for curtains to finish opening,
retrying ualStartLoad when not yet full, not interrupting active isLoading, and continuing once loaded."""
import os
from lupa.lua51 import LuaRuntime

MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(*parts):
    return open(os.path.join(MOD, *parts), encoding="utf-8").read().replace("\r\n", "\n")


s = LuaRuntime(unpack_returned_tuples=True)
s.execute("""
    FillType = {UNKNOWN = 0}
    AutoDrive = {
        DC_VEHICLEINFO = 1,
        DC_EXTERNALINTERFACEINFO = 2,
        MODE_PICKUPANDDELIVER = 2,
        RT_ONLYPICKUP = 1,
        RT_PICKUPANDDELIVER = 3,
        UAL_FILLTYPE_ALL = 1,
    }
    function AutoDrive.debugPrint() end
    function ADInheritsFrom(base)
        local cls = {}
        cls.__index = cls
        function cls:create()
            return setmetatable({}, cls)
        end
        return cls
    end
    AbstractTask = {}

    AutoDriveTON = {}
    AutoDriveTON.__index = AutoDriveTON
    function AutoDriveTON:new()
        return setmetatable({elapsed = 0, isDone = false}, AutoDriveTON)
    end
    function AutoDriveTON:timer(signal, duration, dt)
        if not signal then
            self.elapsed = 0
            self.isDone = false
            return false
        end
        self.elapsed = self.elapsed + (dt or 0)
        if self.elapsed >= (duration or 0) then
            self.isDone = true
        end
        return self.isDone
    end
    function AutoDriveTON:done()
        return self.isDone
    end

    ADGraphManager = {getDistanceFromNetwork = function() return 0 end}
    ADUnloadFilter = {getLoadMaterial = function(object, vehicle, fillType) return fillType end}
    Logging = {error = function() end, devError = function() end}
    Drivable = {CRUISECONTROL_STATE_OFF = 0}
    ADStateModule = {HELPER_CP = 1}
    AutoDrive.modesToStartFromCP = {}

    SETTINGS = {unloadFillLevel = 1.0, ALUnloadWaitTime = 0, rotateTargets = 0, useFolders = false}
    function AutoDrive.getSetting(name, vehicle) return SETTINGS[name] end
    function AutoDrive.setTrailerCoverOpen() end
    function AutoDrive.resetFoldState() end

    -- minimal curtain helpers from AutoDriveUtilFuncs.lua
    local function forEachCurtain(vehicle, fn)
        local spec = vehicle.spec_trailer
        if spec == nil or spec.tipSides == nil or vehicle.playAnimation == nil or vehicle.getIsAnimationPlaying == nil then
            return
        end
        local seen = {}
        local curtains = {}
        local hasBack = false
        for _, tipSide in pairs(spec.tipSides) do
            if tipSide and tipSide.manualTipToggle and tipSide.animation and tipSide.animation.name then
                local name = tipSide.animation.name
                if not seen[name] and tipSide.animation.closeSpeedScale ~= 0 and vehicle.getAnimationDuration and vehicle:getAnimationDuration(name) > 1 then
                    seen[name] = true
                    table.insert(curtains, {name = name, anim = tipSide.animation})
                    if string.find(string.lower(name), "back", 1, true) then
                        hasBack = true
                    end
                end
            end
        end
        for _, c in ipairs(curtains) do
            if not hasBack or string.find(string.lower(c.name), "back", 1, true) then
                fn(c.name, c.anim)
            end
        end
    end
    AutoDrive.curtainWatch = {}
    AutoDrive.CURTAIN_WATCH_TIME = 20000
    function AutoDrive.openCurtain(vehicle)
        forEachCurtain(vehicle, function(name, anim)
            if vehicle:getAnimationTime(name) < 0.99 and not vehicle:getIsAnimationPlaying(name) then
                vehicle:playAnimation(name, anim.speedScale, vehicle:getAnimationTime(name), false)
            end
        end)
    end
    function AutoDrive.openAllCurtains(trailers, onlyUAL)
        for _, trailer in ipairs(trailers or {}) do
            if (not onlyUAL) or (onlyUAL and AutoDrive:hasAL(trailer)) then
                AutoDrive.openCurtain(trailer)
            end
        end
    end
    function AutoDrive.closeAllCurtains(trailers, onlyUAL)
        CLOSED_CURTAINS = CLOSED_CURTAINS + 1
    end
    function AutoDrive.isCurtainOpen(vehicle)
        local ret = true
        forEachCurtain(vehicle, function(name, anim)
            ret = ret and vehicle:getAnimationTime(name) >= 0.99
        end)
        return ret
    end
    function AutoDrive.getAllCurtainsOpen(trailers, onlyUAL)
        local ret = true
        if trailers and #trailers > 0 then
            for _, trailer in ipairs(trailers) do
                if (not onlyUAL) or (onlyUAL and AutoDrive:hasAL(trailer)) then
                    ret = ret and AutoDrive.isCurtainOpen(trailer)
                end
            end
        end
        return ret
    end
""")

# Load ExternalInterface.lua and LoadAtDestinationTask.lua directly from the mod
s.execute(read("scripts", "ExternalInterface.lua"))
s.execute(read("scripts", "Tasks", "LoadAtDestinationTask.lua"))

s.execute("""
    function makeScenario(opts)
        opts = opts or {}
        CLOSED_CURTAINS = 0
        SETTINGS.unloadFillLevel = opts.unloadFillLevel ~= nil and opts.unloadFillLevel or 1.0

        local trailer = {
            animTime = opts.curtainTime ~= nil and opts.curtainTime or 0,
            animPlaying = false,
            spec_trailer = {
                tipSides = {
                    {manualTipToggle = true, animation = {name = "coverAnimationLeftBack", speedScale = 1, closeSpeedScale = -1}},
                    {manualTipToggle = true, animation = {name = "coverAnimationLeftFront", speedScale = 1, closeSpeedScale = -1}},
                }
            },
            spec_universalAutoload = {
                isAutoloadAvailable = true,
                autoloadDisabled = false,
                isLoading = false,
            },
            startCalls = 0,
            stopCalls = 0,
            materialCalls = {},
            fillLevel = 0,
            fillCapacity = 33,
            availableCount = opts.availableCount or 33,
        }
        function trailer:getAnimationDuration() return 3000 end
        function trailer:getAnimationTime(name)
            if string.find(string.lower(name), "front", 1, true) then
                return 0 -- front curtain stays closed, must not block!
            end
            return self.animTime
        end
        function trailer:getIsAnimationPlaying() return self.animPlaying end
        function trailer:playAnimation(name) self.animPlaying = true end
        function trailer:ualSetMaterialTypeIndex(id) table.insert(self.materialCalls, id) end
        function trailer:ualStartLoad()
            self.startCalls = self.startCalls + 1
            if opts.onStartLoad then opts.onStartLoad(self) end
        end
        function trailer:ualStopLoad() self.stopCalls = self.stopCalls + 1 end
        function trailer:ualGetTotalAvailableCount() return self.availableCount end

        local selectedFillTypes = opts.selectedFillTypes or {AutoDrive.UAL_FILLTYPE_ALL}
        local fillIdx = 1
        local finished = false

        local vehicle = {
            lastSpeedReal = 0,
            ad = {
                hasAL = opts.vehicleHasAL == true, -- intentionally false by default to test stale flag
                drivePathModule = {
                    setPathTo = function() end,
                    isTargetReached = function() return true end,
                    getIsReversing = function() return false end,
                    update = function() end,
                },
                specialDrivingModule = {
                    stopVehicle = function() end,
                    update = function() end,
                    releaseVehicle = function() end,
                },
                trailerModule = {
                    reset = function() end,
                    getHasAL = function() return true end,
                    isActiveAtTrigger = function() return false end,
                    update = function() end,
                    stopLoading = function() end,
                },
                stateModule = {
                    getCanRestartHelper = function() return false end,
                    getMode = function() return AutoDrive.MODE_PICKUPANDDELIVER end,
                    getFillType = function() return selectedFillTypes[fillIdx] end,
                    getSelectedFillTypes = function() return selectedFillTypes end,
                    nextSelectedFillType = function()
                        fillIdx = (fillIdx % #selectedFillTypes) + 1
                    end,
                },
                taskModule = {
                    setCurrentTaskFinished = function() finished = true end,
                },
            },
        }
        function trailer:getRootVehicle() return vehicle end
        function vehicle:getRootVehicle() return vehicle end

        AutoDrive.getAllUnits = function() return {vehicle, trailer}, 2 end
        AutoDrive.getAllFillLevels = function()
            local free = math.max(0, trailer.fillCapacity - trailer.fillLevel)
            local filledToUnload = trailer.fillLevel > 0 and free == 0
            return trailer.fillLevel, trailer.fillCapacity, filledToUnload, free
        end

        local task = LoadAtDestinationTask:new(vehicle, 1)
        task:setUp()
        return task, vehicle, trailer, function() return finished end
    end
""")

# 1. Stale vehicle.ad.hasAL == false + curtains still opening -> waits for curtains, then loads and finishes
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = false,
        curtainTime = 0.2,
        onStartLoad = function(t)
            t.fillLevel = 33
        end,
    })
    -- Curtain still opening: must NOT call ualStartLoad yet
    task:update(500)
    assert(vehicle.ad.hasAL == true, "vehicle.ad.hasAL should sync from trailerModule")
    assert(trailer.startCalls == 0, "must wait for curtain to finish opening before ualStartLoad")
    assert(not isFinished(), "must not finish before loading")

    -- Curtain finishes opening (front curtain still 0, back curtain 1.0)
    trailer.animTime = 1.0
    trailer.animPlaying = false
    task:update(500)
    assert(trailer.startCalls == 1, "ualStartLoad should fire once curtain is open")
    assert(trailer.materialCalls[1] == AutoDrive.UAL_FILLTYPE_ALL, "material should be ALL")

    -- After LOAD_RETRY_TIME, filledToUnload is true -> finishes and closes curtains
    task:update(3000)
    assert(isFinished(), "should finish and continue once trailer is full")
    assert(CLOSED_CURTAINS == 1, "should close curtains when finished")
""")

# 2. First ualStartLoad loads nothing -> retries on LOAD_RETRY_TIME and loads on 2nd attempt
s.execute("""
    local attempts = 0
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = true,
        curtainTime = 1.0,
        onStartLoad = function(t)
            attempts = attempts + 1
            if attempts >= 2 then
                t.fillLevel = 33
            end
        end,
    })
    task:update(100)
    assert(trailer.startCalls == 1 and trailer.fillLevel == 0, "first attempt loaded 0")
    assert(not isFinished(), "must not finish while empty")

    -- 3s later: retries ualStartLoad!
    task:update(3000)
    assert(trailer.startCalls == 2 and trailer.fillLevel == 33, "should retry ualStartLoad and load pallets")
    assert(not isFinished(), "will finish on next check after loading")

    -- 3s later: full -> finishes!
    task:update(3000)
    assert(isFinished(), "should finish after retry fills trailer")
""")

# 3. Does NOT interrupt active UAL loading (spec.isLoading == true)
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = true,
        curtainTime = 1.0,
        onStartLoad = function(t)
            t.spec_universalAutoload.isLoading = true
        end,
    })
    task:update(100)
    assert(trailer.startCalls == 1, "initial start")
    task:update(3000)
    assert(trailer.startCalls == 1, "must not re-call ualStartLoad while spec.isLoading is true")
    assert(not isFinished(), "must not finish while loading")
""")

# 4. unloadFillLevel == 0: waits for curtains & UAL loading to settle, then finishes
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = false,
        curtainTime = 0.0,
        unloadFillLevel = 0,
        onStartLoad = function(t)
            t.spec_universalAutoload.isLoading = true
            t.fillLevel = 12
        end,
    })
    -- Even after 3s with curtains still opening, must NOT finish early
    task:update(3500)
    assert(not isFinished(), "must not finish early before curtains open and UAL runs")
    assert(trailer.startCalls == 0, "still waiting for curtains")

    -- Curtains open -> UAL starts loading
    trailer.animTime = 1.0
    task:update(100)
    assert(trailer.startCalls == 1, "UAL started")

    -- While UAL is still loading, must NOT finish (lastFillLevel updates 0 -> 12)
    task:update(3000)
    assert(not isFinished(), "must not finish while UAL is actively loading")

    -- UAL finishes loading with fillLevel already settled at 12 -> finishes immediately
    trailer.spec_universalAutoload.isLoading = false
    task:update(3000)
    assert(isFinished(), "should continue with partial load when unloadFillLevel == 0")
""")

# 5. Multi-fill-type: calls activateALTrailers again when switching to nextSelectedFillType
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = true,
        curtainTime = 1.0,
        selectedFillTypes = {10, 20},
        availableCount = 5,
    })
    task:update(100)
    assert(trailer.startCalls == 1 and trailer.materialCalls[1] == 10, "starts with first fill type")
    task:update(3000)
    assert(trailer.startCalls == 2 and trailer.materialCalls[2] == 20, "re-activates UAL for second fill type")
""")

print("ALL AL LOAD TESTS PASSED")
