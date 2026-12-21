// PC harness: runs the real firmware (main.cpp) against simulated pumps, flow
// meters and battery, and serves its real web API on a local port.
//
//   sim_main <port> <dataDir> [realtime]
// Without "realtime" the clock only moves when a test asks:  GET /sim?run=<seconds>
// Other test hooks:  /sim?foul=<tube>  /sim?block=<tube>  /sim?clear=1  /sim?ina=0|1
//                    /sim?volts=<v>  /sim?reboot=1  /sim?status=1
#include "Arduino.h"
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <fcntl.h>
#include <poll.h>
#include <chrono>
#include <thread>

namespace simw {
  uint64_t nowUs = 1000000;
  int pinLevel[40]; int pinIn[40]; int pinMv[40]; uint32_t pwmDuty[40]; int pwmBits[40];
  void (*isr[40])(void *); void *isrArg[40];
  double battVolts = 13.2, battAmps = 0;
  bool inaPresent = true; bool hiWater = false; bool warnLow = false; bool actInaPresent = true; double actAmps = 0;
  uint8_t ledMask = 0xFF;
  std::string dataDir = "/tmp/tunasim";
}
EspT ESP; SerialT Serial; WiFiT WiFi; LittleFST LittleFS; WireT Wire;

// ---- Preferences (file backed so a "reboot" keeps settings) ----
bool Preferences::begin(const char *ns, bool) {
  path = simw::dataDir + "/nvs_" + ns + ".bin"; kv.clear();
  FILE *f = fopen(path.c_str(), "rb"); if (!f) return true;
  for (;;) { uint32_t kl, vl; if (fread(&kl, 4, 1, f) != 1 || fread(&vl, 4, 1, f) != 1) break;
    std::string k(kl, 0), v(vl, 0); if (fread(&k[0], 1, kl, f) != kl || fread(&v[0], 1, vl, f) != vl) break; kv[k] = v; }
  fclose(f); return true;
}
void Preferences::save() {
  FILE *f = fopen(path.c_str(), "wb"); if (!f) return;
  for (auto &e : kv) { uint32_t kl = e.first.size(), vl = e.second.size(); fwrite(&kl, 4, 1, f); fwrite(&vl, 4, 1, f); fwrite(e.first.data(), 1, kl, f); fwrite(e.second.data(), 1, vl, f); }
  fclose(f);
}

// ---- the simulated plant ----
static const int SIM_PWM[6]  = {16, 17, 18, 19, 23, 25};
static const int SIM_FLOW[6] = {34, 35, 32, 13, 26, 4};
static const int SIM_CELL[3] = {36, 39, 33};
static void simCells(int n) { for (int d = 0; d < 3; d++) simw::pinMv[SIM_CELL[d]] = n > d ? 2720 : 0; }
static int ledOn[8], ledToggles[8], ledLast[8], ledSamples = 0;   // lights 0-5 tubes, 6 battery
static double flowGpm[6], phase[6], trueGal[6];
static bool fouled[6], blocked[6], airlocked[6], jammed[6];
static double meterGain[6] = {1, 1, 1, 1, 1, 1};
static double fullGpm[6] = {8.3, 8.0, 9.0, 8.3, 8.6, 8.2};
static int simPumps = 4;                 // pump outputs with a pump wired (the rest draw nothing and move no water)
static bool simMeters = true;            // flow meters fitted
static const double PULSES_PER_GAL_TRUE = 227.0;
static double runBudgetUs = 0; static bool realtime = false; static bool wantReboot = false;
static int buzzerOnTicks = 0;
// servo drive: 45 s full stroke at full speed, 0.2 A running free (12 V side), current climbs steeply once the
// feet touch (actSeat), 2.1 A stalled against either end or the well, 0.4 s break-away surge when released from tight
static double actPos = 0, actSeat = 0.6, actArmedSec = 0, actOnSec = 0, actStallSec = 0, actStallMax = 0, actBreak = 0, actFuseOut = 0;
static bool actJam = false, actTight = false; static int actViol = 0, actArmPrev = 0;

static void plantStep(double dtUs) {
  double dt = dtUs / 1e6, amps = 0.15;
  for (int i = 0; i < 6; i++) {
    int bits = simw::pwmBits[SIM_PWM[i]] ? simw::pwmBits[SIM_PWM[i]] : 10;
    double duty = simw::pwmDuty[SIM_PWM[i]] / (double)((1u << bits) - 1);
    if (i >= simPumps) duty = 0;
    double want = (duty < 0.12 || blocked[i] || airlocked[i] || jammed[i]) ? 0 : fullGpm[i] * duty;       // stalls below 12 %
    flowGpm[i] += (want - flowGpm[i]) * fmin(1.0, dt / 0.6);                  // 0.6 s water inertia
    trueGal[i] += flowGpm[i] * dt / 60.0;
    double hz = (fouled[i] || !simMeters) ? 0 : flowGpm[i] / 60.0 * PULSES_PER_GAL_TRUE * meterGain[i];
    phase[i] += hz * dt;
    if (phase[i] >= 1.0) { phase[i] -= 1.0; if (simw::isr[SIM_FLOW[i]]) simw::isr[SIM_FLOW[i]](simw::isrArg[SIM_FLOW[i]]); }
    double pa = 3.0 * (0.3 * duty + 0.7 * duty * duty * duty);
    if (airlocked[i]) pa *= 0.3;                       // impeller spinning in air: light load
    if (jammed[i]) pa = duty > 0.05 ? 7.0 * duty : 0;  // locked rotor
    amps += pa;
  }
  {
    int arm = simw::pinLevel[2];
    int bits = simw::pwmBits[5] ? simw::pwmBits[5] : 14;
    double us = simw::pwmDuty[5] * 20000.0 / (1u << bits);
    if (arm && !actArmPrev && (us < 1480 || us > 1520)) actViol++;          // must be at stop when power arrives
    actArmPrev = arm;
    double a = 0;
    if (arm) { actArmedSec += dt; actOnSec += dt; } else actOnSec = 0;
    if (arm && !actFuseOut) {
      a = 0.05;
      double off = (us - 1500) / 600.0; if (off > 1) off = 1; if (off < -1) off = -1;
      if (us > 600 && fabs(off) > 0.04 && actOnSec > 0.15) {
        if (off > 0) {
          if (actPos >= 1) a = 2.1;
          else { a = actPos > actSeat ? 0.25 + (actPos - actSeat) * 50 : 0.2; if (a >= 2.1) a = 2.1; else actPos += off * dt / 45; if (a > 1.0) actTight = true; }
          actBreak = 0;
        } else {
          if (actTight) { actTight = false; actBreak = 0.4; }
          if (actJam || actPos <= 0) a = 2.1;
          else { actPos += off * dt / 45; a = actBreak > 0 ? 1.6 : 0.2; }
          if (actBreak > 0) actBreak -= dt;
        }
      }
    }
    if (a >= 2.05) { actStallSec += dt; if (actStallSec > actStallMax) actStallMax = actStallSec; } else actStallSec = 0;
    simw::actAmps = a; amps += a;
  }
  simw::battAmps = amps;
  if (simw::pinLevel[14]) buzzerOnTicks++;
  ledSamples++;
  for (int p = 0; p < 7; p++) { int v = !((simw::ledMask >> p) & 1); ledOn[p] += v; if (v != ledLast[p]) ledToggles[p]++; ledLast[p] = v; }
}

// ---- tiny HTTP server ----
static std::string urldecode(const std::string &s) {
  std::string o; for (size_t i = 0; i < s.size(); i++) {
    if (s[i] == '+') o += ' ';
    else if (s[i] == '%' && i + 2 < s.size()) { o += (char)strtol(s.substr(i + 1, 2).c_str(), nullptr, 16); i += 2; }
    else o += s[i]; }
  return o;
}
static void parseArgs(const std::string &q, std::map<std::string, std::string> &args) {
  size_t p = 0; while (p < q.size()) { size_t e = q.find('&', p); if (e == std::string::npos) e = q.size();
    std::string kv = q.substr(p, e - p); size_t eq = kv.find('=');
    if (eq != std::string::npos) args[urldecode(kv.substr(0, eq))] = urldecode(kv.substr(eq + 1)); else if (!kv.empty()) args[urldecode(kv)] = "";
    p = e + 1; }
}
extern int g_port;
void WebServer::begin() {
  if (listenFd >= 0) return;
  port = g_port;
  listenFd = socket(AF_INET, SOCK_STREAM, 0); int one = 1; setsockopt(listenFd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
  sockaddr_in a{}; a.sin_family = AF_INET; a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); a.sin_port = htons(port);
  if (bind(listenFd, (sockaddr *)&a, sizeof a) || listen(listenFd, 16)) { perror("bind"); exit(1); }
  fcntl(listenFd, F_SETFL, O_NONBLOCK);
}
static std::string simHook(std::map<std::string, std::string> &a);
void WebServer::handleClient() {
  int c = accept(listenFd, nullptr, nullptr); if (c < 0) return;
  std::string req; char buf[4096]; size_t headEnd = std::string::npos; size_t need = 0;
  for (;;) { pollfd pf{c, POLLIN, 0}; if (poll(&pf, 1, 2000) <= 0) break; ssize_t n = read(c, buf, sizeof buf); if (n <= 0) break; req.append(buf, n);
    if (headEnd == std::string::npos) { headEnd = req.find("\r\n\r\n"); if (headEnd != std::string::npos) {
      size_t cl = req.find("Content-Length:"); if (cl == std::string::npos) cl = req.find("content-length:");
      need = (cl != std::string::npos && cl < headEnd) ? atoi(req.c_str() + cl + 15) : 0; } }
    if (headEnd != std::string::npos && req.size() >= headEnd + 4 + need) break; }
  if (headEnd == std::string::npos) { close(c); return; }
  size_t sp1 = req.find(' '), sp2 = req.find(' ', sp1 + 1);
  std::string method = req.substr(0, sp1), url = req.substr(sp1 + 1, sp2 - sp1 - 1), path = url, query;
  size_t qm = url.find('?'); if (qm != std::string::npos) { path = url.substr(0, qm); query = url.substr(qm + 1); }
  args.clear(); parseArgs(query, args); if (method == "POST") parseArgs(req.substr(headEnd + 4, need), args);
  outHead.clear(); outBody.clear(); outCode = 404; outType = "text/plain"; responded = false;
  if (path == "/sim") { outBody = simHook(args); outCode = 200; outType = "application/json"; }
  else { int m = method == "POST" ? HTTP_POST : HTTP_GET; bool hit = false;
    for (auto &r : routes) if (r.path == path && r.method == m) { r.fn(); hit = true; break; }
    if (!hit && notFound) notFound(); }
  std::string resp = "HTTP/1.1 " + std::to_string(outCode) + " X\r\nContent-Type: " + outType + "\r\nContent-Length: " + std::to_string(outBody.size()) + "\r\nConnection: close\r\n" + outHead + "\r\n" + outBody;
  size_t off = 0; while (off < resp.size()) { ssize_t n = write(c, resp.data() + off, resp.size() - off); if (n <= 0) break; off += n; }
  close(c);
}

static std::string simHook(std::map<std::string, std::string> &a) {
  if (a.count("run")) runBudgetUs += atof(a["run"].c_str()) * 1e6;
  if (a.count("foul")) fouled[atoi(a["foul"].c_str())] = true;
  if (a.count("block")) blocked[atoi(a["block"].c_str())] = true;
  if (a.count("clear")) for (int i = 0; i < 6; i++) { fouled[i] = blocked[i] = airlocked[i] = jammed[i] = false; meterGain[i] = 1; }
  if (a.count("air")) airlocked[atoi(a["air"].c_str())] = true;
  if (a.count("unair")) airlocked[atoi(a["unair"].c_str())] = false;
  if (a.count("jam")) jammed[atoi(a["jam"].c_str())] = true;
  if (a.count("water")) {             // ok: both floats closed; low: warning float open; cut: both open
    std::string w = a["water"];
    simw::warnLow = w != "ok"; simw::pinIn[15] = w == "cut" ? 1 : 0; }
  if (a.count("serial")) Serial.in += a["serial"] + "\n";
  if (a.count("gain") && a.count("tube")) meterGain[atoi(a["tube"].c_str())] = atof(a["gain"].c_str());
  if (a.count("leak")) simw::pinIn[27] = a["leak"] == "1" ? 0 : 1;
  if (a.count("cells")) simCells(atoi(a["cells"].c_str()));
  if (a.count("cellmv") && a.count("dock")) simw::pinMv[SIM_CELL[atoi(a["dock"].c_str())]] = atoi(a["cellmv"].c_str());   // 2720 dry cell, about 900 leaking, 0 none
  std::string leds = "[";
  for (int p = 0; p < 7; p++) {      // per light: fraction of time on, and flashes per second, since last asked
    char t[64]; double sec = ledSamples / 1000.0; snprintf(t, sizeof t, "[%.2f,%.2f],", ledSamples ? ledOn[p] / (double)ledSamples : 0, sec > 0 ? ledToggles[p] / 2.0 / sec : 0);
    leds += t; if (a.count("ledreset")) { ledOn[p] = 0; ledToggles[p] = 0; } }
  leds.back() = ']'; if (a.count("ledreset")) ledSamples = 0;
  if (a.count("pumps")) simPumps = atoi(a["pumps"].c_str());
  if (a.count("meters")) simMeters = a["meters"] == "1";
  if (a.count("ina")) simw::inaPresent = a["ina"] == "1";
  if (a.count("hiwater")) simw::hiWater = a["hiwater"] == "1";
  if (a.count("actina")) simw::actInaPresent = a["actina"] == "1";
  if (a.count("actseat")) actSeat = atof(a["actseat"].c_str());
  if (a.count("actjam")) actJam = a["actjam"] == "1";
  if (a.count("actfuse")) actFuseOut = a["actfuse"] == "0";
  if (a.count("actpos")) actPos = atof(a["actpos"].c_str());
  if (a.count("stallreset")) actStallMax = 0;
  if (a.count("volts")) simw::battVolts = atof(a["volts"].c_str());
  if (a.count("reboot")) wantReboot = true;
  char b[1400]; snprintf(b, sizeof b, "{\"act\":{\"pos\":%.4f,\"a\":%.2f,\"arm\":%d,\"us\":%d,\"viol\":%d,\"stall\":%.3f,\"armed\":%.3f},\"leds\":%s,\"pending\":%.3f,\"now\":%.3f,\"buzz\":%d,\"amps\":%.3f,\"flow\":[%.3f,%.3f,%.3f,%.3f,%.3f,%.3f],\"gal\":[%.4f,%.4f,%.4f,%.4f],\"duty\":[%u,%u,%u,%u,%u,%u]}",
    actPos, simw::actAmps, simw::pinLevel[2], (int)lround(simw::pwmDuty[5] * 20000.0 / (1u << (simw::pwmBits[5] ? simw::pwmBits[5] : 14))), actViol, actStallMax, actArmedSec, leds.c_str(), runBudgetUs / 1e6, simw::nowUs / 1e6, buzzerOnTicks, simw::battAmps, flowGpm[0], flowGpm[1], flowGpm[2], flowGpm[3], flowGpm[4], flowGpm[5],
    trueGal[0], trueGal[1], trueGal[2], trueGal[3],
    simw::pwmDuty[16], simw::pwmDuty[17], simw::pwmDuty[18], simw::pwmDuty[19], simw::pwmDuty[23], simw::pwmDuty[25]);
  return b;
}

void setup(); void loop();
int g_port = 8080;
int main(int argc, char **argv) {
  if (argc > 1) g_port = atoi(argv[1]);
  if (argc > 2) simw::dataDir = argv[2];
  realtime = argc > 3 && !strcmp(argv[3], "realtime");
  if (getenv("SIM_START_US")) simw::nowUs = strtoull(getenv("SIM_START_US"), nullptr, 10);
  if (getenv("SIM_INA")) simw::inaPresent = atoi(getenv("SIM_INA")) != 0;
  if (getenv("SIM_PUMPS")) simPumps = atoi(getenv("SIM_PUMPS"));
  if (getenv("SIM_METERS")) simMeters = atoi(getenv("SIM_METERS")) != 0;
  simw::actInaPresent = getenv("SIM_ACTINA") && atoi(getenv("SIM_ACTINA")) != 0;   // servo sensor only on racks with the drive
  for (int i = 0; i < 40; i++) simw::pinIn[i] = 1;
  simw::pinIn[15] = 0;                             // low-water cut float closed: water up
  if (getenv("SIM_WATER")) { std::string w = getenv("SIM_WATER"); simw::warnLow = w != "ok"; simw::pinIn[15] = w == "cut" ? 1 : 0; }
  simCells(2);                                     // docks 1 and 2 filled, dock 3 empty
  if (getenv("SIM_CELLS")) simCells(atoi(getenv("SIM_CELLS")));
  setup();
  auto wall = std::chrono::steady_clock::now();
  const double STEP = 1000;                      // 1 ms of simulated time per loop
  for (;;) {
    if (wantReboot) {                            // power cycle: PWM pins drop, firmware state is rebuilt
      wantReboot = false;
      for (int i = 0; i < 40; i++) { simw::pwmDuty[i] = 0; simw::pinLevel[i] = 0; }
      execv("/proc/self/exe", argv);
    }
    if (realtime) {
      auto t = std::chrono::steady_clock::now();
      double due = std::chrono::duration<double, std::micro>(t - wall).count();
      int steps = 0;
      while (due >= STEP && steps < 50) { simw::nowUs += (uint64_t)STEP; plantStep(STEP); loop(); due -= STEP; wall += std::chrono::microseconds((int)STEP); steps++; }
      if (!steps) { loop(); std::this_thread::sleep_for(std::chrono::microseconds(300)); }
    } else if (runBudgetUs > 0) {
      simw::nowUs += (uint64_t)STEP; runBudgetUs -= STEP; plantStep(STEP); loop();
    } else { loop(); std::this_thread::sleep_for(std::chrono::microseconds(200)); }
  }
}
