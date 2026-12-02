"""Best price unloading: one stop for the whole load, or each product at its best selling point
(several stops), with the vehicle's own tanks left out, safe stop limits and old savegames."""
import os
import run_undo_test as t

s = t.make_runtime(True)
s.execute("""
    FillType = {UNKNOWN = 0}
    NAMES = {[1] = "WHEAT", [2] = "BARLEY", [3] = "DIESEL", [4] = "CANOLA"}
    g_fillTypeManager = {getFillTypeNameByIndex = function(self, i) return NAMES[i] end,
        getFillTypeTitleByIndex = function(self, i) return NAMES[i]:sub(1, 1) .. NAMES[i]:sub(2):lower() end}
    MESSAGES = {}
    ADMessagesManager = {messageTypes = {INFO = 1}}
    AutoDriveMessageEvent = {sendMessageOrNotification = function(v, t, text, d, ...) table.insert(MESSAGES, string.format(text, ...)) end}
    SETTINGS = {useFolders = true}
    AutoDrive.getSetting = function(name, vehicle)
        if vehicle ~= nil and vehicle.settings[name] ~= nil then return vehicle.settings[name] end
        return SETTINGS[name]
    end
    -- three selling points in the folder "Sell": A (mill), B (port), C (silo), and one far away target D
    ADGraphManager.wayPoints = {{id = 1, x = 0, y = 0, z = 0}, {id = 2, x = 500, y = 0, z = 0}, {id = 3, x = 1000, y = 0, z = 0}, {id = 4, x = 5000, y = 0, z = 0}}
    ADGraphManager.mapMarkers = {{name = "A", id = 1, markerIndex = 1, group = "Sell"}, {name = "B", id = 2, markerIndex = 2, group = "Sell"},
        {name = "C", id = 3, markerIndex = 3, group = "Sell"}, {name = "D", id = 4, markerIndex = 4, group = "Sell"}}
    ADGraphManager.getMapMarkersInGroup = function(self, g) local r = {} for _, m in ipairs(self.mapMarkers) do if m.group == g then table.insert(r, m) end end return r end
""")
s.execute(t.read(os.path.join(t.MOD, "scripts", "Manager", "BestPrice.lua")))
s.execute("""
    -- prices: wheat best at B (2.0), barley best at C (1.5), canola nowhere; the mill A buys both a bit cheaper
    PRICES = {[1] = {{name = "Mill", x = 10, z = 0, price = 1.8}, {name = "Port", x = 510, z = 0, price = 2.0}},
              [2] = {{name = "Mill", x = 10, z = 0, price = 1.3}, {name = "Silo", x = 1010, z = 0, price = 1.5}}}
    ADBestPrice.getStations = function(fillType) return PRICES[fillType] or {} end
    -- fill units {fillType, level}
    function unit(units) return {getFillUnits = function(self) return units end,
        getFillUnitFillType = function(self, i) return units[i][1] end, getFillUnitFillLevel = function(self, i) return units[i][2] end} end
    function makeTruck(mode, units)
        local sm = {first = ADGraphManager.mapMarkers[4], second = ADGraphManager.mapMarkers[3], name = "Truck"}
        function sm:getFirstMarker() return self.first end
        function sm:getSecondMarker() return self.second end
        function sm:setSecondMarker(i) self.second = ADGraphManager.mapMarkers[i] end
        function sm:setFirstMarker(i) self.first = ADGraphManager.mapMarkers[i] end
        function sm:getName() return self.name end
        function sm:getFillType() return 1 end
        local truck = {settings = {bestPriceUnload = mode}, ad = {stateModule = sm, trailerModule = {getHasAL = function() return false end}}}
        truck.units = units
        return truck
    end
    AutoDrive.getAllUnits = function(v) return v.units end
    AutoDrive.getAllFillLevels = function(units)
        local total = 0
        for _, u in ipairs(units) do for i, _ in ipairs(u:getFillUnits()) do if NAMES[u:getFillUnitFillType(i)] ~= "DIESEL" then total = total + u:getFillUnitFillLevel(i) end end end
        return total
    end
""")

# --- the load: own diesel tank left out
s.execute("""
    TRUCK_UNITS = {unit({{3, 400}}), unit({{1, 10000}, {2, 8000}})}   -- truck with diesel, trailer with wheat + barley
    LOAD = ADBestPrice.getLoad({units = TRUCK_UNITS})
""")
# PRICE-001 the own diesel tank is no load
assert s.eval("LOAD[1]") == 10000 and s.eval("LOAD[2]") == 8000 and s.eval("LOAD[3]") is None
# PRICE-001 the loaded fill type
assert s.eval("ADBestPrice.getLoadedFillType({units = TRUCK_UNITS})") == 1

# --- one stop: whole load value per target: A (mill) = 10000*1.8 + 8000*1.3 = 28400, B = 20000, C = 12000
s.execute("ONE = makeTruck(1, TRUCK_UNITS); MESSAGES = {}")
# PRICE-010 one stop plans
assert s.eval("ADBestPrice.apply(ONE, false)") is True
# PRICE-010 the target where the whole load brings the most
assert s.eval("ONE.ad.stateModule.second.name") == "A"
# PRICE-010 the message
assert s.eval("MESSAGES[1]") == "$l10n_AD_Driver_of; Truck $l10n_AD_bestPrice_switch; A (Mill)", s.eval("MESSAGES[1]")
# PRICE-023 with best price a stop ends when nothing more is taken
assert s.eval("ADBestPrice.finishesUnloadEarly(ONE)")
# old savegames: "yes" is one stop
s.execute("OLD = makeTruck(true, TRUCK_UNITS)")
# PRICE-014 an old "yes" is one stop
assert s.eval("ADBestPrice.getMode(OLD)") == 1
# off: nothing changes
s.execute("OFF = makeTruck(0, TRUCK_UNITS)")
# PRICE-013 off: nothing changes
assert s.eval("ADBestPrice.apply(OFF, false)") is False and s.eval("OFF.ad.stateModule.second.name") == "C"
# PRICE-023 off: no early finish
assert not s.eval("ADBestPrice.finishesUnloadEarly(OFF)")

# --- each product: wheat first (10000*2.0 at B = 20000 > barley 8000*1.5 at C = 12000)
s.execute("EACH = makeTruck(2, TRUCK_UNITS); MESSAGES = {}")
# PRICE-011 each product plans
assert s.eval("ADBestPrice.apply(EACH, false)") is True
# PRICE-011 the product worth most first, to where it pays most
assert s.eval("EACH.ad.stateModule.second.name") == "B"
# PRICE-011 the message names the products
assert s.eval("MESSAGES[1]").endswith("B (Port): Wheat"), s.eval("MESSAGES[1]")
# at B only the wheat is sold; the barley is left: drive on
s.execute("TRUCK_UNITS[2] = unit({{1, 0}, {2, 8000}}); EACH.units = TRUCK_UNITS")
# PRICE-020 something sellable left: drive on
assert s.eval("ADBestPrice.wantsNextStop(EACH, 8000)") is True
assert s.eval("ADBestPrice.apply(EACH, false)") is True
# PRICE-020 the next target, the stop counted
assert s.eval("EACH.ad.stateModule.second.name") == "C" and s.eval("EACH.ad.bestPriceStops") == 1

# --- each product: a stop only sells its products, the rest stays on board even if that selling point buys it
s.execute("""
    -- canola is best at the port too (B), barley best at the silo (C); the mill (A) buys wheat and barley but cheaper
    PRICES[4] = {{name = "Port", x = 510, z = 0, price = 3.0}, {name = "Silo", x = 1010, z = 0, price = 2.5}}
    MIX = makeTruck(2, {unit({{1, 10000}}), unit({{2, 8000}}), unit({{4, 2000}})})
    MESSAGES = {}
    ADBestPrice.apply(MIX, false)
    function trailer(fillType) return {getCurrentDischargeNode = function() return {fillUnitIndex = 1} end, getFillUnitFillType = function() return fillType end} end
""")
# PRICE-011 the stop for the best paid product
assert s.eval("MIX.ad.stateModule.second.name") == "B"
# PRICE-011 only the products best paid there
assert s.eval("MIX.ad.bestPriceProducts[1]") and s.eval("MIX.ad.bestPriceProducts[4]") and s.eval("MIX.ad.bestPriceProducts[2]") is None
# PRICE-011 the message lists them
assert s.eval("MESSAGES[1]").endswith("B (Port): Canola, Wheat"), s.eval("MESSAGES[1]")
# PRICE-022 those products tip there
assert s.eval("ADBestPrice.mayUnload(MIX, trailer(1))") and s.eval("ADBestPrice.mayUnload(MIX, trailer(4))")
# PRICE-022 the rest stays on board
assert not s.eval("ADBestPrice.mayUnload(MIX, trailer(2))")  # barley stays on board for the silo
# next stop: the silo for the barley; the mill would also buy it, but cheaper
s.execute("MIX.units = {unit({{1, 0}}), unit({{2, 8000}}), unit({{4, 0}})}")
# PRICE-020 next stop for the rest
assert s.eval("ADBestPrice.wantsNextStop(MIX, 8000)") is True
s.execute("ADBestPrice.apply(MIX, false)")
# PRICE-020 PRICE-022 the silo for the barley, which tips there
assert s.eval("MIX.ad.stateModule.second.name") == "C" and s.eval("ADBestPrice.mayUnload(MIX, trailer(2))")
# one stop sells everything the selling point buys: no restriction
s.execute("ONE2 = makeTruck(1, {unit({{1, 10000}}), unit({{2, 8000}})}); ADBestPrice.apply(ONE2, false)")
# PRICE-022 one stop: no restriction
assert s.eval("ONE2.ad.bestPriceProducts") is None and s.eval("ADBestPrice.mayUnload(ONE2, trailer(2))")
# best price off: no restriction either
# PRICE-022 best price off: no restriction
assert s.eval("ADBestPrice.mayUnload(makeTruck(0, {}), trailer(2))")
s.execute("PRICES[4] = nil")

# --- a product nobody buys is left: no next stop, so no endless waiting
s.execute("""
    STUCK = makeTruck(2, {unit({{1, 5000}, {4, 3000}})})
    ADBestPrice.apply(STUCK, false)
    STUCK.units = {unit({{1, 0}, {4, 3000}})}
""")
# PRICE-021 a product nobody buys: no next stop
assert s.eval("ADBestPrice.wantsNextStop(STUCK, 3000)") is False
# PRICE-021 the chain is over
assert s.eval("STUCK.ad.bestPriceActive") is False and s.eval("STUCK.ad.bestPriceStops") == 0
# --- a stop that sold nothing ends the chain
s.execute("NOSALE = makeTruck(2, {unit({{1, 10000}, {2, 8000}})}); ADBestPrice.apply(NOSALE, false)")
# PRICE-021 a stop that sold nothing ends the chain
assert s.eval("ADBestPrice.wantsNextStop(NOSALE, 18000)") is False

# --- at most MAX_STOPS stops for one load
s.execute("""
    LIMIT = makeTruck(2, {unit({{1, 10000}, {2, 8000}})})
    COUNT = 0
    for i = 1, 10 do
        ADBestPrice.apply(LIMIT, false)
        if not ADBestPrice.wantsNextStop(LIMIT, LIMIT.ad.bestPriceFillBefore - 100) then break end
        COUNT = COUNT + 1
    end
""")
# PRICE-020 at most 5 stops
assert s.eval("COUNT") == s.eval("ADBestPrice.MAX_STOPS") - 1, s.eval("COUNT")
# PRICE-020 at most 5 stops
assert s.eval("ADBestPrice.MAX_STOPS") == 5 and s.eval("COUNT") == 4
# the next load counts from 0 again
s.execute("ADBestPrice.apply(LIMIT, false)")
# PRICE-020 the next load counts from zero
assert s.eval("LIMIT.ad.bestPriceStops") == 0

# --- unload at (first marker): always one stop
s.execute("UA = makeTruck(2, {unit({{1, 10000}, {2, 8000}})}); UA.ad.stateModule.first = ADGraphManager.mapMarkers[4]")
# PRICE-013 unload mode: one stop, the first target
assert s.eval("ADBestPrice.apply(UA, true)") is True and s.eval("UA.ad.stateModule.first.name") == "A"
# --- target in "All": not used
s.execute("ALL = makeTruck(1, {unit({{1, 10000}})}); ALL.ad.stateModule.second = {name = 'X', id = 1, markerIndex = 9, group = 'All'}")
# PRICE-013 a target in "All" is not used
assert s.eval("ADBestPrice.apply(ALL, false)") is False
# --- folders switched off: not used
s.execute("SETTINGS.useFolders = false")
# PRICE-013 folders off: not used
assert s.eval("ADBestPrice.apply(makeTruck(1, {unit({{1, 10000}})}), false)") is False
# --- a factory with a loading and an unloading section: two targets near its selling point. The price belongs to
# the target nearest to where it is unloaded, not to the one that comes first in the folder (the loading section)
s.execute("""
    FACTORY = {{marker = {name = "Cannery load"}, x = 0, z = 40}, {marker = {name = "Cannery unload"}, x = 0, z = 4}}
    CANNERY = {{name = "Cannery", x = 0, z = 0, price = 1.2}}
    FP = ADBestPrice.getPrices(FACTORY, {[1] = CANNERY}, ADBestPrice.MAX_DISTANCE)
    FI = ADBestPrice.pickOneStop(FACTORY, FP, {[1] = 1000})
""")
# PRICE-012 the price belongs to the target nearest to the selling point
assert s.eval("FI") == 2 and s.eval("FP[1][1]") is None and s.eval("FP[2][1].price") == 1.2
# the unloading section does not take it (unload products of the target): the price goes to the next one
s.execute("""
    local original = ADUnloadFilter
    ADUnloadFilter = {getTargetFilter = function(marker) if marker.name == "Cannery unload" then return {BARLEY = true} end end,
        allows = function(set, name) return set == nil or set[name] == true end}
    FP2 = ADBestPrice.getPrices(FACTORY, {[1] = CANNERY}, ADBestPrice.MAX_DISTANCE)
    ADUnloadFilter = original
""")
# PRICE-012 a target that does not take it: the next nearest gets it
assert s.eval("FP2[1][1].price") == 1.2 and s.eval("FP2[2][1]") is None
# two selling points near one target: the nearest counts, as before; one too far away (over 60 m) counts nowhere
s.execute("""
    FP3 = ADBestPrice.getPrices({{marker = {name = "T"}, x = 0, z = 0}}, {[1] = {{name = "Near", x = 5, z = 0, price = 1}, {name = "Other", x = 20, z = 0, price = 3}, {name = "Far", x = 200, z = 0, price = 9}}}, ADBestPrice.MAX_DISTANCE)
""")
# PRICE-012 the nearest selling point counts
assert s.eval("FP3[1][1].station.name") == "Near"
s.execute("""
    FP4 = ADBestPrice.getPrices({{marker = {name = "T"}, x = 0, z = 0}}, {[1] = {{name = "Away", x = 0, z = 75, price = 9}}}, ADBestPrice.MAX_DISTANCE)
""")
# PRICE-012 a selling point more than 60 m from every target counts nowhere
assert s.eval("FP4[1][1]") is None and s.eval("ADBestPrice.MAX_DISTANCE") == 60

print("OK: best price (factory sections: the price belongs to the target at the unloading point, one stop for the whole load, each product with several stops, limits, own tanks, old savegames)")
