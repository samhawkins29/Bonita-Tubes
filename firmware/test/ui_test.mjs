// Drives the real phone page in Chrome against the real firmware code (PC simulation, real time).
//   node ui_test.mjs /path/to/sim_binary /path/for/screenshots
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const BIN = process.argv[2], SHOTS = process.argv[3] || "/tmp/shots";
mkdirSync(SHOTS, { recursive: true });
const port = 18200, base = `http://127.0.0.1:${port}`;
const dir = mkdtempSync(join(tmpdir(), "tunaui-"));
const proc = spawn(BIN, [String(port), dir, "realtime"], { stdio: "ignore" });
let pass = 0, fail = 0;
const ok = (c, msg, extra = "") => { if (c) { pass++; console.log("  ok   " + msg); } else { fail++; console.log("  FAIL " + msg + " " + extra); } };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const state = async () => (await fetch(base + "/api/state")).json();

async function main() {
  // The rack probes its pump outputs for about 13 s after power-up before anything else.
  for (let k = 0; k < 200; k++) { await sleep(200); try { const r = await (await fetch(base + "/api/rack")).json(); if (r.detect.state === "done") break; } catch {} }
  const browser = await chromium.launch({ channel: "chrome", args: ["--no-sandbox"] });
  for (const scheme of ["light", "dark"]) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: scheme });
    const page = await ctx.newPage();
    const errors = [];
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", e => errors.push(String(e)));
    page.on("dialog", d => d.accept());
    await page.goto(base + "/");
    await page.waitForSelector("#card3");
    console.log(scheme + " theme");
    ok(await page.isHidden("#demo"), "not in demo mode when a controller answers");
    ok((await page.locator("#tubes .card").count()) === 4, "four tube cards");
    let s = await state(); ok(s.t > 1.7e9, "phone set the controller clock");
    await sleep(2500);
    ok(/^TunaTubes-[0-9A-F]{4}$/.test(await page.textContent("#podName")), "header shows this pod's name", await page.textContent("#podName"));
    ok((await page.textContent("#bC")) === "2/2" && await page.isVisible("#bCw") && await page.isVisible("#bSw") && await page.isHidden("#bBoat"), "header shows cells docked and charge");
    ok(await page.isVisible("#allOff") && (await page.locator(".allcard #allOff").count()) === 1 && await page.evaluate(() => document.getElementById("allOff").getBoundingClientRect().top < document.getElementById("card0").getBoundingClientRect().top), "big All pumps off button on the Tubes tab");

    if (scheme === "light") {
      // Tube 1: hold GPM from the mode buttons, then nudge with +
      await page.click("#seg0 button[data-m='2']");
      await sleep(300); s = await state(); ok(s.tubes[0].mode === 2 && s.tubes[0].tgt === 6, "Hold GPM button sets mode (6 GPM to start)");
      await page.click("#ctl0 button[data-d='-1']"); await page.click("#ctl0 button[data-d='-1']");
      await sleep(400); s = await state(); ok(s.tubes[0].tgt === 5.5, "minus button steps 0.25 GPM twice", "tgt=" + s.tubes[0].tgt);
      ok((await page.textContent("#val0")) === "5.5", "stepper shows 5.5");
      for (let k = 0; k < 6; k++) { await page.click("#ctl0 button[data-d='1']"); await sleep(330); }     // six taps across two polls
      await sleep(500); s = await state(); ok(s.tubes[0].tgt === 7, "six quick taps on + all count (5.5 to 7)", "tgt=" + s.tubes[0].tgt);
      // slider drag
      await page.locator("#rng0").evaluate(el => { el.value = "6.25"; el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true })); });
      await sleep(400); s = await state(); ok(s.tubes[0].tgt === 6.25, "slider sets 6.25 GPM", "tgt=" + s.tubes[0].tgt);
      // Tube 2: species, then weight
      const want2 = await page.evaluate(() => baitFlow(baitByKey("tunny"), 2).gpm);
      await page.selectOption("#pre1", "s:tunny"); await sleep(300);
      ok(await page.isVisible("#dlgBait") && /Little tunny/.test(await page.textContent("#dlgBaitTitle")), "picking a species asks for its weight");
      await page.click("#baitWeights button[data-lb='2']");
      await sleep(400); s = await state(); ok(s.tubes[1].mode === 2 && s.tubes[1].tgt === want2 && want2 > 3 && want2 <= 8.25, "2 lb little tunny holds its table flow", "tgt=" + s.tubes[1].tgt + " want=" + want2);
      ok((await page.locator("#pre1 option[value='off']").count()) === 1 && (await page.locator("#pre1 option[value='standby']").count()) === 1, "Off and Standby in the tube's list");
      // Tube 3: fixed power
      await page.click("#seg2 button[data-m='1']"); await sleep(300);
      await page.click("#ctl2 button[data-d='1']"); await sleep(400); s = await state();
      ok(s.tubes[2].mode === 1 && s.tubes[2].pwr === 65, "fixed power 60 -> 65%", JSON.stringify([s.tubes[2].mode, s.tubes[2].pwr]));
      // Fish in on tube 4 with preset applied
      const want4 = await page.evaluate(() => baitFlow(baitByKey("skipjack"), 2).gpm);
      await page.click("#fb3"); await page.selectOption("#inPreset", "s:skipjack"); await page.selectOption("#inWeight", "2"); await page.click("#inGo");
      await sleep(600); s = await state();
      ok(s.tubes[3].trial && s.tubes[3].trial.sp === "Skipjack 2 lb" && s.tubes[3].mode === 2 && s.tubes[3].tgt === want4, "Fish in starts a trial and applies the species flow", JSON.stringify([s.tubes[3].trial, s.tubes[3].tgt, want4]));
      await sleep(16000);
      s = await state();
      const shown = parseFloat(await page.textContent("#gpm0"));
      ok(Math.abs(shown - s.tubes[0].gpm) < 0.3 && Math.abs(shown - 6.25) < 0.4, "big number tracks the controller", `shown=${shown} ctl=${s.tubes[0].gpm}`);
      ok((await page.textContent("#chip0")) === "HOLD 6.25 GPM", "status chip");
      ok((await page.textContent("#seg0 button.sel")) === "Hold GPM" && (await page.textContent("#seg2 button.sel")) === "Fixed power", "highlighted mode button matches the mode", await page.textContent("#seg0 button.sel"));
      ok((await page.locator("#seg0 button").allTextContents()).join("|") === "Off|Hold GPM|Fixed power", "mode buttons in order Off, Hold GPM, Fixed power");
      ok(/Skipjack 2 lb · in 0:\d\d · avg/.test(await page.textContent("#fish3")), "fish timer line", await page.textContent("#fish3"));
      ok((await page.textContent("#fb3")) === "Fish out", "button flips to Fish out");
      ok(/^\d+h \d\dm$/.test(await page.textContent("#bH")), "hours left shown", await page.textContent("#bH"));
      await page.screenshot({ path: join(SHOTS, "tubes-light.png"), fullPage: true });
      // alarm: foul tube 1's meter
      await fetch(base + "/sim?foul=0"); await sleep(14000);
      ok(await page.isVisible("#alarm"), "alarm banner appears for a stopped meter");
      await page.evaluate(() => window.scrollTo(0, 2000)); await sleep(200);
      ok(await page.evaluate(() => { const r = document.getElementById("alarm").getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight; }), "alarm banner stays on screen when scrolled down");
      ok((await page.textContent("#chip0")) === "NO FLOW READING", "tube chip shows the alarm");
      await page.screenshot({ path: join(SHOTS, "alarm-light.png") });
      await page.click("#muteBtn"); await sleep(1300);
      ok(/silenced/.test(await page.textContent("#muteBtn")), "silence button shows countdown");
      await fetch(base + "/sim?clear=1"); await sleep(4000);
      ok(await page.isHidden("#alarm"), "banner goes away when flow returns");
      // Fish out
      await page.click("#fb3"); await page.click("#stars button[data-r='5']"); await page.fill("#outNotes", "kicking, tail beating"); await page.click("#outSave");
      await sleep(600); s = await state(); ok(!s.tubes[3].trial, "Fish out ends the trial");
      // Trials tab
      await page.click("nav button[data-v='trials']"); await sleep(600);
      const tt = await page.textContent("#trialTbl");
      ok(tt.includes("Skipjack 2 lb") && tt.includes("kicking") && !tt.includes("no clock"), "finished trial listed with a real date", tt.slice(0, 200));
      ok((await page.textContent("#sumTbl")).includes("Skipjack 2 lb"), "summary table filled");
      await page.screenshot({ path: join(SHOTS, "trials-light.png"), fullPage: true });
      ok(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth) <= 0, "Trials tab fits the phone width");
      // Setup tab
      await page.click("nav button[data-v='setup']"); await sleep(300);
      await page.fill("#pn6", "Goggle eye"); await page.fill("#pg6", "3.5"); await page.click("#presetRows button[data-k='6']");
      await sleep(500); s = await state(); ok(s.presets[6].name === "Goggle eye" && s.presets[6].gpm === 3.5, "preset saved from Setup");
      await page.fill("#cRel", "12.7"); await page.fill("#cAh", "180"); await page.fill("#cLow", "12.2"); await page.click("#saveBatt");
      await sleep(500); s = await state(); ok(s.batt.ah === 180 && s.batt.low === 12.2 && s.batt.rel === 12.7, "battery settings saved");
      await page.fill("#pa1", "2.8"); await page.fill("#pm1", "25"); await page.fill("#cFishMin", "3.25"); await page.click("#savePumps");
      await sleep(900); s = await state(); ok(s.tubes[1].amps === 2.8 && s.tubes[1].min === 25 && s.fishmin === 3.25, "pump and alarm settings saved");
      ok(await page.isVisible("#shuntBox") && (await page.locator("#trimBox").count()) === 0, "shunt field shown, old voltage trim gone");
      ok(/TunaTubes-[0-9A-F]{4} · firmware \d+\.\d+\.\d+/.test(await page.textContent("#about")), "Setup shows pod name and firmware version", await page.textContent("#about"));
      // bucket test through the page
      await page.click("#calBtn0"); await sleep(5000);
      ok(/pulses counted/.test(await page.textContent("#calInfo0")), "bucket test counts pulses live", await page.textContent("#calInfo0"));
      const sim = await (await fetch(base + "/sim?status=1")).json();
      await page.fill("#calGal0", "0.5"); await page.click("#calBtn0"); await sleep(600); s = await state();
      ok(s.tubes[0].cal === false && s.tubes[0].ppg > 100 && s.tubes[0].ppg !== 227, "bucket test stores a new calibration", "ppg=" + s.tubes[0].ppg);
      await page.screenshot({ path: join(SHOTS, "setup-light.png"), fullPage: true });
      ok(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth) <= 0, "Setup tab fits the phone width");
      // what the rack found, then hand overrides
      ok(/^Pro v1: 4 tubes · flow meters · Attwood T800 pumps, 3\.0 A each · battery cells \(2 of 2 docks\) · no auto-tighten drive\.$/.test(await page.textContent("#rackFound")), "Setup shows what the rack found by itself", await page.textContent("#rackFound"));
      ok(!(await page.evaluate(() => document.getElementById("rackHand").open)), "hand settings folded away");
      await page.click("#rackHand summary"); await sleep(200);
      ok((await page.inputValue("#cTubes")) === "4" && (await page.inputValue("#cMeters")) === "1" && (await page.inputValue("#cDocks")) === "2" && (await page.inputValue("#cCellA")) === "16", "rack card shows the present build");
      await fetch(base + "/sim?pumps=6");
      await page.selectOption("#cTubes", "6"); await page.selectOption("#cDocks", "3"); await page.click("#saveRack"); await sleep(1500); s = await state();
      ok(s.n === 6 && s.batt.docks === 3, "rack saved as six tubes, three docks");
      ok(/6 tubes \(set by hand\)/.test(await page.textContent("#rackFound")) && /Set by hand: tubes, docks, battAh\./.test(await page.textContent("#rackNote")), "overrides listed", await page.textContent("#rackNote"));
      ok((await page.locator("#calRows [id^=calBtn]").count()) === 6 && (await page.locator("#pumpRows [id^=pa]").count()) === 6, "Setup grows to six tubes");
      await page.click("nav button[data-v='tubes']"); await sleep(400);
      ok((await page.locator("#tubes .card").count()) === 6, "six tube cards");
      await page.click("#seg5 button[data-m='2']"); await sleep(6000); s = await state();
      ok(s.tubes[5].mode === 2 && parseFloat(await page.textContent("#gpm5")) > 2, "tube 6 runs from its card", await page.textContent("#gpm5"));
      await page.screenshot({ path: join(SHOTS, "tubes-six-light.png"), fullPage: true });
      ok(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth) <= 0, "six tubes fit the phone width");
      await page.click("nav button[data-v='setup']"); await sleep(300);
      await page.selectOption("#cTubes", "4"); await page.selectOption("#cDocks", "2"); await page.click("#saveRack"); await sleep(1500); s = await state();
      ok(s.n === 4 && s.batt.docks === 2, "rack back to four tubes");
      await page.selectOption("#cMeters", "0"); await page.click("#saveRack"); await sleep(1500); s = await state();
      ok(s.meters === false, "meters switched off from Setup");
      ok((await page.textContent("#calTitle")) === "Pump flow check" && /full power ≈ \d/.test(await page.textContent("#calInfo1")), "calibration card becomes the timed pump check", await page.textContent("#calInfo1"));
      await page.fill("#pf1", "8"); await page.click("#savePumps"); await sleep(1200); s = await state();
      ok(s.tubes[1].full === 8, "GPM at full power typed in for tube 2", String(s.tubes[1].full));
      await fetch(base + "/api/tube", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "i=1&tgt=5.5" }); await sleep(1500);
      await page.click("#calBtn1"); await sleep(3200);
      ok(/timing, \d+ s/.test(await page.textContent("#calInfo1")), "timed bucket test counts seconds", await page.textContent("#calInfo1"));
      await sleep(2300); await page.fill("#calGal1", "0.5"); await page.click("#calBtn1"); await sleep(1200); s = await state();
      ok(s.tubes[1].cal === false && s.tubes[1].full > 7 && s.tubes[1].full < 9 && s.tubes[1].full !== 8, "timed bucket test stores the pump's flow at full power", String(s.tubes[1].full));
      ok((await page.inputValue("#pf1")) === String(s.tubes[1].full), "and the Setup field follows it", await page.inputValue("#pf1"));
      await page.click("nav button[data-v='tubes']"); await sleep(1200);
      ok((await page.textContent("#gu0")) === "GPM est." && parseFloat(await page.textContent("#gpm0")) > 2, "tube cards mark the flow as estimated", await page.textContent("#gu0"));
      await page.screenshot({ path: join(SHOTS, "tubes-nometer-light.png") });
      await page.click("nav button[data-v='setup']"); await sleep(300);
      await page.screenshot({ path: join(SHOTS, "setup-nometer-light.png"), fullPage: true });
      await page.selectOption("#cMeters", "1"); await page.click("#saveRack"); await sleep(1500); s = await state();
      ok(s.meters === true && (await page.textContent("#calTitle")) === "Flow meter calibration", "meters switched back on");
      // optional actuator
      ok(await page.isHidden("#actCard"), "no clamp card unless an actuator is set up");
      await fetch(base + "/sim?actina=1");
      await page.selectOption("#cAct", "1"); await page.fill("#cActA", "1.1"); await page.selectOption("#cActR", "1"); await page.fill("#cActSp", "90"); await page.click("#saveRack"); await sleep(1500); s = await state();
      ok(s.act.fit === true && s.act.stopA === 1.1 && s.act.rev === true && s.act.spd === 90, "auto-tighten drive switched on and set from Setup", JSON.stringify(s.act));
      await page.selectOption("#cActR", "0"); await page.fill("#cActSp", "100"); await page.click("#saveRack"); await sleep(1200); await fetch(base + "/sim?actpos=0.5");
      await page.click("nav button[data-v='tubes']"); await sleep(1200);
      ok(await page.isVisible("#actCard") && /Ready/.test(await page.textContent("#actInfo")), "Rack clamp card appears", await page.textContent("#actInfo"));
      await page.click("#actT"); await sleep(2500);
      ok(/Tightening, 0\.\d\d A/.test(await page.textContent("#actInfo")) && await page.isVisible("#actS") && await page.isHidden("#actT"), "Tighten shows live current and a Stop button", await page.textContent("#actInfo"));
      await page.locator("#actCard").screenshot({ path: join(SHOTS, "clamp-moving-light.png") });
      await sleep(6000);
      ok(/Last move: tight \(peak 1\.\d\d A\)\. Servo resting for \d+ s\./.test(await page.textContent("#actInfo")) && await page.isDisabled("#actT"), "finishes by itself, shows the result and the rest time", await page.textContent("#actInfo"));
      await page.locator("#actCard").screenshot({ path: join(SHOTS, "clamp-done-light.png") });
      await page.click("nav button[data-v='setup']"); await sleep(300);
      await page.selectOption("#cAct", "0"); await page.click("#saveRack"); await sleep(1500); s = await state(); ok(s.act.fit === false, "actuator switched off again");
      // Detect again: back to what the rack finds
      await fetch(base + "/sim?pumps=4&actina=0");
      await page.click("#rackDetect"); await sleep(1500);
      ok(/Checking each pump output/.test(await page.textContent("#rackFound")), "Detect again shows the check running", await page.textContent("#rackFound"));
      await sleep(13000); s = await state();
      ok((await page.locator("#pre0 option").count()) > 10 && (await page.locator("#pre3 option").count()) > 10, "tube cards rebuilt after a tube count change still have their bait lists");
      ok(s.n === 4 && s.act.fit === false && /^Pro v1: 4 tubes · flow meters/.test(await page.textContent("#rackFound")) && await page.isHidden("#rackNote"), "rack found again, overrides gone", await page.textContent("#rackFound"));
      await page.screenshot({ path: join(SHOTS, "setup-rack-light.png") });
      // back to tubes, all off
      await page.click("nav button[data-v='tubes']"); await page.click("#allOff"); await sleep(500); s = await state();
      ok(s.tubes.every(t => t.mode === 0), "All pumps off");
      await fetch(base + "/sim?leak=1"); await sleep(4500);
      ok((await page.textContent("#alarmList")).includes("Water in the control pod"), "leak alarm shown");
      await fetch(base + "/sim?leak=0"); await page.click("#leakBtn"); await sleep(1500);
      ok(await page.isHidden("#alarm"), "leak alarm cleared from the phone");
      await fetch(base + "/sim?hiwater=1"); await sleep(7000);
      ok((await page.textContent("#alarmList")).includes("The well is over-full"), "over-full well shown on the phone", await page.textContent("#alarmList"));
      await fetch(base + "/sim?hiwater=0"); await sleep(12000); ok(await page.isHidden("#alarm"), "and clears when the level drops");
      await fetch(base + "/sim?dock=1&cellmv=900"); await sleep(4500);
      ok((await page.textContent("#alarmList")).includes("Water inside the battery cell in dock 2"), "leaking battery cell named on the phone", await page.textContent("#alarmList"));
      await page.screenshot({ path: join(SHOTS, "cell-leak-light.png") });
      await fetch(base + "/sim?dock=1&cellmv=0"); await sleep(3500);
      ok(await page.isHidden("#alarm") && (await page.textContent("#bC")) === "1/2", "alarm clears when that cell is unplugged, header shows 1 of 2 cells");
      await fetch(base + "/sim?dock=1&cellmv=2720"); await sleep(3000);
      await page.selectOption("#allPreset", "standby"); await sleep(500); s = await state();
      ok(s.tubes.every(t => t.mode === 2 && t.tgt === 3), "Set all tubes to Standby (3 GPM)");
      await page.selectOption("#allPreset", "6"); await sleep(500); s = await state();
      ok(s.tubes.every(t => t.mode === 2 && t.tgt === 3.5), "Set all tubes to your own preset");
      // boat 12 V: no cells docked
      await fetch(base + "/sim?cells=0"); await sleep(3500);
      ok(await page.isVisible("#bBoat") && await page.isHidden("#bSw") && await page.isHidden("#bHw"), "on boat power the header says Boat 12 V, no charge or hours");
      await page.screenshot({ path: join(SHOTS, "boat-power-light.png") });
      await fetch(base + "/sim?cells=2"); await sleep(3000);
    } else {
      await sleep(2500);
      await page.screenshot({ path: join(SHOTS, "tubes-dark.png"), fullPage: true });
    }
    // layout: nothing wider than the screen
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    ok(overflow <= 0, "no sideways scrolling on a phone", "overflow=" + overflow);
    ok(errors.length === 0, "no browser errors", errors.join(" | "));
    await ctx.close();
  }
  // wide screen (tablet / laptop)
  const ctx = await browser.newContext({ viewport: { width: 1024, height: 768 } });
  const page = await ctx.newPage(); await page.goto(base + "/"); await page.waitForSelector("#card3"); await sleep(1500);
  await page.screenshot({ path: join(SHOTS, "tubes-wide.png"), fullPage: true });
  // demo fallback: open the same HTML with no controller behind it
  const page2 = await ctx.newPage(); const errs = []; page2.on("pageerror", e => errs.push(String(e)));
  await page2.goto(base + "/?demo"); await sleep(2500);
  console.log("demo mode");
  ok(await page2.isVisible("#demo"), "demo banner when no controller answers");
  ok((await page2.locator("#tubes .card").count()) === 4 && parseFloat(await page2.textContent("#gpm0")) > 1, "simulated tubes run");
  ok(errs.length === 0, "no errors in demo mode", errs.join("|"));
  const page4 = await ctx.newPage(); await page4.goto(base + "/?demo&tubes=6"); await sleep(2000);
  ok((await page4.locator("#tubes .card").count()) === 6 && (await page4.textContent("#podName")) === "Bonita Bullets test rack", "demo can show a six tube rack");
  await page4.screenshot({ path: join(SHOTS, "demo-six-wide.png"), fullPage: true });
  const page5 = await ctx.newPage(); await page5.goto(base + "/?demo&act"); await sleep(1500);
  await page5.click("#actT"); await sleep(6500);
  ok(/Last move: tight/.test(await page5.textContent("#actInfo")), "demo can show the clamp card", await page5.textContent("#actInfo"));
  console.log("connection lost");
  const page3 = await ctx.newPage(); await page3.goto(base + "/"); await page3.waitForSelector("#card3"); await sleep(1200);
  await page3.route("**/api/**", r => r.abort()); await sleep(4500);
  ok(await page3.isVisible("#lost") && await page3.isHidden("#demo"), "lost-connection banner shown, and the page does not fall into demo mode");
  await page3.unroute("**/api/**"); await sleep(2500);
  ok(await page3.isHidden("#lost"), "banner clears when the controller answers again");
  console.log("protection (0.8.0)");
  const sim = q => fetch(base + "/sim?" + q).then(r => r.json()); let s;
  const post = (u, d) => fetch(base + u, { method: "POST", body: new URLSearchParams(d) }).then(r => r.json());
  const p6 = await ctx.newPage(); const e6 = []; p6.on("pageerror", e => e6.push(String(e))); p6.on("dialog", d => d.accept());
  await post("/api/tube", { i: "all", mode: 0 }); await sleep(1500);
  await p6.goto(base + "/"); await p6.waitForSelector("#card3");
  await post("/api/tube", { i: "all", mode: 2, tgt: 6 }); await sleep(3000);
  ok(/clearing air from the hoses, wait \d+ s before adding bait/.test(await p6.textContent("#total")), "air purge note after the pumps start", await p6.textContent("#total"));
  await sim("water=cut"); await sleep(4000);
  ok(await p6.isVisible("#alarm") && /Low water: every pump is stopped/.test(await p6.textContent("#alarmList")) && await p6.isVisible("#floatBtn"), "low water banner, with the faulty-float button");
  await p6.screenshot({ path: join(SHOTS, "low-water-wide.png") });
  await p6.click("#floatBtn"); await sleep(1500); s = await state();
  ok(s.bypass > 1700 && /being ignored/.test(await p6.textContent("#alarmList")) && await p6.isHidden("#floatBtn"), "float ignored for 30 min from the page", String(s.bypass));
  await post("/api/cfg", { floatbypass: 0 }); await sim("water=ok"); await sleep(22000);
  await sim("air=2"); await sleep(17000);
  ok(/AIR-LOCK · RETRY \d+ s/.test(await p6.textContent("#chip2")) && /spinning in air/.test(await p6.textContent("#alarmList")) && await p6.isVisible("#protBtn"), "air-locked pump: chip, alarm and restart button", await p6.textContent("#chip2"));
  await p6.screenshot({ path: join(SHOTS, "air-lock-wide.png") });
  await sim("clear=1"); await p6.click("#protBtn"); await sleep(1500); s = await state();
  ok(s.tubes[2].prot === "ok" && await p6.isHidden("#protBtn"), "Restart stopped pumps clears it");
  await p6.click("nav button[data-v='setup']").catch(() => {}); await sleep(600);
  ok(await p6.isVisible("#protCard") && (await p6.inputValue("#cDry")) === "0.45" && (await p6.inputValue("#cMaxA")) === "18" && await p6.isVisible("#benchLink"), "Setup shows the protection settings and the bench test link");
  await p6.fill("#cDry", "0.5"); await p6.click("#saveProt"); await sleep(800); s = await state();
  ok(s.dryfrac === 0.5, "air-lock threshold saved from Setup", String(s.dryfrac));
  ok(e6.length === 0, "no page errors", e6.join("|"));
  console.log("bench page (0.8.0)");
  const p7 = await ctx.newPage(); const e7 = []; p7.on("pageerror", e => e7.push(String(e))); p7.on("dialog", d => d.accept());
  await p7.goto(base + "/bench"); await sleep(1500);
  ok(/Bench mode off/.test(await p7.textContent("#top")) && (await p7.locator("#outs tr").count()) === 6, "bench page: six outputs, bench mode off");
  await p7.click("#bStart"); await sleep(1500);
  ok(/Bench mode ON/.test(await p7.textContent("#top")), "Start bench mode");
  await p7.locator("#p1").evaluate(el => { el.value = "70"; el.dispatchEvent(new Event("input")); });
  await p7.click("#outs button[data-i='1']"); await sleep(4000);
  const d1 = parseInt(await p7.textContent("#d1")), c1 = parseInt(await p7.textContent("#c1"));
  ok(d1 > 30 && c1 > 20, "Run 10 s: output 2 ramps up and its meter counts", d1 + "% " + c1);
  ok(/OK/.test(await p7.textContent("#sens")) && /water up/.test(await p7.textContent("#sens")), "sensors listed");
  await p7.click("#bScan"); await sleep(1500); ok(/0x20, 0x40/.test(await p7.textContent("#scan")), "I2C scan shown", await p7.textContent("#scan"));
  await p7.screenshot({ path: join(SHOTS, "bench-wide.png"), fullPage: true });
  await p7.click("#bStop"); await sleep(1200); ok(/Bench mode off/.test(await p7.textContent("#top")), "End bench mode");
  ok(e7.length === 0, "no bench page errors", e7.join("|"));
  await browser.close(); proc.kill();
  console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
}
main().catch(e => { console.error(e); proc.kill(); process.exit(2); });
