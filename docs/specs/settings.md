# Overdrive settings (SET)
All settings Overdrive adds have their own tab in the AutoDrive settings window, so the other tabs stay as in
AutoDrive: a section for the vehicle the player sits in and a section for the player. Code: `scripts/Settings.lua`,
`scripts/Gui/OverdriveSettingsPage.lua`, `gui/overdriveSettingsPage.xml`.

## The tab
- **SET-001** The settings window has an Overdrive tab with the speedometer icon, before the debug tab; its page has
  three section headers (this vehicle, the note without a vehicle, you).
- **SET-002** The tab holds every setting Overdrive adds: Best price unloading, While tipping, Drive clear when
  blocked, Drive through obstructions, Start work at, Stop work at, Pipe Offset Front/Back and Refuel at for the
  vehicle; Waypoint panel, Ticker at the bottom, Fleet on the map and Route problems in the editor for the player.
  None of them is on another tab, except Pipe Offset Front/Back, which is also next to Pipe Offset on the vehicle tab.
- **SET-003** The vehicle settings come first and are saved on the vehicle; the player settings come after them and
  are kept per player.
- **SET-004** Without a vehicle only the player rows are shown, with a note instead of the vehicle rows, and applying
  or resetting the page only touches the rows shown; in a vehicle all rows are shown and the section header names the
  vehicle (`This vehicle: <name>`).
- **SET-005** The Drive through obstructions row is only shown while No AI Collisions is loaded, also in a vehicle
  (see DRIVE-003).
- **SET-006** The row stripes start again under each section header and skip hidden rows.
- **SET-007** The tab's title and section texts exist in every language, without format characters.

## Values and defaults
- **SET-010** Best price unloading: off (default), one stop, each product.
- **SET-011** While tipping: drive through or stand still (default).
- **SET-012** Drive clear when blocked: off by default; Drive through obstructions: yes by default.
- **SET-013** Start work at and Stop work at: off (`--:--`, default) or an hour from 0 to 23.
- **SET-014** Pipe Offset Front/Back: -5 m to +5 m in 0.25 m steps, default 0.
- **SET-015** Waypoint panel: on by default; Ticker at the bottom: off by default; Fleet on the map: on by default;
  Route problems in the editor: on by default.
