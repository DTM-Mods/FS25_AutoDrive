"""od.92: the unloader comes up on the pipe side, pulls all the way up under the pipe and stays there.

Runs the REAL code paths the older tests mocked, in Lua 5.1 (lupa): the real pipe side (CombineUtil getPipeSide,
isPipeOut, isPipeMoving, the strips), the real front strip and clearApproach (UnloaderClear, with a harvest manager
stub and the real task module / move-aside task), the real CombineUnloaderMode (getUnloaderOnSide,
isUnloaderOnCorrectSide, getRearChaseOffsetX, getPipeChasePosition) and FollowCombineTask (getSides, updatePipeLock).
Engine transforms are doubles (2D, heading h); driving itself is not simulated (see test_unloader_sim.py).

Harvesters: pipe tips 6.8 m (X9-like), 8 m (CR11-like) and 10.6 m (Lexion-like) out with 12.2 and 13.8 m headers,
a pipe-node beet harvester (Ropa-like, pipe on the right) and a forage harvester; rigs: a semi (7 m tractor, 13.6 m
trailer) and a tractor and cart (5.5 m tractor, 9 m cart); after a server restart (no side learned yet); two
unloaders. Each check prints ok / FAIL; the exit code is 1 when any failed.
"""
import sys
from pathlib import Path

from lupa.lua51 import LuaError, LuaRuntime

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
AutoDrive = {MODE_UNLOAD=1, CHASEPOS_LEFT=1, CHASEPOS_RIGHT=-1, CHASEPOS_REAR=3, CHASEPOS_FRONT=4,
    CHASEPOS_UNKNOWN=0, CHASEPOS_AUTO=0, DC_COMBINEINFO=1}
NetworkNode={}; Sprayer={}; Utils={overwrittenFunction=function(original) return original end}
MathUtil = {vector2Length=function(x,z) return math.sqrt(x*x+z*z) end}
ADInheritsFrom = function(base)
    local c = {}; c.__index=c; setmetatable(c,{__index=base})
    c.create=function() return setmetatable({},c) end; return c
end
AbstractMode = {}
-- 2D doubles: a node is a table with x, z and heading h (0 = +z forward, local +x = left = world +x)
getWorldTranslation=function(n) return n.x,0,n.z end
worldToLocal=function(n,x,y,z)
    local dx,dz=x-n.x,z-n.z; local h=n.h or 0
    return dx*math.cos(h)-dz*math.sin(h),y,dx*math.sin(h)+dz*math.cos(h)
end
localToWorld=function(n,x,y,z)
    local h=n.h or 0; return n.x+x*math.cos(h)+z*math.sin(h),y,n.z-x*math.sin(h)+z*math.cos(h)
end
localDirectionToWorld=function(n,x,y,z)
    local h=n.h or 0; return x*math.cos(h)+z*math.sin(h),y,-x*math.sin(h)+z*math.cos(h)
end
entityExists=function() return true end
getTerrainHeightAtWorldPos=function() return 0 end
LOG = {}
Logging={info=function(f, ...) table.insert(LOG, string.format(f, ...)) end, error=function() end, warning=function() end}
ADDiag={name=function(v) return v and v.name or '?' end}
g_server={}; g_time=0; g_currentMission={terrainRootNode=1,nodeToObject=setmetatable({},{__index=function() return true end})}
CombineUnloaderMode={}
Queue={new=function() return {items={},Clear=function(s) s.items={} end,
    Enqueue=function(s,v) table.insert(s.items,v) end} end}
Dischargeable={DISCHARGE_STATE_OFF=0, DISCHARGE_STATE_OBJECT=1}
""")
for name in ("Utils/UtilFuncs.lua", "Utils/CollisionDetectionUtils.lua", "Utils/AutoDriveTON.lua",
             "Tasks/AbstractTask.lua", "Modules/TaskModule.lua", "Manager/UnloaderEscape.lua",
             "Manager/UnloaderClear.lua", "Tasks/MoveClearOfHarvesterTask.lua", "Utils/CombineUtil.lua",
             "Modes/CombineUnloaderMode.lua", "Tasks/CatchCombinePipeTask.lua", "Tasks/FollowCombineTask.lua"):
    lua.execute((ROOT / "scripts" / name).read_text(encoding="utf-8"))
lua.execute("""
AutoDrive.debugPrint=function() end
AutoDrive.selectVehicleNode=function(v,node) return node or v.components[1].node end
AutoDrive.getFrontToolWidth=function(v) return v.headerWidth or 0 end
AutoDrive.getTractorTrainLength=function(v) return v.trainLength or 20 end
AutoDrive.checkIsOnField=function() return true end
AutoDrive.getSetting=function(name) if name == 'activeUnloading' then return true end return false end
AutoDrive.createWayPointRelativeToVehicle=function(c,x,z) local wx,_,wz=localToWorld(c.ad.ADRootNode,x,0,z) return {x=wx,y=0,z=wz} end
CatchCombinePipeTask.debugMsg=function() end
FollowCombineTask.debugMsg=function() end
UNREGISTERED=0
ADHarvestManager={harvesters={},unregisterAsUnloader=function() UNREGISTERED=UNREGISTERED+1 end}

function obj(name,x,z,w,l)
    local v={name=name,x=x,z=z,h=0,size={width=w,length=l,lengthOffset=0},ad={},lastSpeedReal=0}
    v.components={{node=v}}; v.ad.ADRootNode=v
    v.getRootVehicle=function(s) return s end
    return v
end
-- a node at (lx, lz) in the harvester's frame
function at(c,lx,lz) local x,_,z=localToWorld(c,lx,0,lz) return {x=x,z=z,h=c.h} end

-- a combine with a grain tank: body w x l, header headerW, pipe tip at (tipX, tipZ) when out, outlet at
-- (foldX, foldZ) when folded; joint = pipe node position (nil: no pipe nodes, e.g. Lexion, X9, S7, CR11)
function combine(t)
    local c=obj(t.name or 'combine',0,0,t.w or 4,t.l or 11.1)
    c.headerWidth=t.header or 12.2
    c.ad.isHarvester=true; c.ad.isChopper=t.chopper or false
    c.ad.noMovementTimer={elapsedTime=t.standing and 5000 or 0}
    c.lastSpeedReal=t.standing and 0 or 6/3600
    c.tipX,c.tipZ,c.foldX,c.foldZ=t.tipX or 8,t.tipZ or 1,t.foldX or 1.26,t.foldZ or -1
    c.outlet={x=0,z=0}
    c.spec_combine={}; c.spec_pipe={currentState=1}
    c.spec_dischargeable={dischargeNodes={{node=c.outlet}}}
    c.getPipeDischargeNodeIndex=function() return 1 end
    c.getIsDischargeNodeActive=function(self) return self.pipeOut end
    if t.joint ~= nil then c.spec_pipe.nodes={{node=at(c,t.joint,2)}} end
    setPipe(c,t.out)
    return c
end
-- out: 'out' (unfolded, settled), 'moving' (swinging, outlet between), anything else folded
function setPipe(c,state)
    local p
    if state=='out' then c.pipeOut=true; c.spec_pipe.currentState=2; p=at(c,c.tipX,c.tipZ)
    elseif state=='moving' then c.pipeOut=false; c.spec_pipe.currentState=0; p=at(c,(c.tipX+c.foldX)/2,(c.tipZ+c.foldZ)/2)
    else c.pipeOut=false; c.spec_pipe.currentState=1; p=at(c,c.foldX,c.foldZ) end
    c.outlet.x,c.outlet.z=p.x,p.z
end

-- a rig with its trailer's fill point (center) at (lx, lz) in the harvester's frame, facing the harvester's way
RIGS={semi={cab=7,cabW=2.55,trailer=13.6,trailerW=2.55,cabToFill=9.3},
      cart={cab=5.5,cabW=2.6,trailer=9,trailerW=3,cabToFill=7.5}}
function rig(name,kind,c,lx,lz)
    local r=RIGS[kind]
    local p=at(c,lx,lz+r.cabToFill); local q=at(c,lx,lz)
    local v=obj(name,p.x,p.z,r.cabW,r.cab); v.h=c.h
    local t=obj(name..' trailer',q.x,q.z,r.trailerW,r.trailer); t.h=c.h
    v.units={v,t}; v.trailer=t
    v.trainLength=r.cab+r.trailer
    local mode=setmetatable({vehicle=v,tractorTrainLength=v.trainLength},{__index=CombineUnloaderMode})
    v.ad.modes={[1]=mode}; v.mode=mode
    v.ad.specialDrivingModule={stopVehicle=function() v.stops=(v.stops or 0)+1 end,update=function() end,
        releaseVehicle=function() end,isBlocked=false}
    v.ad.drivePathModule={update=function() v.drives=(v.drives or 0)+1 end}
    v.ad.pathFinderModule={abort=function() end}
    v.ad.taskModule=setmetatable({tasks=Queue:new(),onTaskChange=function() end},{__index=ADTaskModule})
    return v
end
AutoDrive.getAllImplements=function(v) return v.units or {v} end
AutoDrive.getAllUnits=AutoDrive.getAllImplements
AutoDrive.getVehicleDimensions=function(v) return v.size.width,v.size.length end

function entries(c) return {{harvester=c,root=c,frame=c,width=ADUnloaderClear.getWorkWidth(c,c)}} end
function danger(v,c,route)
    local _,why=ADUnloaderClear.getApproachDanger(v,entries(c),route,1)
    return why
end
-- the cab moved straight back along the lane (the trailer with it), as when coming up the pipe lane
function back(v,c,d)
    for _,u in ipairs(v.units) do local p=at(c,0,0); local lx,_,lz=worldToLocal(c,u.x,0,u.z)
        local q=at(c,lx,lz-d); u.x,u.z=q.x,q.z end
end
ADUnloaderClear.findSafeSpot=function() return 60,-40,0,1 end
""")

TIPS = (("X9-like", 6.8, 2.0), ("CR11-like", 8.0, 1.0), ("Lexion-like", 10.6, 1.0))
HEADERS = (12.2, 13.8)
RIGS = ("semi", "cart")

failed = []
count = 0


def check(name, code):
    global count
    count += 1
    try:
        lua.execute(code)
        print("ok    " + name)
    except LuaError as e:
        failed.append(name)
        print("FAIL  " + name + "\n      " + str(e).splitlines()[0])


# ---------------------------------------------------------------------------------------------------------------
# CATCH-036: the own unloader in the pipe lane is never "in front"
# ---------------------------------------------------------------------------------------------------------------
for label, tip_x, tip_z in TIPS:
    for header in HEADERS:
        for kind in RIGS:
            # CATCH-036 under the pipe beside a moving harvester: not in the strip
            check(f"{label} {header} m header, {kind} under the tip: not in front", f"""
                C=combine{{tipX={tip_x},tipZ={tip_z},header={header},out='out'}}
                V=rig('truck','{kind}',C,{tip_x},{tip_z}); V.mode.combine=C
                local why=danger(V,C)
                assert(why==nil, 'CATCH-036 own unloader under the pipe is not in front, got '..tostring(why))
            """)
            # CATCH-036 coming up the pipe lane: the route to the pipe does not cross the strip
            check(f"{label} {header} m header, {kind} coming up the lane: route is clear", f"""
                C=combine{{tipX={tip_x},tipZ={tip_z},header={header},out='out'}}
                V=rig('truck','{kind}',C,{tip_x},{tip_z}); V.mode.combine=C; back(V,C,14)
                local p=at(C,{tip_x},{tip_z}+9)
                local why=danger(V,C,{{{{x=p.x,z=p.z}}}})
                assert(why==nil, 'CATCH-036 route up the pipe lane is clear, got '..tostring(why))
            """)

# CATCH-036 the real clearApproach (harvest manager stub, task module, move-aside task): the job is kept
check("real clearApproach: semi under an X9-like pipe keeps the job", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','semi',C,6.8,2); V.mode.combine=C; V.mode.state=CombineUnloaderMode.STATE_ACTIVE_UNLOAD_COMBINE
    V.ad.drivePathModule.wayPoints=nil
    local moved=ADUnloaderClear.clearApproach({vehicle=V},16,false)
    assert(not moved and V.mode.combine==C and V.mode.state==CombineUnloaderMode.STATE_ACTIVE_UNLOAD_COMBINE,
        'CATCH-036 clearApproach does not send the unloader away from under the pipe')
""")
# CATCH-036 the real catch-up task: the run-up along the pipe lane hands over to the chase, no move aside
check("catch-up along the pipe lane hands over to the chase", """
    C=combine{tipX=8,tipZ=1,header=12.2,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','cart',C,8,1); V.mode.combine=C; back(V,C,12)
    V.mode.state=CombineUnloaderMode.STATE_DRIVE_TO_COMBINE
    local p=at(C,8,10); V.ad.drivePathModule.wayPoints={{x=p.x,z=p.z}}; V.ad.drivePathModule.currentWayPoint=1
    local task=CatchCombinePipeTask:new(V,C); task.state=CatchCombinePipeTask.STATE_DRIVING; task.lastState=task.state
    V.ad.taskModule.activeTask=task
    local direct=false; task.shouldChaseDirectly=function() direct=true; return true end
    task.finished=function() end
    task:update(16)
    assert(direct and V.mode.state==CombineUnloaderMode.STATE_DRIVE_TO_COMBINE and V.mode.combine==C,
        'CATCH-036 the catch-up in the pipe lane is not canceled')
""")
# CATCH-036 a second unloader sent after the first: both in the pipe lane, neither is in front
check("two unloaders: the second one coming up behind the first is not sent away", """
    C=combine{tipX=8,tipZ=1,header=12.2,out='out'}; ADHarvestManager.harvesters={C}
    A=rig('first','semi',C,8,1); A.mode.combine=C
    B=rig('second','cart',C,8,1); B.mode.combine=C; back(B,C,24)
    local p=at(C,8,10)
    assert(danger(A,C)==nil and danger(B,C,{{x=p.x,z=p.z}})==nil, 'CATCH-036 both unloaders keep the lane')
""")
# CATCH-036 forage harvester: either side is a lane, the cab level with the 15 m strip is fine
for side in (1, -1):
    check(f"forage harvester: own truck beside on side {side} with the cab ahead of the body is not in front", f"""
        C=combine{{w=3.3,l=9,header=9,chopper=true,tipX=5,out='out'}}
        V=rig('truck','semi',C,{side}*6,-3); V.mode.combine=C
        assert(danger(V,C)==nil, 'CATCH-036 forage harvester: either side is the lane')
    """)
# CATCH-036 a pipe-node beet harvester with its pipe on the right: the right lane
check("pipe-node harvester (pipe right): own truck in the right lane is not in front", """
    C=combine{w=4,l=10,header=6,joint=-1.6,tipX=-8.5,tipZ=0,foldX=-1.8,out='out'}
    V=rig('truck','semi',C,-8.5,0); V.mode.combine=C
    assert(AutoDrive.getPipeSide(C)==-1 and danger(V,C)==nil, 'CATCH-036 the right lane of a right-pipe harvester')
""")
# CATCH-036 after a server restart: side from the folded outlet (PIPE-009), the lane already counts
check("after a restart, pipe still folded: own truck coming up the lane is not in front", """
    C=combine{tipX=10.6,tipZ=1,header=13.8,out='folded'}
    V=rig('truck','semi',C,10.6,1); V.mode.combine=C
    assert(C.ad.travelPipeSide==nil and danger(V,C)==nil, 'CATCH-036 lane from the folded side after a restart')
""")

# CATCH-036 what the strip still catches (od.60 / od.77)
check("own truck across the harvester's front is still in front", """
    C=combine{tipX=8,header=12.2,out='out'}; V=rig('truck','semi',C,0,25); V.mode.combine=C
    assert(danger(V,C)=='in front', 'CATCH-036 across the front: in front')
""")
check("own truck ahead on the side without the pipe is still in front", """
    C=combine{tipX=8,header=12.2,out='out'}; V=rig('truck','semi',C,-7,10); V.mode.combine=C
    assert(danger(V,C)=='in front', 'CATCH-036 the side without the pipe: in front')
""")
check("own truck with its trailer still swinging across the body line is in front", """
    C=combine{tipX=8,header=12.2,out='out'}; V=rig('truck','semi',C,8,12); V.mode.combine=C
    local p=at(C,1.5,8); V.trailer.x,V.trailer.z=p.x,p.z
    assert(danger(V,C)=='in front', 'CATCH-036 a unit only partly in the lane: in front')
""")
check("another vehicle (not sent to this harvester) in the pipe lane is still in front", """
    C=combine{tipX=8,header=12.2,out='out'}; V=rig('other','semi',C,8,15)
    assert(danger(V,C)=='in front', 'CATCH-036 every other vehicle: the strip as before')
    V.mode.combine=combine{tipX=8,out='out'}
    assert(danger(V,C)=='in front', 'CATCH-036 an unloader of another harvester: the strip as before')
    V=rig('other','semi',C,8,1); V.mode.combine=combine{tipX=8,out='out'}
    assert(danger(V,C)=='in front', 'CATCH-036 an unloader of another harvester beside this one: the strip as before')
""")
check("pipe side unknown (outlet on the center line, not learned): the strip as before", """
    C=combine{tipX=8,foldX=0.2,header=12.2,out='folded'}; V=rig('truck','semi',C,8,15); V.mode.combine=C
    assert(AutoDrive.getPipeSide(C)==0 and danger(V,C)=='in front', 'CATCH-036 unknown side: the strip as before')
""")
check("route from the pipe lane across the front is still caught", """
    C=combine{tipX=8,header=12.2,out='out'}; V=rig('truck','semi',C,8,8); V.mode.combine=C
    local p=at(C,-8,20)
    assert(danger(V,C,{{x=p.x,z=p.z}})=='route crosses front', 'CATCH-036 crossing the front: caught')
""")
check("real clearApproach still moves an own truck that stands across the front", """
    C=combine{tipX=8,header=12.2,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','semi',C,0,25); V.mode.combine=C; V.mode.state=CombineUnloaderMode.STATE_ACTIVE_UNLOAD_COMBINE
    local moved=ADUnloaderClear.clearApproach({vehicle=V},16,false)
    assert(moved and V.mode.state==CombineUnloaderMode.STATE_MOVE_CLEAR and V.mode.combine==nil,
        'CATCH-036 really in front: moves aside as before')
""")

# ---------------------------------------------------------------------------------------------------------------
# CATCH-037 (od.93): in the header's path the lane only counts level with the harvester's body
# ---------------------------------------------------------------------------------------------------------------
for kind in RIGS:
    check(f"own {kind} standing 20 m ahead in the header's path on the pipe side is in front", f"""
        C=combine{{tipX=8,tipZ=1,header=12.2,out='out'}}
        V=rig('truck','{kind}',C,4,20); V.mode.combine=C
        assert(danger(V,C)=='in front', 'CATCH-037 ahead of the header in its path: in front, got '..tostring(danger(V,C)))
        V=rig('truck','{kind}',C,{ {'semi': 7.8, 'cart': 8.0}[kind] },30); V.mode.combine=C
        assert(danger(V,C)=='in front', 'CATCH-037 within 1 m of the header path: in front')
    """)
    check(f"own {kind} ahead of the harvester out of the header's path keeps the lane", f"""
        C=combine{{tipX=8,tipZ=1,header=12.2,out='out'}}
        V=rig('truck','{kind}',C,10,30); V.mode.combine=C
        assert(danger(V,C)==nil, 'CATCH-037 ahead, out of the header path: the lane, got '..tostring(danger(V,C)))
    """)
check("own truck ahead out of the path, route into the header's path ahead: route crosses front", """
    C=combine{tipX=8,tipZ=1,header=12.2,out='out'}
    V=rig('truck','semi',C,10,30); V.mode.combine=C
    local p=at(C,3,20)
    assert(danger(V,C,{{x=p.x,z=p.z}})=='route crosses front', 'CATCH-037 a route into the path ahead is caught')
""")
check("under an X9-like pipe beside a 13.8 m header the rig reaches back level with the body", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,out='out'}
    V=rig('truck','semi',C,6.8,2); V.mode.combine=C
    local reach=ADUnloaderClear.getRigReach(entries(C)[1],1,ADUnloaderEscape.getUnitBoxes(V))
    assert(reach<=0 and danger(V,C)==nil, 'CATCH-037 under the pipe: level with the body, in the lane')
    assert(ADUnloaderClear.getRigReach(entries(C)[1],nil,{})==nil, 'CATCH-037 no lane: no reach')
""")
check("real clearApproach moves the own truck standing ahead in the header's path", """
    C=combine{tipX=8,tipZ=1,header=12.2,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','cart',C,4,25); V.mode.combine=C; V.mode.state=CombineUnloaderMode.STATE_ACTIVE_UNLOAD_COMBINE
    local moved=ADUnloaderClear.clearApproach({vehicle=V},16,false)
    assert(moved and V.mode.state==CombineUnloaderMode.STATE_MOVE_CLEAR and V.mode.combine==nil,
        'CATCH-037 ahead in the header path: moves aside')
""")
check("planning: own truck ahead in the header's path is in the way", """
    C=combine{tipX=8,tipZ=1,header=12.2,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','semi',C,4,20); V.mode.combine=C
    assert(ADUnloaderClear.getDanger(V,entries(C),nil)=='ahead', 'CATCH-037 / HARV-005 planning ahead in the path')
""")

# ---------------------------------------------------------------------------------------------------------------
# HARV-005: planning (idle monitor) keeps the own unloader in its pipe lane
# ---------------------------------------------------------------------------------------------------------------
check("planning: own truck in the pipe lane is not in the way, across the front it is", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','semi',C,6.8,2); V.mode.combine=C
    assert(ADUnloaderClear.getDanger(V,entries(C),nil)==nil, 'HARV-005 own unloader in the lane while planning')
    W=rig('waiting','semi',C,6.8,2)
    assert(ADUnloaderClear.getDanger(W,entries(C),nil)=='ahead', 'HARV-005 a waiting unloader there is in the way')
    V=rig('truck','semi',C,0,20); V.mode.combine=C
    assert(ADUnloaderClear.getDanger(V,entries(C),nil)=='ahead', 'HARV-005 own unloader across the front is in the way')
""")
check("planning monitor: the own truck in the lane is not moved, across the front it is", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,out='out'}; ADHarvestManager.harvesters={C}
    ADUnloaderClear.getFruits=function() return nil end
    local function plan(v)
        v.mode.combine=C; v.mode.state=CombineUnloaderMode.STATE_DRIVE_TO_COMBINE
        local task=CatchCombinePipeTask:new(v,C); task.state=CatchCombinePipeTask.STATE_PATHPLANNING
        v.ad.taskModule.activeTask=task
        return ADUnloaderClear.monitor(v.mode,1000)
    end
    assert(not plan(rig('truck','semi',C,6.8,2)), 'HARV-005 not moved from the pipe lane')
    assert(plan(rig('truck','semi',C,0,20)), 'HARV-005 moved from across the front')
""")

# ---------------------------------------------------------------------------------------------------------------
# PIPE-009: the side before it is learned (after a server restart)
# ---------------------------------------------------------------------------------------------------------------
check("after a restart: folded Lexion-like outlet (+1.26 m) gives the left side, not remembered", """
    C=combine{tipX=10.6,foldX=1.26,out='folded'}
    assert(AutoDrive.getPipeSide(C)==1, 'PIPE-009 folded outlet left: left')
    assert(C.ad.travelPipeSide==nil, 'PIPE-009 the folded side is not remembered')
""")
check("after a restart: folded outlet on the right gives the right side", """
    C=combine{tipX=-8,foldX=-1.4,out='folded'}
    assert(AutoDrive.getPipeSide(C)==-1, 'PIPE-009 folded outlet right: right')
""")
check("after a restart: a moving pipe gives its side too", """
    C=combine{tipX=8,foldX=1.26,out='moving'}
    assert(AutoDrive.getPipeSide(C)==1, 'PIPE-009 moving pipe: its side')
""")
check("an outlet within 0.5 m of the center line gives no side", """
    C=combine{tipX=8,foldX=0.45,out='folded'}
    assert(AutoDrive.getPipeSide(C)==0, 'PIPE-009 within 0.5 m: no side')
    C=combine{tipX=8,foldX=-0.55,out='folded'}
    assert(AutoDrive.getPipeSide(C)==-1, 'PIPE-009 just beyond 0.5 m: that side')
""")
check("a deployed outlet seen once decides over the folded one", """
    C=combine{tipX=-8,foldX=1.26,out='out'}
    assert(AutoDrive.getPipeSide(C)==-1 and C.ad.travelPipeSide==-1, 'PIPE-008 the deployed outlet is learned')
    setPipe(C,'folded')
    assert(AutoDrive.getPipeSide(C)==-1, 'PIPE-009 the learned side wins over the folded outlet')
""")
check("after a restart the truck does not stop dead in the pipe lock and waits on the pipe side", """
    C=combine{tipX=10.6,foldX=1.26,header=13.8,out='folded'}
    V=rig('truck','semi',C,-1.5,-30); V.mode.combine=C
    assert(V.mode:getRearChaseOffsetX(false,false)>4, 'PIPE-009 the rear wait is offset to the pipe side')
    F=setmetatable({vehicle=V,combine=C,chaseSide=1,chasePos=at(C,8,1),state=FollowCombineTask.STATE_CHASING,
        stuckTimer=AutoDriveTON:new(),angleWrongTimer=AutoDriveTON:new(),activeUnloading=true},{__index=FollowCombineTask})
    local ran=false; F.updatePipeRun=function() ran=true; return true end
    V.stops=0; F:updatePipeLock(16)
    assert(F:getPipeSide()==1 and ran and V.stops==0, 'PIPE-009 the side is known: no stop for an unknown side')
""")

# ---------------------------------------------------------------------------------------------------------------
# PIPE-040 / PIPE-041: the unloader's side and where it waits
# ---------------------------------------------------------------------------------------------------------------
check("behind the harvester 1.5 m toward the side without the pipe: on neither side, not wrong", """
    C=combine{tipX=8,out='out'}; V=rig('truck','semi',C,-1.5,-25); V.mode.combine=C
    local lr,fb=V.mode:getUnloaderOnSide()
    assert(lr==AutoDrive.CHASEPOS_UNKNOWN and fb==AutoDrive.CHASEPOS_REAR, 'PIPE-040 behind, 1.5 m off: no side')
    assert(V.mode:isUnloaderOnCorrectSide(1), 'PIPE-040 not on the wrong side')
    F=setmetatable({vehicle=V,combine=C},{__index=FollowCombineTask})
    assert(F:getSides()==0, 'PIPE-040 the task sees no side either')
    F:rememberWrongSide()
    assert(V.mode.odWrongSide==nil, 'PIPE-040 not remembered as the wrong side')
""")
check("beside the harvester on the side without the pipe: that side, wrong, remembered", """
    C=combine{tipX=8,out='out'}; V=rig('truck','semi',C,-7,-8); V.mode.combine=C
    local lr=V.mode:getUnloaderOnSide()
    assert(lr==AutoDrive.CHASEPOS_RIGHT and not V.mode:isUnloaderOnCorrectSide(1), 'PIPE-040 beside: that side')
    F=setmetatable({vehicle=V,combine=C},{__index=FollowCombineTask})
    F:rememberWrongSide()
    assert(V.mode.odWrongSide~=nil and V.mode.odWrongSide.side==-1, 'PIPE-040 / PIPE-053 the wrong side is remembered')
""")
lua.execute("""
function chaseSetup(C,V)
    local sensor={setSwathDetection=function() end,pollInfo=function() return false end}
    AutoDrive.getCombineSensors=function() return setmetatable({},{__index=function() return sensor end}) end
    AutoDrive.getNextFreeDischargeableUnit=function() return 1,V.trailer end
    local m=V.mode
    m.getSideChaseOffsetX=function() return 8 end
    m.getSideChaseOffsetZ=function() return 0 end
    m.getRearChaseOffsetZ=function() return -45 end
    m.getPipeSlopeCorrection=function() return 0 end
    m.getAngleToChasePos=function() return 0 end
    m.getDynamicSideChaseOffsetZ_fromDischargeNode=function() return 0 end
    m.getPipeChaseWayPoint=function() local p=at(C,C.tipX,C.tipZ) p.tip=true return p end
end
""")
check("chasing a moving combine from 1.5 m off center behind: the side chase, not behind", """
    C=combine{tipX=8,out='out'}; V=rig('truck','semi',C,-1.5,-25); V.mode.combine=C; chaseSetup(C,V)
    local target,side=V.mode:getPipeChasePosition(false)
    assert(side==1, 'PIPE-040 keeps the side chase, got '..tostring(side))
""")
check("planning to a standing combine after a restart, pipe folded: beside the pipe on the pipe side", """
    C=combine{tipX=10.6,foldX=1.26,standing=true,out='folded'}; V=rig('truck','semi',C,-2,-40); V.mode.combine=C
    chaseSetup(C,V)
    local target,side=V.mode:getPipeChasePosition(true)
    local lx=worldToLocal(C,target.x,0,target.z)
    assert(side==1 and lx>7, 'PIPE-041 beside the pipe on the pipe side, got side '..tostring(side))
    C=combine{tipX=10.6,foldX=0.1,standing=true,out='folded'}; V=rig('truck','semi',C,-2,-40); V.mode.combine=C
    chaseSetup(C,V)
    target,side=V.mode:getPipeChasePosition(true)
    assert(side==AutoDrive.CHASEPOS_REAR and math.abs(worldToLocal(C,target.x,0,target.z))<1e-6,
        'PIPE-041 side unknown: behind the center')
""")

# ---------------------------------------------------------------------------------------------------------------
# PIPE-050: the pipe-moving wait
# ---------------------------------------------------------------------------------------------------------------
lua.execute("""
function lockTask(C,V)
    local F=setmetatable({vehicle=V,combine=C,chaseSide=1,chasePos=at(C,C.tipX,C.tipZ),state=FollowCombineTask.STATE_CHASING,
        stuckTimer=AutoDriveTON:new(),angleWrongTimer=AutoDriveTON:new(),activeUnloading=true},{__index=FollowCombineTask})
    F.ran=0; F.updatePipeRun=function() F.ran=F.ran+1; return true end
    CLEARS=0; local real=ADUnloaderClear.clearApproach
    ADUnloaderClear.clearApproach=function(...) CLEARS=CLEARS+1; return real(...) end
    REAL_CLEAR=real
    return F
end
""")
check("moving combine, pipe swinging out, truck within 10 m: keeps chasing, no stop", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,out='moving'}; ADHarvestManager.harvesters={C}
    V=rig('truck','cart',C,6.8,-4); V.mode.combine=C
    assert(V.mode:getDistanceToCombine()<=10)
    F=lockTask(C,V); V.stops=0
    for i=1,10 do F:updatePipeLock(100) end
    ADUnloaderClear.clearApproach=REAL_CLEAR
    assert(V.stops==0 and F.ran==10, 'PIPE-050 a moving combine: no wait for the pipe')
    assert(CLEARS==0, 'PIPE-050 no move-aside check from the pipe wait')
""")
check("standing combine, pipe swinging out: waits, at most 6 s, never a move aside", """
    C=combine{tipX=6.8,tipZ=2,header=13.8,standing=true,out='moving'}; ADHarvestManager.harvesters={C}
    V=rig('truck','cart',C,6.8,-4); V.mode.combine=C
    F=lockTask(C,V); V.stops=0; LOG={}
    for i=1,59 do F:updatePipeLock(100) end
    assert(V.stops==59 and F.ran==0, 'PIPE-050 a standing combine: it waits while the pipe moves')
    for i=1,5 do F:updatePipeLock(100) end
    ADUnloaderClear.clearApproach=REAL_CLEAR
    assert(V.stops==60 and F.ran==4, 'PIPE-050 at most 6 s, then it goes on, stops '..V.stops..' ran '..F.ran)
    assert(CLEARS==0 and V.mode.state~=CombineUnloaderMode.STATE_MOVE_CLEAR, 'PIPE-050 the wait never moves it aside')
    local n=0 for _,l in ipairs(LOG) do if l:find('waiting for the pipe to finish moving out') then n=n+1 end end
    assert(n==1, 'PIPE-050 the wait is logged once')
""")
check("chase without pipe lock: a moving combine's swinging pipe is no reason to wait", """
    C=combine{tipX=6.8,tipZ=2,out='moving'}; V=rig('truck','cart',C,6.8,-4); V.mode.combine=C
    F=setmetatable({vehicle=V,combine=C},{__index=FollowCombineTask})
    assert(not F:shouldWaitForPipe(100), 'PIPE-050 moving: no wait')
    C.lastSpeedReal=0
    assert(F:shouldWaitForPipe(100), 'PIPE-050 standing and close: wait')
    V.x,V.z=30,-30
    assert(not F:shouldWaitForPipe(100), 'PIPE-050 further than 10 m: no wait')
""")

# ---------------------------------------------------------------------------------------------------------------
# PIPE-051: tip lock-on with release distance
# ---------------------------------------------------------------------------------------------------------------
check("pipe-node harvester: on the tip within 10 m, stays on it up to 15 m, then the joint again", """
    C=combine{w=4,l=10,joint=1.6,tipX=8,tipZ=4,out='out'}; V=rig('truck','semi',C,8,-20); V.mode.combine=C
    chaseSetup(C,V)
    local D=20; V.mode.getDistanceToCombine=function() return D end
    local function tip() local t=V.mode:getPipeChasePosition(false); return t.tip==true end
    assert(not tip(), 'PIPE-051 20 m: beside the joint')
    D=12; assert(not tip(), 'PIPE-051 12 m before the lock: beside the joint')
    D=9; assert(tip(), 'PIPE-051 within 10 m: the tip')
    D=12; assert(tip(), 'PIPE-051 locked: still the tip at 12 m')
    D=14.9; assert(tip(), 'PIPE-051 locked: still the tip just under 15 m')
    D=15.5; assert(not tip(), 'PIPE-051 more than 15 m: beside the joint again')
    D=12; assert(not tip(), 'PIPE-051 released: 12 m is the joint again')
    D=9; assert(tip(), 'PIPE-051 within 10 m again: the tip')
    setPipe(C,'moving'); assert(not tip(), 'PIPE-051 the pipe moving: not the tip')
    setPipe(C,'out'); D=12; assert(not tip(), 'PIPE-051 the lock is gone once the pipe was not fully out')
""")

# ---------------------------------------------------------------------------------------------------------------
# PIPE-054: too close behind the tail to cross with the wrong side remembered
# ---------------------------------------------------------------------------------------------------------------
lua.execute("""
function crossTask(standing)
    C=combine{tipX=8,tipZ=1,standing=standing,out='out'}; ADHarvestManager.harvesters={C}
    V=rig('truck','semi',C,-3,-23.3); V.mode.combine=C -- cab is actually 14 m behind
    local F=setmetatable({vehicle=V,combine=C,chaseSide=1,chasePos=at(C,8,1),state=FollowCombineTask.STATE_CHASING,
        stuckTimer=AutoDriveTON:new(),angleWrongTimer=AutoDriveTON:new(),activeUnloading=true,rememberedWrong=true,
        combineFillPercent=0},{__index=FollowCombineTask})
    F.updatePipeRun=function() return false end
    F.updateTurnRate=function() end
    F.updateBackOff=function() return false end
    F.getCabSpanZ=function() return -8,-15 end
    F.isBesidePipeSide=function() return false end
    F.isPipeOverTrailerSideways=function() return nil end
    AROUND=0; local real=ADUnloaderClear.goAround
    ADUnloaderClear.goAround=function(...) AROUND=AROUND+1 end
    REAL_AROUND=real
    return F
end
""")
check("wrong side remembered, close behind a moving harvester: stops and lets it pull away", """
    F=crossTask(false); V.stops=0
    F:updatePipeLock(16)
    ADUnloaderClear.goAround=REAL_AROUND
    assert(AROUND==0 and V.stops==1, 'PIPE-054 a moving harvester: stop, no drive round, around '..AROUND)
""")
check("wrong side remembered, the stop for a moving harvester in its front strip: moves aside", """
    F=crossTask(false); V.stops=0
    for _,u in ipairs(V.units) do local lx,_,lz=worldToLocal(C,u.x,0,u.z); local q=at(C,-0.5,lz+30); u.x,u.z=q.x,q.z end
    F:updatePipeLock(16)
    ADUnloaderClear.goAround=REAL_AROUND
    assert(AROUND==0 and V.mode.state==CombineUnloaderMode.STATE_MOVE_CLEAR,
        'PIPE-054 / PIPE-053 the stop in the front strip moves aside, state '..tostring(V.mode.state))
""")
check("wrong side remembered, close behind a standing harvester: drives round behind it", """
    F=crossTask(true); V.stops=0
    F:updatePipeLock(16)
    ADUnloaderClear.goAround=REAL_AROUND
    assert(AROUND==1, 'PIPE-054 a standing harvester: round behind it')
""")


# PIPE-053 / PIPE-054 / PIPE-055 / HARV-033: the real rear selector must not bypass recovery.
lua.execute("""
function recoveryFixture(standing, side, x, z, heading)
    C=combine{tipX=side*8,foldX=side*1.33,joint=side*1.33,standing=standing,out='folded',header=4}
    C.h=heading or 0; setPipe(C,'folded'); C.spec_pipe.nodes[1].node=at(C,side*1.33,2)
    ADHarvestManager.harvesters={C}
    V=rig('recovery truck','semi',C,x,z-9.3); V.mode.combine=C
    chaseSetup(C,V)
    BLOCKED=false
    AutoDrive.getCombineSensors=function()
        local free={setSwathDetection=function() end,pollInfo=function() return false end}
        local blocked={setSwathDetection=function() end,pollInfo=function() return BLOCKED end}
        local sensors=setmetatable({},{__index=function() return free end})
        sensors[side==1 and 'leftSensor' or 'rightSensor']=blocked
        return sensors
    end
    C.getDischargeState=function() return Dischargeable.DISCHARGE_STATE_OFF end
    V.ad.specialDrivingModule.driveToPoint=function(_,dt,target,speed,_,_,limit,_,steer)
        V.command={target=target,steer=steer,speed=speed,limit=limit}
    end
    F=setmetatable({vehicle=V,combine=C,state=FollowCombineTask.STATE_CHASING,
        stuckTimer=AutoDriveTON:new(),angleWrongTimer=AutoDriveTON:new(),combineFillPercent=50},
        {__index=FollowCombineTask})
    F.chasePos,F.chaseSide=V.mode:getPipeChasePosition()
    F.updatePipeRun=function() error('PIPE-053 recovery was bypassed by ordinary pipe chase') end
    return F
end
""")
for side in (1, -1):
    for heading in (0, 0.7, 3.141592653589793):
        check(f"wrong-side rear fallback crosses behind on pipe side {side}, heading {heading}", f"""
            recoveryFixture(false,{side},{-side*6},-46.2,{heading})
            assert(F.chaseSide==AutoDrive.CHASEPOS_REAR, 'fixture must exercise the real rear fallback')
            F:updatePipeLock(16)
            assert(F.rememberedWrong and V.mode.odWrongSide.side=={-side}, 'PIPE-053 remember in this chase')
            assert(V.command and V.command.steer, 'PIPE-053 rear fallback must issue crossover guidance')
            local x,_,z=worldToLocal(C,V.command.steer.x,0,V.command.steer.z)
            assert(x*{side}>C.size.width/2 and z<=-C.size.length/2-12,
                'PIPE-054 cross to pipe lane behind the clearance')
            assert(V.command.limit<=6 and V.command.speed>0, 'PIPE-054 bounded crossover speed')
            local n=#LOG; F:updatePipeLock(16)
            assert(#LOG==n, 'PIPE-055 unchanged recovery does not spam the log')
        """)
check("a stationary harvester and folded pipe do not block a clear rear crossover", """
    recoveryFixture(true,1,-6,-46.2)
    F:updatePipeLock(16)
    assert(V.command and V.command.limit==4 and V.command.speed>0, 'PIPE-053 / HARV-033 stationary crossover')
""")
check("crossing the center is not enough; rear-follow and task replacement retain recovery", """
    recoveryFixture(false,1,-6,-46.2); F:updatePipeLock(16)
    for _,u in ipairs(V.units) do u.x=u.x+6.2 end
    F.chasePos,F.chaseSide=V.mode:getPipeChasePosition()
    assert(F:updateWrongSideRecovery(16), 'PIPE-054 centered is still crossing')
    local setCover=AutoDrive.setTrailerCoverOpen; AutoDrive.setTrailerCoverOpen=function() end
    local G=setmetatable({vehicle=V,combine=C},{__index=FollowCombineTask}); G:setUp()
    AutoDrive.setTrailerCoverOpen=setCover
    assert(G.rememberedWrong and G:updateWrongSideRecovery(16), 'PIPE-053 new task keeps recovery')
    local lane=G:getKeepOutLane(1)
    V.x=lane; V.h=C.h+math.rad(50)
    assert(G:updateWrongSideRecovery(16), 'PIPE-054 in lane but angled is still recovery')
    V.h=C.h
    assert(not G:updateWrongSideRecovery(16), 'PIPE-054 in lane and parallel completes crossover')
    assert(V.mode.odWrongSide~=nil, 'PIPE-053 alignment alone does not forget the failure')
    V.x=-6
    assert(G:updateWrongSideRecovery(16), 'PIPE-054 another wrong-side detection reopens recovery')
    G:forgetWrongSide()
    assert(V.mode.odWrongSide==nil and not G.rememberedWrong, 'PIPE-053 unloading clears the memory')
""")
check("blocked pipe lane holds recovery rather than approaching on the other side", """
    recoveryFixture(false,1,-6,-46.2); BLOCKED=true
    F.chasePos,F.chaseSide=V.mode:getPipeChasePosition()
    F:updatePipeLock(16)
    assert(V.stops>0 and V.command==nil, 'PIPE-054 do not cross into a blocked lane')
    BLOCKED=false; F.chasePos,F.chaseSide=V.mode:getPipeChasePosition(); F:updatePipeLock(16)
    assert(V.command~=nil, 'PIPE-054 resume recovery when the lane clears')
""")
check("rear fallback too close to moving tail holds; clear distance resumes crossover", """
    recoveryFixture(false,1,-6,-14)
    F:updatePipeLock(16)
    assert(V.stops>0 and V.command==nil, 'PIPE-054 hold before crossing too close')
    back(V,C,30); F:updatePipeLock(16)
    assert(V.command~=nil, 'PIPE-054 cross once tail clearance opens')
""")
check("far chase cannot bypass wrong-side recovery", """
    recoveryFixture(false,1,-10,-100)
    F:updatePipeLock(16)
    assert(V.command and V.command.steer and V.command.limit<=6, 'PIPE-053 far chase is still recovery')
""")
check("centered, correct-side and forage trucks do not start bunker recovery", """
    recoveryFixture(false,1,0,-46.2)
    assert(not F:updateWrongSideRecovery(16) and V.mode.odWrongSide==nil, 'PIPE-053 centered does not start recovery')
    V.x=8
    assert(not F:updateWrongSideRecovery(16), 'PIPE-053 already on pipe side')
    V.x=-6; C.ad.isChopper=true
    assert(not F:updateWrongSideRecovery(16), 'PIPE-053 no bunker recovery for choppers')
""")

check("the logged narrow-Tiger position starts recovery immediately", """
    recoveryFixture(false,1,-1.6,-46.2); C.size.width=3.15
    F.chasePos,F.chaseSide=V.mode:getPipeChasePosition()
    assert(F.chaseSide==AutoDrive.CHASEPOS_REAR, 'PIPE-053 logged rear fallback')
    F:updatePipeLock(16)
    assert(V.command and V.mode.odWrongSide.side==-1, 'PIPE-053 immediate recovery at x=-1.6')
""")
check("ordinary chasing without Active unloading also honors recovery", """
    recoveryFixture(false,1,-6,-46.2); F.activeUnloading=false
    local updated=false
    F.updateStates=function() updated=true end
    F.updateEndOfRowWait=function() return false end
    F:update(16)
    assert(updated and V.command and F.rememberedWrong, 'PIPE-053 non-active chase recovery')
""")

print()
if failed:
    print("FAILED %d of %d checks: %s" % (len(failed), count, "; ".join(failed)))
    sys.exit(1)
print("PASS: %d checks of the unloader approach (real pipe side, strip, clearApproach, pipe wait, tip lock, tail crossing)"
      % count)
