# Unload products (UNL)
Choose what is unloaded at the unload target: per vehicle ("unload only these products") and per target ("this
target takes only these products"); the rest stays on board. Code: `scripts/Manager/UnloadFilter.lua`,
`scripts/Gui/UnloadFilterGUI.lua`, `scripts/Events/UnloadFilterEvent.lua`.

## Lists
- **UNL-001** A list is a set of fill type names, written as text sorted and separated by `;`; an empty list (or none)
  allows everything.
- **UNL-002** A trailer tips at the target only if its product is allowed by the vehicle's list and by the target's
  list (and by best price, see PRICE-022); a target without a list sets no limit.
- **UNL-003** A stop with something left on board is done when nothing has been tipped for 3 seconds (a gap of more
  than half a second restarts the count); for Universal Autoload trailers with a limit after 10 seconds; without
  lists nothing finishes early.
- **UNL-004** Best price only plans with what the vehicle unloads and only at targets that take it (see PRICE-015).

## Saving and syncing
- **UNL-010** The vehicle's list is saved with the vehicle (`unloadFilter`) and read back; an empty list writes
  nothing.
- **UNL-011** The target lists are saved with the routes of the savegame and read back; a list of a target that no
  longer exists is not saved.
- **UNL-012** A renamed target keeps its list, also through the network function.
- **UNL-013** A client's change of a list goes to the server, which applies it and sends it to all clients; a
  client's request is answered with every vehicle list and the target lists.

## The dialog
- **UNL-020** The list shows what is on board (not the vehicle's own tanks) with the amount, plus the products already
  chosen; on Universal Autoload trailers it shows the pallets on board.
- **UNL-021** Ctrl+Alt+F in the vehicle, the button left of the unload target list in the HUD and the fleet
  overview's vehicle menu open it for the vehicle; in the editor, Ctrl+Alt+F on a waypoint with a target opens it for
  the target, with what the unloading points within 60 m take.
- **UNL-022** AutoDrive's "what to load" list in the HUD shows what is on board first (most first), right after
  "all", with the amount; the rest by name.

## Pallets (Universal Autoload)
- **UNL-030** With a vehicle list, only the pallets of the chosen products are set down at the target; the others
  stay on the trailer and are strapped again, and the place of a pallet that stays is not kept. Without a list
  Universal Autoload unloads everything itself.
- **UNL-031** Best price counts the pallets on Universal Autoload trailers.
- **UNL-032** With the Autoload unload position "center", the dialog shows a hint that only the belts are opened.
- **UNL-033** A Universal Autoload version AutoDrive does not know unloads nothing rather than everything, and a
  warning says it is not supported.
