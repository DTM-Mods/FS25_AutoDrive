"""Universal Autoload pickup: stale vehicle.ad.hasAL, waiting for curtains (with 3.5s fallback),
5-second Shift-R retrigger when pallets aren't moving (even if spec.isLoading is stuck true or empty belts
are fastened), resetting the 5s timer while pallets move, and continuing once full."""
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
    LOGS = {}
    Logging = {
        info = function(f, ...) table.insert(LOGS, string.format(f, ...)) end,
        error = function() end,
        devError = function() end,
    }
    Drivable = {CRUISECONTROL_STATE_OFF = 0}
    ADStateModule = {HELPER_CP = 1}
    AutoDrive.modesToStartFromCP = {}

    SETTINGS = {unloadFillLevel = 1.0, ALUnloadWaitTime = 0, rotateTargets = 0, useFolders = false}
    function AutoDrive.getSetting(name, vehicle) return SETTINGS[name] end
    function AutoDrive.setTrailerCoverOpen() end
    function AutoDrive.resetFoldState() end

    -- minimal curtain helpers matching AutoDriveUtilFuncs.lua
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

s.execute(read("scripts", "ExternalInterface.lua"))
s.execute(read("scripts", "Tasks", "LoadAtDestinationTask.lua"))

s.execute("""
    function makeScenario(opts)
        opts = opts or {}
        CLOSED_CURTAINS = 0
        LOGS = {}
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
            spec_tensionBelts = {
                areAllBeltsFastened = opts.beltsFastened == true,
            },
            spec_universalAutoload = {
                isAutoloadAvailable = true,
                autoloadDisabled = false,
                isLoading = opts.initialIsLoading == true,
                loadedObjects = {},
            },
            startCalls = 0,
            stopCalls = 0,
            beltCalls = {},
            materialCalls = {},
            fillLevel = 0,
            fillCapacity = 33,
            availableCount = opts.availableCount or 33,
        }
        function trailer:getAnimationDuration() return 3000 end
        function trailer:getAnimationTime(name)
            if string.find(string.lower(name), "front", 1, true) then
                return 0 -- front curtain stays closed, must not block
            end
            return self.animTime
        end
        function trailer:getIsAnimationPlaying() return self.animPlaying end
        function trailer:playAnimation(name) self.animPlaying = true end
        function trailer:setAllTensionBeltsActive(active)
            table.insert(self.beltCalls, active)
            self.spec_tensionBelts.areAllBeltsFastened = active
        end
        function trailer:ualGetFillUnitFillLevel() return self.fillLevel end
        function trailer:ualSetMaterialTypeIndex(id) table.insert(self.materialCalls, id) end
        function trailer:ualStartLoad()
            self.startCalls = self.startCalls + 1
            if opts.onStartLoad then opts.onStartLoad(self) end
        end
        function trailer:ualStopLoad()
            self.stopCalls = self.stopCalls + 1
            self.spec_universalAutoload.isLoading = false
        end
        function trailer:ualGetTotalAvailableCount() return self.availableCount end

        local selectedFillTypes = opts.selectedFillTypes or {AutoDrive.UAL_FILLTYPE_ALL}
        local fillIdx = 1
        local finished = false

        local vehicle = {
            lastSpeedReal = 0,
            ad = {
                hasAL = opts.vehicleHasAL == true, -- false by default to cover stale flag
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
                    getName = function() return "Actros L 1863" end,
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

# 1. Stale vehicle.ad.hasAL == false + curtains open -> starts once open, finishes immediately when full
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = false,
        curtainTime = 0.2,
        onStartLoad = function(t)
            t.fillLevel = 33
        end,
    })
    task:update(500)
    assert(vehicle.ad.hasAL == true, "vehicle.ad.hasAL should sync from trailerModule")
    assert(trailer.startCalls == 0, "waits briefly while curtain is opening")
    assert(not isFinished(), "not finished yet")

    trailer.animTime = 1.0
    trailer.animPlaying = false
    task:update(500)
    assert(trailer.startCalls == 1, "ualStartLoad fires as soon as curtain opens")
    assert(isFinished(), "finishes immediately once full")
    assert(CLOSED_CURTAINS == 1, "closes curtains when finished")
""")

# 2. Curtain anim NEVER reports >= 0.99 -> AL_CURTAIN_WAIT_TIME (3.5s) fallback still triggers UAL
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        curtainTime = 0.5, -- stuck halfway forever
        onStartLoad = function(t)
            t.fillLevel = 33
        end,
    })
    task:update(2000)
    assert(trailer.startCalls == 0, "still waiting inside 3.5s curtain window")
    task:update(1600)
    assert(trailer.startCalls == 1, "fallback starts UAL after 3.5s even if curtain anim never hit 0.99")
    assert(isFinished(), "finishes once loaded")
""")

# 3. Every 5 seconds with no pallet movement -> Shift-R retrigger pulses repeatedly until full
s.execute("""
    local attempts = 0
    local task, vehicle, trailer, isFinished = makeScenario({
        vehicleHasAL = true,
        curtainTime = 1.0,
        onStartLoad = function(t)
            attempts = attempts + 1
            if attempts == 3 then
                t.fillLevel = 33
            end
        end,
    })
    task:update(100) -- initial activation (attempt 1)
    assert(trailer.startCalls == 1 and trailer.fillLevel == 0, "attempt 1 loaded 0")

    task:update(4000) -- not yet 5s
    assert(trailer.startCalls == 1, "must wait full 5s before retrigger")

    task:update(1000) -- 5s reached -> attempt 2
    assert(trailer.startCalls == 2 and trailer.fillLevel == 0, "attempt 2 at 5s")
    assert(not isFinished(), "still empty")

    task:update(5000) -- 10s reached -> attempt 3 loads 33
    assert(trailer.startCalls == 3 and trailer.fillLevel == 33, "attempt 3 at 10s fills trailer")
    task:update(100) -- next update detects full -> finishes
    assert(isFinished(), "finishes once full after retrigger")
""")

# 4. Stuck spec.isLoading == true + fastened empty belts -> 5s watchdog stops+restarts UAL and unfastens empty belts
s.execute("""
    local attempts = 0
    local task, vehicle, trailer, isFinished = makeScenario({
        curtainTime = 1.0,
        initialIsLoading = true,
        beltsFastened = true,
        onStartLoad = function(t)
            attempts = attempts + 1
            t.spec_universalAutoload.isLoading = true
            t.fillLevel = 33
        end,
    })
    -- Initial call sees spec.isLoading == true and doesn't interrupt yet
    task:update(100)
    assert(trailer.startCalls == 0 and trailer.stopCalls == 0, "initial start respects existing isLoading")

    -- 5s passes with zero pallets moving -> Shift-R reset: ualStopLoad + cycle empty belts (false, true, false) + ualStartLoad
    task:update(5000)
    assert(trailer.stopCalls == 1, "must call ualStopLoad when stuck isLoading=true for 5s")
    assert(#trailer.beltCalls == 3 and trailer.beltCalls[1] == false and trailer.beltCalls[2] == true and trailer.beltCalls[3] == false,
        "must cycle fastened empty belts false -> true -> false")
    assert(trailer.spec_tensionBelts.areAllBeltsFastened == false, "belts stay unfastened after cycling")
    assert(trailer.startCalls == 1 and trailer.fillLevel == 33, "must call ualStartLoad after stop")

    task:update(100)
    assert(isFinished(), "finishes once pallets loaded")

    -- Partially loaded trailer (fillLevel > 0) must NOT cycle belts on retrigger
    local partial = 0
    local taskP, _, trailerP, isFinishedP = makeScenario({
        curtainTime = 1.0,
        beltsFastened = true,
        onStartLoad = function(t)
            partial = partial + 1
            if partial == 1 then
                t.fillLevel = 10
            else
                t.fillLevel = 33
            end
        end,
    })
    taskP:update(100) -- fillLevel 0 -> 10: initial call WAS empty so cycled straps once (false, true, false)
    assert(#trailerP.beltCalls == 3, "initial empty activation cycled straps")
    taskP:update(5000) -- now fillLevel == 10 (not empty) -> 5s retrigger must NOT cycle straps!
    assert(#trailerP.beltCalls == 3, "partially loaded trailer must not cycle straps")
    taskP:update(100)
    assert(isFinishedP(), "finishes once 33/33 reached")
""")

# 5. Pallets actively streaming (fillLevel grows every 3s) -> 5s stall timer resets, no interruption
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        curtainTime = 1.0,
        onStartLoad = function(t)
            t.spec_universalAutoload.isLoading = true
        end,
    })
    task:update(100)
    assert(trailer.startCalls == 1, "started")

    trailer.fillLevel = 10
    task:update(3000) -- reset 5s timer
    trailer.fillLevel = 20
    task:update(3000) -- reset 5s timer again (total 6s since start, only 0s since move)
    assert(trailer.stopCalls == 0 and trailer.startCalls == 1, "never interrupts while pallets are moving")

    trailer.fillLevel = 33
    task:update(100)
    assert(isFinished(), "finishes when 33/33 reached")
""")

# 6. Multi-fill-type cycles on 5s retrigger & unloadFillLevel == 0 waits one retrigger then finishes
s.execute("""
    local task, vehicle, trailer, isFinished = makeScenario({
        curtainTime = 1.0,
        selectedFillTypes = {10, 20},
        availableCount = 5,
    })
    task:update(100)
    assert(trailer.startCalls == 1 and trailer.materialCalls[1] == 10, "starts with first fill type")
    task:update(5000)
    assert(trailer.startCalls == 2 and trailer.materialCalls[2] == 20, "cycles and retriggers second fill type at 5s")

    local task0, _, trailer0, isFinished0 = makeScenario({
        curtainTime = 1.0,
        unloadFillLevel = 0,
    })
    task0:update(100)
    assert(trailer0.startCalls == 1 and not isFinished0(), "starts UAL")
    task0:update(5000)
    assert(trailer0.startCalls == 2 and not isFinished0(), "gives one Shift-R retry at 5s before finishing empty")
    task0:update(5000)
    assert(isFinished0(), "unloadFillLevel==0 continues after retry if still not loading")
""")

# 7. Trailer with loadside=="none" gets switched to "both", while "left" stays untouched
s.execute("""
    local taskN, _, trailerN, isFinishedN = makeScenario({
        curtainTime = 1.0,
        onStartLoad = function(t)
            if t.spec_universalAutoload.currentState.loadside ~= "none" then
                t.fillLevel = 33
            end
        end,
    })
    trailerN.spec_universalAutoload.currentState = {loadside = "none"}
    function trailerN:ualSetLoadside(side) self.spec_universalAutoload.currentState.loadside = side end
    taskN:update(100)
    assert(trailerN.spec_universalAutoload.currentState.loadside == "both", "loadside=none must switch to both")
    assert(isFinishedN(), "loads once loadside is no longer none")

    local taskL, _, trailerL = makeScenario({curtainTime = 1.0})
    trailerL.spec_universalAutoload.currentState = {loadside = "left"}
    function trailerL:ualSetLoadside(side) self.spec_universalAutoload.currentState.loadside = side end
    taskL:update(100)
    assert(trailerL.spec_universalAutoload.currentState.loadside == "left", "explicit loadside=left stays untouched")
""")

print("ALL AL LOAD TESTS PASSED")
