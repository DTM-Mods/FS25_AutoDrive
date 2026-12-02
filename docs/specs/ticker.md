# Ticker at the bottom (TICK)
A bar along the bottom of the screen scrolls like a news ticker: how many vehicles the drivers of the server drive,
every AutoDrive vehicle of the player's farm with what it is doing and why it waits, Courseplay's infos, problems
and the recent AutoDrive messages. Code: `scripts/Gui/Ticker.lua`.

## Why it waits (server)
- **TICK-001** The server works out for every active AutoDrive vehicle why it waits, once a second, and sends the
  reason with the vehicle's state; a vehicle that drives, stopped less than 1.5 seconds ago, or is switched off has
  no reason.
- **TICK-002** The reasons, in this order: waiting in line to unload; at a waypoint with the seconds left; giving way
  to another vehicle (its name); blocked by something ahead; loading (liters loaded / capacity); at the load point
  and not full (liters still free); tipping (liters left); tipping but nothing comes out (for how long); at the unload
  point with load on board (liters); just standing (for how long).
- **TICK-003** The wait queue, blocked, not full, nothing comes out and standing come with a short hint on what it
  means or what to check.
- **TICK-004** The reason is written last into the vehicle's state stream, read back last and translated on the
  client.

## The line
- **TICK-010** The line starts with the numbers for the whole server: AutoDrive vehicles driving (and how many of
  them wait), Courseplay vehicles and the game's helpers (an implement of a driven vehicle does not count), then
  every switched-on AutoDrive vehicle of the player's farm with its task and its reason, then the messages.
- **TICK-011** Every AutoDrive message is copied into the ticker once (a repeated message once), only the
  notifications of the player's own farm; the pop-ups at the top all still show. Messages stay 3 minutes
  (`MESSAGE_LIFETIME`); warnings are yellow, errors red.
- **TICK-012** Courseplay vehicles of the player's farm are listed with their Courseplay info texts: errors (no path
  found, stuck, blocked, out of fuel, broken, ...) in red, things to look after (fuel low, needs filling or
  unloading, waiting for rain) in yellow, the rest in white; Courseplay vehicles of other farms are not shown.
- **TICK-013** AutoDrive vehicles that stopped because of an error are listed in red for as long as they stand; once
  started again they are not.

## Drawing
- **TICK-020** The bar is drawn over the full width at the very bottom of the screen; the text scrolls to the left
  and wraps around.
- **TICK-021** The ticker is hidden in menus, when the game's HUD is off and when the setting "Ticker at the bottom" is
  off; the setting is off until the player switches it on, per player, under a new name (`tickerBar`) so an older
  saved "on" does not count.
- **TICK-022** While the setting is on (also while a menu hides the bar), the AutoDrive HUD, the waypoint panel and the
  selection menu keep the ticker's height free at the bottom of the screen (see PANEL-004).
