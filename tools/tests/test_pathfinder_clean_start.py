"""A new path search starts clean after an aborted one, with either path finder: on Custom an abort used to leave
dubinsDone set, so every later search finished without building its waypoints and the path stayed empty."""
import os
import run_undo_test as t

s = t.make_runtime(True)
s.execute(t.read(os.path.join(t.MOD, "scripts", "Modules", "PathFinderModule.lua")))
s.execute("""
    AutoDrive.debugPrint = function() end
    AutoDrive.DC_PATHINFO = 1
    AutoDrive.isEditorModeEnabled = function() return false end
    AutoDrive.getDriverRadius = function() return 9 end
    ADScheduler = {removePathfinderVehicle = function() end}
    ADDubins = {new = function() return {} end}
    VEHICLE = {size = {height = 3}}
    PATHFINDER = 0  -- the Pathfinder setting: 0 Custom, 1 A*
    AutoDrive.getSetting = function(name) if name == "Pathfinder" then return PATHFINDER end; return 1 end

    -- the state a search is left in when it has reached its target: startPathPlanningTo cleared smoothDone, the
    -- grid search set isFinished; the next update builds the waypoints (the builders are stubbed, they need the map)
    function found(pf)
        BUILT = 0
        pf.startCell = {x = 0, z = 0, direction = 0}
        pf.isFinished = true
        pf.smoothDone = false
        local build = function(self) BUILT = BUILT + 1; self.wayPoints = {{x = 1, z = 2}, {x = 3, z = 4}}; self.smoothDone = true end
        pf.createWayPoints, pf.createWayPointsNew = build, build
        pf:update(16)
    end

    function search(pathfinder, abortFirst)
        PATHFINDER = pathfinder
        PF = PathFinderModule:new(VEHICLE)
        if abortFirst then PF:abort() end
        PF:reset()  -- what every task does before it starts a search
        found(PF)
    end
""")

# Custom, nothing aborted: the found path is built
s.execute("search(0, false)")
assert s.eval("PF.isNewPF") is False
assert s.eval("PF:hasFinished()") and s.eval("BUILT") == 1 and s.eval("#PF:getPath()") == 2
# Custom, after an aborted search: the next found path is built too (was empty: dubinsDone stayed set)
s.execute("search(0, true)")
assert s.eval("PF:hasFinished()")
# CATCH-050 Custom: a path found after an aborted search is the path that gets driven
assert s.eval("BUILT") == 1 and s.eval("#PF:getPath()") == 2, (s.eval("BUILT"), s.eval("#PF:getPath()"))
# and after several aborts in a row
s.execute("PATHFINDER = 0; PF = PathFinderModule:new(VEHICLE); for i = 1, 3 do PF:abort(); PF:reset() end; found(PF)")
# CATCH-050 Custom: several aborted searches leave nothing behind either
assert s.eval("#PF:getPath()") == 2

# A*: unchanged, with and without an aborted search before
s.execute("search(1, false)")
assert s.eval("PF.isNewPF") is True and s.eval("#PF:getPath()") == 2
s.execute("search(1, true)")
# CATCH-050 A*: a path found after an aborted search is the path that gets driven
assert s.eval("BUILT") == 1 and s.eval("#PF:getPath()") == 2
# A*: a Dubins path found close to the target is driven as found, not built again from the grid
s.execute("""
    PATHFINDER = 1; PF = PathFinderModule:new(VEHICLE); PF:reset()
    DUBINS = {{x = 5, z = 6}, {x = 7, z = 8}, {x = 9, z = 10}}
    found(PF)  -- sets up the stubs; then the Dubins result as update leaves it
    BUILT = 0; PF.dubinsDone = true; PF.wayPoints = DUBINS; PF.isFinished = true; PF.smoothDone = false
    PF:update(16)
""")
# CATCH-050 A*: the Dubins path is driven as found
assert s.eval("PF:hasFinished()") and s.eval("BUILT") == 0 and s.eval("PF:getPath() == DUBINS")

print("OK: a new path search starts clean after an aborted one, Custom and A*")
