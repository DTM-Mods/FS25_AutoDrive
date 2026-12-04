# Undo and redo in the route editor (UNDO)
Overdrive keeps a history of every change to the route network, so a player can undo (Ctrl+Z) and redo (Ctrl+Y)
their own edits. The history lives on the server, works per player in multiplayer and sends every undo or redo to
all players as one event. Code: `scripts/Manager/UndoManager.lua`, `scripts/Events/Graph/UndoRedoEvent.lua`.

## What can be undone
- **UNDO-001** Every edit of the route network can be undone and redone, and an undo restores exactly the network
  before the edit (waypoint ids, positions, flags, field ids, out and incoming connections, targets with their
  names and folders, folders and their colors): creating, deleting and moving waypoints, recorded points,
  connections (one-way, two-way, reverse, set or toggled), curves, creating, renaming, deleting targets and moving
  them to another folder, adding, renaming, deleting folders and changing a folder's color.
- **UNDO-002** A redo restores exactly the network after the edit it redoes.
- **UNDO-003** The history holds the last 100 steps (`MAX_STEPS`); older steps are dropped, also after hundreds of
  edits.
- **UNDO-004** An undo with nothing left to undo changes nothing and says "Nothing to undo"; a redo with nothing to
  redo says "Nothing to redo".
- **UNDO-005** A new edit after an undo clears the player's redo steps.
- **UNDO-006** Generating a field's points (Ctrl+Shift+F) is one undo step: the field's old points are removed and
  the new ones added, also when the game runs the server's own copy of the network events a frame later; the new
  points form a closed two-way loop numbered after the removal, carry the field id, and the clients get one event
  with which they build the same network. Regenerating a field replaces its points again in one step.
- **UNDO-007** Routes loaded with the routes manager are one step ("routes loaded"): one undo brings back the
  previous network with its folders and colors, also on the clients, and edits made on the loaded network undo
  before it.
- **UNDO-008** Renaming a folder to a path (`Home/Farm`), deleting a folder and changing a folder's color are undone
  with the targets back in their folders and the color back: the texts are `folder "Home" created, folder "Farm"
  renamed to "Home/Farm"`, `folder "Farm" deleted` and `color of folder "Yard" changed`.
- **UNDO-009** The routes a placeable with prepared AutoDrive routes adds are one undo step.

## Steps
- **UNDO-010** Changes made between the begin and the end of one action (deleting a selection, a section tool, a
  curve, a recorded drive, a field's points) are one undo step.
- **UNDO-011** Moving the same waypoint again within 10 seconds (`NUDGE_MERGE_TIME`) by the same player adds to the
  same step; a move after 10 seconds, of another waypoint or by another player is a new step.
- **UNDO-012** A waypoint moved back to where it started leaves no undo step.

## Messages
- **UNDO-020** The message says what was undone or redone and how many steps are left:
  `Undone: <what> (<n> more to undo, <m> to redo)` and `Redone: <what> (...)`, with texts for a created, deleted or
  moved waypoint, several waypoints, a toggled side road, a changed connection, and a target created, renamed
  (`target "Silo" renamed to "Big Silo"`), moved to a folder (`moved to folder "G1"`) or deleted; a target name
  with a percent sign is shown as it is.
- **UNDO-021** A client gets the message through the undo event (text key, counts and parts) and shows the same
  text as the server.
- **UNDO-022** Deleting a waypoint with several targets on it removes all of them (`2 targets deleted`), and the
  undo brings all of them back on their waypoint (see EDIT-030).

## Highlights
- **UNDO-030** After an undo or redo the affected waypoints are marked: added or restored green (1), changed
  yellow (2), removed magenta (3), as a sphere and a line each, for 4 seconds (`HIGHLIGHT_DURATION`); a change of a
  connection marks both waypoints as changed.
- **UNDO-031** At most 200 points are marked (`HIGHLIGHT_MAX_POINTS`); a bigger change, e.g. a recorded drive of
  300 points, is sampled down to 200.
- **UNDO-032** A moved waypoint's mark also remembers its previous position, for a line from there.
- **UNDO-033** When the marks are far from the player's vehicle, an arrow from the vehicle points at them; when the
  vehicle is close, no arrow is drawn.

## Preview and HUD state
- **UNDO-040** A preview (held Left Alt + Z, or a right click on the undo icon) shows what the next undo would change
  without changing anything: the marks stay while it is held and the message says `Next undo: <what>`; letting go
  removes the marks.
- **UNDO-041** A client's preview is worked out by the server and sent only to the client that asked, with the marks
  (including the previous position of a moved waypoint).
- **UNDO-042** The server tells each client whether it can undo and redo (for the HUD's undo and redo icons): a
  player without own steps can do neither, after an undo the player can redo.

## While recording
- **UNDO-050** While a drive is recorded, an undo removes the last recorded points covering at least 10 m
  (`RECORDING_UNDO_DISTANCE`), says `Recording: removed the last <n> recorded points, ...`, and the recording goes on
  from the point before them; the preview says `Next undo: the last <n> recorded points`.
- **UNDO-051** While recording, redo is refused ("Redo is not possible while recording"), and undo stops at the first
  recorded point ("Start of the recording reached ...").
- **UNDO-052** Once the recording is stopped, one undo removes the whole recorded drive.

## Multiplayer
- **UNDO-060** Each player undoes only their own edits (identified by the user's unique id; the host and single
  player are the local owner). An older own edit can be undone after other players edited other waypoints.
- **UNDO-061** When another player changed the network after the player's edit in a way that depends on it (a
  structural change after a created waypoint, an edit of the same waypoint), the undo is refused with
  `Can't undo yet: <name> changed the route network after your last edit`, or `another player` when the name is
  empty.
- **UNDO-062** An undo by one player drops the redo steps of the other players; a player without own steps gets
  "Nothing to undo".
- **UNDO-063** Whatever order players undo and redo in, the clients stay in sync with the server, and undoing every
  step from the top leads back to the network before the first edit.
- **UNDO-064** A change a client sends to a dedicated server (moving several waypoints, a move, a connection, a
  delete) is that client's own undo step, also when the server runs its own copy of the event later; the other
  clients still get it once. The host's own changes are the local owner's.
- **UNDO-065** While a client's network event runs on the server, the undo manager knows the client as the actor;
  afterwards nobody is; after an error in the event nobody is from the next frame on. The own connection of the host
  counts as the local player.
- **UNDO-066** In multiplayer the undo manager writes diagnostic lines starting with `[AD Undo]` to the log
  (steps recorded, undo requests and their result, the HUD state on a client); in single player it writes none. A
  player name with percent signs does not break the log.

## History cleared
- **UNDO-070** Placing the color selection points clears the history and says
  `Undo history cleared: color selection points used`, also to every client; when the history is already empty, no
  second message is shown. A client that gets the notice for the debug markers shows
  `Undo history cleared: debug markers changed`.
