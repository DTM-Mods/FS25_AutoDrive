"""The fleet overview screen: the unload list in a row, the refresh every second, enter / start-stop / double click,
the statistics views and their requests, the send-to list of targets, and a failing map draw."""
import os
import run_undo_test as t

s = t.make_runtime(True)
s.execute("""
    Class = function(c, super) local mt = {__index = c}; setmetatable(c, {__index = super}); return mt end
    DialogElement = {new = function(target, mt) return setmetatable({}, mt) end, include = function() end}
    ADGuiDebugMixin = {}
    FillType = {UNKNOWN = 0}
    ADMessagesManager = {messageTypes = {INFO = 1, WARN = 2, ERROR = 3}, history = {}, getHistory = function(self) return self.history end}
    ADNotificationsHistoryGui = {ICON_SLICES = {"ad_gui.info_icon", "ad_gui.warn_icon", "ad_gui.error_icon"}}
    AutoDrive.getSetting = function(name) return nil end
    AutoDrive.MODE_DRIVETO = 1; AutoDrive.MODE_PICKUPANDDELIVER = 2; AutoDrive.MODE_DELIVERTO = 3
    AutoDrive.Hud = {getModeName = function() return "Drive to" end}
    AutoDrive.getAllUnits = function() return {} end
    g_fillTypeManager = {getFillTypeByName = function(self, n) return {title = n:sub(1, 1) .. n:sub(2):lower()} end}
    g_localPlayer = {getFarmId = function() return 1 end}
    function truck(name)
        local sm = {name = name, mode = 1, active = false}
        function sm:isActive() return self.active end
        function sm:getName() return self.name end
        function sm:getMode() return self.mode end
        function sm:getFirstMarkerName() return "Field" end
        function sm:getSecondMarkerName() return "Silo" end
        function sm:getCurrentLocalizedTaskInfo() return "" end
        return {ad = {stateModule = sm}, getOwnerFarmId = function() return 1 end, settings = {}}
    end
    A, B = truck("Alpha"), truck("Bravo")
    AutoDrive.getAllVehicles = function() return {A, B} end
    -- the list element of the screen
    LIST = {selected = 1, reloads = 0}
    function LIST:setDataSource() end
    function LIST:reloadData() self.reloads = self.reloads + 1 end
    function LIST:getSelectedIndexInSection() return self.selected end
    function button() return {setText = function(self, text) self.text = text end} end
""")
for f in [("Manager", "WorkSchedule.lua"), ("Manager", "Statistics.lua"), ("Gui", "FleetGUI.lua"), ("Gui", "SendToGUI.lua"), ("Gui", "FleetMap.lua")]:
    s.execute(t.read(os.path.join(t.MOD, "scripts", *f)))
s.execute("""
    GUI = ADFleetGui.new()
    GUI.vehicleList, GUI.viewButton, GUI.titleText, GUI.actionButton = LIST, button(), button(), button()
    ADFleetGui.superClass = function() return {onOpen = function() end, update = function() end} end
    REQUESTS, RESETS = 0, {}
    AutoDriveStatisticsEvent = {request = function() REQUESTS = REQUESTS + 1 end, requestReset = function(v) table.insert(RESETS, v) end}
    CALLS = {}
    ADInputManager = {onInputCall = function(self, v, input, farm) table.insert(CALLS, {v, input}) end}
    ENTERED, MENU = nil, nil
    AutoDrive.requestToEnterVehicle = function(v) ENTERED = v end
    AutoDrive.onOpenVehicleMenu = function(v) MENU = v end
    GUI.onClickBack = function() CLOSED = true end
    ADUnloadFilter.setVehicleFilter(B, {WHEAT = true, BARLEY = true})
    GUI:onOpen()
""")
rows = [s.eval("GUI.rows[%d].text" % i) for i in (1, 2)]
# FLEET-004 a vehicle with an unload list shows its products in the row
assert "Barley, Wheat" in rows[1] and "Barley" not in rows[0], rows
s.execute("N = LIST.reloads; GUI:update(600)")
# FLEET-005 refreshed every second, not more often
assert s.eval("LIST.reloads") == s.eval("N")
s.execute("GUI:update(500)")
assert s.eval("LIST.reloads") == s.eval("N") + 1
s.execute("LIST.selected = 2; CLOSED = false; GUI:onClickEnter()")
# FLEET-006 enter vehicle closes the screen and enters the selected one
assert s.eval("ENTERED == B") and s.eval("CLOSED")
s.execute("GUI:onClickStartStop()")
# FLEET-006 start / stop starts or stops the selected vehicle's job
assert s.eval("CALLS[1][1] == B") and s.eval("CALLS[1][2]") == "input_start_stop"
s.execute("GUI:onDoubleClick(LIST, 1, 1)")
# FLEET-006 a double click opens the vehicle menu
assert s.eval("MENU == A")
views = []
for _ in range(4):
    s.execute("GUI:onClickView()")
    views.append((s.eval("GUI.statsPeriod"), s.eval("GUI.viewButton.text"), s.eval("GUI.titleText.text")))
# FLEET-010 the view button: statistics (total), today, the last 7 days, back to the state; the button shows the next view
assert [v[0] for v in views] == [s.eval("ADStatistics.PERIOD_TOTAL"), s.eval("ADStatistics.PERIOD_TODAY"), s.eval("ADStatistics.PERIOD_WEEK"), None], views
assert [v[1] for v in views] == [t.TEXTS["button_ad_statsToday"], t.TEXTS["button_ad_statsWeek"], t.TEXTS["button_ad_status"], t.TEXTS["button_ad_statistics"]], views
assert [v[2] for v in views] == [t.TEXTS["gui_ad_fleetTitleTotal"], t.TEXTS["gui_ad_fleetTitleToday"], t.TEXTS["gui_ad_fleetTitleWeek"], t.TEXTS["gui_ad_fleetTitle"]], views
s.execute("REQUESTS = 0; GUI:onClickView()")
# FLEET-011 the statistics are asked for when a statistics view opens, and every 2 seconds while it shows
assert s.eval("REQUESTS") == 1
s.execute("GUI:update(1500)")
assert s.eval("REQUESTS") == 1
s.execute("GUI:update(600)")
assert s.eval("REQUESTS") == 2
# FLEET-011 in a statistics view the action button resets the selected vehicle
assert s.eval("GUI.actionButton.text") == t.TEXTS["button_ad_resetStatistics"]
s.execute("CALLS = {}; LIST.selected = 1; GUI:onClickStartStop()")
assert s.eval("RESETS[1] == A") and s.eval("#CALLS") == 0

# --- load and fuel in the row
s.execute("""
    FUELV = {spec_motorized = {consumersByFillTypeName = {DIESEL = {fillUnitIndex = 1}, DEF = {fillUnitIndex = 2}, AIR = {}}},
        getFillUnitFillLevelPercentage = function(self, i) return ({0.62, 0.18})[i] end}
    UNITS = {{}, {}}
    AutoDrive.getAllUnits = function(v) return v.units end
    AutoDrive.getAllFillLevels = function(units) return 7500, 10000 end
""")
# FLEET-002 the fuel is the lowest of the vehicle's own consumables
assert abs(s.eval("ADFleetGui.getFuelPercent(FUELV)") - 18) < 1e-9
assert s.eval("ADFleetGui.getFuelPercent({})") is None
# FLEET-002 the load in percent of all units, none without units
assert s.eval("ADFleetGui.getLoadPercent({units = UNITS})") == 75 and s.eval("ADFleetGui.getLoadPercent({units = {}})") is None
s.execute("A.spec_motorized = FUELV.spec_motorized; A.getFillUnitFillLevelPercentage = FUELV.getFillUnitFillLevelPercentage; A.units = UNITS; ROWS = ADFleetGui.getRows()")
# FLEET-002 rounded in the row
assert "load 75%  |  fuel 18%" in s.eval("ROWS[1].text"), s.eval("ROWS[1].text")

# --- send to: the targets, by folder and name, with the distance; debug targets left out
s.execute("""
    ADGraphManager.wayPoints = {{id = 1, x = 0, y = 0, z = 2500}, {id = 2, x = 0, y = 0, z = 100}, {id = 3, x = 0, y = 0, z = 0}, {id = 4, x = 0, y = 0, z = 0}}
    ADGraphManager.mapMarkers = {{id = 1, markerIndex = 1, name = "mill", group = "Sell"}, {id = 2, markerIndex = 2, name = "Barn", group = "All"},
        {id = 3, markerIndex = 3, name = "Apple Shop", group = "Sell"}, {id = 4, markerIndex = 4, name = "debug", group = "All", isADDebug = true}}
    getWorldTranslation = function() return 0, 0, 0 end
    TARGETS = ADSendToGui.getTargets({components = {{node = 1}}})
""")
texts = [s.eval("ADSendToGui.getRowText(TARGETS[%d])" % i) for i in range(1, s.eval("#TARGETS") + 1)]
# FLEET-020 by folder, then name (case ignored), the folder before the name, the distance in km; no debug target
assert texts == ["Barn  (0.1 km)", "Sell > Apple Shop  (0.0 km)", "Sell > mill  (2.5 km)"], texts

# --- the map: a failing draw stops the fleet drawing with one warning
s.execute("""
    WARNINGS = {}
    Logging.warning = function(fmt, ...) table.insert(WARNINGS, string.format(fmt, ...)) end
    AutoDrive.getSetting = function(name) return name == "showFleetOnMap" end
    ADFleetMap.getVehicles = function() error("boom") end
    ADFleetMap.safeDraw({}); ADFleetMap.safeDraw({})
""")
# FLEET-042 one warning, then no more drawing
assert s.eval("#WARNINGS") == 1 and "fleet on the map can not draw" in s.eval("WARNINGS[1]") and s.eval("ADFleetMap.drawFailed")

print("OK: fleet overview screen (unload list in the row, refresh every second, enter / start-stop / double click, "
      "statistics views and requests, reset), send-to targets, a failing map draw")
