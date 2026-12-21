// End-to-end checks of the real firmware code running in the PC simulation.
//   node api_test.mjs /path/to/sim_binary
import { spawn } from "node:child_process";
import { mkdtempSync, existsSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const BIN = process.argv[2];
let port = 18080, proc = null, dir = null, base = "";
let pass = 0, fail = 0;
const ok = (c, msg, extra = "") => { if (c) { pass++; console.log("  ok   " + msg); } else { fail++; console.log("  FAIL " + msg + " " + extra); } };
const near = (v, want, tolPct, msg) => ok(Math.abs(v - want) <= Math.abs(want) * tolPct / 100, `${msg} (got ${(+v).toFixed(3)}, want ${want} ±${tolPct}%)`);
const sleep = ms => new Promise(r => setTimeout(r, ms));

// The rack probes its pump outputs for about 9.6 s after the 3 s power-up wait.
const PROBE_END = 3 + 6 * 1.6;
async function start(env = {}, fresh = true, probe = true) {
  if (proc) { proc.kill(); await sleep(100); }
  if (fresh) dir = mkdtempSync(join(tmpdir(), "tunasim-"));
  port++; base = `http://127.0.0.1:${port}`;
  proc = spawn(BIN, [String(port), dir], { env: { ...process.env, ...env }, stdio: "ignore" });
  for (let k = 0; k < 100; k++) {
    try { await fetch(base + "/sim?status=1"); if (probe) await run(PROBE_END + 0.4); return; } catch { await sleep(30); }
  }
  throw new Error("sim did not start");
}
const sim = async q => (await fetch(base + "/sim?" + q)).json();
async function run(sec) { await sim("run=" + sec); for (;;) { const s = await sim("status=1"); if (s.pending <= 0) return s; await sleep(5); } }
const state = async () => (await fetch(base + "/api/state")).json();
async function post(path, params) {
  const r = await fetch(base + path, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(params).toString() });
  return { status: r.status, body: await r.json().catch(() => null) };
}
const text = async path => (await fetch(base + path)).text();

async function main() {
  console.log("1. Boot");
  await start(); await run(4);
  let s = await state();
  ok(s.n === 4 && s.tubes.length === 4, "4 tubes reported");
  ok(s.tubes.every(t => t.mode === 0 && t.gpm === 0), "all tubes off at first boot (the probe's water has stopped)");
  ok(s.presets.length === 10 && s.presets.every(p => p.name === ""), "no stored presets to start with (the page has the species picker)");
  ok(s.batt.meas === true, "battery monitor detected");
  ok(/^TunaTubes-[0-9A-F]{4}$/.test(s.name), "pod has its own Wi-Fi name", s.name); ok(/^\d+\.\d+\.\d+$/.test(s.ver), "firmware version reported", s.ver);
  ok(s.meters === true && s.batt.docks === 2 && s.batt.cells === 2, "found: meters fitted, two docks with cells", JSON.stringify(s.batt));
  let w = await run(3);
  ok(w.duty.every(d => d === 0), "no PWM output while off");

  console.log("2. Hold GPM");
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 });
  w = await run(1); ok(w.duty[0] > 0 && w.duty[0] < 1023 * 0.6, "soft start: under 60% power after 1 s", "duty=" + w.duty[0]);
  w = await run(25); s = await state();
  near(s.tubes[0].gpm, 4, 3, "reading settles on 4 GPM");
  near(w.flow[0], 4, 3, "real water flow is 4 GPM");
  let peak = 0;
  await post("/api/tube", { i: 0, tgt: 5.5 });
  for (let k = 0; k < 40; k++) { w = await run(0.5); peak = Math.max(peak, w.flow[0]); }
  near(w.flow[0], 5.5, 3, "follows a new target of 5.5 GPM");
  ok(peak < 5.5 * 1.08, "overshoot under 8%", "peak=" + peak.toFixed(2));
  await post("/api/tube", { i: 0, tgt: 3 });
  w = await run(20); near(w.flow[0], 3, 4, "follows target down to 3 GPM");

  console.log("3. Fixed power");
  await post("/api/tube", { i: 1, mode: 1, pwr: 60 });
  w = await run(10); s = await state();
  near(w.duty[1] / 1023, 0.6, 1, "60% power gives 60% PWM");
  near(s.tubes[1].gpm, 8.0 * 0.6, 3, "reading matches the pump's flow at 60%");
  await post("/api/tube", { i: 1, pwr: 5 });
  w = await run(3); near(w.duty[1] / 1023, 0.2, 2, "power below the minimum is raised to the minimum (20%)");
  await post("/api/tube", { i: 1, mode: 0 });
  w = await run(1); ok(w.duty[1] === 0, "off stops the pump at once");

  console.log("4. Fouled meter while holding GPM");
  await post("/api/tube", { i: 0, tgt: 4 }); w = await run(40);
  const dutyBefore = w.duty[0], buzz0 = w.buzz;
  await sim("foul=0"); w = await run(20); s = await state();
  ok(s.tubes[0].aNo === true, "no-flow-reading alarm raised");
  ok(Math.abs(w.duty[0] - dutyBefore) / dutyBefore < 0.12, "pump holds its power, does not ramp to full", `before=${dutyBefore} after=${w.duty[0]}`);
  near(w.flow[0], 4, 12, "fish still gets about the target flow");
  ok(w.buzz > buzz0, "buzzer sounds");
  await post("/api/tube", { i: 0, tgt: 5 }); w = await run(20);
  near(w.flow[0], 5, 12, "a new target with the meter still fouled gives about that flow, from what the tube has learned");
  await post("/api/tube", { i: 0, tgt: 4 }); w = await run(20); near(w.flow[0], 4, 12, "and back to about 4 GPM");
  await post("/api/cfg", { mute: 600 }); const b1 = (await run(1)).buzz; const b2 = (await run(10)).buzz;
  ok(b2 === b1, "silence button stops the buzzer"); s = await state(); ok(s.mute > 580 && s.mute <= 600, "mute countdown reported");
  await post("/api/cfg", { mute: 0 });
  await sim("clear=1"); w = await run(15); s = await state();
  ok(s.tubes[0].aNo === false, "alarm clears when the meter turns again"); near(w.flow[0], 4, 4, "back on target");

  console.log("4b. Meter already dead when the pump is switched on");
  await post("/api/tube", { i: 3, mode: 0 }); await run(2); await sim("foul=3");
  await post("/api/tube", { i: 3, mode: 2, tgt: 4 }); w = await run(60); s = await state();
  ok(s.tubes[3].aNo === true, "alarm raised");
  ok(w.flow[3] > 3 && w.flow[3] < 4 * 1.6, "pump runs between 75% and 160% of target, never full blast", "flow=" + w.flow[3].toFixed(2));
  await sim("clear=1"); w = await run(25); near(w.flow[3], 4, 4, "recovers to target when the meter works");
  await post("/api/tube", { i: 3, mode: 0 });

  console.log("5. Blocked hose and unreachable target");
  await sim("block=0"); await run(15); s = await state(); ok(s.tubes[0].aNo === true, "blocked hose raises the no-flow alarm");
  await sim("clear=1"); await run(10);
  await post("/api/tube", { i: 2, mode: 2, tgt: 11.5 }); w = await run(40); s = await state();
  ok(w.duty[2] === 1023, "pump at full power"); ok(s.tubes[2].aMax === true && s.tubes[2].aNo === false, "below-target alarm raised");
  await post("/api/tube", { i: 2, mode: 0 });

  console.log("6. Trials");
  await post("/api/time", { t: 1797200000 });
  await post("/api/tube", { i: 0, tgt: 4 }); await run(20);
  await post("/api/trial", { i: 0, action: "start", species: 'Bait, "2 lb" <x>\\' });
  w = await run(600); s = await state();
  ok(s.tubes[0].trial && s.tubes[0].trial.sp === "Bait 2 lb x", "species name cleaned of commas, quotes and brackets", JSON.stringify(s.tubes[0].trial));
  ok(Math.abs(s.tubes[0].trial.sec - 600) <= 1, "timer reads 10:00");
  near(s.tubes[0].trial.avg, 4, 2, "running average");
  ok(s.tubes[0].aLow === false, "no low-flow alarm at 4 GPM");
  await post("/api/tube", { i: 0, tgt: 2 }); await run(25); s = await state();
  ok(s.tubes[0].aLow === true, "fish-in low-flow alarm at 2 GPM");
  await post("/api/tube", { i: 0, tgt: 4 }); await run(15); s = await state(); ok(s.tubes[0].aLow === false, "alarm clears at 4 GPM");
  let r = await post("/api/trial", { i: 0, action: "stop", rating: 4, notes: 'lively, "strong"' });
  ok(r.body.ok, "trial saved");
  let csv = (await text("/trials.csv")).trim().split("\r\n");
  ok(csv.length === 2 && csv[0].split(",").length === 9, "trials file has header and one row");
  const row = csv[1].split(",");
  ok(row.length === 9, "row has 9 columns even with commas typed in notes", csv[1]);
  ok(row[0] === "1797200020" && row[1] === "1" && row[2] === "Bait 2 lb x" && row[7] === "4", "row content", csv[1]);
  near(+row[3], 640 / 60, 2, "minutes recorded");
  r = await post("/api/trial", { i: 0, action: "stop", rating: 3 }); ok(r.status === 400, "stopping with no trial is refused");

  console.log("7. Bucket calibration");
  await post("/api/cal", { i: 0, ppg: 300 }); await run(20); s = await state();
  near(s.tubes[0].ppg, 300, 0.1, "deliberately wrong calibration stored");
  const g0 = (await sim("status=1")).gal[0];
  await post("/api/cal", { i: 0, action: "start" }); await run(75);
  const g1 = (await sim("status=1")).gal[0];
  r = await post("/api/cal", { i: 0, action: "stop", gal: (g1 - g0).toFixed(3) }); s = await state();
  ok(r.body.ok, "calibration accepted"); near(s.tubes[0].ppg, 227, 1.5, "bucket test recovers the true pulses per gallon");
  await run(30); s = await state(); w = await sim("status=1"); near(w.flow[0], 4, 3, "flow correct again after calibration");
  r = await post("/api/cal", { i: 3, action: "start" }); await run(5); r = await post("/api/cal", { i: 3, action: "stop", gal: 5 });
  ok(r.status === 400, "calibration with the pump off is refused");

  console.log("8. Battery (measured)");
  await post("/api/cfg", { full: 1, ah: 95 }); await post("/api/tube", { i: "all", mode: 1, pwr: 100 });
  w = await run(3600); s = await state();
  near(s.batt.v, 13.2, 1, "voltage"); near(s.batt.a, w.amps, 2, "current matches the shunt");
  near(w.amps, 12.15, 1, "simulated draw: four pumps at 3.0 A plus electronics");
  near(s.batt.soc, 100 * (1 - 12.15 / 95), 3, "charge after one hour");
  near(s.batt.hrs, (95 - 12.15) / 12.15, 3, "hours left");
  await sim("volts=11.6"); await run(120); s = await state(); ok(s.batt.alarm === true, "low battery alarm");
  await sim("volts=13.2"); await run(120); s = await state(); ok(s.batt.alarm === false, "low battery alarm clears");
  await sim("volts=14.3"); await run(60); s = await state(); ok(s.batt.soc === 100, "gauge resets to 100% on charge voltage"); await post("/api/cfg", { ah: 22 });
  await sim("volts=13.2");

  console.log("9. Presets, bad requests");
  r = await post("/api/preset", { idx: 5, name: "Goggle eye", gpm: 3.75 }); s = await state();
  ok(r.body.ok && s.presets[5].name === "Goggle eye" && s.presets[5].gpm === 3.75, "preset saved");
  ok((await post("/api/preset", { idx: 99, name: "x", gpm: 1 })).status === 400, "bad preset slot refused");
  ok((await post("/api/tube", { i: 9, mode: 1 })).status === 400, "bad tube number refused");
  ok((await post("/api/tube", { mode: 1 })).status === 400, "missing tube number refused");
  await post("/api/tube", { i: 0, mode: 7, tgt: 999 }); s = await state();
  ok(s.tubes[0].mode <= 2 && s.tubes[0].tgt <= 40, "out-of-range values are limited");
  const nf = await fetch(base + "/generate_204", { redirect: "manual" }); ok(nf.status === 302, "unknown address redirects to the page");
  const page = await text("/"); ok(page.startsWith("<!DOCTYPE html>") && page.trim().endsWith("</html>"), "page served whole", page.length + " bytes");
  const ic = await fetch(base + "/apple-touch-icon.png"); const icb = new Uint8Array(await ic.arrayBuffer());
  ok(ic.status === 200 && ic.headers.get("content-type") === "image/png" && icb.length > 1000 && icb[1] === 0x50 && icb[2] === 0x4e && icb[3] === 0x47, "iPhone home-screen icon served", ic.status + " " + icb.length);
  ok(page.includes('name="apple-mobile-web-app-capable" content="yes"') && page.includes('rel="apple-touch-icon"'), "page can be added to an iPhone home screen");

  console.log("10. Power cycle keeps settings and restarts pumps");
  await post("/api/tube", { i: "all", mode: 0 });
  await post("/api/tube", { i: 0, mode: 2, tgt: 4.25 }); await post("/api/tube", { i: 3, mode: 1, pwr: 45 });
  await run(10); const before = await state();
  await start({}, false);
  w = await run(30); s = await state();
  ok(s.tubes[0].mode === 2 && s.tubes[0].tgt === 4.25 && s.tubes[3].mode === 1 && s.tubes[3].pwr === 45, "modes and targets restored");
  near(w.flow[0], 4.25, 3, "tube 1 back on 4.25 GPM with no phone connected");
  near(w.duty[3] / 1023, 0.45, 1, "tube 4 back on 45% power");
  ok(s.presets[5].name === "Goggle eye", "presets restored"); near(s.tubes[0].ppg, before.tubes[0].ppg, 0.1, "calibration restored");
  ok(Math.abs(s.batt.soc - before.batt.soc) < 2, "battery gauge restored", `${before.batt.soc} -> ${s.batt.soc}`);

  console.log("11. Flow log");
  const log = (await text("/log.csv")).trim().split("\r\n");
  const cols = log[0].split(",").length;
  ok(cols === 5 + 4 * 4, "header has 21 columns"); ok(log.length > 300, "log has rows: " + (log.length - 1));
  ok(log.slice(1).every(l => l.split(",").length === cols), "every row has the same number of columns");
  const last = log[log.length - 1].split(","); near(+last[5], 4.25, 4, "last row shows tube 1 flow");
  await post("/api/cfg", { logsec: 2 }); await run(5 * 3600);
  ok(existsSync(join(dir, "log_old.csv")), "log rolled over to a second file");
  const sz = statSync(join(dir, "log.csv")).size + statSync(join(dir, "log_old.csv")).size;
  ok(sz < 950000, "stored log stays under 0.95 MB", sz + " bytes");
  const big = await text("/log.csv"); ok(Math.abs(big.length - sz - log[0].length - 2) < 5, "download contains both files");
  await post("/api/clear", { what: "log" }); ok(!existsSync(join(dir, "log.csv")) && !existsSync(join(dir, "log_old.csv")), "erase log works");

  console.log("12. No battery monitor fitted");
  await start({ SIM_INA: "0" });
  await post("/api/tube", { i: "all", mode: 1, pwr: 100 }); w = await run(60); s = await state();
  ok(s.batt.meas === false && s.batt.v === 0, "reported as not fitted, with no voltage reading");
  near(s.batt.a, 12.15, 2, "current estimated from pump power");
  w = await run(120); s = await state();
  ok(s.batt.stage === 0 && s.batt.alarm === false && w.duty[0] === 1023, "a missing reading is not mistaken for a flat battery");
  await sim("ina=1"); await run(8); s = await state(); ok(s.batt.meas === true, "the monitor is picked up when it appears, with no restart"); near(s.batt.v, 13.2, 1, "and reads voltage");

  console.log("13. Clock roll-over (microsecond counter wraps every 71 minutes, millisecond counter every 49 days)");
  await start({ SIM_START_US: String(4294967296n * 1000n - 30n * 1000000n) });   // 30 s before the 49-day wrap
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); await post("/api/trial", { i: 0, action: "start", species: "wrap" });
  await post("/api/cfg", { mute: 120 });
  let worst = 0;
  for (let k = 0; k < 120; k++) { w = await run(1); s = await state(); if (k > 25) worst = Math.max(worst, Math.abs(s.tubes[0].gpm - 4)); }
  ok(worst < 0.25, "flow reading steady through the wrap", "worst error " + worst.toFixed(3));
  ok(Math.abs(s.tubes[0].trial.sec - 120) <= 1, "fish timer correct through the wrap", String(s.tubes[0].trial.sec));
  ok(s.mute === 0 || s.mute < 5, "mute timer correct through the wrap", String(s.mute));
  ok((await text("/log.csv")).trim().split("\r\n").length >= 12, "logging continues after the wrap");
  for (let k = 0; k < 150; k++) { w = await run(60); }                            // 2.5 h: two microsecond wraps
  s = await state(); near(s.tubes[0].gpm, 4, 3, "still on target after 2.5 hours");

  console.log("14. Power-up: wait, then start one at a time");
  await start();
  await post("/api/tube", { i: "all", mode: 1, pwr: 80 }); await run(12);
  await start({}, false, false);
  w = await run(2.5); ok(w.duty.every(d => d === 0), "all pumps still off 2.5 s after power-up");
  w = await run(1.0); ok(w.duty[0] === 1023 && w.duty.slice(1).every(d => d === 0), "rack probe: output 1 alone at full power", JSON.stringify(w.duty));
  w = await run(8.5); ok(w.duty[5] === 1023 && w.duty.slice(0, 5).every(d => d === 0), "then each output alone in turn, output 6 last", JSON.stringify(w.duty));
  w = await run(1.3); ok(w.duty[0] > 0 && w.duty[0] < 1023 && w.duty[1] === 0 && w.duty[2] === 0 && w.duty[3] === 0, "after the probe tube 1 starts first, on its soft start", JSON.stringify(w.duty));
  w = await run(1.0); ok(w.duty[1] > 0 && w.duty[2] === 0, "tube 2 a second later", JSON.stringify(w.duty));
  w = await run(1.0); ok(w.duty[2] > 0 && w.duty[3] === 0, "then tube 3", JSON.stringify(w.duty));
  w = await run(8); ok(w.duty.slice(0, 4).every(d => Math.abs(d / 1023 - 0.8) < 0.01) && w.duty[4] === 0 && w.duty[5] === 0, "all four at their stored 80% with no phone, outputs 5 and 6 idle", JSON.stringify(w.duty));

  console.log("15. Status lights");
  await post("/api/tube", { i: 3, mode: 0 }); await run(2); await sim("ledreset=1"); w = await run(10); w = await sim("ledreset=1");
  ok(w.leds[0][0] === 1 && w.leds[0][1] === 0, "running tube: light steady on", JSON.stringify(w.leds));
  ok(w.leds[3][0] === 0, "tube that is off: light off"); ok(w.leds[6][0] === 1 && w.leds[6][1] === 0, "battery fine: light steady"); ok(w.leds[4][0] === 0 && w.leds[5][0] === 0, "lights 5 and 6 stay dark on a four tube rack");
  await sim("foul=0"); await run(12); await sim("ledreset=1"); w = await run(10); w = await sim("ledreset=1");
  ok(Math.abs(w.leds[0][1] - 4) < 0.3 && w.leds[1][1] === 0, "tube with an alarm flashes 4 times a second, others steady", JSON.stringify(w.leds));
  await sim("clear=1"); await run(10);

  console.log("16. Leak probe");
  await sim("leak=1"); await run(2); s = await state(); ok(s.leak === false, "a 2 s splash is ignored");
  const bz = (await run(3)).buzz; s = await state(); ok(s.leak === true, "wet for 3 s raises the leak alarm");
  await sim("ledreset=1"); w = await run(6); w = await sim("status=1");
  ok([0, 1, 2, 3, 6].every(k => Math.abs(w.leds[k][1] - 4) < 0.3), "the four tube lights and the battery light flash together", JSON.stringify(w.leds)); ok(w.buzz > bz, "buzzer sounds");
  ok(w.duty[0] > 0, "pumps keep running during a leak alarm");
  await sim("leak=0"); await run(5); s = await state(); ok(s.leak === true, "alarm stays latched after the probe dries");
  await post("/api/cfg", { leakreset: 1 }); await run(1); s = await state(); ok(s.leak === false, "cleared from the phone");

  console.log("17. Battery stages: warn, slow, stop");
  await post("/api/tube", { i: "all", mode: 2, tgt: 5 }); await post("/api/trial", { i: 0, action: "start", species: "x" }); await run(40);
  await sim("volts=11.9"); await run(60); s = await state(); w = await sim("ledreset=1");
  ok(s.batt.stage === 1 && s.batt.alarm, "below 12.0 V: warning only"); near(w.flow[0], 5, 4, "flow unchanged at the warning stage");
  await run(6); w = await sim("ledreset=1"); ok(Math.abs(w.leds[6][1] - 1) < 0.2, "battery light flashes slowly", JSON.stringify(w.leds[6]));
  await sim("volts=11.5"); await run(20); s = await state(); ok(s.batt.stage === 1, "20 s below the slow level is not yet enough");
  await run(40); s = await state(); w = await sim("ledreset=1");
  ok(s.batt.stage === 2, "below 11.6 V for 30 s: slow stage"); near(w.flow[0], 3, 5, "every pump slowed to the 3 GPM fish minimum"); near(w.flow[2], 3, 5, "tube 3 too");
  ok(s.tubes[0].tgt === 5, "the stored target is not changed");
  await sim("volts=12.4"); await run(60); s = await state(); ok(s.batt.stage === 2, "voltage bouncing back to 12.4 V does not undo the slow stage");
  await sim("volts=10.9"); await run(45); s = await state(); w = await sim("ledreset=1");
  ok(s.batt.stage === 3 && w.duty.every(d => d === 0), "below 11.0 V for 30 s: all pumps stopped");
  await run(6); w = await sim("ledreset=1"); ok(Math.abs(w.leds[6][1] - 4) < 0.3, "battery light flashes fast", JSON.stringify(w.leds[6]));
  await sim("volts=12.9"); await run(300); w = await sim("status=1"); s = await state();
  ok(w.duty.every(d => d === 0) && s.batt.stage === 3, "stays stopped when the unloaded battery bounces straight back to 12.9 V");
  await sim("volts=13.0"); await run(120); s = await state(); ok(s.batt.stage === 3, "and when it creeps up another 0.1 V");
  await sim("volts=12.5"); await run(60); await sim("volts=13.1"); await run(20); s = await state(); ok(s.batt.stage === 3, "a fresh cell is not believed for the first 20 s");
  w = await run(20); s = await state();
  ok(s.batt.stage === 0, "a fresh cell (step up of 0.6 V, held above 12.6 V for 30 s) restarts the pumps with no phone");
  near(s.batt.soc, 50, 3, "gauge set to half: one cell full, one flat");
  w = await run(30); near(w.flow[0], 5, 4, "pumps back on their stored 5 GPM");
  await post("/api/trial", { i: 0, action: "cancel" });
  await sim("volts=10.9"); await run(45); await post("/api/cfg", { battreset: 1 }); w = await run(20); ok(w.duty[0] > 0, "Restart pumps button overrides the stop");
  await sim("volts=13.2"); await run(30);

  console.log("18. Bad input and meter faults (from the code review)");
  await post("/api/cfg", { noflow: "" }); s = await state(); ok(s.noflow === 0.5, "an empty field does not change a setting");
  await post("/api/cfg", { noflow: 0 }); s = await state(); ok(s.noflow === 0.2, "no-flow threshold cannot be set to zero");
  await post("/api/cfg", { noflow: 0.5 });
  await post("/api/tube", { i: 1, mode: 1, pwr: "nan" }); await post("/api/tube", { i: 1, tgt: "inf" }); await run(3); s = await state(); w = await sim("status=1");
  ok(s.tubes[1].pwr === 80 && s.tubes[1].tgt === 5, "nan and inf are ignored", JSON.stringify([s.tubes[1].pwr, s.tubes[1].tgt]));
  r = await post("/api/preset", { idx: 8, name: "No flow given", gpm: "" }); ok(r.status === 400, "a preset with a name but no flow is refused");
  await post("/api/tube", { i: "all", mode: 0 }); await run(3);
  await post("/api/trial", { i: 2, action: "start", species: "forgot the pump" }); await run(14); s = await state();
  ok(s.tubes[2].aLow === true, "fish in a tube whose pump is off raises the low-flow alarm");
  await post("/api/trial", { i: 2, action: "cancel" });
  // meter dead from switch-on, high target: must not reach full power
  await sim("foul=1"); await post("/api/tube", { i: 1, mode: 2, tgt: 6 }); w = await run(90);
  ok(w.duty[1] / 1023 < 0.9, "meter dead from switch-on at a 6 GPM target: power stays under 90%", (w.duty[1] / 1023).toFixed(2));
  await sim("clear=1"); await post("/api/tube", { i: 1, mode: 0 }); await run(3);
  // slowly fouling meter that under-reads more and more
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); await run(90); const d0 = (await sim("status=1")).duty[0]; s = await state();
  for (let g = 0.95; g >= 0.3; g -= 0.05) { await sim("tube=0&gain=" + g.toFixed(2)); await run(60); }
  w = await sim("status=1"); s = await state();
  ok(w.duty[0] <= d0 * 1.45 && w.duty[0] < 1023 * 0.8, "a meter that slowly under-reads cannot walk the pump past 1.4 times its normal power", `normal=${d0} now=${w.duty[0]}`);
  ok(w.flow[0] < 4 * 1.45, "so the fish never gets more than about 1.4 times the target", w.flow[0].toFixed(2));
  ok(s.tubes[0].aMax === true, "and the below-target alarm is raised");
  await sim("clear=1"); await run(60);
  // noisy meter reading far too high
  await sim("tube=0&gain=3"); w = await run(40); s = await state();
  ok(s.tubes[0].aHi === true, "a meter reading three times too high is flagged as a meter fault");
  near(w.flow[0], 4, 15, "and the pump runs on learned power, close to target");
  await sim("clear=1"); await run(30); s = await state(); ok(s.tubes[0].aHi === false, "fault clears when the meter reads sensibly");
  // small target changes do not dip the flow
  await run(30); let lowest = 99; await post("/api/tube", { i: 0, tgt: 4.25 });
  for (let k = 0; k < 30; k++) { w = await run(0.5); lowest = Math.min(lowest, w.flow[0]); }
  ok(lowest > 3.9, "nudging the target up by 0.25 GPM never dips the flow", "lowest=" + lowest.toFixed(2)); near(w.flow[0], 4.25, 3, "and lands on 4.25");

  console.log("19. Five and six tube racks");
  await start({ SIM_PUMPS: "6" });
  await run(5); s = await state(); ok(s.batt.cells === 2, "two docked cells counted");
  r = await post("/api/cfg", { tubes: 6, docks: 3, ah: 33 }); s = await state();
  ok(r.body.ok && s.n === 6 && s.tubes.length === 6 && s.batt.docks === 3, "rack set to six tubes and three docks");
  ok(s.tubes[4].mode === 0 && s.tubes[5].mode === 0, "the added tubes start switched off");
  await post("/api/tube", { i: "all", mode: 2, tgt: 4 }); w = await run(45); s = await state();
  ok(w.flow.every(f => Math.abs(f - 4) < 0.12), "all six tubes hold 4 GPM", JSON.stringify(w.flow));
  ok(s.tubes.every(t => Math.abs(t.gpm - 4) < 0.12), "all six readings show 4 GPM");
  await sim("ledreset=1"); await run(6); w = await sim("ledreset=1");
  ok([0, 1, 2, 3, 4, 6].every(k => w.leds[k][0] === 1) && w.leds[5][0] === 0, "five tube lights and the battery light on; P5 is the low-water warning float, so no light 6", JSON.stringify(w.leds));
  ok((await post("/api/tube", { i: 5, tgt: 4 })).status === 200 && (await post("/api/tube", { i: 6, tgt: 4 })).status === 400, "tube 6 accepted, tube 7 refused");
  let hdr = (await text("/log.csv")).split("\r\n")[0].split(",").length; ok(hdr === 5 + 4 * 6, "log has columns for six tubes", String(hdr));
  // power cycle: six pumps start one at a time
  await run(5); await start({ SIM_PUMPS: "6" }, false, false);
  w = await run(PROBE_END + 4.7); ok(w.duty[4] > 0 && w.duty[5] === 0, "after power-up and the probe, tube 5 is running and tube 6 is still waiting", JSON.stringify(w.duty));
  w = await run(30); s = await state(); ok(s.n === 6 && w.flow.every(f => Math.abs(f - 4) < 0.25), "six tubes back on their flow after a power cycle", JSON.stringify(w.flow));
  // current limit by number of cells docked (fuse limit raised out of the way for this part)
  await post("/api/cfg", { maxamps: 40 });
  await post("/api/tube", { i: "all", mode: 1, pwr: 100 }); w = await run(30); s = await state();
  near(w.amps, 18.15, 1, "six pumps at full draw 18 A"); ok(s.batt.cap === false && s.batt.cells === 2, "two cells (32 A allowed): no limit");
  await sim("cells=1"); let worstA = 0; await run(10);
  for (let k = 0; k < 50; k++) { w = await run(1); worstA = Math.max(worstA, w.amps); } s = await state();
  ok(s.batt.cells === 1 && s.batt.cap === true, "one cell left: limit active", JSON.stringify(s.batt));
  ok(worstA <= 16.4 && w.amps > 14, "current held between 14 and 16 A", `worst=${worstA.toFixed(2)} now=${w.amps.toFixed(2)}`);
  ok(s.tubes[0].pwr === 100, "the stored setting is not changed");
  await sim("ledreset=1"); await run(6); w = await sim("ledreset=1"); ok(Math.abs(w.leds[6][1] - 1) < 0.2, "battery light flashes slowly while limited", JSON.stringify(w.leds[6]));
  const bzc = w.buzz; w = await run(5); ok(w.buzz === bzc, "no buzzer for the current limit alone");
  await sim("cells=2"); w = await run(25); s = await state(); ok(w.duty.every(d => d === 1023) && s.batt.cap === false, "second cell back in: full power again", JSON.stringify(w.duty));
  await sim("cells=0"); w = await run(20); s = await state(); ok(s.batt.cells === 0 && s.batt.cap === false && w.duty[0] === 1023, "cell sensing not wired: no limit is applied");
  // limit while holding GPM
  await sim("cells=1"); await post("/api/cfg", { cellamps: 6 }); await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); worstA = 0; await run(60);
  for (let k = 0; k < 40; k++) { w = await run(1); worstA = Math.max(worstA, w.amps); } s = await state();
  ok(worstA <= 6.3 && w.amps > 5, "holding GPM: current held between 5 and 6 A", `worst=${worstA.toFixed(2)} now=${w.amps.toFixed(2)}`);
  ok(Math.max(...w.flow) - Math.min(...w.flow) < 0.3 && w.flow[0] < 5.5 && w.flow[0] > 3.5, "every tube gives up the same share of flow", JSON.stringify(w.flow));
  ok(s.tubes.every(t => !t.aMax && !t.aNo && !t.aHi), "no false tube alarms while limited");
  await post("/api/cfg", { cellamps: 16 }); await sim("cells=3"); w = await run(40); ok(w.flow.every(f => Math.abs(f - 6) < 0.2), "back to 6 GPM when the limit lifts", JSON.stringify(w.flow));
  // fresh cell on a three dock rack
  await sim("volts=10.9"); await run(45); s = await state(); ok(s.batt.stage === 3, "stopped on an empty battery");
  await sim("volts=12.5"); await run(60); await sim("volts=13.1"); await run(55); s = await state();
  ok(s.batt.stage === 0, "restarts on a fresh cell"); near(s.batt.soc, 33.3, 5, "gauge set to a third: one cell of three is full");
  await sim("volts=13.2");
  // back down to five and four tubes
  await post("/api/trial", { i: 5, action: "start", species: "x" });
  await post("/api/cfg", { tubes: 5 }); w = await run(3); s = await state();
  ok(s.n === 5 && w.duty[5] === 0 && w.duty[4] > 0, "five tubes: output 6 stops, tube 5 keeps running", JSON.stringify(w.duty));
  await post("/api/cfg", { tubes: 6 }); await run(2); s = await state(); ok(s.tubes[5].mode === 0 && !s.tubes[5].trial, "a tube added back starts off, with no leftover fish timer");
  await post("/api/cfg", { tubes: 5 }); await run(5); await start({ SIM_PUMPS: "6" }, false); await run(15); s = await state(); ok(s.n === 5 && s.batt.docks === 3, "tube count and docks kept through a power cycle");
  await post("/api/cfg", { tubes: 99 }); s = await state(); ok(s.n === 6, "tube count limited to six");
  await post("/api/cfg", { tubes: 0 }); s = await state(); ok(s.n === 1, "and to at least one");

  console.log("19b. Water inside a battery cell");
  await start(); await run(5); s = await state(); ok(s.batt.cells === 2 && s.batt.cleak === 0, "two dry cells, no cell alarm");
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); await run(20);
  await sim("dock=1&cellmv=900"); await run(1.2); s = await state(); ok(s.batt.cleak === 0, "a one second dip on the cell line is ignored");
  let bzL = (await run(3)).buzz; s = await state();
  ok(s.batt.cleak === 2, "the leak level on dock 2 for 2 s raises that cell's alarm", String(s.batt.cleak)); ok(s.batt.cells === 2, "the leaking cell still counts as connected");
  await sim("ledreset=1"); w = await run(6); w = await sim("ledreset=1");
  ok(Math.abs(w.leds[6][1] - 4) < 0.3 && w.leds[0][1] === 0, "battery light flashes fast, tube lights carry on", JSON.stringify(w.leds)); ok(w.buzz > bzL, "buzzer sounds"); near(w.flow[0], 4, 3, "pumps keep running");
  await post("/api/cfg", { leakreset: 1 }); s = await state(); ok(s.batt.cleak === 0, "cleared from the phone"); await run(4); s = await state(); ok(s.batt.cleak === 2, "and it comes back while the cell is still wet");
  await sim("dock=1&cellmv=2720"); await run(10); s = await state(); ok(s.batt.cleak === 2, "the alarm stays latched if the line recovers by itself");
  await sim("dock=1&cellmv=0"); await run(3); s = await state(); ok(s.batt.cleak === 0 && s.batt.cells === 1, "pulling the cell clears its alarm", JSON.stringify(s.batt));
  await sim("dock=1&cellmv=2720"); await run(3); s = await state(); ok(s.batt.cleak === 0 && s.batt.cells === 2, "a dry cell goes back in with no alarm");
  for (const [mv, cells, leak, what] of [[2130, 2, 0, "a dry cell at 10.0 V (2.13 V on the line) reads as in"], [3100, 2, 0, "a dry cell at 14.6 V (3.10 V) reads as in"], [1280, 2, 1, "the top of the leak band (1.28 V) reads as a leak"], [680, 2, 1, "the bottom of the leak band (0.68 V) reads as a leak"], [150, 1, 0, "0.15 V reads as an empty dock"]]) {
    await sim("dock=0&cellmv=0"); await run(3); await sim("dock=0&cellmv=" + mv); await run(3); s = await state();
    ok(s.batt.cells === cells && s.batt.cleak === leak, what, JSON.stringify([s.batt.cells, s.batt.cleak]));
  }
  await sim("dock=0&cellmv=900"); await run(4); await run(3); await start({}, false); await sim("dock=0&cellmv=900"); await run(4); s = await state();
  ok(s.batt.cleak === 1, "a cell that is already wet at power-up is caught");
  await post("/api/cfg", { docks: 3 }); await sim("dock=2&cellmv=950"); await run(4); s = await state(); ok(s.batt.cleak === 5 && s.batt.cells === 3, "dock 3 is read too", JSON.stringify(s.batt));
  await post("/api/cfg", { docks: 2 }); await run(2); s = await state(); ok(s.batt.cleak === 1, "a dock that is no longer fitted drops its alarm");

  console.log("20. Rack built without flow meters");
  await start();
  await post("/api/cfg", { full: 1 }); await run(600);
  r = await post("/api/cfg", { meters: 0 }); s = await state(); ok(r.body.ok && s.meters === false, "meters switched off in Setup");
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); w = await run(1); ok(w.duty[0] > 0 && w.duty[0] < 1023 * 0.6, "soft start kept");
  w = await run(15); s = await state();
  near(w.duty[0] / 1023, 4 / 8.3, 1, "hold 4 GPM sets power from the pump's flow at full power"); near(s.tubes[0].gpm, 4, 1, "reading is the estimate"); near(w.flow[0], 4, 2, "real flow matches when the full-power figure is right");
  await sim("foul=0"); await run(30); s = await state(); ok(!s.tubes[0].aNo && !s.tubes[0].aMax && !s.tubes[0].aHi, "a dead meter input raises no alarms");
  await sim("clear=1");
  // tube 2's pump really gives 8.0 GPM at full, not the default 8.3: timed bucket test
  await post("/api/tube", { i: 1, mode: 2, tgt: 4 }); w = await run(15); near(w.flow[1], 4 * 8.0 / 8.3, 2, "before the bucket test tube 2 is 4% under");
  r = await post("/api/cal", { i: 2, action: "start" }); ok(r.status === 400, "timed bucket test with the pump off is refused");
  await post("/api/tube", { i: 1, mode: 1, pwr: 60 }); await run(10);
  const gA = (await sim("status=1")).gal[1]; await post("/api/cal", { i: 1, action: "start" }); await run(60); s = await state();
  ok(s.tubes[1].cal && Math.abs(s.tubes[1].calp - 60) <= 1, "test shows seconds timed", String(s.tubes[1].calp));
  const gB = (await sim("status=1")).gal[1];
  r = await post("/api/cal", { i: 1, action: "stop", gal: (gB - gA).toFixed(3) }); s = await state();
  ok(r.body.ok, "timed bucket accepted"); near(s.tubes[1].full, 8.0, 2, "it finds the pump's real 8.0 GPM at full power");
  await post("/api/tube", { i: 1, mode: 2, tgt: 4 }); w = await run(15); near(w.flow[1], 4, 2, "after the test tube 2 really gives 4 GPM");
  await run(3600); const socB = (await state()).batt.soc;
  await post("/api/cfg", { i: 2, gfull: 9.0 }); s = await state(); ok(s.tubes[2].full === 9, "flow at full power can be typed in"); ok(s.batt.soc === socB && socB < 100, "typing it does not reset the battery gauge", `${socB} -> ${s.batt.soc}`);
  await post("/api/tube", { i: 2, mode: 2, tgt: 4.5 }); w = await run(15); near(w.flow[2], 4.5, 2, "tube 3 on its typed figure");
  await post("/api/tube", { i: 2, tgt: 12 }); w = await run(15); s = await state(); ok(w.duty[2] === 1023 && s.tubes[2].gpm === 9, "a target above the pump's best gives full power and shows 9 GPM");
  await post("/api/trial", { i: 0, action: "start", species: "x" }); await post("/api/tube", { i: 0, tgt: 2 }); await run(14); s = await state();
  ok(s.tubes[0].aLow === true, "fish-in low-flow alarm still works on the estimate");
  await post("/api/tube", { i: 0, tgt: 4 }); await run(3); s = await state(); ok(s.tubes[0].aLow === false, "and clears");
  await post("/api/tube", { i: 3, mode: 1, pwr: 50 }); w = await run(10); s = await state(); near(w.duty[3] / 1023, 0.5, 1, "fixed power unchanged"); near(s.tubes[3].gpm, 4.15, 1, "with an estimated reading");
  await run(5); await start({}, false); w = await run(20); s = await state();
  ok(s.meters === false && s.tubes[1].full > 7.8 && s.tubes[1].full < 8.2, "no-meter setting and bucket result kept through a power cycle"); near(w.flow[1], 4, 2, "tube 2 back on 4 GPM");
  await post("/api/cfg", { meters: 1 }); w = await run(40); s = await state(); ok(s.meters === true, "meters switched back on"); near(w.flow[0], 4, 3, "and the loop holds 4 GPM from the meter again");

  console.log("21. Auto-tighten servo drive (optional)");
  await start(); await run(5);
  const rest = async () => { for (;;) { const q = await state(); if (!q.act.rest) return; await run(q.act.rest + 1); } };
  s = await state(); ok(s.act.fit === false && s.act.st === 0, "drive is off by default");
  r = await post("/api/act", { action: "tighten" }); w = await run(1); ok(r.status === 400 && w.act.arm === 0 && w.act.armed === 0 && w.act.us === 0, "tighten refused when no drive is set up: servo never powered, no pulses");
  await sim("actina=1"); await post("/api/cfg", { act: 1 }); s = await state(); ok(s.act.fit === true && s.act.stopA === 1.2 && s.act.maxS === 90 && s.act.spd === 100 && s.act.rev === false, "switched on in Setup with defaults 1.2 A, 90 s, full speed", JSON.stringify(s.act));
  await post("/api/tube", { i: "all", mode: 2, tgt: 4 }); await run(30);
  r = await post("/api/act", { action: "tighten" }); ok(r.body.ok, "tighten starts");
  w = await run(0.03); ok(w.act.arm === 0 && Math.abs(w.act.us - 1500) <= 2, "stop pulses go out before the servo gets power", JSON.stringify(w.act));
  w = await run(0.1); ok(w.act.arm === 1 && Math.abs(w.act.us - 1500) <= 2, "then power, still held at stop while the servo wakes", JSON.stringify(w.act));
  w = await run(0.4); ok(w.act.arm === 1 && w.act.us === 2100, "then full speed in the tighten direction (2100 us)", JSON.stringify(w.act));
  r = await post("/api/act", { action: "release" }); ok(r.status === 400, "a second command while moving is refused");
  w = await run(5); s = await state(); ok(s.act.st === 1 && Math.abs(s.act.a - 0.2) < 0.03 && s.act.pause === false, "running free at 0.2 A", JSON.stringify(s.act));
  near(w.flow[0], 4, 3, "pumps keep running");
  w = await run(24); s = await state();
  ok(s.act.st === 0 && s.act.last === "tight", "stops by itself when the feet seat", JSON.stringify(s.act)); ok(w.act.arm === 0, "servo power off afterwards");
  ok(w.act.pos > 0.6 && w.act.pos < 0.625, "stopped within a twentieth of a second of reaching the set current", "pos=" + w.act.pos); ok(s.act.peak >= 1.2 && s.act.peak < 1.3, "peak current just over the 1.2 A setting", String(s.act.peak));
  ok(w.act.stall === 0, "the servo never reached stall", String(w.act.stall)); ok(w.act.viol === 0, "power only ever arrived with the signal at stop");
  w = await sim("status=1"); ok(w.act.us === 0, "pulses stop shortly after");
  s = await state(); ok(s.act.rest > 95 && s.act.rest <= 116, "rest time is four times the 28 s stroke", String(s.act.rest));
  r = await post("/api/act", { action: "release" }); ok(r.status === 400 && /resting/.test(r.body.error), "release refused while the servo rests", r.body && r.body.error);
  await rest(); r = await post("/api/act", { action: "release" }); ok(r.body.ok, "release starts after the rest");
  w = await run(0.7); s = await state(); ok(w.act.us === 900 && s.act.st === 2, "full speed the other way (900 us), break-away surge of 1.6 A did not stop it", JSON.stringify(w.act));
  w = await run(30); s = await state(); ok(s.act.st === 0 && s.act.last === "released" && w.act.pos <= 0.001 && w.act.arm === 0, "runs back to its end stop and stops on the current rise", JSON.stringify([s.act, w.act]));
  ok(w.act.stall < 0.1, "held against the end stop for under 0.1 s", String(w.act.stall));
  await rest(); await post("/api/act", { action: "release" }); w = await run(3); s = await state();
  ok(s.act.st === 0 && /did not move/.test(s.act.last) && w.act.arm === 0, "release when already released: stops and says it did not move", s.act.last); ok(w.act.stall < 1.2, "worst stall in that case is about 1 s, well under the 5 s the maker warns of", String(w.act.stall));
  // time-out
  await rest(); await post("/api/cfg", { actsec: 5 }); await post("/api/act", { action: "tighten" }); w = await run(5.8); s = await state();
  ok(s.act.st === 0 && s.act.last === "timed out" && w.act.arm === 0, "time-out stops the stroke", s.act.last); await post("/api/cfg", { actsec: 90 });
  // stop button
  await rest(); await post("/api/act", { action: "tighten" }); await run(2); await post("/api/act", { action: "stop" }); w = await run(0.05); s = await state();
  ok(s.act.st === 0 && s.act.last === "stopped from the phone" && w.act.arm === 0 && Math.abs(w.act.us - 1500) <= 2, "Stop button cuts power at once");
  // stuck on release
  await rest(); await sim("actjam=1"); await post("/api/act", { action: "release" }); w = await run(2); s = await state();
  ok(s.act.st === 0 && /did not move/.test(s.act.last) && w.act.arm === 0 && w.act.stall < 1.2, "a stuck screw on release is given up after about 1 s", s.act.last + " stall=" + w.act.stall); await sim("actjam=0");
  // sensor missing, sensor lost, no servo current
  await rest(); await sim("actina=0"); r = await post("/api/act", { action: "tighten" }); w = await run(0.5);
  ok(r.status === 400 && /sensor/.test(r.body.error) && w.act.arm === 0, "refuses to run without its current sensor", r.body && r.body.error); await sim("actina=1");
  await post("/api/act", { action: "tighten" }); await run(1); await sim("actina=0"); w = await run(0.2); s = await state();
  ok(s.act.st === 0 && s.act.last === "current sensor lost" && w.act.arm === 0, "stops within 0.2 s if the sensor drops out mid-stroke", s.act.last); await sim("actina=1");
  await rest(); await sim("actfuse=0"); await post("/api/act", { action: "tighten" }); w = await run(1.2); s = await state();
  ok(s.act.st === 0 && /no servo current/.test(s.act.last) && w.act.arm === 0, "a servo that draws nothing (blown fuse, unplugged) is reported", s.act.last); await sim("actfuse=1");
  // direction and speed settings
  await rest(); await post("/api/cfg", { actrev: 1, actspd: 50 }); await post("/api/act", { action: "tighten" }); w = await run(0.6);
  ok(w.act.us === 1200, "reversed at half speed: tighten sends 1200 us", String(w.act.us)); await post("/api/act", { action: "stop" }); await post("/api/cfg", { actrev: 0, actspd: 100 });
  await post("/api/cfg", { actspd: 5 }); s = await state(); ok(s.act.spd === 30, "speed limited to 30% at the low end");  await post("/api/cfg", { actspd: 100 });
  // already tight: tightening again stops almost at once
  await rest(); w = await sim("status=1"); ok(w.act.viol === 0 && w.act.stall < 1.2, "so far: power never arrived off-stop, and no stall lasted over 1.2 s", JSON.stringify(w.act));
  await sim("stallreset=1"); await sim("actpos=0.62"); await post("/api/act", { action: "tighten" }); w = await run(1.5); s = await state();
  ok(s.act.st === 0 && s.act.last === "tight" && w.act.stall < 0.5, "tightening when already tight stops within half a second", s.act.last + " stall=" + w.act.stall);
  // pumps make room when the cells cannot carry both
  await rest(); await post("/api/act", { action: "release" }); await run(32); await rest();
  await post("/api/tube", { i: "all", mode: 1, pwr: 100 }); await post("/api/cfg", { cellamps: 14 }); await sim("cells=1"); await run(20);
  await post("/api/act", { action: "tighten" }); let worstBus = 0; for (let k = 0; k < 12; k++) { w = await run(0.5); worstBus = Math.max(worstBus, w.amps); if (k === 6) s = await state(); }
  ok(s.act.pause === true && s.tubes[0].duty === 0, "one cell near its limit: pumps pause for the stroke", JSON.stringify([s.act.pause, s.tubes[0].duty]));
  ok(worstBus < 14.3, "battery current stays under the cell limit", worstBus.toFixed(2));
  w = await run(32); s = await state(); ok(s.act.st === 0 && s.act.last === "tight" && w.duty[0] === 1023 && s.tubes[0].pwr === 100, "pumps come back on their settings after the stroke", JSON.stringify([s.act.last, w.duty[0]]));
  await sim("cells=2"); await post("/api/cfg", { cellamps: 16 });
  // low battery, switch off mid-stroke, power cycle
  await rest(); await sim("volts=11.5"); await run(60); r = await post("/api/act", { action: "release" }); ok(r.status === 400 && /battery/.test(r.body.error), "refused on a very low battery"); await sim("volts=13.2"); await post("/api/cfg", { battreset: 1 }); await run(5);
  await post("/api/act", { action: "release" }); await run(1); await post("/api/cfg", { act: 0 }); w = await run(0.1); ok(w.act.arm === 0, "switching the drive off in Setup stops a stroke");
  await post("/api/cfg", { act: 1, actamps: 0.9 }); await run(5); await start({ SIM_ACTINA: "1" }, false); w = await run(10); s = await state();
  ok(s.act.fit === true && s.act.stopA === 0.9 && s.act.st === 0 && w.act.arm === 0 && w.act.us === 0, "settings kept through a power cycle, and nothing moves at power-up", JSON.stringify(s.act));
  await post("/api/cfg", { actamps: 99 }); s = await state(); ok(s.act.stopA === 2, "stop current limited to 2.0 A, just under stall");

  console.log("22. High-water probe (well over-full)");
  await start(); await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); await run(20); s = await state(); ok(s.hiwater === false, "no alarm with the probe dry or not fitted");
  await sim("hiwater=1"); await run(4); await sim("hiwater=0"); await run(2); s = await state(); ok(s.hiwater === false, "4 s of slosh is ignored");
  await sim("hiwater=1"); let bzH = (await run(6)).buzz; s = await state(); ok(s.hiwater === true, "wet for 5 s raises the over-full alarm");
  await sim("ledreset=1"); w = await run(6); w = await sim("ledreset=1"); ok(w.buzz > bzH, "buzzer sounds"); near(w.flow[0], 4, 3, "pumps are not touched");
  ok(w.leds[0][0] === 1 && w.leds[0][1] === 0 && w.leds[6][0] === 1, "the lights still work while the probe input is read", JSON.stringify(w.leds));
  await post("/api/cfg", { mute: 600 }); const bm = (await run(1)).buzz; ok((await run(5)).buzz === bm, "silence button works"); await post("/api/cfg", { mute: 0 });
  await sim("hiwater=0"); await run(8); s = await state(); ok(s.hiwater === true, "still on after 8 s dry"); await run(3); s = await state(); ok(s.hiwater === false, "clears by itself after 10 s dry");

  console.log("23. Rack self-configuration");
  await start({ SIM_PUMPS: "5" }); s = await state(); let rk = await (await fetch(base + "/api/rack")).json();
  ok(s.n === 5 && rk.tubes === 5 && rk.tubesSrc === "detected" && rk.detect.state === "done", "five pumps found: a five tube rack, nothing typed in", JSON.stringify(rk.detect));
  ok(rk.outputs.slice(0, 5).every(o => o.pump && o.meter && Math.abs(o.amps - 3.0) < 0.2) && !rk.outputs[5].pump && !rk.outputs[5].meter, "each pump's current (3 A) and meter found, output 6 empty", JSON.stringify(rk.outputs));
  ok(s.tubes.every(t => Math.abs(t.amps - 3.0) < 0.2), "pump current per tube set from the measurement");
  ok(rk.schema === 1 && rk.model === "Pro v1" && rk.pumpModel === "Attwood T800" && rk.ver === s.ver && rk.name === s.name, "build sheet and version reported");
  ok(rk.meters === true && rk.actuator === false && rk.docks === 2 && rk.cells === 2 && rk.power === "cells" && rk.battAh === 22, "meters, no drive, two docks with cells, on cell power", JSON.stringify(rk));
  ok(rk.sensors.battMonitor === true && rk.sensors.lights === true && rk.sensors.servoCurrent === false && rk.sensors.leakProbe === "unknown" && rk.overrides.length === 0, "sensors listed, no overrides", JSON.stringify(rk.sensors));
  ok(s.power === "cells" && s.rack.auto === true && s.rack.state === "done" && s.rack.model === "Pro v1", "state carries power and rack summary", JSON.stringify(s.rack));
  await sim("cells=3"); await run(3); rk = await (await fetch(base + "/api/rack")).json();
  ok(rk.docks === 3 && rk.battAh === 33, "a cell in dock 3: the rack now has three docks and 33 Ah", JSON.stringify([rk.docks, rk.battAh]));
  // boat 12 V, no cells docked
  await start({ SIM_CELLS: "0" }); rk = await (await fetch(base + "/api/rack")).json(); s = await state();
  ok(rk.power === "boat" && rk.cells === 0 && s.power === "boat" && rk.tubes === 4, "no cells docked but 12 V there: boat power, four tubes", JSON.stringify([rk.power, rk.cells]));
  // hand settings become overrides
  r = await post("/api/cfg", { tubes: 3 }); rk = await (await fetch(base + "/api/rack")).json();
  ok(rk.tubes === 3 && rk.tubesSrc === "override" && rk.overrides.includes("tubes"), "a tube count typed in becomes an override", JSON.stringify(rk.overrides));
  await run(5); await start({ SIM_CELLS: "0" }, false); s = await state(); ok(s.n === 3, "the probe leaves an override alone after a power cycle", String(s.n));
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); await run(20);
  r = await post("/api/rack", { action: "detect" }); w = await run(1); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(r.body.ok && rk.detect.state === "running" && rk.overrides.length === 0 && w.duty.filter(d => d > 0).length <= 1, "Detect again clears overrides and probes with the pumps held off", JSON.stringify([rk.detect, w.duty]));
  w = await run(PROBE_END - 3 + 1); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.n === 4 && rk.tubesSrc === "detected" && rk.detect.state === "done", "four tubes found again", String(s.n));
  w = await run(20); near(w.flow[0], 4, 3, "tube 1 back on its flow after the probe");
  r = await post("/api/rack", { action: "nonsense" }); ok(r.status === 400, "unknown rack action refused");
  // probe switched off
  await post("/api/rack", { auto: 0 }); await run(5); await start({ SIM_CELLS: "0" }, false, false); w = await run(4.2); s = await state();
  ok(s.rack.auto === false && s.rack.state === "off" && w.duty[0] > 0 && w.duty[0] < 1023, "probe switched off: pumps start at 3 s on the saved setup", JSON.stringify([s.rack, w.duty]));
  // built without meters, then meters appear (for example the well was dry at power-up)
  await start({ SIM_METERS: "0" }); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.n === 4 && s.meters === false && /estimated/.test(rk.detect.note) && rk.outputs.slice(0, 4).every(o => o.pump && !o.meter), "pumps but no meter pulses: flow is estimated", JSON.stringify(rk.detect));
  await post("/api/tube", { i: 0, mode: 2, tgt: 4 }); w = await run(15); near(w.flow[0], 4 * 8.3 / 8.3, 3, "estimated flow holds about 4 GPM");
  await sim("meters=1"); await run(10); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.meters === true && /meters switched on/.test(rk.detect.note), "meter pulses on a running pump switch meters on by themselves", rk.detect.note);
  w = await run(40); s = await state(); near(s.tubes[0].gpm, 4, 3, "and the meter loop holds 4 GPM");
  // no pump draws current: keep the saved setup
  await start({ SIM_PUMPS: "0" }); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.n === 4 && rk.detect.state === "kept" && /kept/.test(rk.detect.note), "no pump drew current: saved tube count kept", JSON.stringify(rk.detect));
  // no battery monitor: pumps found from meter pulses
  await start({ SIM_INA: "0", SIM_PUMPS: "6" }); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.n === 6 && rk.outputs.every(o => o.pump && o.meter && o.amps === 0) && rk.sensors.battMonitor === false, "no battery monitor: pumps found from their meters", JSON.stringify(rk.outputs));
  // auto-tighten drive found by its current sensor
  await start({ SIM_ACTINA: "1" }); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.act.fit === true && rk.actuator === true && rk.sensors.servoCurrent === true, "servo current sensor answers: auto-tighten drive switched on");

  console.log("24. Low-water floats (0.8.0)");
  await start(); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(s.water === "ok" && rk.sensors.lowWaterFloats === true && rk.sensors.water === "ok", "both floats up: water ok", JSON.stringify([s.water, rk.sensors]));
  await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); w = await run(40);
  ok(w.flow.slice(0, 4).every(f => Math.abs(f - 6) < 0.2), "four tubes holding 6 GPM", JSON.stringify(w.flow));
  let bzW = w.buzz;
  await sim("water=low"); w = await run(8); s = await state();
  ok(s.water === "ok" && w.buzz === bzW, "warning float down for 8 s (slosh): nothing yet");
  w = await run(4); s = await state();
  ok(s.water === "low" && w.buzz > bzW && w.duty.slice(0, 4).every(d => d > 0), "warning float down 10 s: water low, buzzer, pumps keep running", JSON.stringify([s.water, w.duty]));
  await sim("water=cut"); w = await run(1.4); ok(w.duty.slice(0, 4).every(d => d > 0), "cut float down 1.4 s: pumps still on (slosh)");
  w = await run(1.2); s = await state();
  ok(s.water === "cut" && w.duty.every(d => d === 0), "cut float down 2 s: every pump stopped", JSON.stringify([s.water, w.duty]));
  await sim("ledreset=1"); await run(4); w = await sim("ledreset=1");
  ok([0, 1, 2, 3, 6].every(k => w.leds[k][1] > 3), "every light flashes fast together for low water", JSON.stringify(w.leds));
  ok(s.tubes[0].mode === 2 && s.tubes[0].tgt === 6, "stored settings untouched");
  await sim("water=low"); w = await run(15); s = await state();
  ok(s.water === "cut" && w.duty.every(d => d === 0), "cut float back up 15 s: still waiting", JSON.stringify(w.duty));
  w = await run(5.5); ok(w.duty[0] > 0 && w.duty[0] < 400 && w.duty[3] === 0, "back up 20 s: tube 1 restarts first, gently", JSON.stringify(w.duty));
  w = await run(1.0); ok(w.duty[1] > 0, "then tube 2", JSON.stringify(w.duty));
  await sim("water=ok"); w = await run(40); s = await state();
  ok(s.water === "ok" && w.flow.slice(0, 4).every(f => Math.abs(f - 6) < 0.2), "water back: all four on 6 GPM again", JSON.stringify(w.flow));
  // floats at power-up: the probe waits for water
  await start({ SIM_WATER: "cut" }, true, false); w = await run(PROBE_END + 5); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(w.duty.every(d => d === 0) && rk.detect.state === "waiting" && /waiting for water/.test(rk.detect.note), "cut float down at power-up: the probe waits, no pump runs", JSON.stringify(rk.detect));
  await sim("water=ok"); w = await run(18); rk = await (await fetch(base + "/api/rack")).json();
  ok(rk.detect.state === "waiting" && w.duty.every(d => d === 0), "water back: waits 20 s for it to settle", JSON.stringify(rk.detect));
  w = await run(PROBE_END - 3 + 3); rk = await (await fetch(base + "/api/rack")).json();
  ok(rk.detect.state === "done" && rk.tubes === 4, "then the probe runs and finds four pumps", JSON.stringify(rk.detect));
  // faulty float: bypass from the phone
  await post("/api/tube", { i: "all", mode: 1, pwr: 60 }); await run(10);
  await sim("water=cut"); w = await run(3); ok(w.duty.every(d => d === 0), "float wire broken: pumps stop (fails safe)");
  r = await post("/api/cfg", { floatbypass: 30 }); w = await run(8); s = await state();
  ok(r.body.ok && s.bypass > 1700 && s.bypass <= 1800 && w.duty.slice(0, 4).every(d => d > 0), "ignore the float for 30 min: pumps run again, alarm stays", JSON.stringify([s.bypass, w.duty]));
  r = await post("/api/cfg", { floatbypass: 0 }); w = await run(3); s = await state();
  ok(s.bypass === 0 && s.water === "cut" && w.duty.every(d => d === 0), "stop ignoring: pumps off again");
  await sim("water=ok");

  console.log("25. Gentle pump starts and air purge (0.8.0)");
  await start();
  await post("/api/tube", { i: 0, mode: 1, pwr: 100 }); w = await run(3); s = await state();
  ok(w.duty[0] > 0.35 * 1023 && w.duty[0] < 0.65 * 1023, "full power asked: about half way after 3 s (6 s ramp)", String(w.duty[0]));
  ok(s.purge > 50 && s.purge <= 60, "pumps started from all-off: air purge counts down from 60 s", String(s.purge));
  w = await run(4); ok(w.duty[0] === 1023, "full after 6 s");
  await run(55); s = await state(); ok(s.purge === 0, "purge over after a minute");
  await post("/api/tube", { i: 1, mode: 1, pwr: 100 }); await run(2); s = await state(); ok(s.purge === 0, "another pump joining does not restart the purge");
  await post("/api/tube", { i: "all", mode: 0 }); await run(2); await post("/api/tube", { i: 2, mode: 2, tgt: 5 }); await run(2); s = await state();
  ok(s.purge > 55, "all off then on again: purge again", String(s.purge));

  console.log("26. Pump protection: air-lock, dry run, jam (0.8.0)");
  await start();
  await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); w = await run(40);
  s = await state(); ok(s.tubes.every(t => t.prot === "ok"), "all pumps ok");
  await sim("air=1"); w = await run(16); s = await state();
  ok(s.tubes[1].prot === "air" && s.tubes[1].chk === "air" && w.duty[1] === 0, "tube 2 air-locked: meter stops, current check finds it light, pump stopped", JSON.stringify(s.tubes[1]));
  ok(w.duty[0] > 0 && w.duty[2] > 0 && w.duty[3] > 0 && w.flow[0] > 5.5, "the other pumps keep going", JSON.stringify(w.duty));
  ok(s.tubes[1].rest > 20 && s.tubes[1].rest <= 30, "rests 30 s before trying again", String(s.tubes[1].rest));
  await sim("ledreset=1"); await run(4); w = await sim("ledreset=1"); ok(w.leds[1][1] > 3, "its light flashes fast", JSON.stringify(w.leds[1]));
  await sim("unair=1"); w = await run(30); s = await state();
  ok(s.tubes[1].prot === "ok" && w.duty[1] > 0, "after the rest it restarts gently and primes", JSON.stringify(s.tubes[1]));
  w = await run(30); ok(Math.abs(w.flow[1] - 6) < 0.3, "tube 2 back on 6 GPM", String(w.flow[1]));
  // stays air-locked: tries 3 times, then locks out
  await sim("air=3"); let tries = 0, prev = "ok";
  for (let k = 0; k < 400; k++) { await run(1); s = await state(); const p = s.tubes[3].prot; if (p === "air" && prev !== "air") tries++; prev = p; if (p === "locked") break; }
  ok(s.tubes[3].prot === "locked" && s.tubes[3].why === "air" && tries === 3, "never primes: three rests, then locked out", JSON.stringify([tries, s.tubes[3]]));
  w = await run(60); ok(w.duty[3] === 0, "a locked-out pump stays off");
  await sim("unair=3"); r = await post("/api/cfg", { protreset: 1 }); w = await run(40); s = await state();
  ok(r.body.ok && s.tubes[3].prot === "ok" && Math.abs(w.flow[3] - 6) < 0.3, "cleared from the phone: back on 6 GPM", JSON.stringify(w.flow));
  // a fouled meter is not mistaken for an air-lock
  await sim("foul=0"); w = await run(12); s = await state();
  ok(s.tubes[0].prot === "ok" && s.tubes[0].chk === "ok" && w.duty[0] > 0 && w.flow[0] > 5, "meter fouled but the pump draws normal current: pump keeps running", JSON.stringify([s.tubes[0], w.flow[0]]));
  let dips = 0; for (let k = 0; k < 120; k++) { w = await run(0.5); if (w.duty[0] === 0) dips++; }
  ok(dips <= 2, "and it is not switched off again and again for that (checked again after 5 min)", String(dips));
  await sim("clear=1"); await run(30);
  // jam: far too much current
  await sim("jam=2"); w = await run(16); s = await state();
  ok(s.tubes[2].prot === "jam" && w.duty[2] === 0, "tube 2 jammed (locked rotor): found by its high current and stopped", JSON.stringify(s.tubes[2]));
  await sim("clear=1"); await run(35); w = await run(30); s = await state();
  ok(s.tubes[2].prot === "ok" && Math.abs(w.flow[2] - 6) < 0.3, "jam cleared: restarts after its rest", JSON.stringify([s.tubes[2], w.flow[2]]));
  // racks without meters: routine current checks catch an air-lock
  await start({ SIM_METERS: "0" });
  await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); await run(30);
  await sim("air=0"); let stopped = false;
  for (let k = 0; k < 66; k++) { w = await run(5); s = await state(); if (s.tubes[0].prot !== "ok") { stopped = true; break; } }
  ok(stopped && s.tubes[0].chk === "air" && w.duty[0] === 0, "no meters: the routine check finds the air-locked pump within 5 min and stops it", JSON.stringify(s.tubes[0]));
  ok(s.tubes.slice(1).every(t => t.prot === "ok"), "and only that one");
  await sim("clear=1");
  // switched off
  await start(); await post("/api/cfg", { pumpcheck: 0 }); await post("/api/tube", { i: 0, mode: 2, tgt: 6 }); await run(30);
  await sim("air=0"); w = await run(20); s = await state();
  ok(s.pumpcheck === false && s.tubes[0].prot === "ok" && w.duty[0] > 0 && s.tubes[0].aNo, "pump check switched off: only the old no-flow alarm", JSON.stringify(s.tubes[0]));
  await sim("clear=1");

  console.log("27. Supply protection (0.8.0)");
  await start({ SIM_PUMPS: "6" }); await post("/api/cfg", { tubes: 6 });
  await post("/api/tube", { i: "all", mode: 1, pwr: 100 }); let worstT = 0; await run(30);
  for (let k = 0; k < 30; k++) { w = await run(1); worstT = Math.max(worstT, w.amps); } s = await state();
  ok(worstT <= 18.4 && s.maxamps === 18, "six pumps at full on boat power (18.15 A): held at the 18 A fuse limit", `worst=${worstT.toFixed(2)}`);
  await post("/api/cfg", { maxamps: 12 }); worstT = 0; await run(30);
  for (let k = 0; k < 30; k++) { w = await run(1); worstT = Math.max(worstT, w.amps); } s = await state();
  ok(worstT <= 12.4 && w.amps > 10.5 && s.batt.cap === true, "fuse limit set to 12 A in Setup: held between 10.5 and 12 A", `worst=${worstT.toFixed(2)} now=${w.amps.toFixed(2)}`);
  await start(); await post("/api/tube", { i: 0, mode: 1, pwr: 100 }); await run(20);
  await sim("volts=16.5"); w = await run(14); s = await state();
  ok(s.hivolt === true && w.duty[0] < 0.86 * 1023 && w.duty[0] > 0.8 * 1023, "16.5 V supply: alarm, pump power scaled to about 13.8 V worth", JSON.stringify([s.hivolt, w.duty[0]]));
  await sim("volts=13.2"); w = await run(20); s = await state();
  ok(s.hivolt === false && w.duty[0] === 1023, "supply normal again: full power");

  console.log("28. Crash restart (0.8.0)");
  await start(); await post("/api/tube", { i: "all", mode: 1, pwr: 70 }); await run(10);
  await start({ SIM_RESET: "crash" }, false, false); w = await run(1.2); s = await state(); rk = await (await fetch(base + "/api/rack")).json();
  ok(w.duty[0] > 0 && s.reset === "crash" && rk.detect.state === "kept" && /crash/.test(rk.detect.note), "after a crash the pumps restart at once on the saved setup, no 13 s probe", JSON.stringify([w.duty, rk.detect]));
  w = await run(10); ok(w.duty.slice(0, 4).every(d => Math.abs(d / 1023 - 0.7) < 0.01), "all four back at 70%");

  console.log("29. Bench test mode (0.8.0)");
  await start(); await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); await run(20);
  r = await post("/api/bench", { action: "pump", i: 0, pct: 50 }); ok(r.status === 400, "bench commands refused until bench mode starts");
  ok((await text("/bench")).includes("Bench test"), "bench page served at /bench");
  r = await post("/api/bench", { action: "start" }); w = await run(1); s = await state();
  ok(r.body.ok && s.bench === true && w.duty.every(d => d === 0), "bench mode: automatic control stops, every output off", JSON.stringify(w.duty));
  r = await post("/api/bench", { action: "pump", i: 4, pct: 50, sec: 5 }); w = await run(4);
  ok(r.body.ok && w.duty[4] === 512 && w.duty.filter(d => d > 0).length === 1, "output 5 by hand at 50%", JSON.stringify(w.duty));
  w = await run(1.5); ok(w.duty[4] === 0, "stops by itself after its 5 s");
  await post("/api/bench", { action: "pump", i: 0, pct: 100, sec: 999 }); w = await run(10);
  let b = await (await fetch(base + "/api/bench")).json();
  ok(b.out[0].sec > 40 && b.out[0].sec <= 51 && b.out[0].pulses > 100 && b.ina.ok && b.ina.a > 2.5, "runs at most 60 s; meter pulses and battery current shown", JSON.stringify([b.out[0], b.ina]));
  ok(b.floatCut === "closed" && b.floatWarn === "closed" && b.leakWet === false && b.pcf.ok && b.cellMv[0] > 2000, "floats, leak probe, lights chip and cell lines read raw", JSON.stringify(b));
  b = await (await fetch(base + "/api/bench?scan=1")).json(); ok(JSON.stringify(b.i2c) === "[32,64]", "I2C scan lists the lights chip and battery monitor", JSON.stringify(b.i2c));
  await post("/api/bench", { action: "allstop" }); await sim("water=cut"); await run(3);
  r = await post("/api/bench", { action: "pump", i: 1, pct: 80, sec: 30 }); ok(r.status === 400 && /float/.test(r.body.error), "low-water float down: a normal bench run is refused", JSON.stringify(r.body));
  r = await post("/api/bench", { action: "pump", i: 1, pct: 80, sec: 30, dry: 1 }); w = await run(4); ok(r.body.ok && w.duty[1] > 0, "a dry run is allowed");
  w = await run(1.6); ok(w.duty[1] === 0, "but for 5 s at most");
  await sim("water=ok"); await run(21);
  await post("/api/bench", { action: "lights", mask: 5 }); await sim("ledreset=1"); await run(2); w = await sim("ledreset=1");
  ok(w.leds[0][0] === 1 && w.leds[1][0] === 0 && w.leds[2][0] === 1 && w.leds[6][0] === 0, "lights set by hand", JSON.stringify(w.leds));
  bzW = w.buzz; await post("/api/bench", { action: "buzz", ms: 500 }); w = await run(1); ok(w.buzz - bzW >= 400 && w.buzz - bzW <= 600, "buzzer test beeps half a second", String(w.buzz - bzW));
  r = await post("/api/bench", { action: "stop" }); w = await run(8); s = await state();
  ok(r.body.ok && s.bench === false && w.duty.slice(0, 4).every(d => d > 0), "bench mode off: the pumps come back on their settings, one at a time", JSON.stringify(w.duty));
  // leaves by itself
  await post("/api/bench", { action: "start" }); w = await run(9.5 * 60); s = await state(); ok(s.bench === true, "still in bench mode after 9.5 min");
  w = await run(40); s = await state(); ok(s.bench === false && w.duty[0] > 0, "leaves bench mode by itself after 10 min with nobody there, pumps back on");
  // serial console
  await sim("serial=bench on"); await run(0.5); await sim("serial=pump 3 40 5"); w = await run(4); s = await state();
  ok(s.bench === true && w.duty[2] === 409 && w.duty.filter(d => d > 0).length === 1, "USB serial console: bench on, pump 3 at 40%", JSON.stringify(w.duty));
  await sim("serial=bench off"); await run(1); s = await state(); ok(s.bench === false, "serial: bench off");


  proc.kill();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
}
main().catch(e => { console.error(e); if (proc) proc.kill(); process.exit(2); });
