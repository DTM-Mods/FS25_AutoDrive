LoadAtDestinationTask = ADInheritsFrom(AbstractTask)

LoadAtDestinationTask.STATE_PATHPLANNING = 1
LoadAtDestinationTask.STATE_DRIVING = 2

LoadAtDestinationTask.LOAD_RETRY_TIME = 3000
LoadAtDestinationTask.AL_RETRIGGER_TIME = 5000
LoadAtDestinationTask.AL_CURTAIN_WAIT_TIME = 3500

function LoadAtDestinationTask:new(vehicle, destinationID)
    local o = LoadAtDestinationTask:create()
    o.vehicle = vehicle
    o.destinationID = destinationID
    o.trailers = nil
    o.waitForALLoadTimer = AutoDriveTON:new()
    o.curtainWaitTimer = AutoDriveTON:new()
    o.alIdleTimer = AutoDriveTON:new()
    o.activatedUALLoading = false
    o.alRetriggerCount = 0
    o.isReverseTriggerReached = false
    return o
end

function LoadAtDestinationTask:setUp()
    if self.vehicle.spec_locomotive and self.vehicle.ad and self.vehicle.ad.trainModule then
        self.state = LoadAtDestinationTask.STATE_DRIVING
        self.vehicle.ad.trainModule:setPathTo(self.destinationID)
    elseif ADGraphManager:getDistanceFromNetwork(self.vehicle) > 30 then
        self.state = LoadAtDestinationTask.STATE_PATHPLANNING
        self.vehicle.ad.pathFinderModule:reset()
        self.vehicle.ad.pathFinderModule:startPathPlanningToNetwork(self.destinationID)
    else
        self.state = LoadAtDestinationTask.STATE_DRIVING
        self.vehicle.ad.drivePathModule:setPathTo(self.destinationID)
    end
    if self.loadRetryTimer == nil then
        self.loadRetryTimer = AutoDriveTON:new()
    else
        self.loadRetryTimer:timer(false)      -- clear timer
    end
    if self.curtainWaitTimer == nil then
        self.curtainWaitTimer = AutoDriveTON:new()
    else
        self.curtainWaitTimer:timer(false)
    end
    if self.alIdleTimer == nil then
        self.alIdleTimer = AutoDriveTON:new()
    else
        self.alIdleTimer:timer(false)
    end
    self.trailers, _ = AutoDrive.getAllUnits(self.vehicle)
    self.vehicle.ad.trailerModule:reset()
    self.activatedUALLoading = false
    self.alRetriggerCount = 0
    self.fillLevel = 0
    self.fillFreeCapacity = 0
    self.lastFillLevel = 0
    self.filledToUnload = false
    self.retryTime = LoadAtDestinationTask.LOAD_RETRY_TIME
    self.isReverseTriggerReached = false
    AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:setUp end self.state %s", tostring(self.state))
end

function LoadAtDestinationTask:update(dt)
    if self.state == LoadAtDestinationTask.STATE_PATHPLANNING then
        if self.vehicle.ad.pathFinderModule:hasFinished() then
            self.wayPoints = self.vehicle.ad.pathFinderModule:getPath()
            if self.wayPoints == nil or #self.wayPoints == 0 then
                Logging.error("[AutoDrive] Could not calculate path - shutting down")
                self.vehicle.ad.taskModule:abortAllTasks()
                self.vehicle:stopAutoDrive()
                -- Overdrive: what failed, where to, what to check
                ADDiag.pathFailed(self.vehicle, self.destinationID)
            else
                self.vehicle.ad.drivePathModule:setWayPoints(self.wayPoints)
                --self.vehicle.ad.drivePathModule:appendPathTo(self.wayPoints[#self.wayPoints], self.destinationID)
                self.state = LoadAtDestinationTask.STATE_DRIVING
            end
        else
            self.vehicle.ad.pathFinderModule:update(dt)
            self.vehicle.ad.specialDrivingModule:stopVehicle()
            self.vehicle.ad.specialDrivingModule:update(dt)
        end
    else
        -- STATE_DRIVING
        AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update self.state %s", tostring(self.state))
        if self.vehicle.ad.drivePathModule:isTargetReached() then
            --Check if we have actually loaded / tried to load
            AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update isTargetReached")
            AutoDrive.setTrailerCoverOpen(self.vehicle, self.trailers, true)
            -- PropaineX edit (od.70): open the curtains at the pickup point. closeAllCurtains closes every curtain
            -- trailer after loading, but the open in TrailerModule only covered trailers with autoload active, so
            -- the rest arrived shut and stayed shut.
            AutoDrive.openAllCurtains(self.trailers, false)

            if (self.vehicle.ad.stateModule:getCanRestartHelper() and self.vehicle.ad.stateModule:getMode() == AutoDrive.MODE_PICKUPANDDELIVER) then
                AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update stopAutoDrive")
                -- pass over to CP
                self.vehicle:stopAutoDrive()
            else
                self.vehicle.ad.specialDrivingModule:stopVehicle()
                self.vehicle.ad.specialDrivingModule:update(dt)
                -- local waitForALUnloadTime = AutoDrive.getSetting("ALUnloadWaitTime", self.vehicle)

                local hasAL = self.vehicle.ad.hasAL or self.vehicle.ad.trailerModule:getHasAL()
                local curtainsReady = false
                if hasAL then
                    self.vehicle.ad.hasAL = true
                    -- UAL special handling - loading only possible if vehicle not moving -> self.lastSpeedReal < 0.0005
                    -- Wait briefly for curtains to open, but never block forever if a curtain anim does not report 100%
                    curtainsReady = AutoDrive.getAllCurtainsOpen(self.trailers, true)
                    local curtainWaitDone = self.curtainWaitTimer:timer(self.vehicle.lastSpeedReal < 0.0005, LoadAtDestinationTask.AL_CURTAIN_WAIT_TIME, dt)
                    if not self.activatedUALLoading then
                        if self.vehicle.lastSpeedReal < 0.0005 and (curtainsReady or curtainWaitDone) then
                            -- start loading
                            self.activatedUALLoading = true
                            self.ualIterations = 0
                            self.alRetriggerCount = 0
                            self.fillLevel, _, _, _ = AutoDrive.getAllFillLevels(self.trailers)
                            self.lastFillLevel = self.fillLevel
                            self.numberOfSelectedFillTypes = #self.vehicle.ad.stateModule:getSelectedFillTypes()
                            self.alIdleTimer:timer(false)
                            AutoDrive.activateALTrailers(self.vehicle, self.trailers)
                            if AutoDrive.logALPickup ~= nil then
                                AutoDrive.logALPickup(self.vehicle, self.trailers, "start", curtainsReady)
                            end
                        end
                        self.retryTime = LoadAtDestinationTask.LOAD_RETRY_TIME
                    end
                else
                    if ((AutoDrive.getSetting("rotateTargets", self.vehicle) == AutoDrive.RT_ONLYPICKUP or AutoDrive.getSetting("rotateTargets", self.vehicle) == AutoDrive.RT_PICKUPANDDELIVER) and AutoDrive.getSetting("useFolders"))
                        or (AutoDrive.getSetting("unloadFillLevel", self.vehicle) == 0)
                    then
                        AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update -> self:finished")
                        self:finished()
                        return
                    end
                    self.retryTime = LoadAtDestinationTask.LOAD_RETRY_TIME
                end
                if self.vehicle.ad.trailerModule:isActiveAtTrigger() then
                    -- update to catch if no longer active at trigger
                    self.vehicle.ad.trailerModule:update(dt)
                elseif hasAL and self.activatedUALLoading then
                    self.fillLevel, _, self.filledToUnload, self.fillFreeCapacity = AutoDrive.getAllFillLevels(self.trailers)
                    if self.filledToUnload then
                        if AutoDrive.logALPickup ~= nil then
                            AutoDrive.logALPickup(self.vehicle, self.trailers, "finished", true)
                        end
                        self:finished()
                        return
                    end
                    if self.fillLevel ~= self.lastFillLevel then
                        -- Pallets are moving onto the trailer: reset the 5 s Shift-R stall timer
                        self.lastFillLevel = self.fillLevel
                        self.alIdleTimer:timer(false)
                    elseif self.vehicle.lastSpeedReal < 0.0005 and self.alIdleTimer:timer(true, LoadAtDestinationTask.AL_RETRIGGER_TIME, dt) then
                        -- No pallets moved for 5 seconds while standing: pulse Shift-R again until full
                        self.alIdleTimer:timer(false)
                        local isALLoading = AutoDrive.isALLoading(self.trailers)
                        local unloadFillLevelZero = AutoDrive.getSetting("unloadFillLevel", self.vehicle) == 0
                        if unloadFillLevelZero and not isALLoading and self.alRetriggerCount >= 1 then
                            if AutoDrive.logALPickup ~= nil then
                                AutoDrive.logALPickup(self.vehicle, self.trailers, "finished_zero_limit", true)
                            end
                            self:finished()
                            return
                        end
                        if self.numberOfSelectedFillTypes > 1 then
                            local objectsAvailable = AutoDrive.objectsToLoadAvailable(self.vehicle, self.trailers)
                            if objectsAvailable and (self.ualIterations < self.numberOfSelectedFillTypes) then
                                self.ualIterations = self.ualIterations + 1
                                self.vehicle.ad.stateModule:nextSelectedFillType()
                            end
                        end
                        self.alRetriggerCount = self.alRetriggerCount + 1
                        AutoDrive.retriggerALTrailers(self.vehicle, self.trailers)
                        if self.alRetriggerCount == 1 and AutoDrive.logALPickup ~= nil then
                            AutoDrive.logALPickup(self.vehicle, self.trailers, "retrigger", curtainsReady)
                        end
                    end
                elseif not hasAL then
                    -- try to load somehow while standing at destination
                    AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update not isActiveAtTrigger")
                    self.loadRetryTimer:timer(true, self.retryTime, dt)
                    if self.loadRetryTimer:done() then
                        -- performance: avoid to initiate loading while standing at destination to often
                        self.loadRetryTimer:timer(false)      -- clear timer
                        AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update try loading somehow")

                        self.fillLevel, _, self.filledToUnload, self.fillFreeCapacity = AutoDrive.getAllFillLevels(self.trailers)
                        self.vehicle.ad.trailerModule:update(dt)
                        if not self.vehicle.ad.trailerModule:isActiveAtTrigger() then
                            -- check fill levels only if not still filling something
                            if self.filledToUnload or (AutoDrive.getSetting("unloadFillLevel", self.vehicle) == 0) then
                                AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update leftCapacity <= -> self:finished")
                                self:finished()
                                return
                            end
                        end
                    end
                end
            end
        else
            AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update NOT isTargetReached")

            if not (self.vehicle.ad.stateModule:getCanRestartHelper() and self.vehicle.ad.stateModule:getMode() == AutoDrive.MODE_PICKUPANDDELIVER) then
                -- need to try loading if CP is not active
                self.vehicle.ad.trailerModule:update(dt)
            end
            if self.vehicle.ad.trailerModule:isActiveAtTrigger() then
                AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update 2 isActiveAtTrigger -> specialDrivingModule:stopVehicle")
                self.isReverseTriggerReached = self.vehicle.ad.drivePathModule:getIsReversing()
                self.vehicle.ad.specialDrivingModule:stopVehicle()
                self.vehicle.ad.specialDrivingModule:update(dt)
            else
                if self.isReverseTriggerReached then
                    self.fillLevel, _, self.filledToUnload, self.fillFreeCapacity = AutoDrive.getAllFillLevels(self.trailers)
                    if self.filledToUnload then
                        AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update not isActiveAtTrigger isReverseTriggerReached -> finished")
                        self:finished()
                        return
                    end
                end
                AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:update not isActiveAtTrigger -> drivePathModule:update")
                self.vehicle.ad.drivePathModule:update(dt)
            end
        end
    end
end

function LoadAtDestinationTask:continue()
    AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:continue -> trailerModule:stopLoading")
    self.vehicle.ad.trailerModule:stopLoading()
    AutoDrive.deactivateALTrailers(self.vehicle, self.trailers)
    AutoDrive.resetFoldState(self.vehicle)
    AutoDrive.closeAllCurtains(self.trailers, true) -- close curtain at UAL trailers
end

function LoadAtDestinationTask:abort()
    AutoDrive.deactivateALTrailers(self.vehicle, self.trailers)
    AutoDrive.resetFoldState(self.vehicle)
    AutoDrive.closeAllCurtains(self.trailers, true) -- close curtain at UAL trailers
end

function LoadAtDestinationTask:finished()
    AutoDrive.debugPrint(self.vehicle, AutoDrive.DC_VEHICLEINFO, "LoadAtDestinationTask:finished -> specialDrivingModule:releaseVehicle / setCurrentTaskFinished")
    self.vehicle.ad.specialDrivingModule:releaseVehicle()
    AutoDrive.deactivateALTrailers(self.vehicle, self.trailers)
    AutoDrive.resetFoldState(self.vehicle)
    AutoDrive.closeAllCurtains(self.trailers, true) -- close curtain at UAL trailers
    self.vehicle.ad.taskModule:setCurrentTaskFinished()
end

function LoadAtDestinationTask:getI18nInfo()
    if self.state == LoadAtDestinationTask.STATE_PATHPLANNING then
        local actualState, maxStates, steps, max_pathfinder_steps = self.vehicle.ad.pathFinderModule:getCurrentState()
        return "$l10n_AD_task_pathfinding;" .. string.format(" %d / %d - %d / %d", actualState, maxStates, steps, max_pathfinder_steps)
    else
        return "$l10n_AD_task_drive_to_load_point;"
    end
end
