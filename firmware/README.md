# Bonita Bullets flow controller (firmware)

ESP32 firmware and phone page for a rack of tuna tubes: gallons per minute on each
tube, per-tube flow control, bait presets, fish trials, logging and battery state.

Version 0.8.0. See `CHANGELOG.md` for what changed in each version, and
**`FLASHING.md` for flashing, first power-up on the bench and Wi-Fi updates.**

Built for the Pro v1 controller brain: ESP32 DevKit in a sealed Blue Robotics
tube, two Cytron MDD10A pump drivers (20 kHz PWM, DIR tied low), INA226 battery
monitor, PCF8574 lights chip, leak probe, cell lines, two low-water floats.

Protection built in: low-water cut-off (pumps stop before they can suck air),
gentle 6 s pump starts and an air-purge wait so no bubbles reach the bait,
air-lock / dry-run / jam detection by pump current (stop, rest, gentle retry,
lock out), 18 A total current cap for the 20 A fuse, high-voltage guard,
battery low / slow / stop stages, leak and high-water alarms, 10 s watchdog
with the pumps straight back after a crash.

Bench test mode: `http://192.168.4.1/bench`, or type `help` on the USB serial
port at 115200 baud.

The product is now called Bonita Bullets; the Wi-Fi name stays `TunaTubes-XXXX`
because the Android app joins by that prefix.

One control pod runs 1 to 6 tubes. The same firmware and wiring serve the 4, 5 and
6 tube racks. **The rack sets itself up**: at every power-up it tries each pump
output for about a second and finds the tube count, pump currents, flow meters,
auto-tighten drive, battery docks and power source by itself (about 10 s, then the
pumps start one at a time). Nobody fills in a form. See `RACK_SELF_CONFIG.md`; the
Setup tab shows what was found and still allows hand overrides. An 8 tube rack is two 4 tube
pods side by side. Each pod makes its own Wi-Fi network (for example
`TunaTubes-3F9A`), so two pods never clash.

An optional auto-tighten drive (a sealed R/C servo on a lead screw, for Pro racks)
is switched on by itself when its current sensor answers. Without it its two pins stay idle.

Racks can be built without flow meters. Flow is then worked out from pump power
and a timed bucket check per tube, and the page marks it "GPM est.".

## Folders

- `TunaTubeController/` is the Arduino sketch. Open `TunaTubeController.ino`.
  - `config.h` holds the build sheet (rack model, pump model), the Wi-Fi name and password, pins and starting values.
  - `control.h` is the flow-hold and alarm logic.
  - `main.cpp` is everything else.
  - `web_ui.h` is the phone page, generated from `ui/index.html`; `bench_ui.h` is the bench page, from `ui/bench.html`.
- `ui/bench.html` is the bench test page (firmware only, served at `/bench`).
- `FLASHING.md` is how to flash, bring up and update the controller.
- `ui/index.html` is the phone page source (the Android app bundles a copy for its Test mode). After editing it, `ui/bench.html` or `ui/icons/apple-touch-icon.png`, run `python3 make_web_ui.py`.
- `RACK_SELF_CONFIG.md` is how the rack finds what is fitted, and the `/api/rack` report.
- `test/` runs the real firmware on a PC against simulated pumps, meters and battery.

## Flashing

See `FLASHING.md`. Short version: first time by USB, write `firmware-merged.bin`
at `0x0` (https://espressif.github.io/esptool-js/ in Chrome, or
`esptool --chip esp32 write-flash 0x0 firmware-merged.bin`); afterwards upload
`firmware.bin` on the bench page over Wi-Fi. From source: Arduino IDE, board
"ESP32 Dev Module", partition scheme "Default 4MB with spiffs" (it has the two
app slots the Wi-Fi update needs). Set `RACK_MODEL`, `PUMP_MODEL`,
`PUMP_NOMINAL_AMPS` and `LOW_WATER_FLOATS` in `config.h` if the rack differs from
a Pro v1 with Attwood T800 pumps and floats.

No extra libraries are needed. Built and checked with board package 3.3.13.

## Tests (optional, needs g++ and Node 22; the page test also needs Playwright and Chrome)

    g++ -std=c++17 -O2 -I test/sim -I TunaTubeController -o /tmp/tunasim test/sim/sim_main.cpp TunaTubeController/main.cpp
    node test/api_test.mjs /tmp/tunasim          # firmware behaviour, 357 checks
    node test/ui_test.mjs /tmp/tunasim /tmp/shots # phone page and bench page in Chrome, 109 checks
    g++ -std=c++17 -O2 -DPUMP_RAMP_SEC=6 -o /tmp/sweep test/control_sweep.cpp && /tmp/sweep   # flow-hold loop, 288 pump/plumbing cases

To try the page by hand against the simulation: `/tmp/tunasim 8080 /tmp/tunadata realtime`, then open `http://127.0.0.1:8080`.
