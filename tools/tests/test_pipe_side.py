"""Physical pipe-side regression tests; engine transforms are doubles, not game physics."""
from pathlib import Path
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
AutoDrive={CHASEPOS_LEFT=1,CHASEPOS_RIGHT=-1,CHASEPOS_REAR=3,MODE_UNLOAD=1}
AbstractTask={}; AbstractMode={}
ADInheritsFrom=function() return {} end
AutoDrive.sign=function(x) return x>0 and 1 or x<0 and -1 or 0 end
getWorldTranslation=function(n) return n.x,0,n.z end
AutoDrive.worldToLocal=function(c,x,y,z,node)
    -- Deliberately different pipe-root and travel frames.
    local h=c.h+(node==c.pipeRoot and math.pi or 0)
    x=x-c.x; z=z-c.z
    return x*math.cos(h)-z*math.sin(h),y,x*math.sin(h)+z*math.cos(h)
end
function world(c,x,z)
    return {x=c.x+x*math.cos(c.h)+z*math.sin(c.h),
            z=c.z-x*math.sin(c.h)+z*math.cos(c.h)}
end
function fixture(h,side)
    C={x=100,z=200,h=h,size={width=4,length=10},ad={isHarvester=true},
       spec_pipe={currentState=2},out=true,pipeRoot={}}
    C.ad.ADRootNode={}; C.ad.pipeRoot=C.pipeRoot
    C.ad.storedPipeSide=-side -- stale legacy cache must not determine travel side
    C.tip=world(C,side*8,2)
    C.spec_dischargeable={dischargeNodes={{node=C.tip}}}
    V={size={width=3,length=8},ad={}}
    MODE=setmetatable({combine=C,vehicle=V},{__index=CombineUnloaderMode})
    F=setmetatable({combine=C,vehicle=V,chaseSide=3,chasePos=world(C,-side*8,-10)},
                   {__index=FollowCombineTask})
end
""")
for name in ("Utils/CombineUtil.lua", "Modes/CombineUnloaderMode.lua", "Tasks/FollowCombineTask.lua"):
    lua.execute((ROOT / "scripts" / name).read_text(encoding="utf-8"))
lua.execute("""
AutoDrive.isPipeOut=function(c) return c.out end
AutoDrive.getHarvesterHalfSize=function(c) return c.size.width/2,c.size.length/2 end
""")
cases = 0
for heading in (0, 0.4, 1.5707963267948966, 3.141592653589793, -2.4):
    for side in (1, -1):
        lua.execute(f"fixture({heading},{side})")
        # PIPE-001 the physical side in the travel frame, not the stale cache
        assert lua.eval("AutoDrive.getPipeSide(C)") == side
        # PIPE-001 not the rear waypoint
        assert lua.eval("F:getPipeSide()") == side  # rear waypoint is on opposite side
        lua.execute(f"V.components={{{{node=world(C,{-side*8},-20)}}}}; V.h=C.h+math.pi")
        truck_side, pipe_side, x, z = lua.eval("F:getSides()")
        # PIPE-040 beside the harvester on the other side: that side (and the pipe side)
        assert truck_side == -side and pipe_side == side and abs(z + 20) < 1e-9
        # PIPE-041 waiting behind, offset to the pipe side
        assert abs(lua.eval("MODE:getRearChaseOffsetX(false,false)") - side * 4.5) < 1e-9
        lua.execute("C.spec_pipe.currentState=0; C.tip=world(C,0.1,1); C.spec_dischargeable.dischargeNodes[1].node=C.tip")
        # PIPE-001 folding keeps the side
        assert lua.eval("AutoDrive.getPipeSide(C)") == side
        lua.execute("C.out=false; C.spec_pipe.currentState=1")
        # PIPE-001 folded keeps the side
        assert lua.eval("AutoDrive.getPipeSide(C)") == side
        cases += 1

lua.execute("fixture(0,1)")
# PIPE-041 pipe lane blocked: behind the center
assert lua.eval("MODE:getRearChaseOffsetX(true,false)") == 0
lua.execute("fixture(0,-1)")
# PIPE-041 pipe lane blocked on the right
assert lua.eval("MODE:getRearChaseOffsetX(false,true)") == 0
lua.execute("fixture(0,1); C.spec_pipe.currentState=0; C.tip=world(C,0.4,1); C.spec_dischargeable.dischargeNodes[1].node=C.tip")
# PIPE-009 not learned and the outlet within 0.5 m of the center line: no side
assert lua.eval("AutoDrive.getPipeSide(C)") == 0
# PIPE-009 no side for the task either
assert lua.eval("F:getPipeSide()") is None
# PIPE-041 unknown side: behind the center
assert lua.eval("MODE:getRearChaseOffsetX(false,false)") == 0
lua.execute("C.spec_pipe.currentState=2; C.tip.x=C.x+0.1")
# PIPE-008 no side learned from the center line
assert lua.eval("AutoDrive.getPipeSide(C)") == 0  # don't learn a centerline sign
lua.execute("fixture(0,1); V.components={{node=world(C,0.1,-20)}}")
# PIPE-040 behind the center line: neither side
assert lua.eval("F:getSides()")[0] == 0
lua.execute("V.components[1].node=world(C,-0.1,-20)")
# PIPE-040 on the other side of the center line too
assert lua.eval("F:getSides()")[0] == 0

# Exercise the real chase-target selector, including its standing/planning
# exception, rather than testing only the offset helper.
lua.execute("""
fixture(0,1); C.out=false; C.ad.noMovementTimer={elapsedTime=5000}
C.tip=world(C,0.2,2); C.spec_dischargeable.dischargeNodes[1].node=C.tip -- side unknown: outlet on the center line
local sensor={setSwathDetection=function() end,pollInfo=function() return false end}
AutoDrive.getCombineSensors=function() return setmetatable({},{__index=function() return sensor end}) end
AutoDrive.getSetting=function() return false end
AutoDrive.getNextFreeDischargeableUnit=function() return 1,1 end
AutoDrive.createWayPointRelativeToVehicle=function(c,x,z) return world(c,x,z) end
MODE.getSideChaseOffsetX=function() return 8 end
MODE.getSideChaseOffsetZ=function() return 0 end
MODE.getRearChaseOffsetZ=function() return -45 end
MODE.getPipeSlopeCorrection=function() return 0 end
MODE.getAngleToChasePos=function() return 0 end
MODE.isUnloaderOnCorrectSide=function() return true end
local target,side=MODE:getPipeChasePosition(true)
-- PIPE-041 a standing harvester with a folded pipe: behind its center while planning
assert(side==AutoDrive.CHASEPOS_REAR and target.x==C.x)
C.tip=world(C,1.26,-1); C.spec_dischargeable.dischargeNodes[1].node=C.tip -- folded beside the body (Lexion)
target,side=MODE:getPipeChasePosition(true)
-- PIPE-041 the side known from the folded outlet: beside the pipe on the pipe side while planning
assert(side==AutoDrive.CHASEPOS_LEFT and target.x-C.x>7.9)
""")

# Unknown physical side must stop before pipe running or chasing, while still
# allowing the existing front-strip clearance to take priority.
lua.execute("""
fixture(0,1); C.out=false
C.tip=world(C,0.3,2); C.spec_dischargeable.dischargeNodes[1].node=C.tip -- side unknown: outlet on the center line
F.stuckTimer={timer=function() end}; F.angleWrongTimer=F.stuckTimer
STOPS=0; CLEARS=0; UNSAFE=false
V.ad.specialDrivingModule={stopVehicle=function() STOPS=STOPS+1 end,update=function() end}
ADUnloaderClear={clearApproach=function() CLEARS=CLEARS+1; return UNSAFE end}
F.updatePipeRun=function() error('unknown side must not drive') end
F:updatePipeLock(100)
-- PIPE-005 unknown side: stops, the front check still first
assert(STOPS==1 and CLEARS==1)
UNSAFE=true; F:updatePipeLock(100)
-- PIPE-005 an unsafe front: the clearance takes over, no stop here
assert(STOPS==1 and CLEARS==2)
""")
# od.89: three strips (box 4 m + 1 m each side = 6 m -> 2 m each; center strip |x| <= 1 m)
lua.execute("fixture(0,1)")
# PIPE-008 three strips: center
assert lua.eval("AutoDrive.getHarvesterStrip(C,0.9)") == 0
# PIPE-008 left strip
assert lua.eval("AutoDrive.getHarvesterStrip(C,1.1)") == 1
# PIPE-008 right strip
assert lua.eval("AutoDrive.getHarvesterStrip(C,-1.1)") == -1
# PIPE-008 beyond the strips
assert lua.eval("AutoDrive.getHarvesterStrip(C,-9)") == -1
# PIPE-008 the strips cover the width plus 1 m each side
assert abs(lua.eval("select(2, AutoDrive.getHarvesterStripEdges(C))") - 3) < 1e-9
lua.execute("V.components={{node=world(C,1.5,-20)}}")
# PIPE-040 1.5 m off center behind a 4 m harvester (od.89: the left strip) is on neither side
assert lua.eval("F:getSides()")[0] == 0
lua.execute("V.components={{node=world(C,-1.9,-20)}}")
# PIPE-040 just inside the half width on the other side: neither side either
assert lua.eval("F:getSides()")[0] == 0
lua.execute("V.components={{node=world(C,2.1,-20)}}")
# PIPE-040 just outside the half width: that side
assert lua.eval("F:getSides()")[0] == 1
# od.89: the joint's strip decides, even with the pipe folded and the tip on the other side
joints = 0
for heading in (0, 0.4, 1.5707963267948966, 3.141592653589793, -2.4):
    for side in (1, -1):
        lua.execute(f"fixture({heading},{side}); C.out=false; C.tip=world(C,{-side}*3,0); C.spec_dischargeable.dischargeNodes[1].node=C.tip")
        lua.execute(f"C.spec_pipe.nodes={{{{node=world(C,{side}*1.6,2)}}}}")
        # PIPE-008 the joint's strip decides
        assert lua.eval("AutoDrive.getPipeSide(C)") == side
        joints += 1
# joint in the center strip, unfold side not readable (no states): falls back to the deployed outlet
lua.execute("fixture(0,-1); C.spec_pipe.nodes={{node=world(C,0.2,2)}}")
# PIPE-008 joint in the center: the deployed outlet decides
assert lua.eval("AutoDrive.getPipeSide(C)") == -1

# od.90: joint approach must apply the trailer Z offset so the trailer (not the cab) lines up under the pipe joint
lua.execute("""
fixture(0, 1); C.out = false; C.spec_pipe.currentState = 1
C.ad.noMovementTimer = {elapsedTime = 5000}
C.spec_pipe.nodes = {{node = world(C, 1.33, -2.45)}}
V.x, V.z, V.h = C.x + 8, C.z - 25, 0
V.pipeRoot = {}
V.components = {{node = {x = V.x, z = V.z}}}
C.components = {{node = {x = C.x, z = C.z}}}
local fillNode = {x = V.x, z = V.z - 9} -- trailer fill node 9 m behind cab
AutoDrive.getNextFreeDischargeableUnit = function() return 1, fillNode end
AutoDrive.getSetting = function() return 0 end
MODE.getSideChaseOffsetX = function() return 8 end
MODE.getSideChaseOffsetZ = function() return 6 end
MODE.getRearChaseOffsetZ = function() return -45 end
MODE.getPipeSlopeCorrection = function() return 0 end
MODE.getAngleToChasePos = function() return 0 end
MODE.isUnloaderOnCorrectSide = function() return true end
MODE.getDistanceToCombine = function() return 25 end
local target, side = MODE:getPipeChasePosition(true)
-- Expected Z: jointZ (-2.45) + (-vehicleZOffsetToTarget = +9) + vehicle.size.length/2 (+4) = +10.55
assert(side == AutoDrive.CHASEPOS_LEFT, "expected left side, got " .. tostring(side))
-- PIPE-006 the trailer's fill point lines up with the joint
assert(math.abs((target.z - C.z) - 10.55) < 1e-6, "expected trailer-offset Z +10.55, got " .. tostring(target.z - C.z))
""")

# od.90: EmptyHarvesterTask must not deadlock on a Courseplay combine waiting for discharge when pipe is settled
lua.execute((ROOT / "scripts" / "Tasks" / "EmptyHarvesterTask.lua").read_text(encoding="utf-8"))
lua.execute("""
Dischargeable = {DISCHARGE_STATE_OFF = 0, DISCHARGE_STATE_OBJECT = 1}
g_currentMission = {nodeToObject = {}}
AutoDriveTON = {}
function AutoDriveTON:new()
    local o = {elapsedTime = 0}
    function o:timer(cond, limit, dt)
        if cond then self.elapsedTime = self.elapsedTime + (dt or 0) else self.elapsedTime = 0 end
        self.isDone = cond and self.elapsedTime >= (limit or 0)
    end
    function o:done() return self.isDone == true end
    return o
end
local cNode = {x = 0, z = 0}
g_currentMission.nodeToObject[cNode] = true
local comb = {
    components = {{node = cNode}},
    spec_pipe = {currentState = 0}, -- pipe moving first
    ad = {isHarvester = true, noMovementTimer = {elapsedTime = 0}, driveForwardTimer = {elapsedTime = 0}},
    getDischargeState = function() return Dischargeable.DISCHARGE_STATE_OFF end,
}
local veh = {
    lastSpeedReal = 0,
    components = {{node = {x = 5, z = -5}}},
    ad = {
        drivePathModule = {isTargetReached = function() return true end, update = function() end},
        specialDrivingModule = {stopVehicle = function() end, update = function() end},
        pathFinderModule = {abort = function() end},
    }
}
AutoDrive.getIsCPActive = function() return true end
AutoDrive.debugPrint = function() end
EmptyHarvesterTask.create = function(self) return setmetatable({}, {__index = self}) end
local task = EmptyHarvesterTask:new(veh, comb)
task.state = EmptyHarvesterTask.STATE_DRIVING
local started = 0
task.startUnloading = function() started = started + 1 end
-- While pipe is moving (currentState == 0), hold and do not time out
for i = 1, 5 do task:update(1000) end
-- PIPE-007 a Courseplay combine: waits while the pipe moves
assert(started == 0, "must keep waiting while pipe is moving")
-- Once pipe settles (currentState == 2) and still not discharging, hand off after WAITING_FOR_PIPE_TIMEOUT
comb.spec_pipe.currentState = 2
for i = 1, 3 do task:update(1000) end
-- PIPE-007 hands over 3 s after the pipe settled
assert(started == 1, "must hand off to startUnloading after CP pipe timeout, got " .. tostring(started))
""")

print(f"PASS: {cases} rotated left/right layouts; folding, stale cache, rear targets, blocked lanes, centerline and unknown-side holds; od.89 strips, {joints} joint layouts, od.90 jointZ trailer offset & CP pipe timeout")
