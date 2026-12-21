// ---------------------------------------------------------------------------
// Bonita Bullets flow controller - things you may want to change before uploading
// ---------------------------------------------------------------------------
#pragma once

// The rack sets itself up. At every power-up the controller runs each pump
// output alone for about a second and measures the current step and any flow
// meter pulses, so the tube count, the meters, the pump current, the
// auto-tighten drive, the battery docks and the power source are found without
// anyone filling in a form. See RACK_SELF_CONFIG.md. The same firmware and
// wiring serve a 1 to 6 tube pod.

// ---- Build sheet: what the rack cannot measure about itself ----------------
// Set these once when the rack is built and flashed. The phone app shows them.
#define RACK_MODEL        "Pro v1"
#define PUMP_MODEL        "Attwood T800"
#define PUMP_NOMINAL_AMPS 3.0f    // a measured pump far from this is flagged on the rack report

// ---- Self-configuration probe at power-up ----------------------------------
#define PROBE_BASE_MS     400     // all pumps off this long before each output is tried
#define PROBE_ON_MS       1200    // each output runs at full power this long
#define PROBE_SAMPLE_MS   600     // current is averaged over the last part of the run
#define PROBE_PUMP_AMPS   0.4f    // a current step this big means a pump is fitted
#define PROBE_METER_PULSES 5      // this many meter pulses in the run means a meter is fitted
#define METER_FOUND_PULSES 30     // no-meter mode: this many pulses on a running pump turns meters back on

// Wi-Fi network the controller creates. Each board adds four characters of its
// own chip number, for example "TunaTubes-3F9A", so two pods never clash.
// Join it with your phone, then open http://192.168.4.1
// (the password must be at least 8 characters)
#define WIFI_SSID "TunaTubes"
#define WIFI_PASS "tightlines"

// ---- Low-water floats (Pro v1 brain, 2026-12-20) ----------------------------
// Two float switches that CLOSE when the water is up, so a broken wire reads as
// low water. The cut-off float (about 205 mm, near the pump tops) stops every
// pump before one can suck air; the warning float (about 381 mm) only beeps.
// Set to 0 on a rack built without them: at power-up the controller cannot tell
// "no float fitted" from "water low".
#define LOW_WATER_FLOATS   1
#define PIN_FLOAT_CUT      15     // pull-up on; closed to ground = water OK
#define PCF_FLOAT_WARN_BIT 5      // PCF8574 P5 as an input (tube light 6 is then not available)
#define WATER_CUT_SEC      2      // cut float open this long: all pumps off
#define WATER_RESTART_SEC  20     // cut float closed again this long: pumps restart gently
#define WATER_WARN_SEC     10     // warning float open this long: beep and banner
#define FLOAT_BYPASS_MAX_MIN 60   // the phone can ignore a faulty cut float for at most this long

// ---- Bubble-free pumping ---------------------------------------------------
// A pump that slams from stop to full power can pull a vortex of air in at its
// intake and spit it into the tube. Every pump start is ramped instead.
#define PUMP_RAMP_SEC      6      // stop to full power takes this long (raising power is never faster)
#define PURGE_SEC          60     // after the pumps start from all-off, the page says "clearing air, wait"

// ---- Pump protection (air-lock, dry-run, jam) ------------------------------
// The controller measures each running pump's current now and then by switching
// it off for 0.7 s and watching the battery current drop (water keeps moving,
// the fish do not notice). A pump spinning in air draws far less than it should;
// a jammed one far more. Either is stopped, rested and tried again with a slow
// start (an air-locked pump usually primes on a gentle restart). After
// PROTECT_MAX_TRIES failures it stays off until cleared from the phone.
#define CHECK_EVERY_SEC    300    // racks without flow meters: routine check of each running pump this often
#define CHECK_SUSPECT_SEC  6      // meter reads no flow this long on a running pump: check it now
#define CHECK_BEFORE_MS    450    // current averaged with the pump running
#define CHECK_DIP_MS       700    // pump off this long; current averaged over the last 400 ms
#define DEFAULT_DRY_FRACTION 0.45f // current drop under this share of normal = air-locked or dry (tune on the bench)
#define JAM_FRACTION       1.8f   // current drop over this share of normal (and 1 A more) = jammed
#define PROTECT_REST_SEC   30     // rest before the first retry; doubles each time
#define PROTECT_MAX_TRIES  3
#define CHECK_MIN_AMPS     0.6f   // only judge a pump expected to draw at least this much

// ---- Supply protection -----------------------------------------------------
#define MAX_TOTAL_AMPS     18.0f  // all pumps together stay under this (20 A fuse at the boat end; Setup can change it)
#define HIGH_VOLTS         15.5f  // above this for 5 s: alarm, and pump power is scaled down to protect the pumps
#define WDT_TIMEOUT_MS     10000  // a hung program restarts in this long; after a crash the pumps restart at once

// ---- Bench test / bring-up mode --------------------------------------------
// http://192.168.4.1/bench, or type "help" on the USB serial port (115200 baud).
// Automatic control stops; each output can be run by hand. Leaves by itself
// after BENCH_TIMEOUT_MIN with no bench request.
#define BENCH_TIMEOUT_MIN  10
#define BENCH_MAX_RUN_SEC  60     // longest one bench pump run
#define BENCH_DRY_RUN_SEC  5      // longest run allowed with the cut float showing low water

// ---- Pins (ESP32 DevKit, see the controller guide) -------------------------
// Pump drivers: two Cytron MDD10A (rev 2.0) dual 10 A boards. Each channel takes
// PWM (this pin, 20 kHz, active high, 10k pull-down so a reset means off) and
// DIR, which is tied to ground on the board because the pumps turn one way only.
// Outputs 1-2 = driver A M1/M2, 3-4 = driver B M1/M2, 5-6 = a third board on 5/6-tube pods.
static const int PIN_PWM[6]  = {16, 17, 18, 19, 23, 25};
// Pulse input from each flow sensor (through a 10k/20k divider, 5V -> 3.3V)
static const int PIN_FLOW[6] = {34, 35, 32, 13, 26, 4};
// I2C bus: INA226 battery monitor (voltage and real current) and the PCF8574
// that drives the status lights.
#define PIN_SDA      21
#define PIN_SCL      22
#define INA226_ADDR  0x40
#define PCF8574_ADDR 0x20   // P0..P5 = tube lights 1..6, P6 = battery light. Active low.
// P7 of the same chip is the high-water probe input: two stainless pins just
// under the battery shelf, one to P7 through 1 k (100 nF at the pod), one to
// ground. The chip's weak pull-up holds P7 high; salt water pulls it low.
// A rack without the probe leaves P7 unconnected.
// Active buzzer (3.3V buzzer module, or a 5V buzzer through a small transistor)
#define PIN_BUZZER 14
// Leak probe: two bare contacts in the bottom of the pod, one to ground and one
// to this pin (100k pull-up to 3.3 V). Water across them pulls the pin low.
#define PIN_LEAK   27
// Cell line from each battery dock (pin 4 of the cell plug). The cell feeds it
// from battery positive through 100 k, and 27 k + 100 nF at the controller bring
// it to about 2.1 - 3.1 V while a dry cell is in. The cell's own leak probe pulls
// the line down through 10 k, to about 0.7 - 1.3 V. An empty dock reads 0 V.
// These must be ADC1 pins (GPIO32-39): the other analog pins stop working while
// Wi-Fi is on. Tie the pins of docks that are not fitted to ground.
static const int PIN_CELL[3] = {36, 39, 33};
#define CELL_ABSENT_MV  300    // below this: no cell in the dock
#define CELL_OK_MV      1800   // above this: cell in and dry. In between: water in the cell.

// ---- Optional auto-tighten drive (Pro racks; switched on from the Setup tab) ----
// A submersible R/C servo set to continuous rotation turns a lead screw that
// pushes the rack's feet out against the well. 1500 us = stop; the offset from
// 1500 sets speed and direction (900 to 2100 us for the goBILDA 2000 series
// torque servo in continuous mode).
//   SERVO  signal to the servo, 50 Hz.
//   ARM    active high, 10k pull-down: switches on the regulator that feeds the
//          servo, so any reset of the ESP32 takes its power away at once.
// A second INA226 on a 10 milliohm shunt in the 12 V feed to that regulator
// measures the current. The servo has no thermal protection and a stall held
// for seconds can destroy it, so the current is checked every 10 ms.
#define PIN_ACT_SERVO    5
#define PIN_ACT_ARM      2
#define INA226_ACT_ADDR  0x41
#define ACT_SHUNT_MOHM   10.0f
#define ACT_PWM_BITS     14
#define ACT_SPAN_US      600     // full speed = 1500 +/- this
#define ACT_RESERVE_AMPS 2.5f    // battery current kept free for a stroke; pumps pause if it is not there
#define ACT_PRE_MS       60      // stop pulses sent this long before the servo gets power
#define ACT_WAKE_MS      300     // then held at stop this long while the servo wakes
#define ACT_BLANK_MS     300     // tightening: ignore the starting surge for this long
#define ACT_BREAK_MS     1000    // releasing: allow this long to break loose from tight
#define ACT_MIN_AMPS     0.08f   // less than this while running: the servo is not drawing power
#define DEFAULT_ACT_STOP_AMPS 1.2f   // stop when the current reaches this
#define ACT_STOP_AMPS_MAX     2.0f   // must stay under stall (about 2.1 A on the 12 V side) or a stall would never trip it
#define DEFAULT_ACT_MAX_SEC   90     // give up after this long (a full stroke is about 35 to 50 s)

// After power is applied the pumps wait this long, then start one at a time.
#define START_DELAY_MS   3000
#define START_STAGGER_MS 1000

// ---- Electrical constants --------------------------------------------------
#define PWM_FREQ_HZ    20000    // above hearing range; the Cytron MDD10A takes up to 20 kHz
#define PWM_BITS       10

// Default flow sensor calibration in pulses per gallon. This is only a starting
// figure for the Seeed G1" hall turbine sensor (1 Hz per L/min = 60 pulses per
// litre). Run the bucket calibration on the Setup page for each tube.
#define DEFAULT_PULSES_PER_GAL 227.0f

// Starting values, all changeable from the Setup tab:
#define DEFAULT_TUBES         4
#define DEFAULT_GPM_AT_FULL   8.3f    // flow at full power (Attwood T800 on boat 12 V, measured in the tube plumbing)
#define DEFAULT_PUMP_AMPS     3.0f    // pump current at full power
#define DEFAULT_DOCKS         2       // battery docks in this pod (cells that can be fitted)
#define DEFAULT_BATT_AH       22.0f   // usable amp-hours with every dock filled (12 Ah LiFePO4 cells)
#define CELL_USABLE_AH        11.0f   // usable amp-hours per cell: the rack works out its pack size from the docks it finds
#define DEFAULT_CELL_AMPS     16.0f   // most current to draw per docked cell
#define DEFAULT_SHUNT_MOHM    2.0f    // INA226 shunt resistor in milliohms
