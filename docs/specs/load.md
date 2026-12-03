# Load products and strapped load (LOAD)
Choose which pallets Universal Autoload picks up while AutoDrive loads, and count pallets and bales held by the
game's tension belts as load, released only where they are sold. Code: `scripts/Manager/UnloadFilter.lua` (load
products), `scripts/Manager/StrappedLoad.lua`, `scripts/Manager/PalletAreas.lua`.

## Load products
- **LOAD-001** Without a load list Universal Autoload loads AutoDrive's own fill type and nothing is hooked; with a
  list it is told to load all, and AutoDrive's check, installed once, chooses the pallets.
- **LOAD-002** With a list, Universal Autoload's own checks come first, then only pallets of the chosen products are
  accepted.
- **LOAD-003** Pallets put on by hand or by forklift are always accepted, and nothing is limited while the vehicle is
  not driven by AutoDrive.
- **LOAD-004** The load dialog lists the products of the pallets within 60 m of the vehicle or of its load target,
  with how many there are of each; pallets further away are left out.
- **LOAD-010** Universal Autoload is found through the trailer's specializations, not through a global name.
- **LOAD-011** The load list is saved with the vehicle (`loadFilter`) and read back, and a change goes through the
  server to every player.

## Strapped load
- **LOAD-020** Pallets and bales held by fastened tension belts count as load, each once (also when held by two
  belts); a tractor or machine on a low-loader never counts, and with the belts open nothing counts.
- **LOAD-021** On a Universal Autoload vehicle only the pallets Autoload does not track count (put on by forklift),
  and they are added to Autoload's fill levels and count as loaded; on an APalletAutoLoader vehicle nothing counts.
- **LOAD-022** A trailer without a tippable load of its own reports its strapped load as its fill level, counted as
  full; a tipper with belts keeps its own levels.
- **LOAD-023** At the unload target only the pallets and bales of the products sold there are released from the
  belts, one by one, wherever they sit and on every trailer; the belts stay closed and everything else stays locked
  and can not be sold; while they are taken the vehicle holds still and its motor keeps running.
- **LOAD-024** The stop waits until every released one is sold, or 5 seconds after the last sale, at most 60 seconds;
  then what is left is locked again, and the stop is done (the rest is for other stops). A log line says how many
  were sold there.
- **LOAD-025** With nothing to sell there, nothing is released and the stop is done at once; without best price or
  lists everything is released (as pressing L); a tippable load still on board keeps the stop going.
- **LOAD-026** On a Universal Autoload vehicle with Autoload's unload position "off", the tracked pallets of products
  sold there are released too; with "center" Autoload does it its own way.
- **LOAD-027** A game version without single-object release opens the whole trailer when one of its products is sold
  there, and closes it again after.
- **LOAD-028** The strapped load is wired into the fill levels, the unload task, Universal Autoload's levels, best
  price and the unload list.

## Pallet areas
- **LOAD-030** The pallet triggers of every unloading station can be made taller by a factor (`HEIGHT_FACTOR`, a
  constant in the code, not a setting). This build ships it switched off, with factor 1: no trigger is changed and
  nothing is logged.
- **LOAD-031** With a factor, only pallet triggers are changed, to that factor times their height, taken out of and
  back into physics, once each, also for stations placed later (checked every 10 seconds), on the server; a failure
  leaves a trigger as it was; when none is found a report says so; it is logged.
