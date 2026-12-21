# Change log

Versions are numbered major.minor.patch. The version is shown on the Setup tab
of the phone page and in `/api/state` as `ver`. Each version is kept as a zip in
`releases/`, and the whole history is in `releases/history.bundle`
(`git clone history.bundle`).

None of these versions has run on real hardware yet. All were checked by
compiling for the ESP32 and by running the real firmware code against simulated
pumps, meters and battery on a PC.

## 0.8.0 (2026-12-21)

Brought up to the Pro v1 controller brain (sealed Blue Robotics tube, two
Cytron MDD10A drivers, low-water floats) with a bench test mode for first
power-up, bubble-free pump starts and much stronger protection.

- **Low-water floats** (`LOW_WATER_FLOATS 1` in `config.h`). Cut-off float on
  GPIO 15 (pull-up, closed = water up): open for 2 s stops every pump and
  flashes all lights together; closed again for 20 s restarts them one at a
  time with the gentle ramp. Warning float on PCF8574 P5 (now an input, so a
  6-tube pod has no light 6): open for 10 s beeps and shows "water dropping",
  pumps keep running. A broken wire reads as low water. The power-up rack check
  waits for water (it runs each pump at full power). A faulty cut float can be
  ignored from the phone for up to 60 min (button on the alarm).
  `/api/state` gains `water` (`ok`, `low`, `cut`, `none`) and `bypass`;
  `/api/rack` sensors gain `lowWaterFloats` and `water`.
- **No bubbles from the pumps.** Every pump start now ramps from stop to full
  over 6 s (was 2 s) so it cannot pull air in at its intake. After the pumps
  start from all-off the page says "clearing air from the hoses, wait N s
  before adding bait" for 60 s (`purge` in `/api/state`).
- **Air-lock, dry-run and jam protection.** The controller switches a pump off
  for 0.7 s and watches the battery current drop. A pump spinning in air drops
  less than 45 % of what it should; a jammed one far more. Either is stopped
  (so an air-locked pump cannot blow bubbles into the tube), rested 30 s, 60 s,
  120 s and restarted gently each time, then left off until "Restart stopped
  pumps" is pressed. Checked when a meter reads no flow on a running pump, when
  the total current is far too high, about 15 s after each restart, and on racks
  without meters every 5 min per pump. A fouled meter on a pump that draws
  normal current is told apart: the pump keeps running and the alarm says the
  meter is fouled. Per tube in `/api/state`: `prot` (`ok`, `air`, `jam`,
  `locked`), `rest`, `chk`, `why`. Settings: `pumpcheck`, `dryfrac`.
- **Supply protection.** All pumps together are held under 18 A (20 A fuse at
  the boat end; Setup can change it, `maxamps`). Above 15.5 V for 5 s the page
  alarms and pump power is scaled to about 13.8 V worth (`hivolt`).
- **Crash recovery.** Watchdog cut from 30 s to 10 s. After a crash, watchdog
  or brown-out restart the pumps come straight back on the saved setup (no 13 s
  rack check). The restart reason is in `/api/state` (`reset`) and the count is
  kept. A stuck I2C bus is freed by clocking it. Garbage battery-monitor
  readings are thrown away.
- **Bench test mode** for first power-up: `http://192.168.4.1/bench` (also
  linked from Setup), and the same over the USB serial port at 115200 baud
  (type `help`). Run any output by hand (ramped, 60 s at most; 5 s dry run at
  most with the float down), see meter pulses and Hz, battery volts and amps,
  servo current, raw float, leak, high-water and cell-line readings, I2C scan,
  set lights, beep. Ends by itself after 10 min with nobody there.
- **Firmware update over Wi-Fi** (the brain is sealed: no USB once it is
  built). Upload `firmware.bin` on the bench page; the image is checked before
  the switch, settings are kept, a bad file is refused.
- Pump drivers: Cytron MDD10A, 20 kHz PWM, DIR tied low (comments and guide).
- Phone page: banners for low water, float ignored, air-locked / jammed /
  stopped pumps, high supply voltage, purge note, "Restart stopped pumps" and
  "Float faulty" buttons, a "Pump and supply protection" card in Setup, Bench
  test link. Older app pages ignore the new fields; this page works with older
  firmware (the new card hides).
- Fixed: a time stamp set inside the control tick could make the staggered
  pump start skip (all pumps started at once).
- Saved settings layout changed: settings return to defaults on first start.
- Built with esp32 board package 3.3.13. Checks: 357 firmware (65 new),
  109 phone page (15 new), 288 flow-loop cases, ESP32 compile with no warnings
  (89 % of flash).

## 0.7.0 (2026-12-18)

Rack self-configuration, and the phone page brought up to the Bonita Bullets app
(v1.2.1): boat 12 V flows, species-then-weight picker, Off, All pumps off.

- **The rack sets itself up.** At every power-up, after the 3 s wait, each pump
  output runs alone at full power for 1.2 s while the battery monitor measures
  the current step and the meter pulses are counted (about 9.6 s in all). It
  finds the tube count, each pump's current, whether flow meters are fitted,
  the auto-tighten drive (its current sensor answers), the battery docks and
  the power source (boat 12 V or cells). Then the pumps start one at a time as
  before. Full description: `RACK_SELF_CONFIG.md`.
- New `GET /api/rack` reports all of it (schema 1, matching the app's
  `docs/rack-self-configuration.md`). `POST /api/rack action=detect` runs it
  again and clears hand overrides; `auto=0|1` switches the power-up probe off
  or on. `/api/state` gains `power` and `rack`.
- Rack items set by hand become overrides that the probe leaves alone. On the
  Setup tab, "This rack" now shows what the rack found, a Detect again button,
  and the old fields folded under "Change by hand", which sends only what was
  changed.
- A no-meter rack switches meters on by itself when a running pump gives 30
  meter pulses (for example the well was dry at power-up).
- Docks grow by themselves when a cell shows in a higher dock, and the usable
  amp-hours follow (11 Ah per dock) unless set by hand.
- Build sheet in `config.h`: rack model "Pro v1", pump "Attwood T800", 3.0 A.
- Boat 12 V (decided 2026-12-18): default flow at full power 8.3 GPM per tube
  (T800), default hold target 6 GPM. No stored presets by default: the page's
  species-then-weight picker works out the flow per species and weight, capped
  at 8.25 GPM, plus Off and Standby (3 GPM). Presets you save show as "Your
  own presets".
- Phone page copied from app v1.2.1: "Off · pump off (empty tube)" and Standby
  in every preset list, a big red All pumps off button at the top of the Tubes
  tab, species then weight picker in the tube list and the Fish in dialog,
  product name Bonita Bullets. The Wi-Fi name stays `TunaTubes-XXXX` (the app
  joins by that prefix).
- On boat power the header shows "Boat 12 V" instead of charge and hours left.
- iPhone: home-screen web-app tags, `/apple-touch-icon.png` served (180 px),
  and the same blue theme as the Android app.
- Names (presets, trial species) can now be 31 characters.
- Fixed: after the tube count changed while the page was open, the new tube
  cards had empty preset lists until a preset was edited.
- Saved settings layout changed: settings return to defaults on first start.
- Checks: 292 firmware, 94 phone page, 288 flow-loop cases, ESP32 compile
  with no warnings (87 % of flash).

## 0.6.0 (2026-12-14)

Auto-tighten drive changed from a linear actuator on an H-bridge to a sealed
R/C servo in continuous rotation turning a lead screw (goBILDA 2000 series
torque servo in a Blue Trail SER-2000 housing).

- Servo signal on GPIO5: 50 Hz, 1500 us = stop, 900 to 2100 us full speed
  either way. GPIO15 is spare again. GPIO2 (active high) now switches the
  7.4 V regulator that feeds the servo.
- Start sequence: stop pulses for 60 ms, then power, then 0.3 s held at stop
  while the servo wakes, then run. Stop: power off at once, stop pulses for
  0.2 s, then no pulses.
- The servo has no thermal protection and must not be held stalled. Current
  (second INA226 at 0x41, 10 milliohm, in the 12 V feed) is read every 10 ms
  and the stroke is cut after three readings at or over the stop current,
  about 40 ms. Stop current is a setting: default 1.2 A, 0.3 to 2.0 A (stall
  is about 2.1 A, so a higher setting could never trip).
- No limit switches. Tighten stops on current. Release stops on the current
  rise at the end stop. On release the first 1.0 s is allowed for breaking
  loose; if the current is still high after that it stops as "did not move".
  A servo drawing under 0.08 A for 0.5 s is reported as "no servo current".
- Time-out default 90 s (a full stroke is 35 to 50 s). Rest after a stroke is
  still four times the run time. Pump-pause reserve is now 2.5 A.
- New settings: servo direction (normal or reversed) and speed (30 to 100 %).
- Limits to know: tightening into the end of the screw looks the same as
  seated feet, so the screw travel must be longer than the reach to the well.
- Bench checks owed: that the 50 Hz servo signal and the six 20 kHz pump
  outputs each keep their own timer on the real chip, the real stop current,
  and the real stroke time.
- Saved settings layout changed: settings return to defaults on first start.
- Checks: 265 firmware, 82 phone page, ESP32 compile with no warnings.

## 0.5.1 (2026-12-14)

High-water alarm for an over-full well.

- The light driver chip's spare pin P7 is now an input for a high-water probe
  just under the battery shelf (two stainless pins; one to P7 through 1 k with
  100 nF, one to ground). Wet for 5 s raises "well over-full" on the buzzer and
  the phone. Dry for 10 s clears it. Pumps are not touched.
- A rack without the probe leaves P7 open and never sees the alarm.
- Settings layout unchanged from 0.5.0.
- Checks: 253 firmware, 82 phone page, ESP32 compile with no warnings.

## 0.5.0 (2026-12-14)

Optional auto-tighten actuator. This is a concept feature and is off by default.

- Setup, This rack: "Auto-tighten actuator" Fitted or Not fitted, the current
  to tighten to (default 3.0 A, 1.8 to 6 A) and the longest stroke (default 20 s).
- A Rack clamp card on the Tubes tab with Tighten, Release and Stop.
- Tighten stops by itself when the actuator current reaches the set level
  (feet seated), at the end-of-travel switch (reported as "feet did not
  seat"), or on the time-out. Release runs to its limit switch, and stops as
  jammed above 7 A. The first 0.3 s of starting surge is ignored. Current is
  checked every 10 ms.
- It will not run without its own current sensor (second INA226 at 0x41, 10
  milliohm shunt), on a very low battery, or while the motor is resting. After
  each stroke the motor rests four times the run time (20 % duty rating).
- If the docked cells cannot carry the pumps plus 6.5 A, the pumps pause for
  the stroke and soft-start again after it. Otherwise they keep running.
- New pins: IN1 GPIO5, IN2 GPIO15, arming GPIO2 (active high, 10 k pull-down,
  so any reset of the ESP32 unpowers the bridge). No spare ESP32 pins remain.
- No log or settings writes happen during a stroke.
- Saved settings layout changed: settings return to defaults on first start
  after updating from 0.4.x.
- Not known yet: the actuator's real stroke time and the current at which the
  feet are tight enough. Both are bench measurements.
- Checks: 244 firmware, 80 phone page, ESP32 compile with no warnings (84 % of
  program space). Control-loop code unchanged, sweep not rerun.

## 0.4.1 (2026-12-14)

Leaking battery cell detection, for the 4-pin cell plug.

- Each dock's cell line (pin 4 of the cell plug) is now read as a voltage with
  three bands: under 0.3 V no cell, 0.3 to 1.8 V a cell with water inside it,
  over 1.8 V a dry cell. The cell feeds the line through 100 k, the controller
  has 27 k and 100 nF to ground, and the cell's leak probe pulls the line down
  through 10 k.
- A leaking cell raises an alarm naming its dock: buzzer, fast-flashing battery
  light and a banner on the phone. Pumps keep running and the cell still counts
  as connected. The alarm clears when that cell is unplugged, or from the phone.
  A cell that is already wet at power-up is caught.
- Pin change: dock 3's cell line moves from GPIO13 to GPIO33 (it must be an
  ADC1 pin to work with Wi-Fi on), and tube 4's flow meter moves from GPIO33
  to GPIO13. Flow meters are now 34/35/32/13/26/4 and cell lines 36/39/33.
- Settings layout unchanged: an update from 0.4.0 keeps saved settings.
- Checks: 214 firmware, 73 phone page, ESP32 compile with no warnings (84 % of
  program space). The control-loop code is unchanged from 0.4.0, so its 288
  case sweep was not rerun.

## 0.4.0 (2026-12-14)

One pod for the 4, 5 and 6 tube racks, and a build without flow meters.

- Up to 6 tubes per pod. Tube count is a Setup setting, not a compile option.
  An 8 tube rack is two 4 tube pods.
- New pin map (see `config.h`): PWM 16/17/18/19/23/25, flow meters
  34/35/32/33/26/4, leak probe 27, cell-present lines 36/39/13, buzzer 14,
  I2C 21/22. Spare: 2, 5, 15. This is a wiring change from 0.3.0.
- Status lights moved to a PCF8574 expander at I2C address 0x20
  (P0 to P5 tube lights, P6 battery light, active low).
- Battery docks (1 to 3) with a cell-present line each. The pod limits total
  pump current to 16 A per docked cell (adjustable), sharing the cut equally
  between tubes, and lifts it when a cell goes back in. If no cell-present line
  is wired, no limit is applied. The battery light flashes slowly while limited.
- A fresh cell after an empty-battery stop now sets the gauge to one cell out
  of the number of docks (was fixed at half).
- No-flow-meter mode: Hold GPM sets pump power from each pump's flow at full
  power, found with a timed bucket check or typed in. Meter alarms are off in
  this mode; the fish-in low-flow alarm still works on the estimate.
- Each pod names its Wi-Fi network `TunaTubes-XXXX` from its chip number.
- The INA226 battery monitor is now required for voltage and for the
  low-battery stages. The old voltage-divider fallback on pin 34 is removed.
  Without the monitor the pod still runs, shows no voltage, and estimates
  current. A monitor that appears later is picked up without a restart.
- Phone page: "This rack" card on Setup, cells docked and current-limit notice
  in the header, pod name and firmware version, "GPM est." label.
- Fixed: Setup fields could be overwritten by a refresh in the first second
  after opening the tab.
- Saved settings layout changed: settings return to defaults on first start
  after updating from 0.3.0.
- Checks: 194 firmware, 71 phone page, 288 control-loop cases, ESP32 compile
  on board package 3.3.9 with no warnings (83 % of program space).

## 0.3.0 (2026-12-14)

- Hot-swap battery support: warn, slow and stop stages, with the latch released
  by the voltage step of a fresh cell.
- Sealed pod: status lights, leak probe, auto-start from stored settings with
  staggered pump start, no switches.
- Fixes from an independent code review (15 items): input checking, meter
  fault handling, watchdog, log download while pumps run, lost-connection
  banner.
- Four tubes, fixed at compile time. Checks: 134 firmware, 50 phone page,
  288 control-loop cases.

## 0.2.0 and 0.1.0 (2026-12-13)

- First firmware and phone page: per-tube GPM readout, Hold GPM and Fixed
  power modes, bait presets, fish trials with ratings, flow log, bucket
  calibration, battery gauge. Not kept as separate zips.
