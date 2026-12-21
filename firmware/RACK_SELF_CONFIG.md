# Rack self-configuration (firmware 0.7.0)

Nobody fills in rack details by hand. The control box finds what is fitted at every
power-up and reports it to the phone page and the Bonita Bullets app. The app repo's
`docs/rack-self-configuration.md` describes the same contract from the app side.

## What the rack finds, and how

At each power-up the controller waits 3 s, then runs the **probe** (about 9.6 s):

| Item | How it is found |
|---|---|
| Pumps and tube count | Each of the 6 pump outputs runs alone at full power for 1.2 s, with 0.4 s all-off before it. The battery monitor (INA226 at 0x40) measures the current step over the last 0.6 s. A step of 0.4 A or more means a pump is fitted. Tube count = last output with a pump. |
| Pump current | That step is stored as the tube's full-power pump current. A pump under 60 % or over 160 % of the build sheet's nominal current is named in the note. |
| Flow meters | 5 or more meter pulses while an output runs means a meter is fitted. Any fitted meter switches the rack to measured GPM; none switches it to estimated GPM. If pulses later arrive from a running pump on a no-meter rack (for example the well was dry at power-up), meters switch back on by themselves after 30 pulses. |
| Auto-tighten drive | The servo current sensor (INA226 at 0x41) answers on the I2C bus. |
| Battery docks | The highest dock that has shown a cell. Docks only grow automatically, and the usable amp-hours follow (11 Ah per dock). |
| Power source | `cells` when a cell is docked, `boat` when none is but the monitor reads 10 V or more, otherwise `unknown`. A rack on boat 12 V with cells docked as backup reads `cells` (no separate boat-feed sense line yet). |
| Status lights | The PCF8574 at 0x20 answers. |
| Leak and high-water probes | Cannot be told from an open circuit: always `unknown`. |

Without a battery monitor the probe finds pumps from meter pulses alone and reports no
currents. If no pump draws current (pump breaker off, well empty of pumps), the saved setup
is kept and the state is `kept`.

The pumps then start one at a time, a second apart, as after any power-up. During the probe
the pumps ignore their stored settings, and a meter reading can show the probe's water
coasting down for a few seconds.

Things the rack cannot measure come from the **build sheet** in `config.h`, set once when
the controller is flashed: `RACK_MODEL` ("Pro v1"), `PUMP_MODEL` ("Attwood T800") and
`PUMP_NOMINAL_AMPS` (3.0).

## Overrides

Anything detected wrongly can be set by hand in Setup ("Change by hand"). The page only sends
what was changed. A tube count, meters yes/no, dock count, drive fitted, or usable amp-hours
set through `/api/cfg` becomes an **override**: the probe leaves it alone and it is listed in
`overrides`. `POST /api/rack action=detect` clears every override and runs the probe again
straight away (pumps off for about 10 s, then a staggered restart). `POST /api/rack auto=0`
switches the probe off at power-up (state `off`; the saved setup is used and pumps start 3 s
after power-up as before 0.7.0). `auto=1` switches it back on.

## GET /api/rack

```json
{
  "schema": 1, "ver": "0.7.0", "name": "TunaTubes-3F9A",
  "model": "Pro v1", "pumpModel": "Attwood T800", "pumpNomAmps": 3.0, "auto": true,
  "detect": { "state": "done", "upSec": 13, "note": "" },
  "tubes": 4, "tubesSrc": "detected",
  "outputs": [
    { "pump": true, "amps": 2.95, "meter": true, "pulses": 17 },
    { "pump": true, "amps": 3.02, "meter": true, "pulses": 16 },
    { "pump": true, "amps": 2.98, "meter": true, "pulses": 18 },
    { "pump": true, "amps": 3.01, "meter": true, "pulses": 17 },
    { "pump": false, "amps": 0.00, "meter": false, "pulses": 0 },
    { "pump": false, "amps": 0.00, "meter": false, "pulses": 0 }
  ],
  "meters": true, "actuator": false, "docks": 2, "cells": 0, "battAh": 22,
  "power": "boat", "volts": 13.42,
  "sensors": { "battMonitor": true, "lights": true, "servoCurrent": false, "leakProbe": "unknown", "highWater": "unknown" },
  "overrides": []
}
```

| Field | Meaning |
|---|---|
| `schema` | Layout version. Readers ignore fields they do not know. |
| `ver`, `name` | Firmware version, the rack's Wi-Fi name (always starts `TunaTubes-`; the app joins by that prefix). |
| `model`, `pumpModel`, `pumpNomAmps` | From the build sheet, not measured. |
| `auto` | Probe runs at power-up. |
| `detect.state` | `waiting` (first 3 s), `running`, `done`, `kept` (nothing found, saved setup kept), `off` (probe switched off). |
| `detect.upSec`, `detect.note` | Uptime in seconds when the probe ended; plain-English findings such as "no pump found on output 3", "pump 2 draws 1.1 A, not like a Attwood T800", "no meter pulses on tube 4", "no flow meters: flow is estimated", "flow meter pulses seen while running: meters switched on". Empty when all is as expected. |
| `tubes`, `tubesSrc` | Tube count and where it came from: `detected`, `saved` or `override`. |
| `outputs` | Always 6 entries, one per pump output: pump found, current step (A), meter found, pulses counted. All false/0 until a probe has run since power-up. |
| `meters`, `actuator`, `docks`, `cells`, `battAh` | What the rack is running with now (detected or overridden). |
| `power`, `volts` | `boat`, `cells` or `unknown`; supply voltage (0 without a monitor). |
| `sensors` | What answered on the bus. |
| `overrides` | Any of `tubes`, `meters`, `docks`, `actuator`, `battAh`. |

`GET /api/state` also carries `"power"` and `"rack": {"auto", "state", "model"}`. All older
fields (`n`, `meters`, `batt.docks`, `act.fit` ...) keep their meaning.

`POST /api/rack`: `action=detect` (re-run, clears overrides), `auto=0|1`. Any other action is
refused with HTTP 400.

## Limits

- A jammed pump still draws current and counts as fitted (and its current is noted if far
  off nominal).
- A meter in a dry tube passes no pulses. The rack then runs estimated GPM until pulses
  appear, then switches meters on by itself.
- Outputs are numbered from 1: a missing pump between two fitted ones is reported in the
  note, and that tube's card stays.
- Not yet run on hardware. The real INA226 settles in about 140 ms per reading at 64-sample
  averaging, which the 0.6 s sampling window allows for; check the measured pump currents on
  the first bench power-up.

## Changes in 0.8.0

- With low-water floats built (`LOW_WATER_FLOATS 1`), the power-up check waits
  until the cut-off float has shown water for 20 s, because it runs each pump at
  full power. `detect.note` says "waiting for water" meanwhile. If the water
  drops during the check it stops and waits again.
- After a crash, watchdog or brown-out restart the check is skipped
  (`detect.state` "kept", the note names the reason) and the pumps restart at
  once on the saved setup.
- Starting bench mode during the check skips it ("kept"); press Detect again
  after the bench test.
- `sensors` gains `lowWaterFloats` (build sheet) and `water` (`ok`, `low`,
  `cut`, `none`). Schema stays 1: the fields are additions.
- PCF8574 P5 is the warning float input when floats are built, so a 6-tube pod
  has no light 6.
