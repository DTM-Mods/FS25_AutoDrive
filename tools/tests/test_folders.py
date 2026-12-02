"""Target folders: sub folders as paths (shown by their last part, indented, listed only while the parents are
expanded), rename with sub folders, the color cycle, folder colors in the savegame and in route exports, and the
folder event through the network stream."""
import os
import run_undo_test as t

s = t.make_runtime(True)
s.execute("""
    Class = function(c, super) local mt = {__index = c}; setmetatable(c, {__index = super}); return mt end
    Event = {new = function(mt) return setmetatable({}, mt) end}
    InitEventClass = function() end
    -- like the game: an event the server broadcasts with sendLocal also runs on the server
    local captureUndo = g_server.broadcastEvent
    g_server.broadcastEvent = function(self, ev, sendLocal)
        if ev.groupName ~= nil then
            if sendLocal then ev:run({getIsServer = function() return true end}) end
            return
        end
        return captureUndo(self, ev, sendLocal)
    end
""")
for f in [("Hud", "GenericHudElement.lua"), ("Hud", "PullDownList.lua"), ("Events", "GroupsEvent.lua")]:
    s.execute(t.read(os.path.join(t.MOD, "scripts", *f)))
s.execute(t.read(os.path.join(t.MOD, "scripts", "XML.lua")))
s.globals().setupNetwork(10, 1)
s.execute("ADGraphManager.mapMarkers = {}; ADGraphManager.groups = {All = 1}; ADGraphManager.groupColors = {}; ADUndoManager:clear()")
G = "ADGraphManager"

# --- sub folders are paths
# FOLDER-001 a typed name is cleaned, the list shows the last part, one level per separator
assert s.eval(G + ":normalizeGroupName('Farm / /Silos/')") == "Farm/Silos"
assert s.eval(G + ":getGroupDisplayName('Farm/Silos')") == "Silos" and s.eval(G + ":getGroupDisplayName('Farm')") == "Farm"
assert s.eval(G + ":getGroupDepth('Farm')") == 0 and s.eval(G + ":getGroupDepth('Farm/Silos/North')") == 2
assert s.eval(G + ":getParentGroupName('Farm/Silos/North')") == "Farm/Silos"
s.execute(G + ":addGroup('Farm/Silos/North', false)")
# FOLDER-002 adding a sub folder adds its missing parents
assert s.eval(G + ".groups['Farm']") is not None and s.eval(G + ".groups['Farm/Silos']") is not None
assert s.eval(G + ".groups['Farm/Silos/North']") is not None

# --- the target list: a sub folder only while its parents are expanded, with its depth for the indentation
s.execute("""
    SETTINGS = {useFolders = true}
    AutoDrive.getSetting = function(name) return SETTINGS[name] end
    EDITOR = true
    AutoDrive.isEditorModeEnabled = function() return EDITOR end
    LIST = setmetatable({type = ADPullDownList.TYPE_TARGET, selected = 1,
        groupNames = {"Farm", "Farm/Silos", "Field"},
        options = {{{displayName = "Barn", returnValue = 1}}, {{displayName = "Silo A", returnValue = 2}}, {{displayName = "Field 1", returnValue = 3}}}},
        {__index = ADPullDownList})
    V = {ad = {destinationFilterText = "", groups = {Farm = false, ["Farm/Silos"] = true, Field = true}}}
    function names()
        local list, i = {}, 1
        while true do
            local e = LIST:getListElementByIndex(V, i)
            if e == nil then break end
            table.insert(list, e.displayName .. ":" .. tostring(e.depth))
            i = i + 1
        end
        return table.concat(list, ",")
    end
""")
# FOLDER-003 Farm collapsed: its sub folder is not listed
assert s.eval("names()") == "Farm:0,Field:0,Field 1:0", s.eval("names()")
s.execute("V.ad.groups.Farm = true")
# FOLDER-003 FOLDER-001 Farm expanded: the sub folder by its last part, one level deeper
assert s.eval("names()") == "Farm:0,Barn:0,Silos:1,Silo A:1,Field:0,Field 1:0", s.eval("names()")
# FOLDER-001 the list indents by the depth
assert s.eval("ADPullDownList.INDENT") == "   "
assert "string.rep(ADPullDownList.INDENT, depth)" in t.read(os.path.join(t.MOD, "scripts", "Hud", "PullDownList.lua"))
# FOLDER-004 a sub folder can be added in the editor, not to All or the debug folder, not outside the editor
assert s.eval("LIST:canAddSubFolder('Farm')") and not s.eval("LIST:canAddSubFolder('All')")
assert not s.eval("LIST:canAddSubFolder(ADGraphManager.debugGroupName)")
s.execute("EDITOR = false")
assert not s.eval("LIST:canAddSubFolder('Farm')")

# --- rename: sub folders and targets move along; refused cases
s.execute("""
    EDITOR = true
    ADGraphManager:createMapMarker(3, 'Silo A', false); ADGraphManager:changeMapMarkerGroup('Farm/Silos', 1, false)
    ADGraphManager:addGroup('Shed', false)
""")
for old, new in [("All", "X"), (s.eval(G + ".debugGroupName"), "X"), ("Nope", "X"), ("Farm", ""), ("Farm", "Farm"),
                 ("Farm", "All"), ("Farm", "Farm/Silos/Inner"), ("Farm/Silos", "Shed")]:
    # FOLDER-010 refused: All, the debug folder, a missing folder, empty or unchanged names, into itself, a clash
    assert not s.eval(G + ":canRenameGroup(%r, %r)" % (old, new)), (old, new)
assert s.eval(G + ":canRenameGroup('Farm', 'Home')")
s.execute(G + ":renameGroup('Farm', 'Home', false)")
# FOLDER-010 the sub folders are renamed, their targets move along
assert s.eval(G + ".groups['Home/Silos/North']") is not None and s.eval(G + ".groups['Farm/Silos']") is None
assert s.eval(G + ".mapMarkers[1].group") == "Home/Silos"

# --- colors: 12 and back to the default; a color from elsewhere starts again
s.execute("""
    CYCLE = {}
    local c = nil
    for i = 1, 13 do c = LIST:getNextFolderColor(c); CYCLE[i] = c and string.format("%.2f,%.2f,%.2f", c[1], c[2], c[3]) or "default" end
""")
cycle = list(s.eval("CYCLE").values())
# FOLDER-020 red, orange, yellow, lime, green, cyan, light blue, blue, purple, pink, brown, white, then the default
assert cycle == ["1.00,0.25,0.25", "1.00,0.55,0.10", "1.00,0.90,0.20", "0.55,1.00,0.20", "0.15,0.80,0.30", "0.20,0.90,0.90",
                 "0.40,0.70,1.00", "0.30,0.40,1.00", "0.70,0.40,1.00", "1.00,0.45,0.80", "0.70,0.50,0.30", "1.00,1.00,1.00",
                 "default"], cycle
# FOLDER-020 a color not in the list starts the cycle again
assert s.eval("LIST:getNextFolderColor({0.123, 0.456, 0.789})[1]") == 1 and s.eval("LIST:getNextFolderColor({0.123, 0.456, 0.789})[2]") == 0.25
# FOLDER-020 the folder's name is drawn in its color
assert "setTextColor(folderColor[1], folderColor[2], folderColor[3], 1)" in t.read(os.path.join(t.MOD, "scripts", "Hud", "PullDownList.lua"))

# --- the savegame: folder colors as "r g b", read back, colored empty folders kept, only existing folders saved
s.execute("""
    XMLV = {}
    local function set(id, k, v) XMLV[k] = v end
    local function get(id, k) return XMLV[k] end
    setXMLString, setXMLInt, setXMLFloat, setXMLBool = set, set, set, set
    getXMLString, getXMLInt, getXMLFloat, getXMLBool = get, get, get, get
    hasXMLProperty = function(id, k) for key in pairs(XMLV) do if key == k or key:sub(1, #k + 1) == k .. "#" or key:sub(1, #k + 1) == k .. "." then return true end end return false end
    removeXMLProperty = function() end
    createXMLFile = function() return 1 end
    saveXMLFile = function() end
    AutoDrive.getXMLFile_new = function() return "AutoDrive_config.xml" end
    AutoDrive.settings = {}; AutoDrive.experimentalFeatures = {}
    AutoDrive.loadedMap = "Map"; AutoDrive.version = "3.0.1.4"; AutoDrive.currentDebugChannelMask = 0
    Utils = Utils or {}
    Utils.getNoNil = function(a, b) if a == nil then return b end return a end
    string.split = string.split or function(str, sep)
        local r = {}
        for part in (str .. sep):gmatch("(.-)" .. sep:gsub("%p", "%%%0")) do table.insert(r, part) end
        return r
    end
    ADGraphManager:addGroup('Empty', false)
    ADGraphManager:setGroupColor('Home', {1, 0.25, 0.25}, false)
    ADGraphManager:setGroupColor('Empty', {0.2, 0.9, 0.9}, false)
    ADGraphManager.groupColors['Gone'] = {0, 0, 1}       -- a color without its folder
    AutoDrive.saveToXML(1)
""")
saved = {s.eval("XMLV['AutoDrive.groupColors.g(%d)#name']" % i): s.eval("XMLV['AutoDrive.groupColors.g(%d)#color']" % i) for i in range(0, 3)}
# FOLDER-021 saved as "r g b" under AutoDrive.groupColors, only for existing folders
assert saved == {"Home": "1.000 0.250 0.250", "Empty": "0.200 0.900 0.900", None: None}, saved
assert s.eval("AutoDrive.groupColorToString({1, 0.25, 0})") == "1.000 0.250 0.000"
# FOLDER-021 a broken color is ignored
assert s.eval("AutoDrive.groupColorFromString('1 x 0')") is None and s.eval("AutoDrive.groupColorFromString('')") is None
s.execute("""
    ADGraphManager.groups = {All = 1}; ADGraphManager.groupColors = {}; ADGraphManager.mapMarkers = {}
    ADGraphManager.resetWayPoints = ADGraphManager.resetWayPoints or function() end
    local ok, err = pcall(AutoDrive.readFromXML, 1)
    READ_ERROR = (not ok) and tostring(err) or nil
""")
# FOLDER-021 read back: the colors, the empty colored folder kept
assert s.eval(G + ".groupColors['Home'][2]") == 0.25 and s.eval(G + ".groupColors['Empty'][3]") == 0.9, s.eval("READ_ERROR")
assert s.eval(G + ".groups['Empty']") is not None

# --- route exports carry the colors
s.execute("""
    XMLV = {}
    AutoDrive.writeGraphToXml(1, "routeExport", {}, {}, {All = 1, Home = 2, Plain = 3}, {Home = {0.7, 0.5, 0.3}})
    local _, _, GROUPS, COLORS = AutoDrive.readGraphFromXml(1, "routeExport")
    READ_GROUPS, READ_COLORS = GROUPS, COLORS
""")
# FOLDER-022 the folder's color as #c in the export
assert any(k.startswith("routeExport.groups.g(") and k.endswith("#c") and v == "0.700 0.500 0.300" for k, v in s.eval("XMLV").items())
# FOLDER-022 read back from the export, a folder without a color has none
assert s.eval("READ_COLORS.Home[1]") == 0.7 and s.eval("READ_COLORS.Plain") is None
rm = t.read(os.path.join(t.MOD, "scripts", "Manager", "RoutesManager.lua"))
# FOLDER-022 the routes manager exports and imports them, and loading routes applies them
assert rm.count("ADGraphManager:getGroupColors())") == 2 and "AutoDriveRoutesUploadEvent.sendEvent(wayPoints, mapMarkers, groups, groupColors)" in rm
assert "ADGraphManager:replaceNetwork(self.wayPoints, self.mapMarkers, self.groups, self.groupColors)" in t.read(os.path.join(t.MOD, "scripts", "Events", "Graph", "RoutesUploadEvent.lua"))

# --- the folder event: rename with its new name, color with its values or none, through the stream
s.execute("""
    FSTREAM, FPOS = {}, 0
    local function w(id, v) table.insert(FSTREAM, v) end
    local function r() FPOS = FPOS + 1; return FSTREAM[FPOS] end
    streamWriteUInt8, streamWriteFloat32, streamWriteString = w, w, w
    streamWriteBool = function(id, v) table.insert(FSTREAM, v); return v end
    streamReadUInt8, streamReadFloat32, streamReadString, streamReadBool = r, r, r, r
    AutoDrive.streamWriteStringOrEmpty = function(id, v) table.insert(FSTREAM, v or "") end
    ADGraphManager.groups = {All = 1, Farm = 2}; ADGraphManager.groupColors = {}
    function roundTrip(ev)
        FSTREAM, FPOS = {}, 0
        ev:writeStream(1, nil)
        local got = AutoDriveGroupsEvent.emptyNew()
        got:readStream(1, {getIsServer = function() return true end})
        return got
    end
    E1 = roundTrip(AutoDriveGroupsEvent.new("Farm", AutoDriveGroupsEvent.TYPE_SET_COLOR, nil, {0.4, 0.7, 1}))
    E2 = roundTrip(AutoDriveGroupsEvent.new("Farm", AutoDriveGroupsEvent.TYPE_SET_COLOR, nil, nil))
    E3 = roundTrip(AutoDriveGroupsEvent.new("Farm", AutoDriveGroupsEvent.TYPE_RENAME, "Yard"))
""")
# FOLDER-030 a color goes with its three values and is applied
assert s.eval("E1.color[2]") == 0.7 and s.eval("E2.color") is None
# FOLDER-030 the rename goes with its new name and is applied on the receiving side
assert s.eval("E3.newGroupName") == "Yard" and s.eval(G + ".groups['Yard']") is not None and s.eval(G + ".groups['Farm']") is None
# FOLDER-030 the color event set the color, the default event removed it again (applied in order)
assert s.eval(G + ".groupColors['Farm']") is None and s.eval(G + ".groupColors['Yard']") is None

print("OK: target folders (paths, list by expanded parents with depth, sub folder rules, rename with sub folders and targets, "
      "12 colors and back, savegame and export colors, folder event)")
