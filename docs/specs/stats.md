# Driver statistics (STATS)
While AutoDrive drives a vehicle, the server counts its distance, driving and waiting time, deliveries and the
amounts unloaded per crop, in total and per in-game day. They are saved with the savegame and shown in the fleet
overview. Code: `scripts/Manager/Statistics.lua`, `scripts/Events/StatisticsEvent.lua`.

## Counting
- **STATS-001** A sample is taken every second while AutoDrive drives; the first sample of a drive counts nothing.
  Moving faster than 0.5 m/s counts as driving with its distance, slower as standing (waiting time); a jump of more
  than 100 m in one sample (a teleport) adds no distance and counts as standing.
- **STATS-002** Everything is counted in the total and on the in-game day it happened.
- **STATS-003** A delivery is counted when the load has gone down by at least 500 l, or by a quarter of a smaller
  trailer's capacity, and then stayed for 3 samples; the amount is added to the unloaded total and to the fill type.
- **STATS-004** Loading (the load going up) and drops of less than 1 l are not counted; a smaller partial unload is
  added to the amounts but is no delivery.

## Periods and value
- **STATS-010** Days more than 7 in-game days back are dropped when a new day starts; the views are total, today and
  the last 7 days.
- **STATS-011** The estimated value uses today's best selling price of each crop, or its base price when no selling
  point buys it.
- **STATS-012** The statistics text reads `123.5 km  |  driving 5:20 h  |  waiting 1:10 h (18%)  |  deliveries: 12  |
  345600 l unloaded  |  Wheat 200000 l, Barley 145600 l  |  about 298240 $` (the waiting share of the total time, the
  top crops); a vehicle without statistics shows zeros.

## Savegame and multiplayer
- **STATS-020** The statistics are saved with the vehicle in the savegame, with their days and fill types, and read
  back the same; an old savegame without statistics loads without them, and a vehicle with nothing counted writes
  nothing.
- **STATS-030** A client asks the server for the statistics; the server answers with every vehicle that has
  statistics (vehicles never driven are not sent), and the client gets the same numbers, days and fill types.
- **STATS-031** A reset request sets the vehicle's statistics back to zero on the server and answers the client.
