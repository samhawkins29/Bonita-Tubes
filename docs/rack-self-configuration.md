# Bonita Bullets: rack self-configuration

Goal: nobody fills in rack details by hand. The control box works out what is fitted,
reports it, and the app shows controls that match.

## Who does what

- **The rack measures.** Only the control box can tell which pumps, meters and sensors are
  really connected, so detection lives in the controller firmware.
- **The rack reports.** One request, `GET /api/rack`, returns everything it found.
- **The app adapts.** The app shows the control page the rack serves, so the page reads
  `/api/rack` and builds itself from it: the right number of tube cards, measured or
  estimated GPM, the clamp card only when a clamp drive is fitted, and so on. The Setup tab
  shows what was detected instead of asking for it.
- **Overrides stay possible.** Anything detected wrongly can be set by hand in Setup. A
  hand-set value is remembered and listed as an override until detection is re-run.

The native part of the app needs no rack settings. It only needs the rack's Wi-Fi password,
typed once.

## How the rack detects

At each power-up, after a 3 second wait:

1. Each of the 6 pump outputs runs alone at full for about 1 second while the current
   monitor measures the step. 0.4 A or more means a pump is fitted. The tube count is the
   last fitted output.
2. Flow meter pulses during that second (5 or more) mean a meter is fitted on that tube.
3. A servo current sensor answering on the I2C bus means the auto-tighten drive is fitted.
4. Battery docks: the highest dock that has ever shown a cell.
5. Power source: `cells` if a cell is docked, `boat` if none is and the monitor reads 10 V
   or more, otherwise `unknown`.

This takes about 9 seconds, then the pumps start as normal. Things that cannot be measured
(rack model, pump model) come from a build sheet set when the controller is flashed.

## What the rack sends

`GET /api/rack`

```json
{
  "schema": 1,
  "ver": "0.7.0",
  "name": "TunaTubes-3F9A",
  "model": "TT-4S",
  "pumpModel": "Attwood T800",
  "detect": { "state": "done", "upSec": 42, "note": "" },
  "tubes": 4,
  "tubesSrc": "detected",
  "outputs": [
    { "pump": true, "amps": 2.9, "meter": true },
    { "pump": true, "amps": 3.0, "meter": true },
    { "pump": true, "amps": 2.8, "meter": false },
    { "pump": true, "amps": 3.1, "meter": true },
    { "pump": false, "amps": 0.0, "meter": false },
    { "pump": false, "amps": 0.0, "meter": false }
  ],
  "meters": true,
  "actuator": false,
  "docks": 2,
  "cells": 0,
  "power": "boat",
  "volts": 13.4,
  "sensors": { "battMonitor": true, "lights": true, "servoCurrent": false, "leakProbe": "unknown", "highWater": "unknown" },
  "overrides": []
}
```

| Field | Meaning |
|---|---|
| `schema` | Version of this layout. The page ignores fields it does not know |
| `ver`, `name` | Firmware version and the rack's Wi-Fi name |
| `model`, `pumpModel` | From the build sheet. Not measured |
| `detect.state` | `running`, `done`, `kept` (saved result reused) or `off` |
| `tubes`, `tubesSrc` | Tube count and where it came from: `detected`, `saved` or `override` |
| `outputs` | One entry per pump output: pump found, the current it drew, meter found |
| `meters` | True when the rack shows measured GPM. False means GPM is estimated from pump power |
| `actuator` | Auto-tighten drive fitted |
| `docks`, `cells` | Battery docks known, and cells in place now |
| `power`, `volts` | `boat`, `cells` or `unknown`, and the supply voltage |
| `sensors` | What answered. `unknown` means the rack cannot tell whether that probe is wired |
| `overrides` | Names of values set by hand |

Firmware 0.7.0 also sends a few extra fields: `pumpNomAmps` (the pump's rated current),
`auto` (whether the power-up check is switched on), `battAh`, a pulse count in each
`outputs` entry, and `detect.state` can be `waiting` during the first 3 seconds.

`POST /api/rack` with `action=detect` runs detection again and clears the overrides.
`auto=0` or `auto=1` switches the power-up check off or on.

`GET /api/state` (the once-a-second readout) also gains `power` and `rack: {auto, state}`.
Its existing fields keep their meaning, so an older page still works on newer firmware.

## How the page uses it

| The rack says | The page does |
|---|---|
| `tubes: 4` | Builds four tube cards |
| `meters: false`, or one output without a meter | Marks that GPM as "est." and hides meter alarms for it |
| `actuator: false` | Hides the rack clamp card |
| `power: "boat"` | Shows supply voltage and hides hours-left on battery |
| `power: "cells"` | Shows charge, hours left and cells in place |
| `detect.state: "running"` | Shows "Checking the rack" for those few seconds |
| an output whose pump vanished since last time | Flags that tube: pump unplugged or failed |

## Limits

- A pump that is jammed solid can still draw current and count as fitted.
- A meter on a tube with no water passes no pulses and reads as not fitted. Detection is
  best run with the rack in the water.
- Leak and high-water probes cannot be told apart from an open circuit, so they report
  `unknown`.

## Status

Designed 2026-12-18 and built the same day as controller firmware 0.7.0, tested against
simulated pumps only. The app's Test mode shows it on a simulated rack: open Setup and look
at "This rack". Nothing here has run on hardware yet.
