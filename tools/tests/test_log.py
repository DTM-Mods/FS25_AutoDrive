import run_undo_test as t
import test_new as n

s, c = n.server_with(20, 21, client=True)
s.execute("ADGraphManager:moveWayPoint(3, 1, 1, 1, 0, false); ADUndoManager:undo(nil)")
# UNDO-066 single player: no log lines
assert s.eval("#LOGS") == 0, s.eval("LOGS[1]")

# multiplayer
for rt in (s, c):
    rt.execute("g_currentMission.missionDynamicInfo = {isMultiplayer = true}; g_currentMission.playerUserId = 1")
s.execute("g_currentMission.userManager.getUserIdByConnection = function(self, conn) return conn.userId end; PLAYERS.B.userId = 2; PLAYERS.B.streamId = 5")
n.as_player(s, "A", "ADGraphManager:createWayPointWithConnections(1, 2, 3, {}, {}, 0, false, false, false, nil, false)")
n.as_player(s, "B", "ADGraphManager:moveWayPoint(4, 6, 6, 6, 0, false)")
n.undo_as(s, "A")
n.undo_as(s, "B")
n.undo_as(s, "A")
s.execute("ADUndoManager:beginGroup({}, nil)")
# a name with format characters must not break the log
s.execute("PLAYERS.C.user.nickname = '100%% %s'")
n.undo_as(s, "C")
server_lines = list(s.eval("LOGS").values())
for line in server_lines:
    print("server:", line)
# UNDO-066 in multiplayer every line starts with [AD Undo]: steps recorded, undo requests and their result
assert server_lines and all(line.startswith("[AD Undo] ") for line in server_lines), server_lines
assert any("recorded for 'Bob'" in line for line in server_lines), server_lines
assert any("undo requested by" in line and "refused AD_undo_conflict" in line for line in server_lines), server_lines
# UNDO-066 a player name with percent signs is written as it is
assert any("100%% %s" in line for line in server_lines), server_lines
# client side
c.execute("ADUndoManager:setClientAvailability(true, false); ADUndoManager.showFeedback('AD_undo_empty', 0, 0, {})")
client_lines = list(c.eval("LOGS").values())
for line in client_lines:
    print("client:", line)
# UNDO-066 the client logs the HUD state and the feedback it got
assert any(line.startswith("[AD Undo] HUD buttons") for line in client_lines), client_lines
assert any(line.startswith("[AD Undo] feedback from server") for line in client_lines), client_lines
print("OK")
