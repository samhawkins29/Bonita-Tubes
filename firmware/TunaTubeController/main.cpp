// Bonita Bullets flow controller - ESP32 firmware
//
// Reads one hall-effect flow sensor per tube, drives one 12 V pump per tube
// through a Cytron MDD10A PWM motor driver, watches the supply, the low-water
// floats and the leak probes, protects the pumps from air-locks, dry running
// and jams, logs to flash, and serves a phone page at http://192.168.4.1 on its
// own Wi-Fi network. A bench test page at /bench (and a USB serial console)
// brings a new controller up one part at a time.
//
// Needs the "esp32 by Espressif" board package version 3.x. No extra libraries.

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <LittleFS.h>
#include <Wire.h>
#include "config.h"
#include "control.h"
#include "web_ui.h"
#include "bench_ui.h"

#if ESP_ARDUINO_VERSION_MAJOR < 3
#error "Please update the esp32 board package to version 3.x (Tools > Board > Boards Manager)."
#endif

// Watchdog: if the program ever hangs, the chip restarts itself and the pumps
// come back on their saved settings within a couple of seconds.
#if defined(ESP32)
#include <esp_task_wdt.h>
#include <esp_system.h>
#include <Update.h>
static void wdtBegin() {
  esp_task_wdt_config_t c = {};
  c.timeout_ms = WDT_TIMEOUT_MS;
  c.idle_core_mask = 0;
  c.trigger_panic = true;
  esp_task_wdt_reconfigure(&c);
  esp_task_wdt_add(NULL);
}
static inline void wdtFeed() { esp_task_wdt_reset(); }
// Why the chip last started. A crash, a watchdog or a brown-out restart means
// the rack was already set up and running, so the pumps come straight back.
static const char *resetReason(bool &crash) {
  esp_reset_reason_t r = esp_reset_reason();
  crash = r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT || r == ESP_RST_BROWNOUT;
  switch (r) {
    case ESP_RST_POWERON:  return "power-on";
    case ESP_RST_SW:       return "restart";
    case ESP_RST_PANIC:    return "crash";
    case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "brown-out";
    case ESP_RST_DEEPSLEEP: return "wake";
    case ESP_RST_EXT:      return "reset button";
    default:               return "other";
  }
}
#define HAVE_OTA 1
#else
static void wdtBegin() {}
static inline void wdtFeed() {}
static const char *resetReason(bool &crash) {     // PC simulation: SIM_RESET=crash pretends a crash restart
  const char *e = getenv("SIM_RESET");
  crash = e && !strcmp(e, "crash");
  return crash ? "crash" : "power-on";
}
#define HAVE_OTA 0
#endif

#define MAX_TUBES    6
#define MAX_DOCKS    3
#define MAX_PRESETS  10
#define NAME_LEN     32
#define FW_VERSION   "0.8.0"
#define SETTINGS_MAGIC 0x54554E3EUL   // bump to reset saved settings
#define LOG_MAX_BYTES  450000UL       // per file; two files are kept
#define TICK_MS        500

struct Preset { char name[NAME_LEN]; float gpm; };

struct Settings {
  uint32_t     magic;
  TubeSettings tube[MAX_TUBES];
  Preset       preset[MAX_PRESETS];
  float        battAh;      // usable amp-hours
  float        lowVolts;    // low battery alarm
  float        slowVolts;   // below this: slow every pump to the fish minimum
  float        stopVolts;   // below this: stop the pumps before the battery cuts out
  float        releaseVolts;// a fresh cell must hold the bus above this to undo slow/stop
  uint8_t      numTubes;    // tubes fitted to this pod, 1..6
  uint8_t      docks;       // battery docks in this pod, 1..3
  uint8_t      meters;      // 1 = flow meters fitted, 0 = none (flow is estimated from pump power)
  float        cellAmps;    // most current to draw per docked cell
  float        shuntMohm;   // INA226 shunt resistor, milliohms
  float        noFlowGpm;   // below this with the pump on = no-flow alarm
  float        fishMinGpm;  // below this with a fish in the tube = low-flow alarm
  uint16_t     logSec;      // seconds between log lines
  uint8_t      actuator;    // 1 = auto-tighten drive fitted
  uint8_t      actReverse;  // 1 = the servo turns the other way
  uint8_t      actSpeedPct; // servo speed, 30..100
  float        actStopAmps; // a stroke stops when the servo current reaches this
  uint16_t     actMaxSec;   // longest a stroke may run
  uint8_t      autoRack;    // 1 = run the self-configuration probe at every power-up
  uint8_t      ovr;         // rack items set by hand, which the probe leaves alone (OVR_ bits)
  float        maxAmps;     // all pumps together stay under this (fuse at the boat end)
  float        dryFrac;     // pump check: current drop under this share of normal = air-locked or dry
  uint8_t      pumpCheck;   // 1 = check running pumps for air-locks, dry running and jams
};
enum { OVR_TUBES = 1, OVR_METERS = 2, OVR_DOCKS = 4, OVR_ACT = 8, OVR_AH = 16 };

struct Trial {
  bool     active = false;
  char     species[NAME_LEN] = "";
  uint32_t startMs = 0;
  uint32_t startEpoch = 0;
  double   sum = 0;
  uint32_t n = 0;
  float    mn = 0, mx = 0;
};

static Settings     cfg;
#define NUM_TUBES ((int)cfg.numTubes)
static TubeLive     live[MAX_TUBES];
static Trial        trial[MAX_TUBES];
static BatteryModel batt;
static Preferences  prefs;
static WebServer    server(80);
static DNSServer    dns;

static volatile uint32_t pulseCount[MAX_TUBES];
static volatile uint32_t pulseLastUs[MAX_TUBES];
static uint32_t pulseSeen[MAX_TUBES];
static uint32_t pulseSeenUs[MAX_TUBES];
static float    rawGpm[MAX_TUBES];
static bool     flowStopped[MAX_TUBES];
static bool     inaOk = false;
static uint16_t inaFails = 0, inaRetry = 0;
static bool     calActive[MAX_TUBES];
static uint32_t calStart[MAX_TUBES];

static uint32_t epochBase = 0, epochAtMs = 0;   // phone sets the clock
static uint32_t lastTick = 0, lastLog = 0, lastUsedSave = 0;
static uint32_t settingsDirtyAt = 0;
static uint32_t muteUntil = 0;
static bool     fsOk = false;
static bool     startupDone = false;
static inline uint32_t nz(uint32_t ms) { return ms ? ms : 1; }   // a time stamp where 0 means "not set"
static uint32_t bootMs = 0;
static float    leakSec = 0;
static bool     leakAlarm = false;
static float    hiWetSec = 0, hiDrySec = 0;
static bool     hiWaterAlarm = false;          // well over-full: water near the battery shelf
static int      cellsIn = 0;                   // docks with a cell in (0 = sensing not fitted)
static uint8_t  cellLeak = 0;                  // bit per dock: water inside that cell (latched)
static float    capScale = 1.0f;               // below 1 while holding current under the cell limit
static char     podName[32] = WIFI_SSID;
static float    busAmpsNow = 0;                // latest unfiltered battery current

// Auto-tighten actuator
enum { ACT_IDLE = 0, ACT_TIGHTEN = 1, ACT_RELEASE = 2 };
static uint8_t  actState = ACT_IDLE;
static uint32_t actStartMs = 0, actSampleMs = 0, actPhaseMs = 0, actNeutralUntil = 0;
static uint8_t  actPhase = 0;                  // 0 stop pulses before power, 1 servo waking, 2 running
static uint8_t  actHi = 0, actLo = 0, actBad = 0;
static float    actAmps = 0, actPeak = 0;
static bool     actPausePumps = false;         // pumps held off for this stroke
static const char *actLast = "";               // how the last stroke ended
static uint32_t actRestUntil = 0;              // the motor is rated for 20 % duty: rest 4 x the run time

// Rack self-configuration probe (see RACK_SELF_CONFIG.md)
enum { PROBE_WAIT = 0, PROBE_RUN = 1, PROBE_DONE = 2, PROBE_KEPT = 3, PROBE_OFF = 4 };
static const char *PROBE_NAMES[] = {"waiting", "running", "done", "kept", "off"};
static uint8_t  probeState = PROBE_WAIT;
static uint8_t  probeCh = 0, probePhase = 0;   // phase 0 all off (baseline), 1 output on
static uint32_t probeT0 = 0, probeSampleMs = 0, probeStartPulses = 0;
static double   probeSum = 0; static uint16_t probeN = 0;
static float    probeBase = 0;
static float    outAmps[MAX_TUBES];             // current step measured on each output
static uint32_t outPulses[MAX_TUBES];           // meter pulses counted while it ran
static bool     outPump[MAX_TUBES], outMeter[MAX_TUBES];
static bool     probeHadIna = false;
static uint32_t probeEndUp = 0;                 // uptime (s) when the probe finished
static char     probeNote[96] = "";
static const char *tubesSrc = "saved";
static uint32_t startBaseMs = 0;                // staggered pump start counts from here (0 = not yet)
static uint32_t meterRunPulses = 0;             // no-meter mode: pulses seen on running pumps
static bool     lightsOk = false, servoSensorOk = false;

// Low-water floats
enum { WATER_NONE = 0, WATER_OK = 1, WATER_LOW = 2, WATER_CUT = 3 };
static const char *WATER_NAMES[] = {"none", "ok", "low", "cut"};
static float    cutOpenSec = 0, cutClosedSec = 0, warnOpenSec = 0;
static bool     waterCut = false, waterLow = false;
static bool     cutFloatOpenNow = false;          // cut float reads open right now (not debounced)
static uint32_t floatBypassUntil = 0;             // cut float ignored until then (0 = not ignored)
static uint32_t waterCuts = 0;                    // times the pumps were stopped for low water since power-up

// Air purge after the pumps start from all-off
static float    purgeLeft = 0;
static bool     anyRunPrev = false;

// Pump protection (air-lock, dry run, jam)
enum { PROT_OK = 0, PROT_AIR = 1, PROT_JAM = 2, PROT_LOCKED = 3 };
static const char *PROT_NAMES[] = {"ok", "air", "jam", "locked"};
struct PumpProt {
  uint8_t  st = PROT_OK;
  uint8_t  tries = 0;
  uint8_t  cause = PROT_OK;      // what locked it out (air or jam)
  uint32_t until = 0;            // resting until (millis)
  float    suspectSec = 0;       // meter reads no flow on a running pump
  float    okSec = 0;            // running well since the last trouble
  bool     recheck = false;      // just restarted after a rest: check it again once it is up to speed
  uint32_t lastCheck = 0;        // millis of the last current check (0 = never)
  float    lastDrop = -1;        // current drop seen at the last check, amps (-1 = none)
  float    lastExpect = 0;       // current it should have dropped by
  const char *last = "";         // result of the last check: ok, air, jam
};
static PumpProt prot[MAX_TUBES];
enum { PC_IDLE = 0, PC_BEFORE = 1, PC_DIP = 2 };
static uint8_t  pcState = PC_IDLE, pcTube = 0, pcRR = 0;
static uint32_t pcT0 = 0, pcSampleMs = 0, pcNextRoutine = 0;
static double   pcSum = 0; static uint16_t pcN = 0;
static float    pcBefore = 0;
static float    steadyAllSec = 0;                 // every pump's power has been steady this long
static float    hiAmpsSec = 0;

// Supply
static float    hiVoltSec = 0, hiVoltOkSec = 0;
static bool     hiVoltAlarm = false;
static float    vScale = 1.0f;                    // below 1 while the supply is too high for the pumps

// Restart reason
static const char *bootReason = "power-on";
static bool     crashBoot = false;
static uint32_t crashCount = 0;

// Bench test mode
static bool     benchOn = false;
static uint32_t benchSeenMs = 0;
static float    benchDuty[MAX_TUBES];
static uint32_t benchUntil[MAX_TUBES];
static int      benchLights = -1;                 // -1 = normal lights, else light bit mask
static uint32_t benchBuzzUntil = 0;
static uint32_t benchPulse0[MAX_TUBES];
static void benchStop();

// ---------------------------------------------------------------------------
// Flow sensor interrupts
// ---------------------------------------------------------------------------
static void IRAM_ATTR onPulse(void *arg) {
  int i = (int)(intptr_t)arg;
  uint32_t now = (uint32_t)micros();
  if (now - pulseLastUs[i] < 400) return;        // ignore electrical noise spikes
  pulseLastUs[i] = now;
  pulseCount[i] = pulseCount[i] + 1;
}

static uint32_t readPulses(int i, uint32_t *lastUs = nullptr) {
  noInterrupts();
  uint32_t v = pulseCount[i];
  if (lastUs) *lastUs = pulseLastUs[i];
  interrupts();
  return v;
}

// Flow from pulse timing: pulses divided by the time between the first and last
// of them. Far steadier than counting pulses per tick on a slow (1 Hz per L/min) meter.
static uint32_t sampleFlow(int i) {
  uint32_t lastUs;
  uint32_t p = readPulses(i, &lastUs);
  uint32_t d = p - pulseSeen[i];
  if (d > 0) {
    uint32_t span = lastUs - pulseSeenUs[i];
    if (!flowStopped[i] && span > 0 && span < 3000000UL) {
      float hz = d * 1e6f / span;
      rawGpm[i] = hz * 60.0f / (cfg.tube[i].pulsesPerGal > 1 ? cfg.tube[i].pulsesPerGal : 1);
    }                                             // else: first pulses after a stop, wait for the next
    flowStopped[i] = false;
    pulseSeen[i] = p;
    pulseSeenUs[i] = lastUs;
  } else if ((uint32_t)micros() - lastUs > 1500000UL) {
    rawGpm[i] = 0;                                // nothing for 1.5 s: stopped
    flowStopped[i] = true;
  }
  return d;
}

// ---------------------------------------------------------------------------
// INA226 battery monitor (voltage + current), no library needed
// ---------------------------------------------------------------------------
static bool inaReadAt(uint8_t addr, uint8_t reg, uint16_t &val) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom((int)addr, 2) != 2) return false;
  uint8_t hi = Wire.read();
  uint8_t lo = Wire.read();
  val = ((uint16_t)hi << 8) | lo;
  return true;
}
static bool inaRead(uint8_t reg, uint16_t &val) { return inaReadAt(INA226_ADDR, reg, val); }

static void inaProbe() {
  uint16_t id = 0;
  inaOk = inaRead(0xFE, id) && id == 0x5449;      // Texas Instruments ID
  if (inaOk) {
    Wire.beginTransmission(INA226_ADDR);          // 64-sample averaging, continuous
    Wire.write(0x00); Wire.write(0x47); Wire.write(0x27);
    Wire.endTransmission();
    inaFails = 0;
  }
}

static void inaBegin() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setTimeOut(20);
  inaProbe();
}

// Battery volts and amps (positive = discharging). Returns false if the sensor is absent.
static bool inaMeasure(float &volts, float &amps) {
  uint16_t bus, sh;
  if (!inaOk || !inaRead(0x02, bus) || !inaRead(0x01, sh)) return false;
  volts = bus * 0.00125f;                                        // 1.25 mV per bit
  float shuntV = (int16_t)sh * 2.5e-6f;                          // 2.5 uV per bit
  amps = shuntV / (cfg.shuntMohm > 0.01f ? cfg.shuntMohm / 1000.0f : 0.002f);
  if (!(volts >= 0 && volts <= 36.0f) || !(amps > -150 && amps < 150)) return false;   // garbage on the bus
  return true;
}

// Free a stuck I2C bus (a sensor holding the data line low after a glitch):
// clock it nine times, then start the bus again.
static void i2cRecover() {
#if defined(ESP32)
  Wire.end();
  pinMode(PIN_SDA, INPUT_PULLUP);
  pinMode(PIN_SCL, OUTPUT_OPEN_DRAIN);
  for (int k = 0; k < 9 && digitalRead(PIN_SDA) == LOW; k++) {
    digitalWrite(PIN_SCL, LOW); delayMicroseconds(6);
    digitalWrite(PIN_SCL, HIGH); delayMicroseconds(6);
  }
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setTimeOut(20);
#endif
}

// ---------------------------------------------------------------------------
// Pump PWM
// ---------------------------------------------------------------------------
static void pwmBegin() {
  for (int i = 0; i < MAX_TUBES; i++) {
    pinMode(PIN_PWM[i], OUTPUT);
    digitalWrite(PIN_PWM[i], LOW);
    ledcAttach(PIN_PWM[i], PWM_FREQ_HZ, PWM_BITS);
    ledcWrite(PIN_PWM[i], 0);
  }
}

static void pwmWrite(int i, float duty) {
  uint32_t maxv = (1UL << PWM_BITS) - 1;
  if (!(duty >= 0)) duty = 0;
  uint32_t v = (uint32_t)(clampf(duty, 0, 1) * maxv + 0.5f);
  ledcWrite(PIN_PWM[i], v);
}

// ---------------------------------------------------------------------------
// Auto-tighten actuator (optional)
// ---------------------------------------------------------------------------
static void servoUs(uint16_t us) {               // 0 = no pulses
  ledcWrite(PIN_ACT_SERVO, us ? (uint32_t)us * (1UL << ACT_PWM_BITS) / 20000UL : 0);
}

static bool actSensorBegin() {
  uint16_t id = 0;
  if (!inaReadAt(INA226_ACT_ADDR, 0xFE, id) || id != 0x5449) return false;
  Wire.beginTransmission(INA226_ACT_ADDR);        // 4-sample averaging, about 9 ms per reading
  Wire.write(0x00); Wire.write(0x43); Wire.write(0x27);
  return Wire.endTransmission() == 0;
}

static bool actReadAmps(float &amps) {
  uint16_t sh;
  if (!inaReadAt(INA226_ACT_ADDR, 0x01, sh)) return false;
  amps = fabsf((int16_t)sh * 2.5e-6f / (ACT_SHUNT_MOHM / 1000.0f));   // either polarity
  return true;
}

static long actRestLeft() {
  if (!actRestUntil) return 0;
  int32_t left = (int32_t)(actRestUntil - millis());
  if (left <= 0) { actRestUntil = 0; return 0; }
  return (left + 999) / 1000;
}

static void actStop(const char *why) {
  digitalWrite(PIN_ACT_ARM, LOW);                 // power off the servo first
  servoUs(1500);                                  // and tell it to stop while its supply dies away
  actNeutralUntil = (millis() + 200) | 1;
  if (actState != ACT_IDLE) actRestUntil = (millis() + 4UL * (millis() - actStartMs)) | 1;
  actState = ACT_IDLE;
  actPausePumps = false;
  actLast = why;
}

static float cellCapAmps();

// Returns nullptr when the stroke has started, otherwise why it was refused.
static const char *actStart(uint8_t dir) {
  if (!cfg.actuator) return "no auto-tighten drive is set up on this rack";
  if (actState != ACT_IDLE) return "the drive is already moving";
  if (batt.stage >= 2) return "battery too low to run the drive";
  if (actRestLeft() > 0) return "the servo is resting, try again shortly";
  if (!actSensorBegin()) return "servo current sensor not found, so it is not safe to run";
  actPausePumps = busAmpsNow + ACT_RESERVE_AMPS > cellCapAmps();
  actHi = actLo = actBad = 0; actAmps = 0; actPeak = 0;
  servoUs(1500);                                  // stop pulses first, power second
  actNeutralUntil = 0;
  actPhase = 0;
  actState = dir;
  actStartMs = actSampleMs = millis();
  actLast = "";
  return nullptr;
}

// Called every pass of the main loop.
static void actService() {
  uint32_t now = millis();
  if (actState == ACT_IDLE) {
    if (actNeutralUntil && (int32_t)(now - actNeutralUntil) >= 0) { servoUs(0); actNeutralUntil = 0; }
    return;
  }
  if (!cfg.actuator) return actStop("stopped");
  if (batt.stage >= 3) return actStop("battery empty");
  if (actPhase == 0) {                            // stop pulses are going out: now give it power
    if (now - actStartMs >= ACT_PRE_MS) { digitalWrite(PIN_ACT_ARM, HIGH); actPhase = 1; actPhaseMs = now; }
    return;
  }
  if (actPhase == 1) {                            // servo waking up, held at stop
    if (now - actPhaseMs >= ACT_WAKE_MS) {
      int sign = (actState == ACT_TIGHTEN ? 1 : -1) * (cfg.actReverse ? -1 : 1);
      int span = (int)(ACT_SPAN_US * clampf(cfg.actSpeedPct, 30, 100) / 100.0f);
      servoUs((uint16_t)(1500 + sign * span));
      actPhase = 2; actPhaseMs = actSampleMs = now;
    }
    return;
  }
  uint32_t ran = now - actPhaseMs;
  if (ran > (uint32_t)cfg.actMaxSec * 1000UL) return actStop("timed out");
  if (now - actSampleMs < 10) return;
  actSampleMs = now;
  float a;
  if (!actReadAmps(a)) { if (++actBad >= 5) actStop("current sensor lost"); return; }
  actBad = 0; actAmps = a;
  if (a < ACT_MIN_AMPS) actLo++; else actLo = 0;
  if (actLo >= 50) return actStop("no servo current, check the servo and its fuse");
  if (ran < (actState == ACT_TIGHTEN ? (uint32_t)ACT_BLANK_MS : (uint32_t)ACT_BREAK_MS)) return;
  if (a > actPeak) actPeak = a;
  if (a >= clampf(cfg.actStopAmps, 0.3f, ACT_STOP_AMPS_MAX)) actHi++; else actHi = 0;
  if (actHi >= 3) {                               // three readings in a row: cut within about 40 ms
    if (actState == ACT_TIGHTEN) return actStop("tight");
    return actStop(ran < (uint32_t)ACT_BREAK_MS + 500 ? "did not move: already released, or stuck" : "released");
  }
}

// ---------------------------------------------------------------------------
// Settings
// ---------------------------------------------------------------------------
static void setName(char *dst, const String &src) {
  // Keep names safe for both JSON and CSV: drop quotes, commas, backslashes, control chars.
  int n = 0;
  for (unsigned k = 0; k < src.length() && n < NAME_LEN - 1; k++) {
    char c = src[k];
    if (c == '"' || c == ',' || c == '\\' || c == '<' || c == '>' || (uint8_t)c < 32) continue;
    dst[n++] = c;
  }
  dst[n] = 0;
}

static String cleanText(const String &src, unsigned maxLen) {
  String out;
  for (unsigned k = 0; k < src.length() && out.length() < maxLen; k++) {
    char c = src[k];
    if (c == '"' || c == ',' || c == '\\' || c == '<' || c == '>' || (uint8_t)c < 32) c = ' ';
    out += c;
  }
  return out;
}

static void defaultSettings() {
  memset(&cfg, 0, sizeof(cfg));
  cfg.magic = SETTINGS_MAGIC;
  for (int i = 0; i < MAX_TUBES; i++) {
    cfg.tube[i].mode = MODE_OFF;
    cfg.tube[i].powerPct = 60;
    cfg.tube[i].targetGpm = 6;
    cfg.tube[i].pulsesPerGal = DEFAULT_PULSES_PER_GAL;
    cfg.tube[i].pumpAmps = DEFAULT_PUMP_AMPS;
    cfg.tube[i].minDutyPct = 20;
    cfg.tube[i].gpmAtFull = DEFAULT_GPM_AT_FULL;
  }
  // No stored presets to start with. The phone page has the species-then-weight
  // picker (flows worked out for the boat 12 V Attwood T800, at most 8.25 GPM),
  // plus Off and Standby. Presets saved here show as "Your own presets".
  cfg.battAh = DEFAULT_BATT_AH;
  cfg.lowVolts = 12.0f;
  cfg.slowVolts = 11.6f;
  cfg.stopVolts = 11.0f;
  cfg.releaseVolts = 12.6f;
  cfg.numTubes = DEFAULT_TUBES;
  cfg.docks = DEFAULT_DOCKS;
  cfg.meters = 1;
  cfg.cellAmps = DEFAULT_CELL_AMPS;
  cfg.shuntMohm = DEFAULT_SHUNT_MOHM;
  cfg.noFlowGpm = 0.5f;
  cfg.fishMinGpm = 3.0f;
  cfg.logSec = 10;
  cfg.actuator = 0;
  cfg.actReverse = 0;
  cfg.actSpeedPct = 100;
  cfg.actStopAmps = DEFAULT_ACT_STOP_AMPS;
  cfg.actMaxSec = DEFAULT_ACT_MAX_SEC;
  cfg.autoRack = 1;
  cfg.ovr = 0;
  cfg.maxAmps = MAX_TOTAL_AMPS;
  cfg.dryFrac = DEFAULT_DRY_FRACTION;
  cfg.pumpCheck = 1;
}

// Most current all pumps together may draw: the docked cells' limit, and never
// more than the boat-end fuse allows.
static float cellCapAmps() { return fminf(cfg.cellAmps * (cellsIn > 0 ? cellsIn : cfg.docks), cfg.maxAmps); }

static bool settingsLoaded = false;
static void loadSettings() {
  prefs.begin("tuna", false);
  size_t n = prefs.getBytesLength("cfg");
  if (n == sizeof(cfg)) prefs.getBytes("cfg", &cfg, sizeof(cfg));
  settingsLoaded = n == sizeof(cfg) && cfg.magic == SETTINGS_MAGIC;
  if (!settingsLoaded) defaultSettings();
  if (cfg.numTubes < 1 || cfg.numTubes > MAX_TUBES) cfg.numTubes = DEFAULT_TUBES;
  if (cfg.docks < 1 || cfg.docks > MAX_DOCKS) cfg.docks = DEFAULT_DOCKS;
  if (!(cfg.maxAmps >= 2 && cfg.maxAmps <= 100)) cfg.maxAmps = MAX_TOTAL_AMPS;
  if (!(cfg.dryFrac >= 0.15f && cfg.dryFrac <= 0.85f)) cfg.dryFrac = DEFAULT_DRY_FRACTION;
  batt.usedAh = prefs.getFloat("usedAh", 0);
}

static void markDirty() { settingsDirtyAt = nz(millis()); }

static void saveSettingsIfDue() {
  if (settingsDirtyAt && millis() - settingsDirtyAt > 3000) {
    prefs.putBytes("cfg", &cfg, sizeof(cfg));
    settingsDirtyAt = 0;
  }
}

// ---------------------------------------------------------------------------
// Clock and battery
// ---------------------------------------------------------------------------
static uint32_t nowEpoch() {
  if (!epochBase) return 0;
  return epochBase + (millis() - epochAtMs) / 1000;
}


// ---------------------------------------------------------------------------
// Logging
// ---------------------------------------------------------------------------
static bool appendLine(const char *path, const String &line) {
  if (!fsOk) return false;
  File f = LittleFS.open(path, FILE_APPEND);
  if (!f) return false;
  bool wrote = f.println(line) > 0;
  size_t sz = f.size();
  f.close();
  if (strcmp(path, "/log.csv") == 0 && sz > LOG_MAX_BYTES) {
    LittleFS.remove("/log_old.csv");
    LittleFS.rename("/log.csv", "/log_old.csv");
  }
  return wrote;
}

static String logHeader() {
  String h = "epoch,uptime_s,batt_v,est_amps,batt_pct";
  for (int i = 0; i < NUM_TUBES; i++) {
    String t = "t" + String(i + 1);
    h += "," + t + "_gpm," + t + "_power_pct," + t + "_target_gpm," + t + "_species";
  }
  return h;
}

static void writeLogLine() {
  String l;
  l.reserve(160);
  l += String(nowEpoch()); l += ',';
  l += String(millis() / 1000); l += ',';
  l += String(batt.volts, 2); l += ',';
  l += String(batt.amps, 1); l += ',';
  l += String(batt.socPct(cfg.battAh), 0);
  for (int i = 0; i < NUM_TUBES; i++) {
    l += ','; l += String(live[i].gpm, 2);
    l += ','; l += String(live[i].duty * 100, 0);
    l += ','; l += (cfg.tube[i].mode == MODE_GPM) ? String(cfg.tube[i].targetGpm, 2) : String("");
    l += ','; l += trial[i].active ? trial[i].species : "";
  }
  appendLine("/log.csv", l);
}

static const char *TRIAL_HEADER =
  "start_epoch,tube,species,minutes,avg_gpm,min_gpm,max_gpm,rating_1to5,notes";

// ---------------------------------------------------------------------------
// The 0.5 s control tick
// ---------------------------------------------------------------------------
static bool floatBypassed() {
  if (!floatBypassUntil) return false;
  if ((int32_t)(floatBypassUntil - millis()) <= 0) { floatBypassUntil = 0; return false; }
  return true;
}

static uint8_t waterState() {
#if LOW_WATER_FLOATS
  return waterCut ? WATER_CUT : waterLow ? WATER_LOW : WATER_OK;
#else
  return WATER_NONE;
#endif
}

// Cut-off float on its own pin. Open (water low, or a broken wire) for 2 s stops
// every pump; closed again for 20 s lets them restart one at a time, gently.
static void serviceCutFloat(float dt) {
#if LOW_WATER_FLOATS
  cutFloatOpenNow = digitalRead(PIN_FLOAT_CUT) == HIGH;
  if (cutFloatOpenNow) { cutOpenSec += dt; cutClosedSec = 0; } else { cutClosedSec += dt; cutOpenSec = 0; }
  bool bypass = floatBypassed();
  if (!waterCut && cutOpenSec >= WATER_CUT_SEC && !bypass) { waterCut = true; waterCuts++; }
  if (waterCut && (cutClosedSec >= WATER_RESTART_SEC || bypass)) {
    waterCut = false;
    if (probeState != PROBE_RUN && probeState != PROBE_WAIT) {   // start again one at a time, as after power-up
      startupDone = false; startBaseMs = nz(millis());
    }
  }
#else
  (void)dt;
#endif
}

// Supply voltage too high for 12 V pumps (charging fault, wrong battery):
// alarm, and scale pump power down so each pump sees no more than about 13.8 V.
static void serviceVolts(float dt) {
  float v = batt.volts;
  if (v > HIGH_VOLTS) { hiVoltSec += dt; hiVoltOkSec = 0; } else { hiVoltOkSec += dt; hiVoltSec = 0; }
  if (hiVoltSec >= 5.0f) hiVoltAlarm = true;
  if (hiVoltAlarm && hiVoltOkSec >= 10.0f) hiVoltAlarm = false;
  vScale = hiVoltAlarm && v > 13.8f ? clampf(13.8f / v, 0.4f, 1.0f) : 1.0f;
}

static bool pumpHeld(int i);
static void protTick(float dt);

// Bench mode: outputs run only as asked from /bench or the serial console.
static void benchTick(float dt) {
  float amps = 0.15f;
  for (int i = 0; i < MAX_TUBES; i++) {
    sampleFlow(i);
    float want = 0;
    if (benchUntil[i] && (int32_t)(benchUntil[i] - millis()) > 0) want = benchDuty[i];
    else { benchUntil[i] = 0; benchDuty[i] = 0; }
    if (want > live[i].duty) live[i].duty = fminf(want, live[i].duty + PUMP_SLEW_UP * dt); else live[i].duty = want;
    pwmWrite(i, live[i].duty);
    if (i < NUM_TUBES) amps += pumpAmpsAtDuty(cfg.tube[i].pumpAmps, live[i].duty);
  }
  float v, a;
  if (inaOk && inaMeasure(v, a)) { busAmpsNow = a; batt.update(v, a, dt, cfg.lowVolts, cfg.slowVolts, cfg.stopVolts, cfg.releaseVolts); }
  else if (!inaOk) { busAmpsNow = amps; if (++inaRetry >= 10) { inaRetry = 0; inaProbe(); } }
  if ((int32_t)(millis() - benchSeenMs) > (int32_t)(BENCH_TIMEOUT_MIN * 60000UL)) benchStop();
}

static void tick(float dt) {
  if (dt > 1.0f) dt = 1.0f;                         // after a long pause, do not jump the timers
  serviceCutFloat(dt);
  if (benchOn) {
    benchTick(dt);
    // Low water still stops a bench run unless it was asked as a short dry run
#if LOW_WATER_FLOATS
    for (int i = 0; i < MAX_TUBES; i++)
      if (cutFloatOpenNow && !floatBypassed() && benchUntil[i] && (int32_t)(benchUntil[i] - millis()) > (int32_t)(BENCH_DRY_RUN_SEC * 1000UL))
        benchUntil[i] = millis() + BENCH_DRY_RUN_SEC * 1000UL;
#endif
    bool beep = benchBuzzUntil && (int32_t)(benchBuzzUntil - millis()) > 0;
    digitalWrite(PIN_BUZZER, beep ? HIGH : LOW);
    return;
  }
  float amps = 0.15f;                               // controller + sensors
  bool anyRun = false;
  for (int i = 0; i < NUM_TUBES; i++) {
    uint32_t d = sampleFlow(i);
    if (cfg.meters) tubeUpdateFlow(cfg.tube[i], live[i], d, rawGpm[i]);

    // Things that override the stored setting for the moment, without changing it:
    TubeSettings &s = cfg.tube[i];
    uint8_t keepMode = s.mode; float keepPwr = s.powerPct, keepTgt = s.targetGpm;
    bool waiting = !startupDone && (!startBaseMs || millis() - startBaseMs < (uint32_t)i * START_STAGGER_MS);
    bool protOff = prot[i].st != PROT_OK;                            // resting after an air-lock or jam, or locked out
    if (waiting || batt.stage >= 3 || actPausePumps || waterCut || protOff) s.mode = MODE_OFF;   // power-up wait, battery empty, making room for the actuator, low water, pump protection
    else if (batt.stage == 2) {                                      // battery very low: minimum flow
      if (cfg.fishMinGpm >= 0.5f && s.targetGpm > cfg.fishMinGpm) s.targetGpm = cfg.fishMinGpm;
      if (s.powerPct > 50) s.powerPct = 50;
    }
    if (capScale < 1.0f) {                                           // too few cells in for full flow
      s.targetGpm *= capScale;
      s.powerPct *= capScale;
    }
    if (vScale < 1.0f) s.powerPct *= vScale;                         // supply too high: spare the pumps
    if (cfg.meters) tubeUpdateControl(s, live[i], dt, cfg.noFlowGpm, trial[i].active, cfg.fishMinGpm);
    else tubeUpdateNoMeter(s, live[i], dt, trial[i].active, cfg.fishMinGpm);
    s.mode = keepMode; s.powerPct = keepPwr; s.targetGpm = keepTgt;
    if (probeState != PROBE_RUN && !pumpHeld(i)) pwmWrite(i, live[i].duty);   // the probe and the pump check drive the outputs themselves
    if (live[i].duty > 0.01f) anyRun = true;
    amps += pumpAmpsAtDuty(cfg.tube[i].pumpAmps, live[i].duty);
    // Rack built or last probed without meters: pulses from a running pump mean meters are fitted after all
    // (for example the well was dry at power-up). Switch them on by themselves.
    if (!cfg.meters && cfg.autoRack && !(cfg.ovr & OVR_METERS) && live[i].duty > 0.1f) {
      meterRunPulses += d;
      if (meterRunPulses >= METER_FOUND_PULSES) {
        cfg.meters = 1; meterRunPulses = 0;
        for (int k = 0; k < MAX_TUBES; k++) { live[k].gpm = 0; live[k].lastTarget = -1; calActive[k] = false; }
        snprintf(probeNote, sizeof(probeNote), "flow meter pulses seen while running: meters switched on");
        markDirty();
      }
    }

    Trial &t = trial[i];
    if (t.active) {
      float g = live[i].gpm;
      if (t.n == 0) { t.mn = g; t.mx = g; }
      t.sum += g; t.n++;
      if (g < t.mn) t.mn = g;
      if (g > t.mx) t.mx = g;
    }
  }
  float v, a;
  float &ampsNow = busAmpsNow;                      // latest unfiltered current, for the cell limit
  if (!inaOk) ampsNow = amps;
  if (inaOk) {
    if (inaMeasure(v, a)) { ampsNow = a; batt.update(v, a, dt, cfg.lowVolts, cfg.slowVolts, cfg.stopVolts, cfg.releaseVolts); inaFails = 0; }   // measured
    else if (++inaFails > 20) { inaOk = false; i2cRecover(); }   // sensor gone: free the bus, fall back below
    // a single failed read is simply skipped
  } else {
    v = 0;                                          // no monitor: no voltage reading
    batt.update(v, amps, dt, cfg.lowVolts, cfg.slowVolts, cfg.stopVolts, cfg.releaseVolts);   // current estimated from pump power
    if (++inaRetry >= 10) { inaRetry = 0; inaProbe(); }   // look for the sensor again every 5 s
  }

  // A fresh cell went in while the pack was flat: one cell full, the others empty.
  if (batt.freshCell) batt.usedAh = cfg.battAh * (cfg.docks - 1) / cfg.docks;

  // How many cells are docked, and the current they may be asked for together.
  // If no dock reports a cell the sensing is not wired, so assume all are in.
  // Each dock's line reads one of three levels: no cell, cell in, or cell in with
  // water inside it. A level must hold for 4 ticks (2 s) to count. A leaking cell
  // is still connected, so it still counts towards the current the pack can give.
  static uint8_t cellSeen[MAX_DOCKS], cellWet[MAX_DOCKS], cellGone[MAX_DOCKS];
  cellsIn = 0;
  bool autoDocks = cfg.autoRack && !(cfg.ovr & OVR_DOCKS);
  for (int d = 0; d < MAX_DOCKS; d++) {
    if (d >= cfg.docks && !autoDocks) { cellSeen[d] = cellWet[d] = cellGone[d] = 0; cellLeak &= ~(1 << d); continue; }
    uint32_t mv = analogReadMilliVolts(PIN_CELL[d]);
    bool in = mv >= CELL_ABSENT_MV, wet = in && mv < CELL_OK_MV;
    if (in)  { if (cellSeen[d] < 4) cellSeen[d]++; cellGone[d] = 0; } else { cellSeen[d] = 0; if (cellGone[d] < 4) cellGone[d]++; }
    if (wet) { if (cellWet[d] < 4) cellWet[d]++; } else cellWet[d] = 0;
    if (cellSeen[d] >= 4) {
      cellsIn++;
      if (autoDocks && d + 1 > cfg.docks) {        // a cell in a higher dock: the rack has that many docks
        cfg.docks = d + 1;
        if (!(cfg.ovr & OVR_AH)) cfg.battAh = cfg.docks * CELL_USABLE_AH;
        markDirty();
      }
    }
    if (cellWet[d] >= 4) cellLeak |= (1 << d);                  // latches until the cell is pulled or the phone clears it
    if (cellGone[d] >= 4) cellLeak &= ~(1 << d);
  }
  float capAmps = cellCapAmps();
  float nowAmps = ampsNow;
  if (nowAmps > capAmps) capScale -= clampf(0.03f * (nowAmps - capAmps), 0.002f, 0.10f);
  else if (nowAmps < 0.93f * capAmps) capScale += 0.004f;   // ease back up slowly so it settles inside the band
  capScale = clampf(capScale, 0.2f, 1.0f);

  if (!startupDone && startBaseMs && millis() - startBaseMs >= (uint32_t)NUM_TUBES * START_STAGGER_MS) startupDone = true;

  // Pumps starting from all-off: the hoses and plenums hold air for a while.
  // The page asks for bait to wait until it has been flushed out.
  if (anyRun && !anyRunPrev) purgeLeft = PURGE_SEC;
  else if (anyRun && purgeLeft > 0) purgeLeft -= dt;
  if (!anyRun) purgeLeft = 0;
  if (purgeLeft < 0) purgeLeft = 0;
  anyRunPrev = anyRun;

  serviceVolts(dt);
  protTick(dt);

  // Leak probe: wet for 3 s latches the alarm (cleared from the phone or by a power cycle)
  if (digitalRead(PIN_LEAK) == LOW) leakSec += dt; else leakSec = 0;
  if (leakSec >= 3.0f) leakAlarm = true;

  // High-water probe on the light driver chip's P7: wet for 5 s raises the alarm
  // (so slosh is ignored), dry for 10 s clears it. No reading = no alarm.
  static uint8_t pcfFails = 0;
  if (Wire.requestFrom((int)PCF8574_ADDR, 1) == 1) {
    uint8_t in = Wire.read();
    pcfFails = 0;
    bool wet = (in & 0x80) == 0;
    if (wet) { hiWetSec += dt; hiDrySec = 0; } else { hiDrySec += dt; hiWetSec = 0; }
    if (hiWetSec >= 5.0f) hiWaterAlarm = true;
    if (hiDrySec >= 10.0f) hiWaterAlarm = false;
#if LOW_WATER_FLOATS
    // Warning float on P5: open (pulled up by the chip) = water dropping. Beep only.
    if (in & (1 << PCF_FLOAT_WARN_BIT)) warnOpenSec += dt; else warnOpenSec = 0;
#endif
  } else {
#if LOW_WATER_FLOATS
    warnOpenSec += dt;                               // chip not answering: the warning float cannot be read, so say so
#endif
    if (++pcfFails == 6 && !inaOk) i2cRecover();      // three seconds of silence on the bus: try to free it
  }
#if LOW_WATER_FLOATS
  waterLow = warnOpenSec >= WATER_WARN_SEC || waterCut;
#endif

  // Buzzer: short beep once a second while any alarm is active and not muted
  bool alarm = batt.alarmLow || batt.stage >= 2 || leakAlarm || cellLeak || hiWaterAlarm || waterLow || waterCut || hiVoltAlarm || floatBypassed();
  for (int i = 0; i < NUM_TUBES; i++) alarm = alarm || live[i].alarmNoFlow || live[i].alarmCantReach || live[i].alarmLowFish || live[i].alarmMeterHigh || prot[i].st != PROT_OK;
  bool muted = muteUntil && (int32_t)(muteUntil - millis()) > 0;
  bool beep = alarm && !muted && ((millis() / TICK_MS) % 2 == 0);
  digitalWrite(PIN_BUZZER, beep ? HIGH : LOW);
}


// ---------------------------------------------------------------------------
// Pump protection: air-lock, dry running and jams
// ---------------------------------------------------------------------------
// Current one pump should draw at its present power. The probe's measurement
// is used, but never less than 70 % of the build sheet figure, in case a pump
// was already air-locked when the rack was probed.
static float expectAmps(int i) {
  float full = fmaxf(cfg.tube[i].pumpAmps, 0.7f * PUMP_NOMINAL_AMPS);
  return pumpAmpsAtDuty(full, live[i].duty);
}

static bool pumpHeld(int i) { return pcState == PC_DIP && pcTube == i; }

static bool checkAllowed() {
  return cfg.pumpCheck && inaOk && !benchOn && probeState != PROBE_RUN && actState == ACT_IDLE && startupDone &&
         !waterCut && capScale >= 0.99f && vScale >= 0.99f && batt.stage < 2 && steadyAllSec >= 3.0f;
}

static bool checkable(int i) {
  return i < NUM_TUBES && prot[i].st == PROT_OK && live[i].duty > 0.2f && expectAmps(i) >= CHECK_MIN_AMPS;
}

static void pcStart(int i) {
  pcState = PC_BEFORE; pcTube = (uint8_t)i;
  pcT0 = pcSampleMs = millis(); pcSum = 0; pcN = 0;
}

static void pcAbort() {
  if (pcState == PC_DIP) pwmWrite(pcTube, live[pcTube].duty);
  pcState = PC_IDLE;
}

static void protTrip(int i, uint8_t why) {
  PumpProt &p = prot[i];
  p.tries++;
  p.okSec = 0;
  if (p.tries > PROTECT_MAX_TRIES) { p.st = PROT_LOCKED; p.cause = why; p.until = 0; }
  else { p.st = why; p.until = (millis() + (uint32_t)PROTECT_REST_SEC * 1000UL * (1UL << (p.tries - 1))) | 1; }
  live[i].duty = 0; pwmWrite(i, 0);
  p.suspectSec = 0;
}

static void protClear(int i) {
  prot[i] = PumpProt();
}

// Every 0.5 s tick: rest timers, what to check next.
static void protTick(float dt) {
  // Steady means no pump's power moved in the last tick.
  static float prevDuty[MAX_TUBES];
  bool steady = true;
  // (A slow creep of the hold-GPM loop is fine; a soft start or a big step is not.)
  for (int i = 0; i < NUM_TUBES; i++) { if (fabsf(live[i].duty - prevDuty[i]) > 0.03f) steady = false; prevDuty[i] = live[i].duty; }
  steadyAllSec = steady ? steadyAllSec + dt : 0;

  int want = -1;
  for (int i = 0; i < NUM_TUBES; i++) {
    PumpProt &p = prot[i];
    if ((p.st == PROT_AIR || p.st == PROT_JAM) && (int32_t)(millis() - p.until) >= 0) { p.st = PROT_OK; p.until = 0; p.recheck = true; }   // rested: start again, gently, and check it again soon
    if (p.st != PROT_OK) continue;
    bool running = live[i].duty > 0.2f;
    if (running) p.okSec += dt;
    if (p.okSec >= 600.0f && p.tries) { p.tries = 0; }            // ten good minutes: forget old trouble
    // A meter that reads nothing on a running pump: is the pump moving water?
    if (cfg.meters && running && live[i].gpm < cfg.noFlowGpm) p.suspectSec += dt; else p.suspectSec = 0;
    // After a check that found the pump fine (so the meter is at fault) wait 5 min before asking again.
    uint32_t gap = strcmp(p.last, "ok") == 0 ? 300000UL : 20000UL;
    if (p.suspectSec >= CHECK_SUSPECT_SEC && (!p.lastCheck || millis() - p.lastCheck > gap) && checkable(i)) want = i;
    if (p.recheck && p.okSec >= PUMP_RAMP_SEC + 8 && checkable(i)) want = i;
  }
  // Far more current than all pumps together should draw: one may be jammed.
  if (inaOk && startupDone && steadyAllSec >= 3.0f) {
    float exp = 0.15f;
    for (int i = 0; i < NUM_TUBES; i++) exp += expectAmps(i);
    if (busAmpsNow > 1.25f * exp + 1.5f) hiAmpsSec += dt; else hiAmpsSec = 0;
  } else hiAmpsSec = 0;
  // Racks with flow meters are checked when a meter shows trouble; racks without
  // them get a routine check of each running pump every CHECK_EVERY_SEC.
  if (!pcNextRoutine) pcNextRoutine = (millis() + (uint32_t)CHECK_EVERY_SEC * 1000UL / (NUM_TUBES ? NUM_TUBES : 1)) | 1;
  bool routine = (!cfg.meters && (int32_t)(millis() - pcNextRoutine) >= 0) || hiAmpsSec >= 3.0f;
  if (pcState != PC_IDLE || !checkAllowed()) return;
  if (want < 0 && routine) {
    for (int k = 0; k < NUM_TUBES; k++) {                   // next running pump, round robin
      int i = (pcRR + k) % NUM_TUBES;
      if (checkable(i)) { want = i; pcRR = (uint8_t)((i + 1) % NUM_TUBES); break; }
    }
    pcNextRoutine = (millis() + (uint32_t)CHECK_EVERY_SEC * 1000UL / (NUM_TUBES ? NUM_TUBES : 1)) | 1;
    hiAmpsSec = 0;
  }
  if (want >= 0) pcStart(want);
}

// Every pass of the main loop while a check runs: measure, dip, judge.
static void pcService() {
  if (pcState == PC_IDLE) return;
  uint32_t now = millis();
  int i = pcTube;
  if (!cfg.pumpCheck || !inaOk || benchOn || probeState == PROBE_RUN || actState != ACT_IDLE || waterCut || live[i].duty <= 0.2f) return pcAbort();
  uint32_t el = now - pcT0;
  if (pcState == PC_BEFORE) {
    if (now - pcSampleMs >= 40) { float v, a; pcSampleMs = now; if (inaMeasure(v, a)) { pcSum += a; pcN++; } }
    if (el >= CHECK_BEFORE_MS) {
      if (!pcN) return pcAbort();
      pcBefore = (float)(pcSum / pcN);
      pcSum = 0; pcN = 0;
      pwmWrite(i, 0);                                   // the pump coasts; water keeps moving for this short dip
      pcState = PC_DIP; pcT0 = now;
    }
    return;
  }
  if (el + 400 >= CHECK_DIP_MS && now - pcSampleMs >= 40) { float v, a; pcSampleMs = now; if (inaMeasure(v, a)) { pcSum += a; pcN++; } }
  if (el < CHECK_DIP_MS) return;
  pwmWrite(i, live[i].duty);                            // back on at once: it is still turning
  pcState = PC_IDLE;
  if (!pcN) return;
  PumpProt &p = prot[i];
  float drop = pcBefore - (float)(pcSum / pcN);
  float expd = expectAmps(i);
  p.lastCheck = nz(now); p.lastDrop = drop; p.lastExpect = expd; p.recheck = false;
  if (drop < cfg.dryFrac * expd) { p.last = "air"; protTrip(i, PROT_AIR); }
  else if (drop > JAM_FRACTION * expd && drop > expd + 1.0f) { p.last = "jam"; protTrip(i, PROT_JAM); }
  else { p.last = "ok"; p.suspectSec = 0; }
}

// ---------------------------------------------------------------------------
// Rack self-configuration (see RACK_SELF_CONFIG.md)
// ---------------------------------------------------------------------------
static void setTubeCount(uint8_t n) {
  cfg.numTubes = (uint8_t)clampf(n, 1, MAX_TUBES);
  for (int k = cfg.numTubes; k < MAX_TUBES; k++) {     // tubes no longer fitted: stop and forget
    pwmWrite(k, 0);
    live[k] = TubeLive();
    trial[k].active = false;
    calActive[k] = false;
    cfg.tube[k].mode = MODE_OFF;
  }
}

static void setMeters(uint8_t m) {
  m = m ? 1 : 0;
  if (m == cfg.meters) return;
  cfg.meters = m;
  meterRunPulses = 0;
  for (int k = 0; k < MAX_TUBES; k++) { live[k].gpm = 0; live[k].lastTarget = -1; calActive[k] = false; }
}

static const char *powerSource() {
  if (cellsIn > 0) return "cells";                     // a cell is docked
  if (inaOk && batt.volts >= 10.0f) return "boat";     // no cell, but 12 V is there: the boat's supply
  return "unknown";
}

static bool i2cAck(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

// Start (or start again) the probe. The pumps stay off until it ends, then
// start one at a time as after any power-up.
static void probeBegin() {
  for (int k = 0; k < MAX_TUBES; k++) {
    outAmps[k] = 0; outPulses[k] = 0; outPump[k] = outMeter[k] = false;
    pwmWrite(k, 0);
    live[k].duty = 0;
  }
  pcAbort();
  probeState = PROBE_RUN;
  probeCh = 0; probePhase = 0;
  probeT0 = millis(); probeSampleMs = 0; probeSum = 0; probeN = 0;
  probeHadIna = inaOk;
  probeNote[0] = 0;
  startupDone = false; startBaseMs = 0;
}

static void probeSample(uint32_t now) {
  float v, a;
  probeSampleMs = now;
  if (inaMeasure(v, a)) { probeSum += a; probeN++; }
}

static void probeFinish() {
  int last = -1, pumps = 0, meters = 0;
  for (int k = 0; k < MAX_TUBES; k++) if (outPump[k]) { last = k; pumps++; if (outMeter[k]) meters++; }
  lightsOk = i2cAck(PCF8574_ADDR);
  servoSensorOk = actSensorBegin();
  String note;
  if (!pumps) {
    probeState = PROBE_KEPT;
    note = probeHadIna ? "no pump drew current: kept the saved tube count" : "no battery monitor and no meter pulses: kept the saved setup";
  } else {
    probeState = PROBE_DONE;
    if (!(cfg.ovr & OVR_TUBES)) setTubeCount(last + 1);
    if (!(cfg.ovr & OVR_METERS)) setMeters(meters > 0);
    for (int k = 0; k <= last; k++) {
      if (!outPump[k]) { note += note.length() ? "; " : ""; note += "no pump found on output " + String(k + 1); continue; }
      if (probeHadIna) {
        cfg.tube[k].pumpAmps = clampf(outAmps[k], 0.5f, 30);
        if (outAmps[k] < PUMP_NOMINAL_AMPS * 0.6f || outAmps[k] > PUMP_NOMINAL_AMPS * 1.6f) {
          note += note.length() ? "; " : "";
          note += "pump " + String(k + 1) + " draws " + String(outAmps[k], 1) + " A, not like a " PUMP_MODEL;
        }
      }
      if (cfg.meters && !outMeter[k]) { note += note.length() ? "; " : ""; note += "no meter pulses on tube " + String(k + 1); }
    }
    if (!cfg.meters && !(cfg.ovr & OVR_METERS)) { note += note.length() ? "; " : ""; note += "no flow meters: flow is estimated"; }
  }
  if (!(cfg.ovr & OVR_ACT)) {
    cfg.actuator = servoSensorOk ? 1 : 0;
    if (!cfg.actuator && actState) actStop("stopped");
  }
  tubesSrc = (cfg.ovr & OVR_TUBES) ? "override" : pumps ? "detected" : "saved";
  strncpy(probeNote, note.c_str(), sizeof(probeNote) - 1); probeNote[sizeof(probeNote) - 1] = 0;
  probeEndUp = millis() / 1000;
  meterRunPulses = 0;
  startBaseMs = nz(millis());
  markDirty();
}

// Called every pass of the main loop.
static void probeService() {
  uint32_t now = millis();
  if (probeState == PROBE_WAIT) {
    if (crashBoot) {                                    // restarted after a crash or brown-out: the rack was running,
      probeState = PROBE_KEPT;                          // so keep its setup and bring the pumps straight back
      lightsOk = i2cAck(PCF8574_ADDR);
      servoSensorOk = actSensorBegin();
      tubesSrc = (cfg.ovr & OVR_TUBES) ? "override" : "saved";
      snprintf(probeNote, sizeof(probeNote), "restarted after a %s: kept the saved setup, pumps restarted at once", bootReason);
      probeEndUp = now / 1000;
      startBaseMs = nz(now);
      return;
    }
    if (now - bootMs < START_DELAY_MS) return;
#if LOW_WATER_FLOATS
    // The probe runs each pump at full power: never with the water below the pumps.
    if ((digitalRead(PIN_FLOAT_CUT) == HIGH || waterCut) && !floatBypassed()) {
      snprintf(probeNote, sizeof(probeNote), "waiting for water: the low-water float is down");
      return;
    }
#endif
    if (cfg.autoRack) return probeBegin();
    probeState = PROBE_OFF;                             // switched off: keep the saved setup
    lightsOk = i2cAck(PCF8574_ADDR);
    servoSensorOk = actSensorBegin();
    tubesSrc = (cfg.ovr & OVR_TUBES) ? "override" : "saved";
    startBaseMs = nz(now);
    return;
  }
  if (probeState != PROBE_RUN) return;
#if LOW_WATER_FLOATS
  if (waterCut) {                                       // water dropped during the probe: stop and wait for it
    for (int k = 0; k < MAX_TUBES; k++) pwmWrite(k, 0);
    probeState = PROBE_WAIT; bootMs = now - START_DELAY_MS;
    return;
  }
#endif
  uint32_t el = now - probeT0;
  if (probePhase == 0) {                               // all off: measure the baseline current
    if (el + 200 >= PROBE_BASE_MS && now - probeSampleMs >= 40) probeSample(now);
    if (el >= PROBE_BASE_MS) {
      probeBase = probeN ? (float)(probeSum / probeN) : 0;
      probeSum = 0; probeN = 0;
      probeStartPulses = readPulses(probeCh);
      pwmWrite(probeCh, 1.0f);
      probePhase = 1; probeT0 = now;
    }
    return;
  }
  if (el + PROBE_SAMPLE_MS >= PROBE_ON_MS && now - probeSampleMs >= 40) probeSample(now);
  if (el < PROBE_ON_MS) return;
  int c = probeCh;
  pwmWrite(c, 0);
  outPulses[c] = readPulses(c) - probeStartPulses;
  float step = probeN ? (float)(probeSum / probeN) - probeBase : 0;
  outAmps[c] = probeHadIna && step > 0 ? step : 0;
  outMeter[c] = outPulses[c] >= PROBE_METER_PULSES;
  outPump[c] = probeHadIna ? step >= PROBE_PUMP_AMPS : outMeter[c];
  probeSum = 0; probeN = 0;
  if (++probeCh >= MAX_TUBES) return probeFinish();
  probePhase = 0; probeT0 = now;
}

// ---------------------------------------------------------------------------
// Web API
// ---------------------------------------------------------------------------
static void jnum(String &j, const char *key, float v, int dec = 2) {
  j += '"'; j += key; j += "\":";
  if (isnan(v) || isinf(v)) j += "0"; else j += String(v, (unsigned int)dec);
  j += ',';
}
static void jint(String &j, const char *key, long v) {
  j += '"'; j += key; j += "\":"; j += String(v); j += ',';
}
static void jbool(String &j, const char *key, bool v) {
  j += '"'; j += key; j += "\":"; j += v ? "true" : "false"; j += ',';
}
static void jstr(String &j, const char *key, const char *v) {
  j += '"'; j += key; j += "\":\""; j += v; j += "\",";
}
static void jclose(String &j, char c) {
  if (j.endsWith(",")) j.remove(j.length() - 1);
  j += c;
}

static void sendState() {
  String j;
  j.reserve(3000);
  j += '{';
  jint(j, "t", nowEpoch());
  jint(j, "up", millis() / 1000);
  jint(j, "n", NUM_TUBES);
  jstr(j, "name", podName);
  jstr(j, "ver", FW_VERSION);
  jbool(j, "meters", cfg.meters);
  long muteLeft = muteUntil ? (long)((int32_t)(muteUntil - millis()) / 1000) : 0;
  jint(j, "mute", muteLeft > 0 ? muteLeft : 0);
  jnum(j, "noflow", cfg.noFlowGpm, 1);
  jnum(j, "fishmin", cfg.fishMinGpm, 2);
  jint(j, "logsec", cfg.logSec);
  jbool(j, "fs", fsOk);
  jbool(j, "leak", leakAlarm);
  jbool(j, "hiwater", hiWaterAlarm);
  jstr(j, "power", powerSource());
  jstr(j, "water", WATER_NAMES[waterState()]);
  jint(j, "bypass", floatBypassed() ? (long)((int32_t)(floatBypassUntil - millis()) / 1000) : 0);
  jint(j, "purge", (long)ceilf(purgeLeft));
  jbool(j, "hivolt", hiVoltAlarm);
  jbool(j, "bench", benchOn);
  jstr(j, "reset", bootReason);
  jbool(j, "pumpcheck", cfg.pumpCheck);
  jnum(j, "dryfrac", cfg.dryFrac, 2);
  jnum(j, "maxamps", cfg.maxAmps, 1);
  j += "\"rack\":{";
  jbool(j, "auto", cfg.autoRack);
  jstr(j, "state", PROBE_NAMES[probeState]);
  jstr(j, "model", RACK_MODEL);
  jclose(j, '}'); j += ',';

  j += "\"batt\":{";
  jnum(j, "v", batt.volts, 2);
  jnum(j, "a", batt.amps, 1);
  jnum(j, "soc", batt.socPct(cfg.battAh), 0);
  jnum(j, "hrs", batt.runtimeHours(cfg.battAh), 1);
  jnum(j, "ah", cfg.battAh, 0);
  jnum(j, "low", cfg.lowVolts, 1);
  jbool(j, "alarm", batt.alarmLow);
  jint(j, "stage", batt.stage);
  jint(j, "docks", cfg.docks);
  jint(j, "cells", cellsIn);
  jnum(j, "cellA", cfg.cellAmps, 1);
  jbool(j, "cap", capScale < 0.99f);
  jint(j, "cleak", cellLeak);
  jnum(j, "slow", cfg.slowVolts, 1);
  jnum(j, "stop", cfg.stopVolts, 1);
  jnum(j, "rel", cfg.releaseVolts, 1);
  jbool(j, "meas", inaOk);
  jnum(j, "shunt", cfg.shuntMohm, 2);
  jclose(j, '}'); j += ',';

  j += "\"act\":{";
  jbool(j, "fit", cfg.actuator);
  jint(j, "st", actState);
  jnum(j, "a", actState ? actAmps : 0, 2);
  jnum(j, "peak", actPeak, 2);
  jbool(j, "rev", cfg.actReverse);
  jint(j, "spd", cfg.actSpeedPct);
  jstr(j, "last", actLast);
  jbool(j, "pause", actPausePumps);
  jint(j, "rest", actRestLeft());
  jnum(j, "stopA", cfg.actStopAmps, 2);
  jint(j, "maxS", cfg.actMaxSec);
  jclose(j, '}'); j += ',';

  j += "\"tubes\":[";
  for (int i = 0; i < NUM_TUBES; i++) {
    const TubeSettings &s = cfg.tube[i];
    const TubeLive &l = live[i];
    j += '{';
    jint(j, "mode", s.mode);
    jnum(j, "pwr", s.powerPct, 0);
    jnum(j, "tgt", s.targetGpm, 2);
    jnum(j, "gpm", l.gpm, 2);
    jnum(j, "duty", l.duty * 100, 0);
    jnum(j, "gal", (float)l.gallons, 1);
    jnum(j, "ppg", s.pulsesPerGal, 1);
    jnum(j, "amps", s.pumpAmps, 1);
    jnum(j, "min", s.minDutyPct, 0);
    jnum(j, "full", s.gpmAtFull, 1);
    jbool(j, "aNo", l.alarmNoFlow);
    jbool(j, "aMax", l.alarmCantReach);
    jbool(j, "aLow", l.alarmLowFish);
    jbool(j, "aHi", l.alarmMeterHigh);
    jbool(j, "learned", s.learnedSec >= 20.0f && s.refFull > 0);
    jstr(j, "prot", PROT_NAMES[prot[i].st]);
    if (prot[i].st == PROT_LOCKED) jstr(j, "why", PROT_NAMES[prot[i].cause]);
    int32_t restMs = prot[i].until ? (int32_t)(prot[i].until - millis()) : 0;
    jint(j, "rest", restMs > 0 ? (long)((restMs + 999) / 1000) : 0);
    jstr(j, "chk", prot[i].last);
    jbool(j, "cal", calActive[i]);
    jint(j, "calp", !calActive[i] ? 0 : cfg.meters ? (long)(readPulses(i) - calStart[i]) : (long)((millis() - calStart[i]) / 1000));
    if (trial[i].active) {
      j += "\"trial\":{";
      jstr(j, "sp", trial[i].species);
      jint(j, "sec", (millis() - trial[i].startMs) / 1000);
      jnum(j, "avg", trial[i].n ? (float)(trial[i].sum / trial[i].n) : 0, 1);
      jclose(j, '}'); j += ',';
    }
    jclose(j, '}'); j += ',';
  }
  jclose(j, ']'); j += ',';

  j += "\"presets\":[";
  for (int p = 0; p < MAX_PRESETS; p++) {
    j += '{';
    jstr(j, "name", cfg.preset[p].name);
    jnum(j, "gpm", cfg.preset[p].gpm, 2);
    jclose(j, '}'); j += ',';
  }
  jclose(j, ']');
  j += '}';
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", j);
}

static void ok() { server.send(200, "application/json", "{\"ok\":true}"); }
static void bad(const char *why) { server.send(400, "application/json", String("{\"ok\":false,\"error\":\"") + why + "\"}"); }

// Returns tube index, -1 for "all", -2 for invalid
static int argTube() {
  String a = server.arg("i");
  if (a == "all") return -1;
  if (a.length() == 0) return -2;
  int i = a.toInt();
  return (i >= 0 && i < NUM_TUBES) ? i : -2;
}

// Read a number from the request. False if it is missing, empty or not a real number.
static bool argF(const char *key, float &out) {
  if (!server.hasArg(key)) return false;
  String a = server.arg(key);
  if (a.length() == 0) return false;
  float v = a.toFloat();
  if (!isfinite(v)) return false;
  out = v;
  return true;
}

static void applyTube(int i) {
  TubeSettings &s = cfg.tube[i];
  float v;
  if (argF("mode", v) && v >= 0 && v <= 2) s.mode = (uint8_t)v;   // 0 off, 1 fixed power, 2 hold GPM
  if (argF("pwr", v)) s.powerPct = clampf(v, 0, 100);
  if (argF("tgt", v)) s.targetGpm = clampf(v, 0.5f, 40);
}

static void handleTube() {
  int i = argTube();
  if (i == -2) return bad("tube");
  if (i == -1) { for (int k = 0; k < NUM_TUBES; k++) applyTube(k); }
  else applyTube(i);
  markDirty();
  ok();
}

static void handlePreset() {
  int p = server.arg("idx").toInt();
  if (!server.hasArg("idx") || p < 0 || p >= MAX_PRESETS) return bad("idx");
  char name[NAME_LEN];
  float gpm = 0;
  setName(name, server.arg("name"));
  if (name[0] && (!argF("gpm", gpm) || gpm < 0.5f || gpm > 40)) return bad("give the preset a flow between 0.5 and 40 GPM");
  memcpy(cfg.preset[p].name, name, NAME_LEN);
  cfg.preset[p].gpm = name[0] ? gpm : 0;
  markDirty();
  ok();
}

static void handleCal() {
  int i = argTube();
  if (i < 0) return bad("tube");
  String act = server.arg("action");
  if (act == "start") {
    if (!cfg.meters && live[i].duty < 0.05f) return bad("turn the pump on first");
    calActive[i] = true;
    calStart[i] = cfg.meters ? readPulses(i) : millis();
  } else if (act == "stop" && !cfg.meters) {
    // No meter: time the bucket instead. Flow = gallons / minutes at the present power.
    float gal = 0;
    float minutes = (millis() - calStart[i]) / 60000.0f;
    calActive[i] = false;
    if (!argF("gal", gal) || gal < 0.2f || gal > 500) return bad("enter the gallons in the bucket");
    if (minutes < 0.08f || live[i].duty < 0.05f) return bad("run the pump for at least 5 seconds");
    cfg.tube[i].gpmAtFull = clampf(gal / minutes / live[i].duty, 2, 60);
    cfg.tube[i].refFull = cfg.tube[i].gpmAtFull;
    cfg.tube[i].learnedSec = 20;
    markDirty();
  } else if (act == "stop") {
    float gal = 0;
    uint32_t pulses = readPulses(i) - calStart[i];
    calActive[i] = false;
    if (!argF("gal", gal) || gal < 0.2f || gal > 500) return bad("enter the gallons in the bucket");
    if (pulses < 50) return bad("too few pulses - check the sensor");
    cfg.tube[i].pulsesPerGal = pulses / gal;
    cfg.tube[i].learnedSec = 0;                   // flow numbers changed: learn the pump again
    cfg.tube[i].refFull = 0;
    markDirty();
  } else if (act == "cancel") {
    calActive[i] = false;
  } else if (act == "relearn") {
    cfg.tube[i].learnedSec = 0;                   // e.g. after changing the nozzle insert
    cfg.tube[i].refFull = 0;
    markDirty();
  } else if (server.hasArg("ppg")) {
    float ppg = 0;
    if (!argF("ppg", ppg) || ppg < 10 || ppg > 100000) return bad("ppg");
    cfg.tube[i].pulsesPerGal = ppg;
    cfg.tube[i].learnedSec = 0;
    cfg.tube[i].refFull = 0;
    markDirty();
  } else return bad("action");
  ok();
}

static void handleCfg() {
  float v;
  if (argF("ah", v))      { cfg.battAh = clampf(v, 1, 2000); cfg.ovr |= OVR_AH; }
  if (argF("low", v))     cfg.lowVolts = clampf(v, 9, 14);
  if (argF("slowv", v))   cfg.slowVolts = clampf(v, 0, 14);          // 0 switches the stage off
  if (argF("stopv", v))   cfg.stopVolts = clampf(v, 0, 14);
  if (argF("relv", v))    cfg.releaseVolts = clampf(v, 11, 14);
  if (server.hasArg("leakreset")) { leakAlarm = false; leakSec = 0; cellLeak = 0; }   // comes back in 2-3 s if still wet
  if (server.hasArg("battreset")) { batt.stage = 0; batt.slowSec = 0; batt.stopSec = 0; }
  if (server.hasArg("protreset")) { for (int k = 0; k < MAX_TUBES; k++) protClear(k); }   // pumps stopped for air or a jam start again
  if (argF("floatbypass", v)) {                         // minutes to ignore a faulty cut float (0 = stop ignoring)
    float m = clampf(v, 0, FLOAT_BYPASS_MAX_MIN);
    floatBypassUntil = m > 0 ? ((millis() + (uint32_t)(m * 60000.0f)) | 1) : 0;
  }
  if (argF("maxamps", v)) cfg.maxAmps = clampf(v, 2, 100);
  if (argF("dryfrac", v)) cfg.dryFrac = clampf(v, 0.15f, 0.85f);
  if (argF("pumpcheck", v)) { cfg.pumpCheck = v >= 0.5f ? 1 : 0; if (!cfg.pumpCheck) pcAbort(); }
  if (argF("noflow", v))  cfg.noFlowGpm = clampf(v, 0.2f, 3);
  if (argF("fishmin", v)) cfg.fishMinGpm = clampf(v, 0, 20);
  if (argF("logsec", v))  cfg.logSec = (uint16_t)clampf(v, 2, 600);
  if (argF("shunt", v))   cfg.shuntMohm = clampf(v, 0.05f, 200);
  if (argF("cellamps", v)) cfg.cellAmps = clampf(v, 2, 100);
  if (argF("act", v))     { cfg.actuator = v >= 0.5f ? 1 : 0; cfg.ovr |= OVR_ACT; if (!cfg.actuator && actState) actStop("stopped"); }
  if (argF("actamps", v)) cfg.actStopAmps = clampf(v, 0.3f, ACT_STOP_AMPS_MAX);
  if (argF("actsec", v))  cfg.actMaxSec = (uint16_t)clampf(v, 5, 180);
  if (argF("actrev", v))  cfg.actReverse = v >= 0.5f ? 1 : 0;
  if (argF("actspd", v))  cfg.actSpeedPct = (uint8_t)clampf(v, 30, 100);
  // Rack items typed in by hand become overrides that the self-configuration probe leaves alone.
  if (argF("meters", v))  { setMeters(v >= 0.5f); cfg.ovr |= OVR_METERS; }
  if (argF("docks", v))   { cfg.docks = (uint8_t)clampf(v, 1, MAX_DOCKS); cfg.ovr |= OVR_DOCKS; }
  if (argF("tubes", v))   { setTubeCount((uint8_t)clampf(v, 1, MAX_TUBES)); cfg.ovr |= OVR_TUBES; tubesSrc = "override"; }
  if (server.hasArg("full")) { batt.usedAh = 0; prefs.putFloat("usedAh", 0); }
  if (server.hasArg("mute")) {
    long sec = server.arg("mute").toInt();
    muteUntil = sec > 0 ? ((millis() + (uint32_t)sec * 1000UL) | 1) : 0;
  }
  int i = argTube();
  if (i >= 0) {
    if (argF("amps", v)) cfg.tube[i].pumpAmps = clampf(v, 0, 30);
    if (argF("gfull", v)) {                             // flow at full power, typed in by hand
      cfg.tube[i].gpmAtFull = clampf(v, 2, 60);
      cfg.tube[i].refFull = cfg.tube[i].gpmAtFull;
      cfg.tube[i].learnedSec = 20;
    }
    if (argF("min", v))  cfg.tube[i].minDutyPct = clampf(v, 0, 90);
  }
  markDirty();
  ok();
}

static void sendRack() {
  String j;
  j.reserve(1400);
  j += '{';
  jint(j, "schema", 1);
  jstr(j, "ver", FW_VERSION);
  jstr(j, "name", podName);
  jstr(j, "model", RACK_MODEL);
  jstr(j, "pumpModel", PUMP_MODEL);
  jnum(j, "pumpNomAmps", PUMP_NOMINAL_AMPS, 1);
  jbool(j, "auto", cfg.autoRack);
  j += "\"detect\":{";
  jstr(j, "state", PROBE_NAMES[probeState]);
  jint(j, "upSec", probeEndUp);
  jstr(j, "note", probeNote);
  jclose(j, '}'); j += ',';
  jint(j, "tubes", NUM_TUBES);
  jstr(j, "tubesSrc", tubesSrc);
  j += "\"outputs\":[";
  bool have = probeState == PROBE_DONE || probeState == PROBE_KEPT;
  for (int k = 0; k < MAX_TUBES; k++) {
    j += '{';
    jbool(j, "pump", have && outPump[k]);
    jnum(j, "amps", have ? outAmps[k] : 0, 2);
    jbool(j, "meter", have && outMeter[k]);
    jint(j, "pulses", have ? (long)outPulses[k] : 0);
    jclose(j, '}'); j += ',';
  }
  jclose(j, ']'); j += ',';
  jbool(j, "meters", cfg.meters);
  jbool(j, "actuator", cfg.actuator);
  jint(j, "docks", cfg.docks);
  jint(j, "cells", cellsIn);
  jnum(j, "battAh", cfg.battAh, 0);
  jstr(j, "power", powerSource());
  jnum(j, "volts", batt.volts, 2);
  j += "\"sensors\":{";
  jbool(j, "battMonitor", inaOk);
  jbool(j, "lights", lightsOk);
  jbool(j, "servoCurrent", servoSensorOk);
  jstr(j, "leakProbe", "unknown");
  jstr(j, "highWater", "unknown");
  jbool(j, "lowWaterFloats", LOW_WATER_FLOATS);
  jstr(j, "water", WATER_NAMES[waterState()]);
  jclose(j, '}'); j += ',';
  j += "\"overrides\":[";
  const char *on[] = {"tubes", "meters", "docks", "actuator", "battAh"};
  for (int b = 0; b < 5; b++) if (cfg.ovr & (1 << b)) { j += '"'; j += on[b]; j += "\","; }
  jclose(j, ']');
  j += '}';
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", j);
}

static void handleRack() {
  float v;
  if (argF("auto", v)) { cfg.autoRack = v >= 0.5f ? 1 : 0; markDirty(); }
  String act = server.arg("action");
  if (act == "detect") {
    if (actState) actStop("stopped for rack detection");
    for (int k = 0; k < MAX_TUBES; k++) calActive[k] = false;
    cfg.ovr = 0;
    probeBegin();
    markDirty();
  } else if (act.length()) return bad("action");
  ok();
}

// ---------------------------------------------------------------------------
// Bench test / bring-up mode
// ---------------------------------------------------------------------------
static void benchStart() {
  if (benchOn) { benchSeenMs = millis(); return; }
  if (actState) actStop("stopped for bench test");
  pcAbort();
  if (probeState == PROBE_RUN || probeState == PROBE_WAIT) {     // do not let the probe start under the bench
    probeState = PROBE_KEPT; tubesSrc = (cfg.ovr & OVR_TUBES) ? "override" : "saved";
    snprintf(probeNote, sizeof(probeNote), "rack check skipped for the bench test: Detect again when done");
  }
  for (int k = 0; k < MAX_TUBES; k++) {
    benchDuty[k] = 0; benchUntil[k] = 0; live[k].duty = 0; pwmWrite(k, 0);
    calActive[k] = false;
    benchPulse0[k] = readPulses(k);
  }
  benchLights = -1; benchBuzzUntil = 0;
  benchOn = true; benchSeenMs = millis();
}

static void benchStop() {
  if (!benchOn) return;
  benchOn = false;
  for (int k = 0; k < MAX_TUBES; k++) { benchDuty[k] = 0; benchUntil[k] = 0; live[k].duty = 0; pwmWrite(k, 0); live[k].lastTarget = -1; }
  benchLights = -1; benchBuzzUntil = 0;
  digitalWrite(PIN_BUZZER, LOW);
  startupDone = false; startBaseMs = nz(millis());   // normal running again: pumps start one at a time, gently
}

// Returns nullptr when done, else why not.
static const char *benchPump(int i, float pct, float sec, bool dry) {
  if (!benchOn) return "start bench mode first";
  if (i < 0 || i >= MAX_TUBES) return "output 1 to 6";
  pct = clampf(pct, 0, 100);
  sec = clampf(sec, 0, dry ? BENCH_DRY_RUN_SEC : BENCH_MAX_RUN_SEC);
#if LOW_WATER_FLOATS
  if (pct > 0 && digitalRead(PIN_FLOAT_CUT) == HIGH && !floatBypassed() && !dry)
    return "the low-water float is down: put the pump in water, or ask for a short dry run";
#endif
  benchDuty[i] = pct / 100.0f;
  benchUntil[i] = pct > 0 && sec > 0 ? ((millis() + (uint32_t)(sec * 1000)) | 1) : 0;
  return nullptr;
}

static String i2cScan() {
  String r = "[";
  for (uint8_t a = 1; a < 127; a++) {
    if (i2cAck(a)) { if (r.length() > 1) r += ','; r += String((int)a); }
    if ((a & 15) == 0) wdtFeed();
  }
  return r + "]";
}

static String benchJson(bool scan) {
  String j;
  j.reserve(1400);
  j += '{';
  jbool(j, "bench", benchOn);
  long left = benchOn ? (long)(BENCH_TIMEOUT_MIN * 60L - (long)((millis() - benchSeenMs) / 1000)) : 0;
  jint(j, "left", left > 0 ? left : 0);
  jstr(j, "ver", FW_VERSION);
  jint(j, "up", millis() / 1000);
  jstr(j, "reset", bootReason);
  jint(j, "crashes", crashCount);
#if defined(ESP32)
  jint(j, "heap", ESP.getFreeHeap());
#endif
  j += "\"out\":[";
  for (int k = 0; k < MAX_TUBES; k++) {
    j += '{';
    jnum(j, "duty", live[k].duty * 100, 0);
    jnum(j, "ask", benchDuty[k] * 100, 0);
    int32_t lft = benchUntil[k] ? (int32_t)(benchUntil[k] - millis()) : 0;
    jint(j, "sec", lft > 0 ? (lft + 999) / 1000 : 0);
    jint(j, "pulses", (long)(readPulses(k) - benchPulse0[k]));
    jnum(j, "hz", rawGpm[k] * (cfg.tube[k].pulsesPerGal > 1 ? cfg.tube[k].pulsesPerGal : 1) / 60.0f, 1);
    jclose(j, '}'); j += ',';
  }
  jclose(j, ']'); j += ',';
  float v = 0, a = 0;
  bool im = inaOk && inaMeasure(v, a);
  j += "\"ina\":{"; jbool(j, "ok", im); jnum(j, "v", v, 2); jnum(j, "a", a, 2); jclose(j, '}'); j += ',';
  float sa = 0; bool so = servoSensorOk || actSensorBegin();
  if (so) so = actReadAmps(sa);
  j += "\"servo\":{"; jbool(j, "ok", so); jnum(j, "a", sa, 2); jbool(j, "fit", cfg.actuator); jclose(j, '}'); j += ',';
  int pcf = -1;
  if (Wire.requestFrom((int)PCF8574_ADDR, 1) == 1) pcf = Wire.read();
  j += "\"pcf\":{"; jbool(j, "ok", pcf >= 0); jint(j, "raw", pcf); jbool(j, "hiwet", pcf >= 0 && !(pcf & 0x80)); jclose(j, '}'); j += ',';
  jbool(j, "leakWet", digitalRead(PIN_LEAK) == LOW);
#if LOW_WATER_FLOATS
  jstr(j, "floatCut", digitalRead(PIN_FLOAT_CUT) == HIGH ? "open" : "closed");
  jstr(j, "floatWarn", pcf < 0 ? "unread" : (pcf & (1 << PCF_FLOAT_WARN_BIT)) ? "open" : "closed");
#else
  jstr(j, "floatCut", "none");
  jstr(j, "floatWarn", "none");
#endif
  jstr(j, "water", WATER_NAMES[waterState()]);
  j += "\"cellMv\":[";
  for (int d = 0; d < MAX_DOCKS; d++) { j += String((long)analogReadMilliVolts(PIN_CELL[d])); j += ','; }
  jclose(j, ']'); j += ',';
  jint(j, "lights", benchLights);
  if (scan) { j += "\"i2c\":"; j += i2cScan(); j += ','; }
  jclose(j, '}');
  return j;
}

static void sendBench() {
  if (benchOn) benchSeenMs = millis();
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", benchJson(server.hasArg("scan")));
}

static void handleBench() {
  String act = server.arg("action");
  float v = 0;
  if (act == "start") benchStart();
  else if (act == "stop") benchStop();
  else if (!benchOn) return bad("start bench mode first");
  else if (act == "pump") {
    float pct = 0, sec = 10;
    int i = server.arg("i").toInt();
    if (!server.hasArg("i")) return bad("output 1 to 6");
    argF("pct", pct); argF("sec", sec);
    const char *why = benchPump(i, pct, sec, server.arg("dry") == "1");
    if (why) return bad(why);
  } else if (act == "allstop") { for (int k = 0; k < MAX_TUBES; k++) { benchDuty[k] = 0; benchUntil[k] = 0; } }
  else if (act == "lights") { benchLights = argF("mask", v) ? (int)clampf(v, -1, 127) : -1; }
  else if (act == "buzz") { float ms = 500; argF("ms", ms); benchBuzzUntil = (millis() + (uint32_t)clampf(ms, 0, 5000)) | 1; }
  else return bad("action");
  benchSeenMs = millis();
  ok();
}

static void handleBenchPage() {
  server.sendHeader("Cache-Control", "no-cache");
  server.send_P(200, "text/html", BENCH_UI);
}

// ---------------------------------------------------------------------------
// USB serial console (115200 baud): the same bench tests without a phone
// ---------------------------------------------------------------------------
static void serialHelp() {
  Serial.printf("Bonita Bullets controller %s. Commands:\n"
                "  status            readings (same as the bench page)\n"
                "  scan              list I2C addresses (0x40 battery monitor, 0x41 servo monitor, 0x20 lights)\n"
                "  bench on | off    bench mode (automatic control stops)\n"
                "  pump N P [S] [dry] run output N (1-6) at P %% for S s (default 10)\n"
                "  stop              all outputs off\n"
                "  lights M          light mask 0-127 (bit 0 = tube 1, bit 6 = battery), -1 = normal\n"
                "  buzz              half-second beep\n"
                "  detect            run the rack self-check again\n"
                "  clear             clear pump protection lock-outs\n"
                "  restart           restart the controller\n", FW_VERSION);
}

static void serialCommand(char *line) {
  char *cmd = strtok(line, " \t");
  if (!cmd) return;
  char *a1 = strtok(nullptr, " \t"), *a2 = strtok(nullptr, " \t"), *a3 = strtok(nullptr, " \t"), *a4 = strtok(nullptr, " \t");
  if (!strcmp(cmd, "help") || !strcmp(cmd, "?")) serialHelp();
  else if (!strcmp(cmd, "status")) Serial.printf("%s\n", benchJson(false).c_str());
  else if (!strcmp(cmd, "scan")) Serial.printf("I2C: %s\n", i2cScan().c_str());
  else if (!strcmp(cmd, "bench")) {
    if (a1 && !strcmp(a1, "off")) { benchStop(); Serial.printf("bench off\n"); } else { benchStart(); Serial.printf("bench on\n"); }
  } else if (!strcmp(cmd, "pump") && a1 && a2) {
    bool dry = (a3 && !strcmp(a3, "dry")) || (a4 && !strcmp(a4, "dry"));
    float sec = (a3 && strcmp(a3, "dry")) ? (float)atof(a3) : 10.0f;
    const char *why = benchPump(atoi(a1) - 1, (float)atof(a2), sec, dry);
    Serial.printf("%s\n", why ? why : "ok");
  } else if (!strcmp(cmd, "stop")) { for (int k = 0; k < MAX_TUBES; k++) { benchDuty[k] = 0; benchUntil[k] = 0; } Serial.printf("ok\n"); }
  else if (!strcmp(cmd, "lights") && a1) { if (!benchOn) Serial.printf("bench on first\n"); else { benchLights = (int)clampf((float)atoi(a1), -1, 127); Serial.printf("ok\n"); } }
  else if (!strcmp(cmd, "buzz")) { if (!benchOn) Serial.printf("bench on first\n"); else { benchBuzzUntil = (millis() + 500) | 1; Serial.printf("ok\n"); } }
  else if (!strcmp(cmd, "detect")) { benchStop(); if (actState) actStop("stopped for rack detection"); cfg.ovr = 0; probeBegin(); markDirty(); Serial.printf("rack check started\n"); }
  else if (!strcmp(cmd, "clear")) { for (int k = 0; k < MAX_TUBES; k++) protClear(k); Serial.printf("ok\n"); }
#if defined(ESP32)
  else if (!strcmp(cmd, "restart")) { Serial.printf("restarting\n"); delay(100); ESP.restart(); }
#endif
  else Serial.printf("? type help\n");
  if (benchOn) benchSeenMs = millis();
}

static void serialService() {
  static char buf[64]; static uint8_t n = 0;
  while (Serial.available() > 0) {
    int c = Serial.read();
    if (c < 0) break;
    if (c == '\r' || c == '\n') { if (n) { buf[n] = 0; serialCommand(buf); n = 0; } }
    else if (n < sizeof(buf) - 1) buf[n++] = (char)c;
  }
}

// ---------------------------------------------------------------------------
// Firmware update over Wi-Fi (the brain is sealed: no USB once it is built)
// ---------------------------------------------------------------------------
static void controlTickIfDue();
#if HAVE_OTA
static bool otaFailed = false;
static void handleUpdateDone() {
  bool good = !otaFailed && !Update.hasError();
  server.sendHeader("Connection", "close");
  server.send(good ? 200 : 500, "application/json", good ? "{\"ok\":true}" : "{\"ok\":false,\"error\":\"update failed: old firmware kept\"}");
  if (good) { delay(300); ESP.restart(); }
}
static void handleUpdateUpload() {
  HTTPUpload &u = server.upload();
  if (u.status == UPLOAD_FILE_START) {
    otaFailed = false;
    for (int k = 0; k < MAX_TUBES; k++) pwmWrite(k, live[k].duty);   // pumps keep running during the upload
    if (actState) actStop("stopped for a firmware update");
    if (!Update.begin(UPDATE_SIZE_UNKNOWN, U_FLASH)) otaFailed = true;
  } else if (u.status == UPLOAD_FILE_WRITE) {
    if (!otaFailed && Update.write(u.buf, u.currentSize) != u.currentSize) otaFailed = true;
    wdtFeed();
    controlTickIfDue();
  } else if (u.status == UPLOAD_FILE_END) {
    if (!otaFailed && !Update.end(true)) otaFailed = true;      // checks the image before switching to it
  } else if (u.status == UPLOAD_FILE_ABORTED) {
    Update.abort(); otaFailed = true;
  }
}
#endif

static void handleAct() {
  String act = server.arg("action");
  if (act == "stop") { if (actState) actStop("stopped from the phone"); return ok(); }
  const char *why = act == "tighten" ? actStart(ACT_TIGHTEN) : act == "release" ? actStart(ACT_RELEASE) : "action";
  if (why) return bad(why);
  ok();
}

static void handleTrial() {
  int i = argTube();
  if (i < 0) return bad("tube");
  Trial &t = trial[i];
  String act = server.arg("action");
  if (act == "start") {
    t = Trial();
    t.active = true;
    setName(t.species, server.arg("species"));
    t.startMs = millis();
    t.startEpoch = nowEpoch();
  } else if (act == "stop") {
    if (!t.active) return bad("no trial running");
    String l;
    l += String(t.startEpoch); l += ',';
    l += String(i + 1); l += ',';
    l += t.species; l += ',';
    l += String((millis() - t.startMs) / 60000.0f, 1); l += ',';
    l += String(t.n ? (float)(t.sum / t.n) : 0, 2); l += ',';
    l += String(t.mn, 2); l += ',';
    l += String(t.mx, 2); l += ',';
    l += String((int)clampf(server.arg("rating").toInt(), 0, 5)); l += ',';
    l += cleanText(server.arg("notes"), 120);
    if (!appendLine("/trials.csv", l)) return bad("could not save: storage not available");
    t.active = false;
  } else if (act == "cancel") {
    t.active = false;
  } else return bad("action");
  ok();
}

static void handleTime() {
  uint32_t t = strtoul(server.arg("t").c_str(), nullptr, 10);
  if (t > 1700000000UL) { epochBase = t; epochAtMs = millis(); }
  ok();
}

static void controlTickIfDue();

// Send a stored file to the phone. The pumps keep being controlled between
// chunks, and a phone that stops listening gets dropped instead of waited for.
static bool streamFileBody(const char *path) {
  if (!fsOk || !LittleFS.exists(path)) return true;
  File f = LittleFS.open(path, FILE_READ);
  if (!f) return true;
  static char buf[1024];
  bool good = true;
  while (f.available()) {
    size_t n = f.readBytes(buf, sizeof(buf));
    if (!n) break;
    uint32_t t0 = millis();
    server.sendContent(buf, n);
    wdtFeed();
    controlTickIfDue();
    if (millis() - t0 > 2000 || !server.client().connected()) { good = false; break; }
  }
  f.close();
  return good;
}

static void handleLogCsv() {
  server.setContentLength(CONTENT_LENGTH_UNKNOWN);
  server.sendHeader("Content-Disposition", "attachment; filename=\"tuna_flow_log.csv\"");
  server.send(200, "text/csv", "");
  server.sendContent(logHeader() + "\r\n");
  if (streamFileBody("/log_old.csv") && streamFileBody("/log.csv")) server.sendContent("");
  else server.client().stop();
}

static void handleTrialsCsv() {
  server.setContentLength(CONTENT_LENGTH_UNKNOWN);
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "text/csv", "");
  server.sendContent(String(TRIAL_HEADER) + "\r\n");
  if (streamFileBody("/trials.csv")) server.sendContent("");
  else server.client().stop();
}

static void handleClear() {
  String what = server.arg("what");
  if (what == "log") { LittleFS.remove("/log.csv"); LittleFS.remove("/log_old.csv"); }
  else if (what == "trials") LittleFS.remove("/trials.csv");
  else return bad("what");
  ok();
}

static void handleIcon() {
  server.sendHeader("Cache-Control", "max-age=86400");
  server.send_P(200, "image/png", (const char *)TOUCH_ICON, sizeof(TOUCH_ICON));
}

static void handleRoot() {
  server.sendHeader("Cache-Control", "no-cache");
  server.send_P(200, "text/html", WEB_UI);
}

// ---------------------------------------------------------------------------
void setup() {
  // Outputs first, so the pump drivers and the servo see "off" from the first microseconds.
  pwmBegin();
  Serial.begin(115200);
  pinMode(PIN_ACT_ARM, OUTPUT);
  digitalWrite(PIN_ACT_ARM, LOW);               // servo unpowered
  ledcAttach(PIN_ACT_SERVO, 50, ACT_PWM_BITS);  // after the pumps, so it gets a timer of its own
  servoUs(0);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_LEAK, INPUT_PULLUP);
#if LOW_WATER_FLOATS
  pinMode(PIN_FLOAT_CUT, INPUT_PULLUP);
#endif
  bootReason = resetReason(crashBoot);
  for (int d = 0; d < MAX_DOCKS; d++) { pinMode(PIN_CELL[d], INPUT); analogSetPinAttenuation(PIN_CELL[d], ADC_11db); }

  loadSettings();
  crashCount = prefs.getUInt("crashes", 0);
  if (crashBoot) prefs.putUInt("crashes", ++crashCount);
  if (!settingsLoaded) crashBoot = false;          // nothing saved to come back to: check the rack as usual
  inaBegin();
  fsOk = LittleFS.begin(true);

  for (int i = 0; i < MAX_TUBES; i++) {
    pinMode(PIN_FLOW[i], INPUT);
    attachInterruptArg(digitalPinToInterrupt(PIN_FLOW[i]), onPulse, (void *)(intptr_t)i, FALLING);
  }

  WiFi.mode(WIFI_AP);
  snprintf(podName, sizeof(podName), "%s-%04X", WIFI_SSID, (unsigned)((ESP.getEfuseMac() >> 32) & 0xFFFF));
  WiFi.softAP(podName, WIFI_PASS);
  dns.start(53, "*", WiFi.softAPIP());          // any address opens the page

  server.on("/", HTTP_GET, handleRoot);
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/tube", HTTP_POST, handleTube);
  server.on("/api/preset", HTTP_POST, handlePreset);
  server.on("/api/cal", HTTP_POST, handleCal);
  server.on("/api/cfg", HTTP_POST, handleCfg);
  server.on("/api/trial", HTTP_POST, handleTrial);
  server.on("/api/act", HTTP_POST, handleAct);
  server.on("/api/rack", HTTP_GET, sendRack);
  server.on("/api/rack", HTTP_POST, handleRack);
  server.on("/api/time", HTTP_POST, handleTime);
  server.on("/api/bench", HTTP_GET, sendBench);
  server.on("/api/bench", HTTP_POST, handleBench);
  server.on("/bench", HTTP_GET, handleBenchPage);
#if HAVE_OTA
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
#endif
  server.on("/api/clear", HTTP_POST, handleClear);
  server.on("/log.csv", HTTP_GET, handleLogCsv);
  server.on("/trials.csv", HTTP_GET, handleTrialsCsv);
  server.on("/favicon.ico", HTTP_GET, []() { server.send(204, "text/plain", ""); });
  server.on("/apple-touch-icon.png", HTTP_GET, handleIcon);              // iPhone "Add to Home Screen"
  server.on("/apple-touch-icon-precomposed.png", HTTP_GET, handleIcon);
  server.onNotFound([]() {
    server.sendHeader("Location", String("http://") + WiFi.softAPIP().toString() + "/");
    server.send(302, "text/plain", "");
  });
  server.begin();

  Serial.printf("Bonita Bullets controller %s up (%s). Join Wi-Fi \"%s\" and open http://%s  (bench test: /bench, or type help)\n",
                FW_VERSION, bootReason, podName, WiFi.softAPIP().toString().c_str());
  lastTick = bootMs = millis();
  wdtBegin();
}

// Status lights, readable through the lid with no phone:
//   tube light    off = pump off, steady = running, fast flash = that tube has an alarm
//   battery light steady = fine, slow flash = low or current-limited,
//                 fast flash = pumps slowed or stopped, or water inside a battery cell
//   all flashing together = water in the control pod
static void updateLights() {
  uint32_t ms = millis();
  bool fast = (ms / 125) % 2 == 0;      // 4 flashes a second
  bool slow = (ms / 500) % 2 == 0;      // 1 flash a second
  uint8_t mask = 0;                     // bit set = light on
  for (int i = 0; i < NUM_TUBES; i++) {
    const TubeLive &l = live[i];
    bool alarm = l.alarmNoFlow || l.alarmCantReach || l.alarmLowFish || l.alarmMeterHigh;
    bool on = leakAlarm ? fast : alarm ? fast : l.duty > 0.01f;
    if (on) mask |= (1 << i);
  }
  for (int i = 0; i < NUM_TUBES; i++) if (prot[i].st != PROT_OK && !leakAlarm) { if (fast) mask |= (1 << i); else mask &= ~(1 << i); }
  bool b = leakAlarm ? fast : (batt.stage >= 2 || cellLeak || hiVoltAlarm) ? fast : (batt.stage == 1 || capScale < 0.99f) ? slow : true;
  if (b) mask |= (1 << 6);
  if (waterCut && !leakAlarm) mask = fast ? 0x7F : 0;   // low water: every light flashes fast together
  if (benchOn) mask = benchLights >= 0 ? (uint8_t)benchLights : 0;
#if LOW_WATER_FLOATS
  mask &= ~(1 << PCF_FLOAT_WARN_BIT);                   // P5 is the warning float input, not a light
#endif
  static uint8_t lastMask = 0xFF;
  static uint32_t lastSent = 0;
  if (mask != lastMask || ms - lastSent > 2000) {    // resend now and then in case the chip was reset
    lastMask = mask; lastSent = ms;
    Wire.beginTransmission(PCF8574_ADDR);
    uint8_t inputs = 0x80;                            // P7 stays high: it is the high-water input
#if LOW_WATER_FLOATS
    inputs |= (1 << PCF_FLOAT_WARN_BIT);              // and P5, the warning float
#endif
    Wire.write((uint8_t)(~mask | inputs));            // lights are active low
    Wire.endTransmission();
  }
}

static void controlTickIfDue() {
  probeService();
  actService();
  pcService();
  updateLights();
  uint32_t now = millis();
  if (now - lastTick >= TICK_MS) {
    float dt = (now - lastTick) / 1000.0f;
    lastTick = now;
    tick(dt);
  }
}

void loop() {
  wdtFeed();
  dns.processNextRequest();
  server.handleClient();
  serialService();
  controlTickIfDue();

  if (actState != ACT_IDLE) { delay(1); return; }   // no flash writes during a stroke: they would delay the current check
  uint32_t now = millis();
  if (now - lastLog >= (uint32_t)cfg.logSec * 1000UL) {
    lastLog = now;
    writeLogLine();
  }
  if (now - lastUsedSave >= 120000UL) {         // remember battery use across restarts
    lastUsedSave = now;
    prefs.putFloat("usedAh", batt.usedAh);
    markDirty();                                // also keeps what each tube has learned
  }
  saveSettingsIfDue();
  delay(2);
}
