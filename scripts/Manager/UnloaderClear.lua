-- PropaineX edit: keep a waiting combine unloader out of the harvesters' way.
-- While the unloader waits on the field to be called (STATE_WAIT_TO_BE_CALLED) it checks every CHECK_INTERVAL
-- whether it stands where a working harvester is going to drive:
--   * ahead: in the strip in front of the harvester (working width + UNSAFE_MARGIN each side, AHEAD_LENGTH long)
--   * crop: closer than UNSAFE_MARGIN to standing crop (where the next passes go)
--   * headland: in the band along the field edge where the harvester turns (getHeadland)
-- When it does for UNSAFE_TIME it drives (MoveClearOfHarvesterTask, pathfinder) to the nearest spot on harvested
-- ground that is SAFE_MARGIN clear of all of that, else to just outside the field edge, and waits there again.
-- Choppers (forage harvesters, ad.isChopper) count the same as combines (user's rule: never in their way either).
ADUnloaderClear = {}

ADUnloaderClear.CHECK_INTERVAL = 1000   -- ms between checks
ADUnloaderClear.UNSAFE_TIME = 3000      -- ms in the way before it moves (the harvester may just be pulling away)
ADUnloaderClear.UNSAFE_MARGIN = 10      -- m: closer than this counts as in the way
ADUnloaderClear.SAFE_MARGIN = 15        -- m: a new spot is at least this clear
ADUnloaderClear.HARVESTER_RANGE = 200   -- m: harvesters further away are not looked at
ADUnloaderClear.AHEAD_LENGTH = 50       -- m: the strip in front of the harvester (3.4.1.4: was 80)
ADUnloaderClear.AHEAD_MARGIN = 5        -- m: the strip is this much wider than the header on each side (3.4.1.4: was 10)
ADUnloaderClear.TURN_REACH = 200        -- m: how far sideways the turn zone reaches toward the turn side (the field clips it)
ADUnloaderClear.FIELD_SCAN = 400        -- m: how far ahead it looks for the end of the field
ADUnloaderClear.MIN_WORK_WIDTH = 6      -- m
ADUnloaderClear.HEADLAND_MIN = 20       -- m: the turning band along the field edge, at least this or 2 working widths
ADUnloaderClear.SEARCH_RINGS = {15, 25, 40, 60, 80}  -- m from the unloader where new spots are tried
ADUnloaderClear.SEARCH_DIRECTIONS = 16
ADUnloaderClear.OUTSIDE_DISTANCE = 15   -- m past the field edge when no spot on the field is clear
ADUnloaderClear.MAX_FAILS = 3           -- failed moves in a row before it waits FAIL_COOLDOWN
ADUnloaderClear.FAIL_COOLDOWN = 60000   -- ms
ADUnloaderClear.MOVE_COOLDOWN = 15000   -- ms after a move before the next check
ADUnloaderClear.MAX_SPEED = 2           -- km/h: only checked while standing

local function terrainY(x, z)
    if getTerrainHeightAtWorldPos ~= nil and g_currentMission ~= nil and g_currentMission.terrainRootNode ~= nil then
        return getTerrainHeightAtWorldPos(g_currentMission.terrainRootNode, x, 0, z)
    end
    return 0
end

local function isOnField(x, z)
    return AutoDrive.checkIsOnField(x, terrainY(x, z), z)
end

function ADUnloaderClear.getWorkWidth(harvester, root)
    local width = 0
    if AutoDrive.getFrontToolWidth ~= nil then
        width = math.max(AutoDrive.getFrontToolWidth(root) or 0, width)
    end
    -- PropaineX edit (3.10.0.0): Nexat: header width from the module (in front of it, not of the carrier) and the
    -- carrier's length is the rig's width
    local module = AutoDrive.getSidewaysHarvester(harvester)
    if module ~= nil then
        if AutoDrive.getFrontToolWidth ~= nil then
            width = math.max(AutoDrive.getFrontToolWidth(module) or 0, width)
        end
        width = math.max(width, AutoDrive.getHarvesterHalfSize(module) * 2)
    end
    for _, unit in ipairs({harvester, root}) do
        if unit.size ~= nil and unit.size.width ~= nil then
            width = math.max(width, unit.size.width)
        end
    end
    return math.max(width, ADUnloaderClear.MIN_WORK_WIDTH)
end

-- the fruit a harvester cuts (nil: unknown)
function ADUnloaderClear.getHarvestFruit(harvester)
    local spec = harvester.spec_combine
    if spec ~= nil and spec.fillUnitIndex ~= nil and spec.fillUnitIndex ~= 0 and harvester.getFillUnitFillType ~= nil then
        local fillType = harvester:getFillUnitFillType(spec.fillUnitIndex)
        if fillType ~= nil then
            return g_fruitTypeManager:getFruitTypeIndexByFillTypeIndex(fillType)
        end
    end
    return nil
end

-- the working harvesters (combines and choppers) near the vehicle: {harvester, root, width}
function ADUnloaderClear.getHarvesters(vehicle)
    local list = {}
    if ADHarvestManager == nil then
        return list
    end
    for _, harvester in pairs(ADHarvestManager.harvesters or {}) do
        if harvester ~= nil and harvester.ad ~= nil then
            local root = harvester.getRootVehicle ~= nil and harvester:getRootVehicle() or harvester
            if root ~= nil and root.components ~= nil and root ~= vehicle
                and AutoDrive.getDistanceBetween(vehicle, root) < ADUnloaderClear.HARVESTER_RANGE then
                -- PropaineX edit (3.10.0.0): frame = the vehicle facing the way it harvests (the module on a Nexat)
                table.insert(list, {harvester = harvester, root = root, frame = AutoDrive.getHarvesterFrameVehicle(root),
                    width = ADUnloaderClear.getWorkWidth(harvester, root)})
            end
        end
    end
    return list
end

-- the fruits to look for: those the harvesters cut, or every fruit when one is unknown (nil)
function ADUnloaderClear.getFruits(harvesters)
    local fruits, seen = {}, {}
    for _, entry in ipairs(harvesters) do
        local fruit = ADUnloaderClear.getHarvestFruit(entry.harvester)
        if fruit == nil then
            return nil
        end
        if not seen[fruit] then
            seen[fruit] = true
            table.insert(fruits, fruit)
        end
    end
    return fruits
end

-- od.87: forage harvesters get a short front strip (the truck loads from either side), and a
-- harvester standing still has none for the "in the way" checks (it cannot drive into the truck).
ADUnloaderClear.CHOPPER_AHEAD_LENGTH = 15 -- m
ADUnloaderClear.CHOPPER_NEAR_DISTANCE = 20 -- m: closer to a forage harvester, its route is not checked against the strip
ADUnloaderClear.STAND_SPEED = 1           -- km/h: slower than this counts as standing
ADUnloaderClear.STAND_TIME = 2000         -- ms standing before the strip is dropped

function ADUnloaderClear.getAheadLength(entry)
    if entry.harvester ~= nil and entry.harvester.ad ~= nil and entry.harvester.ad.isChopper then
        return ADUnloaderClear.CHOPPER_AHEAD_LENGTH
    end
    return ADUnloaderClear.AHEAD_LENGTH
end

function ADUnloaderClear.isStanding(entry)
    local vehicle = entry.root or entry.harvester
    if vehicle == nil or vehicle.ad == nil or g_time == nil then return false end
    local ad = vehicle.ad
    -- a gap in checks means we did not see it the whole time: start counting again
    if ad.odStandChecked == nil or g_time - ad.odStandChecked > 500 then ad.odStandSince = nil end
    ad.odStandChecked = g_time
    if (vehicle.lastSpeedReal or 0) * 3600 >= ADUnloaderClear.STAND_SPEED then
        ad.odStandSince = nil
        return false
    end
    ad.odStandSince = ad.odStandSince or g_time
    return g_time - ad.odStandSince >= ADUnloaderClear.STAND_TIME
end

-- the strip in front of the harvester, margin wider on each side than it works
function ADUnloaderClear.getAheadBox(entry, margin)
    local root = entry.frame or entry.root -- PropaineX edit (3.10.0.0): Nexat
    local x, y, z = getWorldTranslation(root.components[1].node)
    local dirX, _, dirZ = AutoDrive.localDirectionToWorld(root, 0, 0, 1)
    local _, halfLength = AutoDrive.getHarvesterHalfSize(root)
    local length = halfLength * 2
    local aheadLength = ADUnloaderClear.getAheadLength(entry) -- od.87
    local centre = length / 2 + aheadLength / 2
    return ADUnloaderEscape.makeBox(x + dirX * centre, y, z + dirZ * centre, dirX, dirZ,
        entry.width / 2 + margin, aheadLength / 2)
end

-- od.92: the pipe lane of the harvester the vehicle is sent to (CombineUnloaderMode.combine): its pipe side (1 / -1),
-- 0 = either side (forage harvester), nil = no lane (another harvester, not sent to one, pipe side unknown).
-- A semi or a tractor and cart under a pipe 7-11 m out lies inside the strip beside a 12-14 m header (header half
-- width + AHEAD_MARGIN): it was sent away just as it pulled up (od.77 strip, od.91 pipe-wait call).
function ADUnloaderClear.getPipeLane(vehicle, entry)
    local mode = vehicle.ad ~= nil and vehicle.ad.modes ~= nil and vehicle.ad.modes[AutoDrive.MODE_UNLOAD] or nil
    local combine = mode ~= nil and mode.combine or nil
    if combine == nil or (combine ~= entry.harvester and combine ~= entry.root) then
        return nil
    end
    if entry.harvester.ad ~= nil and entry.harvester.ad.isChopper then
        return 0
    end
    local side = AutoDrive.getPipeSide ~= nil and AutoDrive.getPipeSide(entry.harvester) or 0
    if side == 0 then
        return nil
    end
    return side
end

-- od.93: in the header's path (inside its half width + PIPE_LANE_CLEAR) the lane only counts while the rig reaches
-- back level with the harvester's body (coming up beside it or under the pipe). A truck standing or planning ahead of
-- the header in its path is in front, as before od.92 (the header would drive into it).
ADUnloaderClear.PIPE_LANE_CLEAR = 1 -- m outside the header's half width

-- od.93: the rearmost point of the vehicle's units, in m ahead of the harvester's body front (<= 0: level with or
-- beside the body); nil without a lane
function ADUnloaderClear.getRigReach(entry, lane, boxes)
    if lane == nil then
        return nil
    end
    local root = entry.frame or entry.root
    local x, _, z = getWorldTranslation(root.components[1].node)
    local dirX, _, dirZ = AutoDrive.localDirectionToWorld(root, 0, 0, 1)
    local _, halfL = AutoDrive.getHarvesterHalfSize(root)
    local rear = math.huge
    for _, box in ipairs(boxes) do
        for i = 1, 4 do
            rear = math.min(rear, (box[i].x - x) * dirX + (box[i].z - z) * dirZ)
        end
    end
    return rear - halfL
end

-- od.92: every corner of the box out beyond the harvester's half width on the lane's side (lane 0: all on one side)
-- od.93: and either out of the header's path too, or the rig is level with the body (reach <= 0, getRigReach)
function ADUnloaderClear.isInPipeLane(entry, lane, box, reach)
    if lane == nil then
        return false
    end
    local root = entry.frame or entry.root
    local x, _, z = getWorldTranslation(root.components[1].node)
    local sideX, _, sideZ = AutoDrive.localDirectionToWorld(root, 1, 0, 0)
    local halfW = AutoDrive.getHarvesterHalfSize(root)
    local pathHalf = (entry.width or 0) / 2 + ADUnloaderClear.PIPE_LANE_CLEAR
    local beside = reach ~= nil and reach <= 0
    local first = nil
    for i = 1, 4 do
        local lx = (box[i].x - x) * sideX + (box[i].z - z) * sideZ
        local s = 0
        if lx > halfW then
            s = 1
        elseif lx < -halfW then
            s = -1
        end
        if s == 0 or (lane ~= 0 and s ~= lane) or (first ~= nil and s ~= first) then
            return false
        end
        if not beside and math.abs(lx) <= pathHalf then
            return false
        end
        first = s
    end
    return true
end

-- od.92: the box is in the strip in front of the harvester and not in the vehicle's pipe lane
function ADUnloaderClear.isInStrip(ahead, entry, lane, box, reach)
    return AutoDrive.boxesIntersect(ahead, box) and not ADUnloaderClear.isInPipeLane(entry, lane, box, reach)
end

function ADUnloaderClear.getHeadland(harvesters)
    local width = 0
    for _, entry in ipairs(harvesters) do
        width = math.max(width, entry.width)
    end
    return math.max(ADUnloaderClear.HEADLAND_MIN, 2 * width)
end

-- od.77: approach safety runs BEFORE driving or handing over to the chase. Unlike the idle
-- monitor it has no speed gate, delay or cooldown. Test the whole train now, then sweep the
-- next part of the route (not just its endpoints, which can straddle the danger strip).
ADUnloaderClear.APPROACH_LOOK = 15 -- m along the route, at least
function ADUnloaderClear.getApproachDanger(vehicle, harvesters, wayPoints, index)
    local boxes = ADUnloaderEscape.getUnitBoxes(vehicle)
    local sweeps = {}
    if wayPoints ~= nil then
        local x, y, z = getWorldTranslation(vehicle.components[1].node)
        local speed = (vehicle.lastSpeedReal or 0) * 1000 -- m/s
        local remaining = math.max(ADUnloaderClear.APPROACH_LOOK, speed * 2 + speed * speed / 4)
        local halfWidth = (vehicle.size.width or 3) / 2 + 1
        local halfLength = (vehicle.size.length or 6) / 2
        for i = math.max(index or 1, 1), #wayPoints do
            local point = wayPoints[i]
            local dx, dz = point.x - x, point.z - z
            local distance = MathUtil.vector2Length(dx, dz)
            if distance > 0.01 then
                local travel = math.min(distance, remaining)
                dx, dz = dx / distance, dz / distance
                table.insert(sweeps, ADUnloaderEscape.makeBox(x + dx * travel / 2, y,
                    z + dz * travel / 2, dx, dz, halfWidth, travel / 2 + halfLength))
                remaining = remaining - travel
                if remaining <= 0 then break end
            end
            x, z = point.x, point.z
        end
    end
    for _, entry in ipairs(harvesters) do
        if not ADUnloaderClear.isStanding(entry) then -- od.87: no front strip while it stands
            local ahead = ADUnloaderClear.getAheadBox(entry, ADUnloaderClear.AHEAD_MARGIN)
            local lane = ADUnloaderClear.getPipeLane(vehicle, entry) -- od.92
            local reach = ADUnloaderClear.getRigReach(entry, lane, boxes) -- od.93
            for _, box in ipairs(boxes) do
                if ADUnloaderClear.isInStrip(ahead, entry, lane, box, reach) then return entry, "in front" end
            end
            -- od.87: close to a forage harvester the route only runs in beside it; its look-ahead
            -- overshoot clipped the strip and sent the truck away just as it arrived
            local nearChopper = false
            if entry.harvester ~= nil and entry.harvester.ad ~= nil and entry.harvester.ad.isChopper then
                local vx, _, vz = getWorldTranslation(vehicle.components[1].node)
                local hx, _, hz = getWorldTranslation((entry.root or entry.harvester).components[1].node)
                nearChopper = MathUtil.vector2Length(vx - hx, vz - hz) <= ADUnloaderClear.CHOPPER_NEAR_DISTANCE
            end
            for _, box in ipairs(nearChopper and {} or sweeps) do
                if ADUnloaderClear.isInStrip(ahead, entry, lane, box, reach) then return entry, "route crosses front" end
            end
        end
    end
    return nil
end

function ADUnloaderClear.clearApproach(task, dt, checkRoute)
    if g_server == nil then return false end
    local vehicle = task.vehicle
    local harvesters = ADUnloaderClear.getHarvesters(vehicle)
    if #harvesters == 0 then return false end
    local drive = vehicle.ad.drivePathModule
    local points = checkRoute and drive.wayPoints or nil
    local entry, reason = ADUnloaderClear.getApproachDanger(vehicle, harvesters, points, drive.currentWayPoint)
    if entry == nil then return false end
    local mode = vehicle.ad.modes[AutoDrive.MODE_UNLOAD]
    -- Brake this frame: the queued move task starts on the next task-module update.
    vehicle.ad.specialDrivingModule:stopVehicle()
    vehicle.ad.specialDrivingModule:update(dt)
    local fruits = ADUnloaderClear.getFruits(harvesters)
    local x, z, dirX, dirZ = ADUnloaderClear.findSafeSpot(vehicle, harvesters, fruits)
    if x == nil then
        -- No blind straight-ahead fallback into the header. Retry the search next update.
        return true
    end
    Logging.info("[AD] %s: moving clear of harvester approach (%s)", ADDiag.name(vehicle), reason)
    -- od.87: remember the harvester so the cover can stay open while it moves clear
    local lastCombine = mode.combine
    ADUnloaderClear.start(mode, x, z, dirX, dirZ, false)
    mode.combine, mode.followingUnloader, mode.targetUnloader = nil, nil, nil
    mode.moveClearCombine = lastCombine
    return true
end

-- standing crop in the box (corners as ADUnloaderEscape.makeBox: 1 and 2 one end, 4 the other side)
function ADUnloaderClear.hasCrop(box, fruits)
    local c1, c2, c4 = box[1], box[2], box[4]
    if fruits == nil then
        return AutoDrive.checkForUnknownFruitInArea({c1, c2, c4})
    end
    for _, fruit in ipairs(fruits) do
        if AutoDrive.getFruitValue(fruit, c1.x, c1.z, c2.x, c2.z, c4.x, c4.z) > 10 then
            return true
        end
    end
    return false
end

-- the field edge closer than distance (checked in 8 directions)
function ADUnloaderClear.isNearFieldEdge(x, z, distance)
    for i = 0, 7 do
        local angle = i * math.pi / 4
        local dx, dz = math.sin(angle), math.cos(angle)
        for _, d in ipairs({distance / 2, distance}) do
            if not isOnField(x + dx * d, z + dz * d) then
                return true
            end
        end
    end
    return false
end

-- why the vehicle (all its units) is in the way, or nil
function ADUnloaderClear.getDanger(vehicle, harvesters, fruits)
    local boxes = ADUnloaderEscape.getUnitBoxes(vehicle)
    for _, entry in ipairs(harvesters) do
        if not ADUnloaderClear.isStanding(entry) then -- od.87: no front strip while it stands
            local ahead = ADUnloaderClear.getAheadBox(entry, ADUnloaderClear.AHEAD_MARGIN)
            local lane = ADUnloaderClear.getPipeLane(vehicle, entry) -- od.92: planning to its own harvester
            local reach = ADUnloaderClear.getRigReach(entry, lane, boxes) -- od.93
            for _, box in ipairs(boxes) do
                if ADUnloaderClear.isInStrip(ahead, entry, lane, box, reach) then
                    return "ahead"
                end
            end
        end
    end
    -- PropaineX edit (3.4.1.4): next to standing crop is fine now (no crop rule); the headland only counts where
    -- the harvester is going to turn
    for _, zone in ipairs(ADUnloaderClear.getTurnZones(harvesters, fruits)) do
        for _, box in ipairs(boxes) do
            if AutoDrive.boxesIntersect(zone, box) then
                return "turn"
            end
        end
    end
    return nil
end

-- PropaineX edit (3.4.1.4): where a harvester will turn: the headland band at the end of the field it is heading to,
-- from its own lane (header + AHEAD_MARGIN) toward the side with standing crop (it turns into the next pass). Crop on
-- neither or both sides: both directions. nil when the field end isn't found ahead.
function ADUnloaderClear.getTurnZone(entry, headland, fruits)
    local root = entry.frame or entry.root -- PropaineX edit (3.10.0.0): Nexat
    local x, y, z = getWorldTranslation(root.components[1].node)
    local dirX, _, dirZ = AutoDrive.localDirectionToWorld(root, 0, 0, 1)
    local dist = nil
    for d = 5, ADUnloaderClear.FIELD_SCAN, 5 do
        if not isOnField(x + dirX * d, z + dirZ * d) then
            dist = d
            break
        end
    end
    if dist == nil then
        return nil
    end
    -- sideways axis, the same one makeBox uses for its width
    local px, pz = -dirZ, dirX
    local side = entry.width / 2 + 8
    local function cropOn(sign)
        local cx, cz = x + px * sign * side + dirX * 10, z + pz * sign * side + dirZ * 10
        return ADUnloaderClear.hasCrop(ADUnloaderEscape.makeBox(cx, y, cz, dirX, dirZ, 5, 15), fruits)
    end
    local plus, minus = cropOn(1), cropOn(-1)
    local inner = entry.width / 2 + ADUnloaderClear.AHEAD_MARGIN
    local u0, u1 = -ADUnloaderClear.TURN_REACH, ADUnloaderClear.TURN_REACH
    if plus and not minus then
        u0 = -inner
    elseif minus and not plus then
        u1 = inner
    end
    local v0, v1 = dist - 5 - headland, dist + 5 -- the edge lies between dist - 5 (on the field) and dist
    local cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    return ADUnloaderEscape.makeBox(x + px * cu + dirX * cv, y, z + pz * cu + dirZ * cv, dirX, dirZ, (u1 - u0) / 2, (v1 - v0) / 2)
end

function ADUnloaderClear.getTurnZones(harvesters, fruits)
    local zones = {}
    local headland = ADUnloaderClear.getHeadland(harvesters)
    for _, entry in ipairs(harvesters) do
        local zone = ADUnloaderClear.getTurnZone(entry, headland, fruits)
        if zone ~= nil then
            table.insert(zones, zone)
        end
    end
    return zones
end

-- a spot for the whole rig at x, z (pointing dirX, dirZ) that is clear by SAFE_MARGIN
function ADUnloaderClear.isSafeSpot(vehicle, x, z, dirX, dirZ, harvesters, zones, halfLength)
    local foot = ADUnloaderEscape.makeBox(x, terrainY(x, z), z, dirX, dirZ, 2, halfLength)
    for i = 1, 4 do
        if not isOnField(foot[i].x, foot[i].z) then
            return false
        end
    end
    -- PropaineX edit (3.4.1.4): clear of where the harvesters turn (was: of the whole headland)
    local grown = ADUnloaderEscape.growBox(foot, ADUnloaderClear.SAFE_MARGIN - ADUnloaderClear.UNSAFE_MARGIN)
    for _, zone in ipairs(zones) do
        if AutoDrive.boxesIntersect(zone, grown) then
            return false
        end
    end
    for _, entry in ipairs(harvesters) do
        if AutoDrive.boxesIntersect(ADUnloaderClear.getAheadBox(entry, ADUnloaderClear.SAFE_MARGIN), foot) then
            return false
        end
    end
    if AutoDrive.checkForVehiclesInBox(ADUnloaderEscape.growBox(foot, 3), {vehicle}) then
        return false
    end
    return true -- PropaineX edit (3.4.1.4): next to standing crop is fine
end

-- the nearest clear spot, tried first in the directions away from the harvesters; else just outside the field.
-- returns x, z, dirX, dirZ or nil
function ADUnloaderClear.findSafeSpot(vehicle, harvesters, fruits, minDistance)
    local x, _, z = getWorldTranslation(vehicle.components[1].node)
    local zones = ADUnloaderClear.getTurnZones(harvesters, fruits)
    local halfLength = math.max(AutoDrive.getTractorTrainLength(vehicle, true, false) or 0, 6) / 2
    -- away from the harvesters, and the direction they work in (to park along)
    local awayX, awayZ, workX, workZ = 0, 0, 0, 0
    for _, entry in ipairs(harvesters) do
        local hx, _, hz = getWorldTranslation(entry.root.components[1].node)
        local d = math.max(MathUtil.vector2Length(x - hx, z - hz), 1)
        awayX, awayZ = awayX + (x - hx) / d, awayZ + (z - hz) / d
        local dx, _, dz = AutoDrive.localDirectionToWorld(entry.frame or entry.root, 0, 0, 1) -- PropaineX edit (3.10.0.0): Nexat
        workX, workZ = workX + dx, workZ + dz
    end
    local workLength = MathUtil.vector2Length(workX, workZ)
    if workLength < 0.01 then
        workX, _, workZ = AutoDrive.localDirectionToWorld(vehicle, 0, 0, 1)
    else
        workX, workZ = workX / workLength, workZ / workLength
    end
    -- park along the working direction, the way that points away from the harvesters
    if workX * awayX + workZ * awayZ < 0 then
        workX, workZ = -workX, -workZ
    end
    local directions = {}
    for i = 0, ADUnloaderClear.SEARCH_DIRECTIONS - 1 do
        local angle = i * 2 * math.pi / ADUnloaderClear.SEARCH_DIRECTIONS
        local dx, dz = math.sin(angle), math.cos(angle)
        table.insert(directions, {x = dx, z = dz, score = dx * awayX + dz * awayZ})
    end
    table.sort(directions, function(a, b) return a.score > b.score end)
    for _, ring in ipairs(ADUnloaderClear.SEARCH_RINGS) do
        -- PropaineX edit (3.6.0.4): minDistance: only spots at least that far away (moving aside after no path)
        for _, dir in ipairs(ring >= (minDistance or 0) and directions or {}) do
            local px, pz = x + dir.x * ring, z + dir.z * ring
            if ADUnloaderClear.isSafeSpot(vehicle, px, pz, workX, workZ, harvesters, zones, halfLength) then
                return px, pz, workX, workZ
            end
        end
    end
    -- no clear spot on the field: just outside its edge
    local ex, ez = ADUnloaderEscape.findFieldEdge(x, z)
    if ex ~= nil then
        local dx, dz = ex - x, ez - z
        local d = MathUtil.vector2Length(dx, dz)
        if d > 0.01 then
            dx, dz = dx / d, dz / d
            local extra = math.max(ADUnloaderClear.OUTSIDE_DISTANCE - ADUnloaderEscape.EDGE_OUTSIDE, 0)
            if minDistance == nil or d + extra >= minDistance then
                return ex + dx * extra, ez + dz * extra, dx, dz
            end
        end
    end
    return nil
end

-- PropaineX edit (3.6.1.4): standing still while planning a route to a harvester (CatchCombinePipeTask planning or
-- waiting to plan, EmptyHarvesterTask planning)
function ADUnloaderClear.isPlanning(vehicle)
    local task = vehicle.ad.taskModule ~= nil and vehicle.ad.taskModule:getActiveTask() or nil
    if task == nil then
        return false
    end
    if task.taskType == "CatchCombinePipeTask" then
        return task.state == CatchCombinePipeTask.STATE_PATHPLANNING or task.state == CatchCombinePipeTask.STATE_DELAY_PATHPLANNING
    elseif task.taskType == "EmptyHarvesterTask" then
        return task.state == EmptyHarvesterTask.STATE_PATHPLANNING
    end
    return false
end

-- every frame from CombineUnloaderMode:monitorTasks (server); true when it has started a move.
-- PropaineX edit (3.6.1.4): also while it plans a route to a harvester, and then getting out of the way comes first: it
-- moves at the first check (no UNSAFE_TIME), lets go of the job (the next free unloader is sent, or it is called again
-- once it waits) and, without a clear spot, drives 25 m straight.
function ADUnloaderClear.monitor(mode, dt)
    local vehicle = mode.vehicle
    local planning = mode.state ~= mode.STATE_WAIT_TO_BE_CALLED and ADUnloaderClear.isPlanning(vehicle)
    if g_server == nil or (mode.state ~= mode.STATE_WAIT_TO_BE_CALLED and not planning) then
        mode.clearUnsafeTime = 0
        return false
    end
    mode.clearCheckTimer = (mode.clearCheckTimer or 0) + dt
    if mode.clearCheckTimer < ADUnloaderClear.CHECK_INTERVAL then
        return false
    end
    local elapsed = mode.clearCheckTimer
    mode.clearCheckTimer = 0
    if mode.clearCooldownUntil ~= nil and (g_time or 0) < mode.clearCooldownUntil then
        return false
    end
    if vehicle.lastSpeedReal ~= nil and vehicle.lastSpeedReal * 3600 > ADUnloaderClear.MAX_SPEED then
        return false
    end
    local x, _, z = getWorldTranslation(vehicle.components[1].node)
    local harvesters = isOnField(x, z) and ADUnloaderClear.getHarvesters(vehicle) or {}
    if #harvesters == 0 then
        mode.clearUnsafeTime = 0
        return false
    end
    local fruits = ADUnloaderClear.getFruits(harvesters)
    local danger = ADUnloaderClear.getDanger(vehicle, harvesters, fruits)
    if danger == nil then
        mode.clearUnsafeTime = 0
        return false
    end
    mode.clearUnsafeTime = (mode.clearUnsafeTime or 0) + elapsed
    if not planning and mode.clearUnsafeTime < ADUnloaderClear.UNSAFE_TIME then
        return false
    end
    mode.clearUnsafeTime = 0
    local tx, tz, dirX, dirZ = ADUnloaderClear.findSafeSpot(vehicle, harvesters, fruits)
    if planning then
        ADUnloaderClear.start(mode, tx, tz, dirX, dirZ, true)
        mode.combine = nil
        mode.followingUnloader = nil
        mode.targetUnloader = nil
        return true
    end
    if tx == nil then
        ADUnloaderClear.onMoveFailed(vehicle)
        return false
    end
    AutoDrive.debugPrint(vehicle, AutoDrive.DC_COMBINEINFO, "ADUnloaderClear: in the way of a harvester (%s), moving to %.0f %.0f", danger, tx, tz)
    ADUnloaderClear.start(mode, tx, tz, dirX, dirZ)
    return true
end

function ADUnloaderClear.start(mode, x, z, dirX, dirZ, straightFallback)
    local vehicle = mode.vehicle
    -- not idle while moving, or the harvest manager could assign it and get no answer
    ADHarvestManager:unregisterAsUnloader(vehicle)
    vehicle.ad.specialDrivingModule:releaseVehicle()
    vehicle.ad.taskModule:abortAllTasks()
    local target = x ~= nil and {x = x, y = terrainY(x, z), z = z} or nil
    local direction = dirX ~= nil and {x = dirX, z = dirZ} or nil
    mode.activeTask = MoveClearOfHarvesterTask:new(vehicle, target, direction, straightFallback)
    mode.state = mode.STATE_MOVE_CLEAR
    mode.moveClearCombine = nil -- od.87: only clearApproach sets it (cover stays open)
    vehicle.ad.taskModule:addTask(mode.activeTask)
end

-- PropaineX edit (3.6.0.4): after no path to a harvester: to the closest safe spot at least minDistance away, else
-- minDistance straight ahead (MoveClearOfHarvesterTask straight fallback); then it waits for a call again
function ADUnloaderClear.moveAside(mode, minDistance)
    local vehicle = mode.vehicle
    local harvesters = ADUnloaderClear.getHarvesters(vehicle)
    local fruits = ADUnloaderClear.getFruits(harvesters)
    local x, z, dirX, dirZ = ADUnloaderClear.findSafeSpot(vehicle, harvesters, fruits, minDistance)
    ADUnloaderClear.start(mode, x, z, dirX, dirZ, true)
end

-- PropaineX edit (od.55): stuck at a standing harvester with nothing falling in (FollowCombineTask): drive FORWARD
-- round it (path finder, field only, the harvester is an obstacle) to GO_AROUND_BEHIND m behind its tail, facing its
-- way; never reverses (no straight fallback). Then it waits for a call and starts the approach over. No path: it waits
-- for a call where it is.
ADUnloaderClear.GO_AROUND_BEHIND = 25 -- m behind the harvester's tail
function ADUnloaderClear.goAround(mode, combine)
    local node = combine.ad.ADRootNode
    local _, halfL = AutoDrive.getHarvesterHalfSize(combine)
    local x, _, z = AutoDrive.localToWorld(combine, 0, 0, -(halfL + ADUnloaderClear.GO_AROUND_BEHIND), node)
    local dirX, _, dirZ = AutoDrive.localDirectionToWorld(combine, 0, 0, 1, node)
    ADUnloaderClear.start(mode, x, z, dirX, dirZ, false)
    mode.activeTask.harvester = combine
    mode.activeTask.stayOnField = true
end

-- PropaineX edit (od.62): no grain falling in beside a standing harvester and the truck can't fix it by moving along
-- its lane: go ROUND THE HARVESTER (forward only), never a loop out away from it (at a field edge that is the forest).
-- Legs: GO_ROUND_AHEAD m ahead of its front, then GO_ROUND_SIDE m out beside its other side facing back, then
-- GO_AROUND_BEHIND m behind its tail facing its way. Field only. The harvester starts rolling: it gives up and the
-- normal chase takes over. No path: it waits for a call and tries again later.
ADUnloaderClear.GO_ROUND_AHEAD = 15 -- m ahead of the harvester's front
ADUnloaderClear.GO_ROUND_SIDE = 8   -- m out from its side, on the side away from the truck
function ADUnloaderClear.goRoundHarvester(mode, combine, side)
    local node = combine.ad.ADRootNode
    local halfW, halfL = AutoDrive.getHarvesterHalfSize(combine)
    local far = -(side or 1)
    local function leg(lx, lz, dz, dx)
        local x, _, z = AutoDrive.localToWorld(combine, lx, 0, lz, node)
        local fx, _, fz = AutoDrive.localDirectionToWorld(combine, dx or 0, 0, dz, node)
        return {target = {x = x, y = terrainY(x, z), z = z}, direction = {x = fx, z = fz}}
    end
    local first = leg(0, halfL + ADUnloaderClear.GO_ROUND_AHEAD, 0, far)
    ADUnloaderClear.start(mode, first.target.x, first.target.z, first.direction.x, first.direction.z, false)
    local task = mode.activeTask
    task.harvester = combine
    task.stayOnField = true
    task.abortIfRolls = true
    task.legs = {
        leg(far * (halfW + ADUnloaderClear.GO_ROUND_SIDE), 0, -1),
        leg(0, -(halfL + ADUnloaderClear.GO_AROUND_BEHIND), 1),
    }
end

local function getMode(vehicle)
    return vehicle ~= nil and vehicle.ad ~= nil and vehicle.ad.modes ~= nil and vehicle.ad.modes[AutoDrive.MODE_UNLOAD] or nil
end

function ADUnloaderClear.onMoveDone(vehicle)
    local mode = getMode(vehicle)
    if mode ~= nil then
        mode.clearFails = 0
        mode.clearCooldownUntil = (g_time or 0) + ADUnloaderClear.MOVE_COOLDOWN
    end
end

function ADUnloaderClear.onMoveFailed(vehicle)
    local mode = getMode(vehicle)
    if mode == nil then
        return
    end
    mode.clearFails = (mode.clearFails or 0) + 1
    if mode.clearFails >= ADUnloaderClear.MAX_FAILS then
        mode.clearFails = 0
        mode.clearCooldownUntil = (g_time or 0) + ADUnloaderClear.FAIL_COOLDOWN
    else
        mode.clearCooldownUntil = (g_time or 0) + ADUnloaderClear.MOVE_COOLDOWN
    end
end

-- PropaineX edit (od.56): never REVERSE into the area in front of the harvester being unloaded (its path ahead and,
-- at the end of a row, where it swings round). Reversing anywhere else is fine. Before every reverse step of a combine
-- unloader: if any corner of the truck or a trailer is in that area now, or would be after REVERSE_LOOK m more of
-- reversing, it stops and holds still until the harvester has passed (the area moves on with it), then carries on.
-- The area: from the harvester's front, FRONT_LENGTH m ahead, its half width + FRONT_SIDE m to each side, in the
-- harvester's own frame (so when it turns, the area turns with it).
ADUnloaderClear.FRONT_LENGTH = 30   -- m ahead of the harvester's front
ADUnloaderClear.FRONT_SIDE = 6      -- m beyond its half width on each side
ADUnloaderClear.REVERSE_LOOK = 4    -- m of reversing looked ahead
ADUnloaderClear.RELEASE_LOOK = 10   -- m looked ahead before a HELD unloader may reverse again (no stop-go at the edge)
ADUnloaderClear.FRONT_RANGE = 80    -- m: harvesters further away than this are not looked at

function ADUnloaderClear.isInFront(combine, x, z)
    local lx, _, lz = AutoDrive.worldToLocal(combine, x, 0, z, combine.ad.ADRootNode)
    local halfW, halfL = AutoDrive.getHarvesterHalfSize(combine)
    return lz > halfL and lz < halfL + ADUnloaderClear.FRONT_LENGTH and math.abs(lx) < halfW + ADUnloaderClear.FRONT_SIDE
end

-- the harvester this unloader works for, while AutoDrive drives it in "unload combine" mode
function ADUnloaderClear.getWorkCombine(vehicle)
    local mode = getMode(vehicle)
    local state = vehicle ~= nil and vehicle.ad ~= nil and vehicle.ad.stateModule or nil
    if mode == nil or mode.combine == nil or state == nil or state:getMode() ~= AutoDrive.MODE_UNLOAD then
        return nil
    end
    local combine = mode.combine
    if combine.ad == nil or combine.components == nil or combine.components[1] == nil then
        return nil
    end
    return combine
end

-- true: the next bit of reversing would put (or keeps) the train in front of the harvester -> stop and hold
function ADUnloaderClear.reverseIntoFront(vehicle, holding)
    local combine = ADUnloaderClear.getWorkCombine(vehicle)
    if combine == nil or AutoDrive.getDistanceBetween(vehicle, combine) > ADUnloaderClear.FRONT_RANGE then
        return false
    end
    local units = AutoDrive.getAllUnits(vehicle) or {vehicle}
    for _, unit in pairs(units) do
        if unit.components ~= nil and unit.components[1] ~= nil and unit.size ~= nil then
            local node = unit.components[1].node
            local hw, hl = (unit.size.width or 0) / 2, (unit.size.length or 0) / 2
            for _, c in ipairs({{-hw, hl}, {hw, hl}, {-hw, -hl}, {hw, -hl}}) do
                local look = holding and ADUnloaderClear.RELEASE_LOOK or ADUnloaderClear.REVERSE_LOOK
                for back = 0, look do -- every meter: a coarser step could jump over the area's edge
                    local x, _, z = localToWorld(node, c[1], 0, c[2] - back)
                    if ADUnloaderClear.isInFront(combine, x, z) then
                        return true, combine
                    end
                end
            end
        end
    end
    return false
end
