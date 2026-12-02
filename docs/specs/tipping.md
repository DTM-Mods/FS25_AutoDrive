# While tipping (TIP)
The vehicle setting While tipping: Drive through (as AutoDrive always did) or Stand still (default). With stand still
the vehicle gets no throttle, the handbrake and the full brake on every unit while the load runs. Code:
`scripts/Manager/GroundUnload.lua`, `scripts/Tasks/UnloadAtDestinationTask.lua`.

## On the ground (bunker silo, heap)
- **TIP-001** With stand still, the vehicle stops at the first place it can tip and stays while the load runs; it waits
  up to 30 seconds for the load to start (the tipper body rises first); once the load ran, after 6 seconds without
  anything coming out (the heap is full) it moves on until the load runs again, then stops again; a load that never
  runs moves on after 30 seconds; a new, fuller load starts fresh.
- **TIP-002** Reversing into a silo and Drive through drive as before; the server log says once which setting is used
  (`tipping on the ground (bunker silo / heap), setting stand still`).

## Silo pit, truck with trailer
- **TIP-010** With stand still, the vehicle does not drive on while one of its units is open and the load runs (also
  when AutoDrive lost track of which unit tips); after 1.5 seconds without anything coming out it drives on as usual;
  with every unit closed it is not tipping; Drive through works as before.

## The hold
- **TIP-020** Standing for tipping with stand still, the vehicle gets no throttle, the handbrake and the full brake on
  the vehicle and every trailer, and its motor is kept running; everything is released once the hold ends. While
  still rolling, or with Drive through, AutoDrive's own hold is used.
- **TIP-021** AutoDrive's rescue for a vehicle stuck in a bunker silo waits only while stand still really waits for the
  load (30 seconds for it to start, 6 seconds after it ran); with Drive through it works as always.

## The setting
- **TIP-030** Stand still is the default; the setting has a new name (`whileTipping`) so older saved values do not
  count, and it is a row on the Overdrive tab.
