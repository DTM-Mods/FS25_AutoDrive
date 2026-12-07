"""Strapped load: pallets and bales held by the tension belts of ordinary trailers count as load, best price and the
unload products dialog see them, and at the unload target only the trailers whose products are sold there get their
belts opened; the stop waits while the selling point takes them and straps what is left again."""
import os
from lupa.lua51 import LuaRuntime

MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(*parts):
    return open(os.path.join(MOD, *parts), encoding="utf-8").read().replace("\r\n", "\n")


s = LuaRuntime(unpack_returned_tuples=True)
s.execute("""
    FillType = {UNKNOWN = 0}
    g_time = 0
    LOG = {}
    Logging = {info = function(f, ...) table.insert(LOG, string.format(f, ...)) end}
    function entityExists(node) return node ~= nil and node > 0 end
    AutoDrive = {}
    function AutoDrive:hasAL(unit) return unit.isAL == true end
    UNITS = {}
    function AutoDrive.getAllUnits(vehicle) return UNITS end
    OWN_LEVEL = 0
    function AutoDrive.getAllFillLevels(units)
        -- the tippable load plus, unless skipped, the strapped load of units without capacity
        local level = OWN_LEVEL
        for _, unit in ipairs(units) do
            local l = ADStrappedLoad.getFillLevels(unit, unit.capacity or 0)
            if l ~= nil then level = level + l end
        end
        return level
    end
    ADUnloadFilter = {}
    function ADUnloadFilter.getObjectProduct(object) return object.ft, object.litres end
    ALLOWED = nil       -- fill type -> true (best price stop / lists); nil = everything
    function ADUnloadFilter.allowsProduct(vehicle, fillType) return ALLOWED == nil or ALLOWED[fillType] == true end
    HOLDS = 0
    ADGroundUnload = {hold = function(vehicle, dt) HOLDS = HOLDS + 1 end}
    VEHICLE = {ad = {stateModule = {getName = function() return "Truck 1" end}, specialDrivingModule = {}}}

    local nextNode = 1
    function pallet(ft, litres)
        nextNode = nextNode + 1
        return {ft = ft, litres = litres, rootNode = nextNode, specializationsByName = {pallet = {}, fillUnit = {}}}
    end
    function bale(ft, litres)
        nextNode = nextNode + 1
        return {ft = ft, litres = litres, nodeId = nextNode, isRoundbale = false}
    end
    function tractor()
        nextNode = nextNode + 1
        return {ft = 99, litres = 400, rootNode = nextNode, specializationsByName = {motorized = {}, fillUnit = {}}}
    end
    function trailer(objects, fastened)
        local t = {belts = fastened ~= false, calls = {}}
        t.spec_tensionBelts = {objectsToJoint = {}}
        t.objects = objects
        function t:setAllTensionBeltsActive(active, noEventSend)
            table.insert(self.calls, active)
            self.belts = active
            self.spec_tensionBelts.objectsToJoint = {}
            if active then
                for i, o in ipairs(self.objects) do
                    if not o.isDeleted then self.spec_tensionBelts.objectsToJoint[o.rootNode or o.nodeId] = {object = o} end
                end
            end
        end
        function t:freeTensionBeltObject(objectId, objectsToJoint, isDynamic, object)
            table.insert(self.freed, object)
            objectsToJoint[objectId] = nil
            object.canBeSold = true
        end
        function t:refreshTensionBelts()
            self.refreshes = self.refreshes + 1
            self:setAllTensionBeltsActive(true)
            table.remove(self.calls)
        end
        t.freed, t.refreshes = {}, 0
        if t.belts then t:setAllTensionBeltsActive(true) end
        t.calls = {}
        return t
    end
    function oldTrailer(objects)
        local t = trailer(objects)
        t.freeTensionBeltObject = nil
        return t
    end
    function sell(objects) for _, o in ipairs(objects) do o.isDeleted = true end end
""")
s.execute(read("scripts", "Manager", "StrappedLoad.lua"))

# --- what counts: pallets and bales, not a tractor on a low-loader; only while strapped; not on autoload trailers
s.execute("A = trailer({pallet(10, 1000), pallet(10, 1000), bale(20, 4000), tractor()})")
# LOAD-020 pallets and bales, not the tractor
assert s.eval("#ADStrappedLoad.getObjects(A)") == 3
# LOAD-020 per fill type
assert s.eval("ADStrappedLoad.getLoad(A)[10]") == 2000 and s.eval("ADStrappedLoad.getLoad(A)[20]") == 4000
# LOAD-020 the tractor never counts
assert s.eval("ADStrappedLoad.getLoad(A)[99]") is None
# LOAD-020 the amount
assert s.eval("ADStrappedLoad.getLitres(A)") == 6000
s.execute("OPEN = trailer({pallet(10, 1000)}, false)")
# LOAD-020 belts open: nothing held
assert s.eval("ADStrappedLoad.getLitres(OPEN)") == 0                          # belts open: nothing held
# Universal Autoload vehicle: only what Autoload does not track (forklift + the game's belts); APalletAutoLoader: nothing
s.execute("""
    TRACKED, MANUAL = pallet(10, 1000), pallet(20, 700)
    UAL = trailer({TRACKED, MANUAL}); UAL.spec_universalAutoload = {loadedObjects = {[TRACKED] = true}}
    APAL = trailer({pallet(10, 1000)}); APAL.spec_aPalletAutoLoader = {}
""")
# LOAD-021 on an Autoload vehicle only what Autoload does not track
assert s.eval("ADStrappedLoad.getLitres(UAL)") == 700 and s.eval("ADStrappedLoad.getLoad(UAL)[10]") is None
# LOAD-021 APalletAutoLoader: nothing
assert s.eval("ADStrappedLoad.getLitres(APAL)") == 0
# Autoload's fill levels get the untracked strapped load added, and count as loaded
# LOAD-021 added to Autoload's levels
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(UAL, 1000, 20000, false, 19000)})[1]") == 1700
# LOAD-021 capacity too
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(UAL, 1000, 20000, false, 19000)})[2]") == 20700
# LOAD-021 counts as loaded
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(UAL, 1000, 20000, false, 19000)})[3]") is True
# LOAD-021 the free capacity unchanged
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(UAL, 1000, 20000, false, 19000)})[4]") == 19000
# LOAD-021 nothing added
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(APAL, 0, 0, false, 0)})[3]") is False   # nothing added
s.execute("ADStrappedLoad.skip = true")
# LOAD-021 skipped while Autoload counts its own
assert s.eval("({ADStrappedLoad.addToAutoloadLevels(UAL, 1000, 20000, false, 19000)})[1]") == 1000
s.execute("ADStrappedLoad.skip = false")
# at a stop on the Autoload vehicle only the untracked pallets of the products sold here are released
s.execute("UNITS = {UAL}; ALLOWED = nil; OWN_LEVEL = 0; g_time = 0; TASK = {vehicle = VEHICLE}")
# LOAD-021 LOAD-023 at a stop the untracked pallet is released
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
# LOAD-021 only the untracked one
assert s.eval("#UAL.freed") == 1 and s.eval("UAL.freed[1] == MANUAL") is True
# Autoload unload position "off": the pallets Autoload tracks are released too (only sold-here products)
s.execute("""
    T1, T2 = pallet(10, 1000), pallet(30, 1000)
    UAL = trailer({T1, T2}); UAL.spec_universalAutoload = {loadedObjects = {[T1] = true, [T2] = true}}
    AL_UNLOAD = 0
    AutoDrive.getSetting = function(name, vehicle) assert(name == "ALUnload"); return AL_UNLOAD end
    UNITS = {UAL}; ALLOWED = {[10] = true}; g_time = 0; TASK = {vehicle = VEHICLE}
""")
# LOAD-026 unload position off: tracked pallets of products sold here are released
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True and s.eval("#UAL.freed") == 1 and s.eval("UAL.freed[1] == T1") is True
# LOAD-021 not counted twice
assert s.eval("ADStrappedLoad.getLitres(UAL)") == 0                            # still counted by Autoload, not twice
s.execute("UAL = trailer({T1, T2}); UAL.spec_universalAutoload = {loadedObjects = {[T1] = true, [T2] = true}}; AL_UNLOAD = 1; UNITS = {UAL}; TASK = {vehicle = VEHICLE}")
# LOAD-026 center: Autoload's way
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False and s.eval("#UAL.freed") == 0   # center: Autoload's way
s.execute("AutoDrive.getSetting = nil")
# the stop logs what it found (diagnostics)
# LOAD-024 the stop logs what it found
assert any("Strapped check" in str(l) for l in s.eval("LOG").values())
s.execute("SAME = trailer({}); local p = pallet(10, 500); SAME.objects = {p}; SAME.spec_tensionBelts.objectsToJoint = {[1] = {object = p}, [2] = {object = p}}")
# LOAD-020 one pallet held by two belts counts once
assert s.eval("ADStrappedLoad.getLitres(SAME)") == 500                         # one pallet held by two belts counts once

# --- as fill levels: only units without a tippable load of their own, counted as full; skippable
# LOAD-022 fill levels as four values
assert s.eval("select('#', ADStrappedLoad.getFillLevels(A, 0))") == 4
# LOAD-022 the strapped load as the level
assert s.eval("({ADStrappedLoad.getFillLevels(A, 0)})[1]") == 6000
# LOAD-022 counted as full
assert s.eval("({ADStrappedLoad.getFillLevels(A, 0)})[3]") is True
# LOAD-022 a tipper keeps its own levels
assert s.eval("ADStrappedLoad.getFillLevels(A, 18000)") is None                # a tipper with belts keeps its own levels
# LOAD-022 belts open: none
assert s.eval("ADStrappedLoad.getFillLevels(OPEN, 0)") is None
s.execute("ADStrappedLoad.skip = true")
# LOAD-022 skippable
assert s.eval("ADStrappedLoad.getFillLevels(A, 0)") is None
s.execute("ADStrappedLoad.skip = false")

# --- a stop: only the pallets / bales of the products sold here are released, wherever they sit
s.execute("""
    W1, W2, C1 = pallet(10, 1000), pallet(10, 1000), pallet(30, 1000)
    A = trailer({W1, C1, W2}); B = trailer({bale(20, 4000), pallet(10, 500)})
    UNITS = {A, B}; ALLOWED = {[10] = true}; OWN_LEVEL = 0; g_time = 1000; HOLDS = 0
    TASK = {vehicle = VEHICLE}
""")
# LOAD-023 a stop starts
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
# LOAD-023 only the products sold here, on every trailer
assert s.eval("#A.freed") == 2 and s.eval("#B.freed") == 1                     # both 10s on A, the 10 on B
# LOAD-023 wherever they sit
assert s.eval("A.freed[1].ft") == 10 and s.eval("A.freed[2].ft") == 10 and s.eval("B.freed[1].ft") == 10
# LOAD-023 belts stay closed
assert len(s.eval("A.calls")) == 0 and len(s.eval("B.calls")) == 0             # belts stay closed
# LOAD-023 the rest stays locked
assert s.eval("C1.canBeSold") is None                                           # product 30 stays locked
# LOAD-023 only the rest still held
assert s.eval("ADStrappedLoad.getLitres(A)") == 1000                            # only C1 still held
# LOAD-023 holds still, motor running
assert s.eval("HOLDS") == 1 and s.eval("VEHICLE.ad.specialDrivingModule.motorShouldNotBeStopped") is True
# LOAD-024 not done while waiting
assert s.eval("ADStrappedLoad.stopFinished(TASK)") is False
s.execute("sell({W1}); g_time = 3000")
# LOAD-024 waits while they are taken
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
s.execute("sell({W2, B.freed[1]}); g_time = 3100")
# LOAD-024 all released ones sold: done
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False                  # all released ones sold: done
# LOAD-024 the rest locked again by cycling straps
assert s.eval("A.belts") is True and s.eval("B.belts") is True
assert s.eval("A.calls[#A.calls - 1] == false and A.calls[#A.calls] == true") is True
assert s.eval("B.calls[#B.calls - 1] == false and B.calls[#B.calls] == true") is True
# LOAD-024 what is left
assert s.eval("ADStrappedLoad.getLitres(A)") == 1000 and s.eval("ADStrappedLoad.getLitres(B)") == 4000
# LOAD-024 the rest is for other stops
assert s.eval("ADStrappedLoad.stopFinished(TASK)") is True                     # the rest is for other stops
# LOAD-024 the log line
assert "3 of 3 pallets / bales sold here" in s.eval("LOG[#LOG]")
# LOAD-024 done stays done
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False

# --- the selling point does not take everything released: done 5 s after the last sale, locked again
s.execute("""
    P1, P2 = pallet(10, 1000), pallet(10, 1000)
    A = trailer({P1, P2}); UNITS = {A}; ALLOWED = {[10] = true}; g_time = 0
    TASK = {vehicle = VEHICLE}
""")
# LOAD-024 a stop starts
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
s.execute("sell({P1}); g_time = 1000")
# LOAD-024 waiting after a sale
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
s.execute("g_time = 5900")
# LOAD-024 still waiting 4.9 s after the last sale
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True
s.execute("g_time = 6000")
# LOAD-024 done 5 s after the last sale
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False
# LOAD-024 the rest locked again by cycling straps
assert s.eval("A.belts") is True and s.eval("A.calls[#A.calls - 1] == false and A.calls[#A.calls] == true") is True and s.eval("ADStrappedLoad.getLitres(A)") == 1000   # P2 locked again

# --- nothing here for it: nothing released, the stop is done at once
s.execute("A = trailer({pallet(30, 1000)}); UNITS = {A}; ALLOWED = {[10] = true}; TASK = {vehicle = VEHICLE}")
# LOAD-025 nothing to sell here: nothing released
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False and s.eval("#A.freed") == 0 and s.eval("A.refreshes") == 0
# LOAD-025 done at once
assert s.eval("ADStrappedLoad.stopFinished(TASK)") is True
# without best price or lists everything is released (as pressing L)
s.execute("A = trailer({pallet(30, 1000)}); B = trailer({bale(20, 1)}); UNITS = {A, B}; ALLOWED = nil; TASK = {vehicle = VEHICLE}")
# LOAD-025 without lists everything is released
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True and s.eval("#A.freed") == 1 and s.eval("#B.freed") == 1
# tippable load left: not finished by the strapped part
s.execute("sell(A.objects); sell(B.objects); g_time = g_time + 100; ADStrappedLoad.updateStop(TASK, 16); OWN_LEVEL = 5000")
# LOAD-025 a tippable load keeps the stop going
assert s.eval("ADStrappedLoad.stopFinished(TASK)") is False
# a game version without freeTensionBeltObject: the whole trailer opens when one of its products is sold here
s.execute("A = oldTrailer({pallet(10, 1000), pallet(30, 1000)}); UNITS = {A}; ALLOWED = {[10] = true}; OWN_LEVEL = 0; g_time = 0; TASK = {vehicle = VEHICLE}")
# LOAD-027 an old game opens the whole trailer
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is True and list(s.eval("A.calls").values()) == [False]
s.execute("g_time = 6000")
# LOAD-027 and closes it again
assert s.eval("ADStrappedLoad.updateStop(TASK, 16)") is False and list(s.eval("A.calls").values()) == [False, True]
# never longer than MAX_TIME, even while things still disappear now and then
s.execute("""
    OBJ = {}
    for i = 1, 30 do OBJ[i] = pallet(10, 100) end
    A = trailer(OBJ); UNITS = {A}; ALLOWED = nil; OWN_LEVEL = 0; g_time = 0; TASK = {vehicle = VEHICLE}
    ADStrappedLoad.updateStop(TASK, 16)
    for i = 1, 25 do g_time = g_time + 2500; sell({OBJ[i]}); RESULT = ADStrappedLoad.updateStop(TASK, 16) end
""")
# LOAD-024 never longer than 60 s
assert s.eval("RESULT") is False and s.eval("g_time") >= 60000

# --- wiring
trailer_util = read("scripts", "Utils", "TrailerUtil.lua")
f = trailer_util[trailer_util.index("function AutoDrive.getObjectFillLevels(object)"):]
f = f[:f.index("\nend\n")]
# LOAD-028 wired into the fill levels
assert f.index("ADStrappedLoad.getFillLevels(object, fillCapacity)") < f.index("local filledToUnload = AutoDrive.isUnloadFillLevelReached")
task = read("scripts", "Tasks", "UnloadAtDestinationTask.lua")
# LOAD-028 into the unload task
assert task.index("if ADStrappedLoad.updateStop(self, dt) then") < task.index("local fillLevel = AutoDrive.getAllFillLevels(self.trailers)\n                if")
# LOAD-028 the stop end
assert "or ADStrappedLoad.stopFinished(self)" in task
# early approach release and abort/continue cleanup wired in UnloadAtDestinationTask
assert "ADStrappedLoad.updateApproach(self)" in task
assert "ADStrappedLoad.cancelStop(self)" in task

# --- early approach release: starts selling within APPROACH_DISTANCE, full settle window after arrival
s.execute("""
    MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end}
    VPOS = {x = 0, z = 0}
    getWorldTranslation = function(node) return VPOS.x, 0, VPOS.z end
    F1, R1 = pallet(10, 1000), pallet(10, 1000)
    A = trailer({F1, R1}); UNITS = {A}; ALLOWED = {[10] = true}; OWN_LEVEL = 0; g_time = 0; HOLDS = 0
    VEHICLE.components = {{node = 1}}
    VEHICLE.ad.drivePathModule = {getLastWayPoint = function() return {x = 0, z = 40} end}
    TASK = {vehicle = VEHICLE}
    -- 40 m away: too far, do not release yet
    ADStrappedLoad.updateApproach(TASK)
    assert(#A.freed == 0 and TASK.strappedStop == nil)
    -- 20 m away (within APPROACH_DISTANCE = 25): releases early without holding
    VPOS.z = 20
    ADStrappedLoad.updateApproach(TASK)
    assert(#A.freed == 2 and TASK.strappedStop ~= nil and TASK.strappedStop.early == true and HOLDS == 0)
    -- front pallet sells while rolling in at t=2000
    g_time = 2000; sell({F1}); ADStrappedLoad.updateApproach(TASK)
    assert(TASK.strappedStop.left == 1 and not TASK.strappedStop.done)
    -- arrives at target at t=8000 (6 s after early release): settle timer resets on arrival so rear gets full 5 s
    g_time = 8000
    assert(ADStrappedLoad.updateStop(TASK, 16) == true and TASK.strappedStop.early == false)
    g_time = 12900
    assert(ADStrappedLoad.updateStop(TASK, 16) == true)
    -- rear pallet sells at t=12950 -> done immediately
    sell({R1}); g_time = 12950
    assert(ADStrappedLoad.updateStop(TASK, 16) == false and A.belts == true and #A.calls == 2 and A.calls[1] == false and A.calls[2] == true)
    -- cancelStop re-locks early-released pallets on abort/continue
    P3 = pallet(10, 1000)
    B = trailer({P3}); UNITS = {B}; TASK2 = {vehicle = VEHICLE}; g_time = 0
    ADStrappedLoad.updateApproach(TASK2)
    assert(#B.freed == 1 and not TASK2.strappedStop.done)
    ADStrappedLoad.cancelStop(TASK2)
    assert(B.belts == true and #B.calls == 2 and TASK2.strappedStop.done == true)
    -- deferred relock on leave: leftover rear pallets stay unlocked until LEAVE_DISTANCE (25 m) past trigger
    R2, R3 = pallet(10, 1000), pallet(10, 1000)
    C = trailer({R2, R3}); UNITS = {C}; TASK3 = {vehicle = VEHICLE}; VPOS.z = 40; g_time = 0
    assert(ADStrappedLoad.updateStop(TASK3, 16) == true)
    -- 5 s pass at target with neither sold -> stop finishes, but stays unlocked while pulling away
    g_time = 5000
    assert(ADStrappedLoad.updateStop(TASK3, 16) == false and #C.calls == 0)
    assert(ADStrappedLoad.pendingRelocks[VEHICLE] ~= nil)
    -- 15 m past target: still unlocked, rear pallet R2 sells on the way out
    VPOS.z = 55; g_time = 8000; sell({R2})
    ADStrappedLoad.updatePendingRelocks()
    assert(#C.calls == 0 and ADStrappedLoad.pendingRelocks[VEHICLE] ~= nil)
    -- 25 m past target: trailer is clear -> remaining R3 re-locks via strap cycle
    VPOS.z = 65; g_time = 10000
    ADStrappedLoad.updatePendingRelocks()
    assert(C.belts == true and #C.calls == 2 and C.calls[1] == false and C.calls[2] == true and ADStrappedLoad.pendingRelocks[VEHICLE] == nil)
    -- UAL trailer completely empty after sale: cycles false -> true -> false so deck refreshes & stays unstrapped
    U1 = pallet(10, 1000)
    U = trailer({U1}); U.spec_universalAutoload = {loadedObjects = {[U1] = true}}
    UNITS = {U}; TASK4 = {vehicle = VEHICLE}; VPOS.z = 40; g_time = 0
    AL_UNLOAD = 0; AutoDrive.getSetting = function(name) if name == "ALUnload" then return AL_UNLOAD end end
    assert(ADStrappedLoad.updateStop(TASK4, 16) == true)
    sell({U1}); g_time = 2000
    assert(ADStrappedLoad.updateStop(TASK4, 16) == false)
    assert(#U.calls == 3 and U.calls[1] == false and U.calls[2] == true and U.calls[3] == false and U.belts == false)
    AutoDrive.getSetting = nil
""")
# LOAD-028 into Autoload's levels
assert "ADStrappedLoad.addToAutoloadLevels(object, fillLevel, fillCapacity, filledToUnload, fillFreeCapacity)" in read("scripts", "ExternalInterface.lua")
# LOAD-028 PRICE-002 best price sees it
assert "ADStrappedLoad.getLoad(unit)" in read("scripts", "Manager", "BestPrice.lua")
# LOAD-028 the unload list sees it
assert "ADStrappedLoad.getLoad(unit)" in read("scripts", "Manager", "UnloadFilter.lua")
reg = read("register.lua")
# LOAD-028 loaded once
assert reg.count("scripts/Manager/StrappedLoad.lua") == 1       # only used at run time, order free

print("OK: strapped load (pallets and bales only, held by fastened belts, on Universal Autoload vehicles only what Autoload does not track, not on APalletAutoLoader, counted once, added to Autoload's levels; "
      "fill levels as full for trailers without own load; stop releases only the pallets sold there, wherever they sit, belts stay closed, waits, locks the rest again, old-game fallback per trailer, "
      "5 s settle, 60 s max, nothing to sell or everything without limits; wiring)")
