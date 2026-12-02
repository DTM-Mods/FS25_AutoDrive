# Work schedule (SCHED)
The vehicle settings "Start work at" and "Stop work at" (in-game hours, `--:--` = off) start a driver's job at the
start hour and stop it at the stop hour. Code: `scripts/Manager/WorkSchedule.lua`.

## Hours
- **SCHED-001** A start or stop happens when the in-game hour crosses the start or stop hour; staying within the same
  hour, the first check after loading, and a vehicle without hours do nothing.
- **SCHED-002** Skipping time (sleeping) counts: when both hours were skipped, the one that came later decides; this
  also works for a night shift over midnight, and with only one of the two hours set.

## Starting and stopping
- **SCHED-010** At the start hour the server starts every vehicle whose start hour it is, once, with the mode and
  targets set in its HUD; vehicles without hours are left alone.
- **SCHED-011** At the stop hour pickup and deliver finishes the round it is on (the message says `Driver of <name>
  finishes the current round and then parks (schedule)`) and then ends its job (and drives to its park position if
  one is set); other modes stop right away.
- **SCHED-012** Once the vehicle has stopped, its finishing flag is cleared.
- **SCHED-013** The work times are shown as `06:00 - 20:00` (in the fleet overview); a vehicle without hours shows
  none.
