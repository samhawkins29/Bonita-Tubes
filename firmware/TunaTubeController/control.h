// Pure control logic: no Arduino calls in here, so it can be unit tested on a PC.
#pragma once
#include <stdint.h>
#include <math.h>

// Fastest a pump's power may rise, as a share of full power per second. Set from
// PUMP_RAMP_SEC in config.h (6 s from stop to full): a gentle start keeps the
// pump from pulling air in at its intake and blowing bubbles into the tube.
#ifndef PUMP_SLEW_UP
#ifdef PUMP_RAMP_SEC
#define PUMP_SLEW_UP (1.0f / PUMP_RAMP_SEC)
#else
#define PUMP_SLEW_UP 0.5f
#endif
#endif

enum TubeMode : uint8_t { MODE_OFF = 0, MODE_POWER = 1, MODE_GPM = 2 };

struct TubeSettings {          // saved to flash
  uint8_t mode;                // TubeMode
  float   powerPct;            // used in MODE_POWER, 0..100
  float   targetGpm;           // used in MODE_GPM
  float   pulsesPerGal;        // flow sensor calibration
  float   pumpAmps;            // pump current at full power (for runtime estimate)
  float   minDutyPct;          // lowest power at which the pump still moves water
  float   gpmAtFull;           // learned: flow this tube gets at 100 % power
  float   learnedSec;          // how long it has been learning (0 = still just a guess)
  float   refFull;             // gpmAtFull when learning first finished (0 = not yet)
};

struct TubeLive {
  float    gpm = 0;            // filtered flow
  float    duty = 0;           // what the pump is getting now, 0..1
  float    loopDuty = 0;       // GPM-hold controller output, 0..1
  float    lastTarget = -1;    // to spot a changed target
  float    settleSec = 0;      // wait for the water to catch up after a jump
  float    goodDuty = 0;       // power at which the meter last showed the target flow (0 = none yet)
  bool     sawFlow = false;    // the meter has turned since this pump was switched on
  double   gallons = 0;        // total since boot
  float    noFlowSec = 0;
  float    cantReachSec = 0;
  float    steadySec = 0;
  float    gpmPrev = 0;        // reading at the previous tick
  float    lowFishSec = 0;
  float    highSec = 0, highOkSec = 0;
  bool     alarmNoFlow = false;     // pump on but the meter reads nothing
  bool     alarmCantReach = false;  // at the power limit and still under target
  bool     alarmLowFish = false;    // fish in the tube and flow under the safe minimum
  bool     alarmMeterHigh = false;  // meter reads far more than this pump can deliver
};

static inline float clampf(float v, float lo, float hi) {
  if (!(v == v)) return lo;                 // NaN never gets through
  return v < lo ? lo : (v > hi ? hi : v);
}

// Feed in the pulses counted this tick and the flow worked out from pulse timing.
static inline void tubeUpdateFlow(const TubeSettings &s, TubeLive &l, uint32_t pulses, float rawGpm) {
  float ppg = s.pulsesPerGal > 1 ? s.pulsesPerGal : 1;
  l.gallons += pulses / ppg;
  rawGpm = clampf(rawGpm, 0, 60);
  l.gpm += 0.4f * (rawGpm - l.gpm);
  if (rawGpm == 0 && l.gpm < 0.05f) l.gpm = 0;
}

// Work out the pump duty for this tick. Call every dtSec seconds (about 0.5 s).
// It also slowly learns s.gpmAtFull, the flow this tube gets at full power.
// Pod without flow meters: the pump runs at the power that should give the flow
// asked for, from the flow-at-full-power figure entered for that tube, and the
// reading shown is that estimate. Nothing is measured, so no meter alarms.
static inline void tubeUpdateNoMeter(const TubeSettings &s, TubeLive &l, float dtSec,
                                     bool fishIn, float fishMinGpm) {
  const float SLEW_UP = PUMP_SLEW_UP;
  dtSec = clampf(dtSec, 0.0f, 1.0f);
  float minDuty = clampf(s.minDutyPct / 100.0f, 0.0f, 0.9f);
  float full = clampf(s.gpmAtFull, 2.0f, 60.0f);
  float cmd = 0;
  if (s.mode == MODE_POWER) cmd = clampf(s.powerPct / 100.0f, 0, 1);
  else if (s.mode == MODE_GPM && s.targetGpm > 0.05f) cmd = clampf(s.targetGpm / full, 0, 1);
  if (cmd > 0 && cmd < minDuty) cmd = minDuty;
  if (cmd > l.duty) l.duty = fminf(cmd, l.duty + SLEW_UP * dtSec); else l.duty = cmd;
  l.loopDuty = l.duty;
  l.gpm = full * l.duty;                       // estimate
  l.gallons += l.gpm * dtSec / 60.0f;
  l.alarmNoFlow = l.alarmCantReach = l.alarmMeterHigh = false;
  l.noFlowSec = l.cantReachSec = l.highSec = 0;
  l.lastTarget = -1; l.goodDuty = 0; l.sawFlow = false;
  if (fishIn && l.gpm < fishMinGpm) l.lowFishSec += dtSec; else l.lowFishSec = 0;
  l.alarmLowFish = l.lowFishSec >= 10.0f;
}

static inline void tubeUpdateControl(TubeSettings &s, TubeLive &l, float dtSec, float noFlowGpm,
                                     bool fishIn = false, float fishMinGpm = 0) {
  const float SLEW_UP = PUMP_SLEW_UP;   // soft start
  dtSec = clampf(dtSec, 0.0f, 1.0f);
  noFlowGpm = clampf(noFlowGpm, 0.2f, 3.0f);
  float minDuty = clampf(s.minDutyPct / 100.0f, 0.0f, 0.9f);
  float full = clampf(s.gpmAtFull, 2.0f, 60.0f);
  bool  learned = s.learnedSec >= 20.0f && s.refFull > 0;
  const float KI = 0.20f / full;   // closes about a fifth of the flow error each second
  float cmd = 0;
  float limit = 1.0f;              // highest power the hold-GPM loop may use
  bool meterDead = l.gpm < noFlowGpm;      // nothing believable from the meter

  // A meter reading far more than this pump can deliver at its present power is
  // faulty (for example electrical noise counted as pulses). Only judged once the
  // tube has been learned.
  bool tooHigh = learned && l.gpm > 1.5f * full * fmaxf(l.duty, minDuty) + 1.0f;
  if (tooHigh) l.highSec += dtSec; else l.highSec = 0;
  if (l.highSec >= 5.0f) l.alarmMeterHigh = true;
  // Once flagged it stays flagged until the reading has been sensible for 10 s.
  bool sane = !learned || l.gpm <= 1.25f * full * fmaxf(l.duty, minDuty) + 0.5f;
  if (sane) l.highOkSec += dtSec; else l.highOkSec = 0;
  if (l.alarmMeterHigh && l.highOkSec >= 10.0f) l.alarmMeterHigh = false;

  if (s.mode == MODE_POWER) {
    cmd = clampf(s.powerPct / 100.0f, 0, 1);
    if (cmd > 0 && cmd < minDuty) cmd = minDuty;
    l.loopDuty = cmd;
    l.lastTarget = -1;
    l.goodDuty = 0;
    l.sawFlow = false;
  } else if (s.mode == MODE_GPM && s.targetGpm > 0.05f) {
    float guess = clampf(s.targetGpm / full, minDuty, 1.0f);   // power that should give the target
    // Once learned, never use more than 1.4 times the power that gave this flow
    // when the tube was learned. A meter that slowly fouls and under-reads then
    // cannot walk the pump up to full power; it stops at the limit and alarms.
    if (learned) limit = clampf(1.4f * s.targetGpm / clampf(s.refFull, 2.0f, 60.0f), minDuty, 1.0f);

    if (l.lastTarget != s.targetGpm) {
      // New target. Never jump the power up: only pull it down if it is clearly
      // too high, and otherwise let the loop walk it to the new target.
      float before = l.loopDuty;
      if (l.loopDuty < minDuty) l.loopDuty = learned ? clampf(0.7f * guess, minDuty, 1.0f) : minDuty;
      if (l.loopDuty > guess) l.loopDuty = guess;
      if (fabsf(l.loopDuty - before) > 0.05f) l.settleSec = 2.0f;
      l.lastTarget = s.targetGpm;
      l.goodDuty = 0;
    }
    if (l.settleSec > 0) {
      l.settleSec -= dtSec;                // let the flow and the reading settle first
    } else if (l.alarmMeterHigh) {
      l.loopDuty = guess;                  // meter cannot be trusted: run on what was learned
    } else if (meterDead) {
      if (l.sawFlow) {
        // The meter was turning and has stopped: most likely a fouled meter.
        // Do not chase it to full power: hold the power that gives the target.
        l.loopDuty = l.goodDuty > 0 ? l.goodDuty : guess;
      } else {
        // No flow seen since the pump was switched on (meter unplugged, jammed,
        // or the pump has not picked up yet). Go no further than a little past
        // the power that normally gives the target, and let the alarm call for help.
        float cap = clampf(guess + 0.10f, minDuty, 1.0f);
        if (l.loopDuty < cap) l.loopDuty = fminf(cap, l.loopDuty + 0.03f * dtSec);
      }
    } else {
      float err = s.targetGpm - l.gpm;
      float gain = err < -0.15f * s.targetGpm ? 3.0f * KI : KI;   // well over target: back off fast
      float step = clampf(gain * err * dtSec, -0.10f, 0.05f);
      l.loopDuty = clampf(l.loopDuty + step, minDuty, limit);
      l.sawFlow = true;
      if (fabsf(err) < 0.1f * s.targetGpm) l.goodDuty = l.loopDuty;
    }
    if (l.loopDuty > limit) l.loopDuty = limit;
    cmd = l.loopDuty;
  } else {
    l.loopDuty = 0;
    l.lastTarget = -1;
    l.goodDuty = 0;
    l.sawFlow = false;
  }

  float before = l.duty;
  if (cmd > l.duty) l.duty = fminf(cmd, l.duty + SLEW_UP * dtSec);
  else              l.duty = cmd;
  if (!(l.duty >= 0)) l.duty = 0;

  // Learn how much flow this tube gets per unit of power, once things are steady.
  // Fast at first; afterwards slow and kept within 30 % of the first result, so a
  // meter that drifts cannot drag it far.
  // "Steady" means neither the power nor the reading is moving, so a meter that is
  // in the middle of stopping or starting teaches it nothing.
  bool readingSteady = fabsf(l.gpm - l.gpmPrev) < 0.03f * l.gpm + 0.03f;
  l.gpmPrev = l.gpm;
  if (fabsf(l.duty - before) < 0.005f && l.duty >= 0.2f && !meterDead && !tooHigh && readingSteady) l.steadySec += dtSec;
  else l.steadySec = 0;
  if (l.steadySec >= 5.0f) {
    float seen = clampf(l.gpm / l.duty, 2.0f, 60.0f);
    if (!learned) {
      s.gpmAtFull += 0.10f * (seen - s.gpmAtFull);
      s.learnedSec += dtSec;
      if (s.learnedSec >= 20.0f) s.refFull = s.gpmAtFull;
    } else {
      s.gpmAtFull += 0.02f * (seen - s.gpmAtFull);
      s.gpmAtFull = clampf(s.gpmAtFull, 0.7f * s.refFull, 1.3f * s.refFull);
    }
  }

  // --- alarms ---
  bool running = l.duty > 0.01f;
  if (running && meterDead) l.noFlowSec += dtSec; else l.noFlowSec = 0;
  l.alarmNoFlow = l.noFlowSec >= 8.0f;

  bool maxed = s.mode == MODE_GPM && running && l.duty >= limit - 0.01f && !meterDead && l.gpm < s.targetGpm * 0.9f;
  if (maxed) l.cantReachSec += dtSec; else l.cantReachSec = 0;
  l.alarmCantReach = l.cantReachSec >= 15.0f;

  // Fish in the tube and less than the safe minimum on the meter, whatever the reason
  // (pump off, target set too low, blocked hose, dead meter).
  bool lowFish = fishIn && l.gpm < fishMinGpm;
  if (lowFish) l.lowFishSec += dtSec; else l.lowFishSec = 0;
  l.alarmLowFish = l.lowFishSec >= 10.0f;
}

// Rough battery current for one pump on PWM: 70 % of full-load power follows
// speed cubed and 30 % follows speed (same model as the pump and battery workup).
// Only used when no current sensor is fitted.
static inline float pumpAmpsAtDuty(float fullAmps, float duty) {
  duty = clampf(duty, 0, 1);
  return fullAmps * (0.3f * duty + 0.7f * duty * duty * duty);
}

struct BatteryModel {
  float volts = 0;       // filtered; 0 = no believable reading
  float amps = 0;        // filtered draw (measured or estimated)
  float usedAh = 0;      // since last "fully charged"
  float lowSec = 0, slowSec = 0, stopSec = 0;
  bool  alarmLow = false;
  // 0 fine, 1 low (warning only), 2 very low (pumps slowed), 3 empty (pumps stopped).
  // Stages 2 and 3 latch, because a tired battery bounces back as soon as the load
  // comes off. They clear by themselves only on the signature of a fresh cell going
  // in: the voltage steps up by 0.5 V or more from where it settled and then stays
  // above the release level for 30 s.
  uint8_t stage = 0;
  float stageSec = 0, settledMin = 99, releaseSec = 0;
  bool  freshCell = false;                         // set for one update when that happens

  // rawVolts <= 0 means "no voltage reading this time".
  void update(float rawVolts, float rawAmps, float dtSec, float lowVolts,
              float slowVolts = 0, float stopVolts = 0, float releaseVolts = 12.6f) {
    freshCell = false;
    dtSec = clampf(dtSec, 0.0f, 1.0f);
    if (rawVolts <= 0) volts = 0;
    else if (volts < 1) volts = rawVolts;
    else volts += 0.1f * (rawVolts - volts);
    rawAmps = clampf(rawAmps, -200, 200);
    amps += 0.2f * (rawAmps - amps);
    usedAh += rawAmps * dtSec / 3600.0f;
    if (usedAh < 0) usedAh = 0;                    // charging faster than using
    if (volts > 14.0f) usedAh = 0;                 // near the top of charge: call it full
    if (volts > 5 && volts < lowVolts) lowSec += dtSec; else lowSec = 0;
    alarmLow = lowSec >= 30.0f;
    if (volts > 5 && volts < slowVolts) slowSec += dtSec; else slowSec = 0;
    if (volts > 5 && volts < stopVolts) stopSec += dtSec; else stopSec = 0;
    uint8_t now = stopSec >= 30.0f ? 3 : slowSec >= 30.0f ? 2 : 0;
    if (now > stage) { stage = now; stageSec = 0; settledMin = 99; releaseSec = 0; }   // only ever gets worse by itself
    if (stage >= 2) {
      stageSec += dtSec;
      if (stageSec >= 20.0f) {                     // the bounce from shedding load is over by now
        if (volts < settledMin) settledMin = volts;
        if (volts >= settledMin + 0.5f && volts > releaseVolts) releaseSec += dtSec; else releaseSec = 0;
        if (releaseSec >= 30.0f) { stage = 0; freshCell = true; }
      }
      if (volts > 13.8f) stage = 0;                // on a charger
    }
    if (stage < 2) { stage = alarmLow ? 1 : 0; stageSec = 0; settledMin = 99; releaseSec = 0; }
  }
  float socPct(float capacityAh) const {
    if (capacityAh <= 0) return 0;
    return clampf(100.0f * (1.0f - usedAh / capacityAh), 0, 100);
  }
  float runtimeHours(float capacityAh) const {
    float left = capacityAh - usedAh;
    if (left < 0) left = 0;
    return amps > 0.05f ? left / amps : -1;       // -1 = nothing drawing
  }
};
