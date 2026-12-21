// Generated from ui/bench.html by make_web_ui.py. Edit that, not this file.
#pragma once
#include <Arduino.h>
static const char BENCH_UI[] PROGMEM = R"BENCHUI(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#082a5e">
<title>Bonita Bullets bench test</title>
<style>
:root{--bg:#eef3fb;--card:#fff;--ink:#0a1f3d;--mute:#566a85;--line:#d3deee;--accent:#0b5fd1;--good:#12805c;--bad:#c0262d}
@media (prefers-color-scheme:dark){:root{--bg:#061226;--card:#0d2140;--ink:#eef4ff;--mute:#9db0cc;--line:#213a61;--accent:#4f9dff;--good:#4cd3a2;--bad:#ff7a7a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{position:sticky;top:0;background:var(--bg);padding:12px 14px;border-bottom:1px solid var(--line);z-index:2}
h1{font-size:19px;margin:0}
h2{font-size:16px;margin:0 0 8px}
main{padding:12px 14px 40px;max-width:760px;margin:auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:12px}
.sub{color:var(--mute);font-size:14px}
button{font:inherit;padding:8px 12px;border-radius:9px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button.pri{background:var(--accent);border-color:var(--accent);color:#fff}
button.bad{background:var(--bad);border-color:var(--bad);color:#fff}
table{width:100%;border-collapse:collapse;font-size:15px}
td,th{padding:5px 4px;border-bottom:1px solid var(--line);text-align:left}
td.n{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:var(--good);font-weight:600}.no{color:var(--bad);font-weight:600}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
input[type=range]{width:120px}
#msg{min-height:1.4em;color:var(--bad);font-size:14px;margin-top:6px}
.lit{display:inline-flex;gap:4px}.lit label{font-size:13px}
</style>
</head>
<body>
<header>
  <h1>Bench test</h1>
  <div class="sub" id="top">Connecting…</div>
</header>
<main>
  <div class="card">
    <div class="row">
      <button class="pri" id="bStart">Start bench mode</button>
      <button id="bStop">End bench mode</button>
      <button class="bad" id="bAll">All outputs off</button>
      <a href="/">Back to the rack</a>
    </div>
    <div class="sub" style="margin-top:8px">Bench mode stops the automatic control so each part can be tried by hand. It ends by itself after 10 minutes with this page closed. Run pumps in water: with the low-water float down only a 5 s dry run is allowed.</div>
    <div id="msg"></div>
  </div>

  <div class="card">
    <h2>Pump outputs</h2>
    <table>
      <thead><tr><th>Out</th><th>Power</th><th></th><th class="n">Now</th><th class="n">Left</th><th class="n">Meter pulses</th><th class="n">Hz</th></tr></thead>
      <tbody id="outs"></tbody>
    </table>
    <div class="sub" style="margin-top:6px">A pump on output N should spin and its meter should count. Note the battery current with one pump in water, then out of water: the difference sets the air-lock threshold (Setup, "dry share", default 0.45).</div>
  </div>

  <div class="card">
    <h2>Sensors</h2>
    <table><tbody id="sens"></tbody></table>
    <div class="row" style="margin-top:8px"><button id="bScan">Scan I2C bus</button><span class="sub" id="scan"></span></div>
  </div>

  <div class="card">
    <h2>Lights and buzzer</h2>
    <div class="row">
      <span class="lit" id="lits"></span>
      <button id="bLights">Normal lights</button>
      <button id="bBuzz">Beep</button>
    </div>
  </div>

  <div class="card">
    <h2>Auto-tighten servo</h2>
    <div class="row">
      <button id="aT">Tighten</button><button id="aR">Release</button><button class="bad" id="aS">Stop</button>
      <span class="sub" id="aInfo"></span>
    </div>
    <div class="sub">Uses the normal stroke with its current limit and time-out. End bench mode first.</div>
  </div>

  <div class="card">
    <h2>Firmware update over Wi-Fi</h2>
    <div class="row"><input type="file" id="fw" accept=".bin"><button id="bFw">Upload</button></div>
    <div class="sub">Pick <b>firmware.bin</b> from the release (not firmware-merged.bin). Settings are kept. The controller restarts when done; a bad file is refused and the old firmware stays.</div>
    <div class="sub" id="fwMsg"></div>
  </div>
</main>
<script>
"use strict";
var $ = function (id) { return document.getElementById(id); };
var B = null, names = ["Tube 1", "Tube 2", "Tube 3", "Tube 4", "Tube 5", "Tube 6"];
function post(url, data) {
  var body = new URLSearchParams(data || {});
  return fetch(url, { method: "POST", body: body }).then(function (r) { return r.json(); }).then(function (j) {
    $("msg").textContent = j.ok ? "" : (j.error || "refused"); return j;
  }).catch(function () { $("msg").textContent = "No answer from the controller"; });
}
function yes(b, t, f) { return '<span class="' + (b ? "ok" : "no") + '">' + (b ? t : f) + "</span>"; }
function build() {
  var h = "";
  for (var i = 0; i < 6; i++) {
    h += "<tr><td>" + (i + 1) + '</td><td><input type="range" min="0" max="100" step="5" value="50" id="p' + i + '"> <span id="pv' + i + '">50</span>%</td>' +
      '<td><button data-i="' + i + '" class="run">Run 10 s</button></td><td class="n" id="d' + i + '"></td><td class="n" id="s' + i + '"></td><td class="n" id="c' + i + '"></td><td class="n" id="h' + i + '"></td></tr>';
  }
  $("outs").innerHTML = h;
  for (var k = 0; k < 6; k++) (function (k) {
    $("p" + k).addEventListener("input", function () { $("pv" + k).textContent = this.value; });
  })(k);
  Array.prototype.forEach.call(document.querySelectorAll("button.run"), function (b) {
    b.addEventListener("click", function () {
      var i = +b.dataset.i, dry = B && B.floatCut === "open";
      if (dry && !confirm("The low-water float is down. Run output " + (i + 1) + " dry for 5 s?")) return;
      post("/api/bench", { action: "pump", i: i, pct: $("p" + i).value, sec: 10, dry: dry ? 1 : 0 }).then(poll);
    });
  });
  var l = "";
  for (var b = 0; b < 7; b++) l += '<label><input type="checkbox" data-b="' + b + '">' + (b < 6 ? b + 1 : "Batt") + "</label>";
  $("lits").innerHTML = l;
  Array.prototype.forEach.call(document.querySelectorAll("#lits input"), function (c) {
    c.addEventListener("change", function () {
      var m = 0; Array.prototype.forEach.call(document.querySelectorAll("#lits input"), function (x) { if (x.checked) m |= 1 << +x.dataset.b; });
      post("/api/bench", { action: "lights", mask: m });
    });
  });
}
function render() {
  var b = B;
  $("top").textContent = (b.bench ? "Bench mode ON · ends in " + Math.ceil(b.left / 60) + " min" : "Bench mode off (rack running normally)") + " · firmware " + b.ver + " · last start: " + b.reset + (b.crashes ? " · crash restarts " + b.crashes : "");
  for (var i = 0; i < 6; i++) {
    var o = b.out[i];
    $("d" + i).textContent = o.duty + "%"; $("s" + i).textContent = o.sec ? o.sec + " s" : "";
    $("c" + i).textContent = o.pulses; $("h" + i).textContent = o.hz.toFixed(1);
  }
  var r = "";
  r += "<tr><td>Battery monitor (INA226 0x40)</td><td>" + yes(b.ina.ok, "OK", "not found") + "</td><td class='n'>" + b.ina.v.toFixed(2) + " V · " + b.ina.a.toFixed(2) + " A</td></tr>";
  r += "<tr><td>Servo current (INA226 0x41)</td><td>" + yes(b.servo.ok, "OK", "not found") + "</td><td class='n'>" + b.servo.a.toFixed(2) + " A</td></tr>";
  r += "<tr><td>Lights chip (PCF8574 0x20)</td><td>" + yes(b.pcf.ok, "OK", "not found") + "</td><td class='n'>" + (b.pcf.ok ? "0x" + b.pcf.raw.toString(16) : "") + "</td></tr>";
  r += "<tr><td>Leak probe (in the tube)</td><td>" + yes(!b.leakWet, "dry", "WET") + "</td><td></td></tr>";
  r += "<tr><td>High-water probe</td><td>" + (b.pcf.ok ? yes(!b.pcf.hiwet, "dry", "WET") : "") + "</td><td></td></tr>";
  r += "<tr><td>Low-water cut float (GPIO 15)</td><td>" + (b.floatCut === "none" ? "not built" : yes(b.floatCut === "closed", "water up", "DOWN / open")) + "</td><td></td></tr>";
  r += "<tr><td>Low-water warning float (P5)</td><td>" + (b.floatWarn === "none" ? "not built" : yes(b.floatWarn === "closed", "water up", b.floatWarn === "unread" ? "can't read" : "DOWN / open")) + "</td><td></td></tr>";
  for (var d = 0; d < 3; d++) { var mv = b.cellMv[d]; r += "<tr><td>Cell dock " + (d + 1) + "</td><td>" + (mv < 300 ? "empty" : mv < 1800 ? '<span class="no">water in cell</span>' : '<span class="ok">cell in, dry</span>') + "</td><td class='n'>" + mv + " mV</td></tr>"; }
  if (b.heap) r += "<tr><td>Free memory</td><td></td><td class='n'>" + Math.round(b.heap / 1024) + " kB</td></tr>";
  $("sens").innerHTML = r;
  if (b.i2c) $("scan").textContent = b.i2c.length ? b.i2c.map(function (a) { return "0x" + a.toString(16); }).join(", ") : "nothing answers";
  $("aInfo").textContent = b.servo.fit ? "" : "Drive not detected on this rack.";
}
function poll(scan) {
  return fetch("/api/bench" + (scan === true ? "?scan=1" : ""), { cache: "no-store" }).then(function (r) { return r.json(); })
    .then(function (j) { B = j; render(); }).catch(function () { $("top").textContent = "No answer from the controller"; });
}
$("bStart").onclick = function () { post("/api/bench", { action: "start" }).then(poll); };
$("bStop").onclick = function () { post("/api/bench", { action: "stop" }).then(poll); };
$("bAll").onclick = function () { post("/api/bench", { action: "allstop" }).then(poll); };
$("bLights").onclick = function () { Array.prototype.forEach.call(document.querySelectorAll("#lits input"), function (x) { x.checked = false; }); post("/api/bench", { action: "lights", mask: -1 }); };
$("bBuzz").onclick = function () { post("/api/bench", { action: "buzz", ms: 500 }); };
$("bScan").onclick = function () { poll(true); };
$("aT").onclick = function () { post("/api/act", { action: "tighten" }); };
$("aR").onclick = function () { post("/api/act", { action: "release" }); };
$("aS").onclick = function () { post("/api/act", { action: "stop" }); };
$("bFw").onclick = function () {
  var f = $("fw").files[0];
  if (!f) { $("fwMsg").textContent = "Pick firmware.bin first."; return; }
  if (/merged/.test(f.name)) { $("fwMsg").textContent = "That is the merged file for USB. Pick firmware.bin."; return; }
  var fd = new FormData(); fd.append("firmware", f, f.name);
  $("fwMsg").textContent = "Uploading… keep this page open.";
  fetch("/update", { method: "POST", body: fd }).then(function (r) { return r.json(); }).then(function (j) {
    $("fwMsg").textContent = j.ok ? "Done. The controller is restarting; rejoin its Wi-Fi in about 15 s." : j.error;
  }).catch(function () { $("fwMsg").textContent = "Upload interrupted. The old firmware is still in place."; });
};
build(); poll(); setInterval(poll, 1000);
</script>
</body>
</html>
)BENCHUI";
