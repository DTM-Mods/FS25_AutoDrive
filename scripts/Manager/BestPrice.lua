-- Best price unloading: when a loaded vehicle sets off to unload, it picks a target of the unload target's
-- folder by the current prices of the selling points next to the targets. Runs on the server.
--   ONE_STOP:     the target where the whole load (all products on board) brings the most
--   EACH_PRODUCT: the most valuable product first, to the target that pays the most for it; pickup and
--                 deliver then drives on to the next stop while something sellable is left
-- Targets without a selling point nearby are left out. A stop counts as done when the selling point takes
-- nothing more, also if something is left on board (else AutoDrive would wait there forever).

ADBestPrice = {}

ADBestPrice.OFF = 0
ADBestPrice.ONE_STOP = 1
ADBestPrice.EACH_PRODUCT = 2

-- a target belongs to a selling point when the point's unload area is this close (meters)
ADBestPrice.MAX_DISTANCE = 60
-- stops in a row for one load (each product), a safety limit
ADBestPrice.MAX_STOPS = 5
-- fill types of the vehicles' own tanks, never part of the load
ADBestPrice.OWN_TANKS = {DIESEL = true, DEF = true, AIR = true, ELECTRICCHARGE = true, METHANE = true}

function ADBestPrice.getMode(vehicle)
    local mode = AutoDrive.getSetting("bestPriceUnload", vehicle)
    if mode == nil or mode == false or mode == 0 then
        return ADBestPrice.OFF
    end
    if mode == true then
        return ADBestPrice.ONE_STOP
    end
    return mode
end

-- the load best price plans with: what is on board and the vehicle unloads (unload products of the vehicle)
function ADBestPrice.getSellableLoad(vehicle)
    local load = ADBestPrice.getLoad(vehicle)
    local filter = vehicle.ad ~= nil and vehicle.ad.unloadFilter or nil
    if ADUnloadFilter ~= nil and not ADUnloadFilter.isEmpty(filter) then
        for fillType, _ in pairs(load) do
            if not ADUnloadFilter.allows(filter, g_fillTypeManager:getFillTypeNameByIndex(fillType)) then
                load[fillType] = nil
            end
        end
    end
    return load
end

-- the load on board: fill type -> liters, without the vehicles' own tanks; pallets of Universal Autoload too
function ADBestPrice.getLoad(vehicle)
    local load = {}
    local units = AutoDrive.getAllUnits(vehicle)
    for _, unit in ipairs(units or {}) do
        if ADUnloadFilter ~= nil then
            for fillType, litres in pairs(ADUnloadFilter.getALLoad(unit)) do
                load[fillType] = (load[fillType] or 0) + litres
            end
        end
        -- pallets / bales strapped on ordinary trailers
        if ADStrappedLoad ~= nil then
            for fillType, litres in pairs(ADStrappedLoad.getLoad(unit)) do
                load[fillType] = (load[fillType] or 0) + litres
            end
        end
        if unit.getFillUnits ~= nil then
            for index, _ in ipairs(unit:getFillUnits()) do
                local fillType = unit:getFillUnitFillType(index)
                local level = unit:getFillUnitFillLevel(index)
                if fillType ~= nil and fillType ~= FillType.UNKNOWN and level > 0 then
                    local name = g_fillTypeManager:getFillTypeNameByIndex(fillType)
                    if not ADBestPrice.OWN_TANKS[name] then
                        load[fillType] = (load[fillType] or 0) + level
                    end
                end
            end
        end
    end
    return load
end

-- the fill type with the most on board, or the fill type selected in the HUD
function ADBestPrice.getLoadedFillType(vehicle)
    local bestFillType, bestLevel = nil, 0
    for fillType, level in pairs(ADBestPrice.getLoad(vehicle)) do
        if level > bestLevel then
            bestFillType, bestLevel = fillType, level
        end
    end
    if bestFillType == nil and vehicle.ad ~= nil and vehicle.ad.stateModule ~= nil then
        bestFillType = vehicle.ad.stateModule:getFillType()
    end
    return bestFillType
end

-- position of the unload area of a selling point, like ADTriggerManager:getMarkerAtStation finds it
function ADBestPrice.getStationPosition(station)
    if station.getAITargetPositionAndDirection ~= nil then
        local x, z = station:getAITargetPositionAndDirection(FillType.UNKNOWN)
        if x ~= nil then
            return x, z
        end
    end
    local trigger = station.unloadTriggers ~= nil and station.unloadTriggers[1] or nil
    if trigger == nil then
        return nil
    end
    if trigger.supportsAIUnloading and trigger.getAITargetPositionAndDirection ~= nil then
        local x, z = trigger:getAITargetPositionAndDirection()
        if x ~= nil then
            return x, z
        end
    end
    local node = trigger.exactFillRootNode
    if node == nil and trigger.baleTrigger ~= nil then
        node = trigger.baleTrigger.triggerNode
    end
    if node ~= nil then
        local x, _, z = getWorldTranslation(node)
        return x, z
    end
    return nil
end

-- selling points that take the fill type: {name, x, z, price}
function ADBestPrice.getStations(fillType)
    local stations = {}
    if g_currentMission == nil or g_currentMission.storageSystem == nil then
        return stations
    end
    for _, station in pairs(g_currentMission.storageSystem:getUnloadingStations()) do
        if station:isa(SellingStation) and not station.hideFromPricesMenu and station.isSellingPoint and station.supportedFillTypes ~= nil and station.supportedFillTypes[fillType] then
            local x, z = ADBestPrice.getStationPosition(station)
            if x ~= nil then
                table.insert(stations, {name = station:getName(), x = x, z = z, price = station:getEffectiveFillTypePrice(fillType)})
            end
        end
    end
    return stations
end

-- does the target take the fill type (unload products of the target)?
local function takes(candidate, fillType)
    local targetFilter = ADUnloadFilter ~= nil and candidate.marker ~= nil and ADUnloadFilter.getTargetFilter(candidate.marker) or nil
    return targetFilter == nil or ADUnloadFilter.allows(targetFilter, g_fillTypeManager:getFillTypeNameByIndex(fillType))
end

-- candidates: {marker, x, z}; stationsByFillType: fill type -> stations (getStations)
-- prices[i][fillType] = {price, station} of candidate i, if a selling point nearby takes the fill type.
-- A selling point counts only for the target nearest to where it is unloaded (within maxDistance) that takes the
-- fill type: a factory with a loading and an unloading section has a target at each, both near its selling point,
-- and only the one at the unloading section is the right one to tip at.
function ADBestPrice.getPrices(candidates, stationsByFillType, maxDistance)
    local prices = {}
    for i, _ in ipairs(candidates) do
        prices[i] = {}
    end
    for fillType, stations in pairs(stationsByFillType) do
        -- each station to its nearest target; a target with several stations keeps the nearest one
        local assigned = {}
        for _, station in ipairs(stations) do
            local nearest, nearestDistance = nil, maxDistance
            for i, candidate in ipairs(candidates) do
                local distance = MathUtil.vector2Length(candidate.x - station.x, candidate.z - station.z)
                if distance <= nearestDistance and takes(candidate, fillType) then
                    nearest, nearestDistance = i, distance
                end
            end
            if nearest ~= nil and (assigned[nearest] == nil or nearestDistance < assigned[nearest].distance) then
                assigned[nearest] = {station = station, distance = nearestDistance}
            end
        end
        for i, entry in pairs(assigned) do
            prices[i][fillType] = {price = entry.station.price, station = entry.station}
        end
    end
    return prices
end

-- one stop: the candidate where the whole load brings the most; returns index, value, a station name
function ADBestPrice.pickOneStop(candidates, prices, load)
    local bestIndex, bestValue, bestStation = nil, 0, nil
    for i, _ in ipairs(candidates) do
        -- the station named is the one taking the biggest part of the value
        local value, station, stationValue = 0, nil, -1
        for fillType, litres in pairs(load) do
            local entry = prices[i][fillType]
            if entry ~= nil then
                value = value + litres * entry.price
                if litres * entry.price > stationValue then
                    station, stationValue = entry.station, litres * entry.price
                end
            end
        end
        if value > bestValue then
            bestIndex, bestValue, bestStation = i, value, station
        end
    end
    return bestIndex, bestValue, bestStation
end

-- each product: the product worth the most at its best target first; returns index, fill type, station
function ADBestPrice.pickProduct(candidates, prices, load)
    local bestIndex, bestFillType, bestValue, bestStation = nil, nil, 0, nil
    for fillType, litres in pairs(load) do
        for i, _ in ipairs(candidates) do
            local entry = prices[i][fillType]
            if entry ~= nil and litres * entry.price > bestValue then
                bestIndex, bestFillType, bestValue, bestStation = i, fillType, litres * entry.price, entry.station
            end
        end
    end
    return bestIndex, bestFillType, bestStation
end

-- each product: the products sold at candidate index, all for which no other target pays more
-- (one stop for each product would be the same money, but more driving)
function ADBestPrice.getProductsForStop(candidates, prices, load, index)
    local products = {}
    for fillType, _ in pairs(load) do
        local here = prices[index][fillType]
        if here ~= nil then
            local isBest = true
            for i, _ in ipairs(candidates) do
                local other = prices[i][fillType]
                if other ~= nil and other.price > here.price then
                    isBest = false
                    break
                end
            end
            if isBest then
                products[fillType] = true
            end
        end
    end
    return products
end

-- is anything of the load sold by a target of the folder?
function ADBestPrice.hasSellableLoad(vehicle, group)
    local load = ADBestPrice.getSellableLoad(vehicle)
    if next(load) == nil then
        return false
    end
    local candidates = ADBestPrice.getCandidates(group)
    local stationsByFillType = {}
    for fillType, _ in pairs(load) do
        stationsByFillType[fillType] = ADBestPrice.getStations(fillType)
    end
    for _, candidatePrices in ipairs(ADBestPrice.getPrices(candidates, stationsByFillType, ADBestPrice.MAX_DISTANCE)) do
        if next(candidatePrices) ~= nil then
            return true
        end
    end
    return false
end

-- targets of the folder with their positions
function ADBestPrice.getCandidates(group)
    local candidates = {}
    for _, marker in ipairs(ADGraphManager:getMapMarkersInGroup(group)) do
        local wp = ADGraphManager:getWayPointById(marker.id)
        if wp ~= nil and not marker.isADDebug then
            table.insert(candidates, {marker = marker, x = wp.x, z = wp.z})
        end
    end
    return candidates
end

-- the unload target the vehicle uses (second marker, or the first one for "unload at")
local function getCurrentTarget(vehicle, useFirstMarker)
    if useFirstMarker then
        return vehicle.ad.stateModule:getFirstMarker()
    end
    return vehicle.ad.stateModule:getSecondMarker()
end

-- sets the unload target to the best paying target of its folder; returns true if the setting is on and a
-- selling point was found. useFirstMarker: "unload at" mode, only one stop
function ADBestPrice.apply(vehicle, useFirstMarker)
    if vehicle == nil or vehicle.ad == nil then
        return false
    end
    vehicle.ad.bestPriceActive = false
    vehicle.ad.bestPriceProducts = nil
    -- a new load starts counting its stops again, a next stop of the same load (wantsNextStop) does not
    if not vehicle.ad.bestPriceNextStop then
        vehicle.ad.bestPriceStops = 0
    end
    vehicle.ad.bestPriceNextStop = false
    local mode = ADBestPrice.getMode(vehicle)
    if mode == ADBestPrice.OFF or not AutoDrive.getSetting("useFolders") then
        return false
    end
    if useFirstMarker then
        mode = ADBestPrice.ONE_STOP
    end
    local stateModule = vehicle.ad.stateModule
    local current = getCurrentTarget(vehicle, useFirstMarker)
    if current == nil or current.group == nil or current.group == "All" then
        return false
    end
    local load = ADBestPrice.getSellableLoad(vehicle)
    if next(ADBestPrice.getLoad(vehicle)) == nil then
        -- nothing on board yet: plan with the fill type selected in the HUD, if the vehicle unloads it
        local fillType = stateModule:getFillType()
        if fillType == nil or fillType == FillType.UNKNOWN then
            return false
        end
        if ADUnloadFilter ~= nil and not ADUnloadFilter.allows(vehicle.ad.unloadFilter, g_fillTypeManager:getFillTypeNameByIndex(fillType)) then
            return false
        end
        load[fillType] = 1
    elseif next(load) == nil then
        -- nothing on board the vehicle unloads
        return false
    end

    local candidates = ADBestPrice.getCandidates(current.group)
    local stationsByFillType = {}
    for fillType, _ in pairs(load) do
        stationsByFillType[fillType] = ADBestPrice.getStations(fillType)
    end
    local prices = ADBestPrice.getPrices(candidates, stationsByFillType, ADBestPrice.MAX_DISTANCE)

    local index, station, productText
    if mode == ADBestPrice.EACH_PRODUCT then
        local fillType
        index, fillType, station = ADBestPrice.pickProduct(candidates, prices, load)
        if index ~= nil then
            -- only these products are unloaded at this stop, the rest stays on board (ADTrailerModule)
            vehicle.ad.bestPriceProducts = ADBestPrice.getProductsForStop(candidates, prices, load, index)
            local titles = {}
            for productFillType, _ in pairs(vehicle.ad.bestPriceProducts) do
                table.insert(titles, g_fillTypeManager:getFillTypeTitleByIndex(productFillType))
            end
            table.sort(titles)
            productText = table.concat(titles, ", ")
        end
    else
        index, _, station = ADBestPrice.pickOneStop(candidates, prices, load)
    end
    if index == nil then
        return false
    end

    local best = candidates[index]
    vehicle.ad.bestPriceActive = true
    vehicle.ad.bestPriceFillBefore = AutoDrive.getAllFillLevels(AutoDrive.getAllUnits(vehicle) or {}) or 0
    if best.marker.markerIndex ~= current.markerIndex or productText ~= nil then
        if useFirstMarker then
            stateModule:setFirstMarker(best.marker.markerIndex)
        else
            stateModule:setSecondMarker(best.marker.markerIndex)
        end
        local where = string.format("%s (%s)", best.marker.name, station ~= nil and station.name or "")
        if productText ~= nil then
            where = where .. ": " .. productText
        end
        AutoDriveMessageEvent.sendMessageOrNotification(vehicle, ADMessagesManager.messageTypes.INFO, "$l10n_AD_Driver_of; %s $l10n_AD_bestPrice_switch; %s", 5000, stateModule:getName(), where)
    end
    return true
end

-- Clear per-run best-price state when AutoDrive stops or switches away from delivery modes
function ADBestPrice.reset(vehicle)
    if vehicle ~= nil and vehicle.ad ~= nil then
        vehicle.ad.bestPriceActive = nil
        vehicle.ad.bestPriceProducts = nil
        vehicle.ad.bestPriceFillBefore = nil
    end
end

-- ADTrailerModule: may this trailer unload here? Each product only unloads the products of this stop
function ADBestPrice.mayUnload(vehicle, trailer)
    local products = vehicle.ad ~= nil and vehicle.ad.bestPriceProducts or nil
    if products == nil or vehicle.ad.bestPriceActive ~= true or ADBestPrice.getMode(vehicle) == ADBestPrice.OFF
        or trailer.getCurrentDischargeNode == nil or trailer.getFillUnitFillType == nil then
        return true
    end
    local stateModule = vehicle.ad.stateModule
    if stateModule ~= nil and stateModule.getMode ~= nil then
        local mode = stateModule:getMode()
        if mode ~= AutoDrive.MODE_PICKUPANDDELIVER and mode ~= AutoDrive.MODE_DELIVERTO then
            return true
        end
    end
    local node = trailer:getCurrentDischargeNode()
    if node == nil or node.fillUnitIndex == nil then
        return true
    end
    return products[trailer:getFillUnitFillType(node.fillUnitIndex)] == true
end

-- UnloadAtDestinationTask: the stop is done when the selling point takes nothing more, even with something
-- left on board (a product it does not buy)
function ADBestPrice.finishesUnloadEarly(vehicle)
    return vehicle ~= nil and vehicle.ad ~= nil and vehicle.ad.bestPriceActive == true and ADBestPrice.getMode(vehicle) ~= ADBestPrice.OFF
        and vehicle.ad.trailerModule ~= nil and vehicle.ad.trailerModule:getHasAL() ~= true
end

-- pickup and deliver after a stop: drive on to the next selling point? (each product, something sellable
-- left, the last stop sold something, not too many stops)
function ADBestPrice.wantsNextStop(vehicle, fillLevel)
    local ad = vehicle.ad
    local target = ad.stateModule:getSecondMarker()
    local wanted = ad.bestPriceActive == true and ADBestPrice.getMode(vehicle) == ADBestPrice.EACH_PRODUCT
        and (ad.bestPriceStops or 0) + 1 < ADBestPrice.MAX_STOPS
        and fillLevel < (ad.bestPriceFillBefore or 0) - 1
        and target ~= nil and target.group ~= nil and ADBestPrice.hasSellableLoad(vehicle, target.group)
    if wanted then
        ad.bestPriceStops = (ad.bestPriceStops or 0) + 1
        ad.bestPriceNextStop = true
    else
        ad.bestPriceStops = 0
        ad.bestPriceActive = false
        ad.bestPriceProducts = nil
    end
    return wanted
end
