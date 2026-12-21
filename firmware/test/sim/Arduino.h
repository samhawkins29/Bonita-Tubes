// Minimal PC stand-in for the ESP32 Arduino API, just enough to run main.cpp
// unmodified against a simulated pump/flow-meter/battery. Test use only.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <string>
#include <map>
#include <vector>
#include <functional>

#define ESP_ARDUINO_VERSION_MAJOR 3
#define IRAM_ATTR
#define PROGMEM
#define INPUT 1
#define INPUT_PULLUP 5
#define INPUT_PULLDOWN 9
#define OUTPUT 2
#define OUTPUT_OPEN_DRAIN 0x12
#define HIGH 1
#define LOW 0
#define FALLING 2
#define ADC_11db 3
#define WIFI_AP 2
#define HTTP_GET 1
#define HTTP_POST 2
#define CONTENT_LENGTH_UNKNOWN ((size_t)-1)
#define FILE_READ "r"
#define FILE_APPEND "a"

// ---- simulated world (defined in sim_main.cpp) ----
namespace simw {
  extern uint64_t nowUs;
  extern int pinLevel[40];
  extern int pinIn[40]; extern int pinMv[40]; extern bool hiWater; extern bool warnLow; extern bool actInaPresent; extern double actAmps;
  extern uint32_t pwmDuty[40];
  extern int pwmBits[40];
  extern void (*isr[40])(void *);
  extern void *isrArg[40];
  extern double battVolts, battAmps;
  extern bool inaPresent;
  extern uint8_t ledMask;      // PCF8574 output latch, as the firmware wrote it (active low)
  extern std::string dataDir;
}

inline uint32_t millis() { return (uint32_t)(simw::nowUs / 1000); }
inline uint32_t micros() { return (uint32_t)simw::nowUs; }
inline void delay(uint32_t) {}
inline void delayMicroseconds(uint32_t) {}
inline void pinMode(int, int) {}
inline void digitalWrite(int pin, int v) { simw::pinLevel[pin] = v; }
inline int digitalRead(int pin) { return simw::pinIn[pin]; }
inline int digitalPinToInterrupt(int p) { return p; }
inline void attachInterruptArg(int pin, void (*fn)(void *), void *arg, int) { simw::isr[pin] = fn; simw::isrArg[pin] = arg; }
inline void noInterrupts() {}
inline void interrupts() {}
inline void analogSetPinAttenuation(int, int) {}
inline uint32_t analogReadMilliVolts(int pin) { return (uint32_t)simw::pinMv[pin]; }
inline bool ledcAttach(int pin, uint32_t, int bits) { simw::pwmBits[pin] = bits; return true; }
inline void ledcWrite(int pin, uint32_t v) { simw::pwmDuty[pin] = v; }

class String {
 public:
  std::string s;
  String() {}
  String(const char *c) : s(c ? c : "") {}
  String(const std::string &c) : s(c) {}
  String(char c) : s(1, c) {}
  String(int v) : s(std::to_string(v)) {}
  String(unsigned int v) : s(std::to_string(v)) {}
  String(long v) : s(std::to_string(v)) {}
  String(unsigned long v) : s(std::to_string(v)) {}
  String(float v, unsigned int dec = 2) { char b[48]; snprintf(b, sizeof b, "%.*f", (int)dec, (double)v); s = b; }
  String(double v, unsigned int dec = 2) { char b[48]; snprintf(b, sizeof b, "%.*f", (int)dec, v); s = b; }
  unsigned length() const { return (unsigned)s.size(); }
  const char *c_str() const { return s.c_str(); }
  void reserve(unsigned n) { s.reserve(n); }
  char operator[](unsigned i) const { return s[i]; }
  String &operator+=(const String &o) { s += o.s; return *this; }
  String &operator+=(const char *o) { s += o; return *this; }
  String &operator+=(char c) { s += c; return *this; }
  bool operator==(const char *o) const { return s == o; }
  bool operator==(const String &o) const { return s == o.s; }
  bool endsWith(const char *e) const { size_t n = strlen(e); return s.size() >= n && s.compare(s.size() - n, n, e) == 0; }
  void remove(unsigned idx) { if (idx < s.size()) s.erase(idx); }
  long toInt() const { return atol(s.c_str()); }
  float toFloat() const { return (float)atof(s.c_str()); }
};
inline String operator+(const String &a, const String &b) { return String(a.s + b.s); }
inline String operator+(const String &a, const char *b) { return String(a.s + b); }
inline String operator+(const char *a, const String &b) { return String(std::string(a) + b.s); }

struct EspT { uint64_t getEfuseMac() { return 0x3F9A00000000ULL; } };
extern EspT ESP;
struct SerialT {
  std::string in;                 // test hook /sim?serial=... queues a line here
  void begin(int) {}
  int available() { return (int)in.size(); }
  int read() { if (in.empty()) return -1; int c = (unsigned char)in[0]; in.erase(0, 1); return c; }
  template <class... A> void printf(const char *f, A... a) { ::printf(f, a...); fflush(stdout); }
};
extern SerialT Serial;

struct IPAddress { String toString() const { return String("127.0.0.1"); } };
struct WiFiT { void mode(int) {} bool softAP(const char *, const char *) { return true; } IPAddress softAPIP() { return IPAddress(); } };
extern WiFiT WiFi;
struct DNSServer { void start(int, const char *, IPAddress) {} void processNextRequest() {} };

class Preferences {
  std::map<std::string, std::string> kv; std::string path;
  void save();
 public:
  bool begin(const char *ns, bool);
  size_t getBytesLength(const char *k) { return kv.count(k) ? kv[k].size() : 0; }
  size_t getBytes(const char *k, void *buf, size_t n) { if (!kv.count(k)) return 0; memcpy(buf, kv[k].data(), n); return n; }
  size_t putBytes(const char *k, const void *buf, size_t n) { kv[k] = std::string((const char *)buf, n); save(); return n; }
  uint32_t getUInt(const char *k, uint32_t d) { uint32_t v = d; if (kv.count(k) && kv[k].size() == 4) memcpy(&v, kv[k].data(), 4); return v; }
  size_t putUInt(const char *k, uint32_t v) { kv[k] = std::string((const char *)&v, 4); save(); return 4; }
  float getFloat(const char *k, float d) { float v = d; if (kv.count(k) && kv[k].size() == 4) memcpy(&v, kv[k].data(), 4); return v; }
  size_t putFloat(const char *k, float v) { kv[k] = std::string((const char *)&v, 4); save(); return 4; }
};

class File {
 public:
  FILE *f = nullptr;
  File() {}
  File(FILE *x) : f(x) {}
  operator bool() const { return f != nullptr; }
  size_t println(const String &l) { fputs(l.c_str(), f); fputs("\r\n", f); return l.length() + 2; }
  size_t size() { long p = ftell(f); fseek(f, 0, SEEK_END); long e = ftell(f); fseek(f, p, SEEK_SET); return (size_t)e; }
  int available() { long p = ftell(f); fseek(f, 0, SEEK_END); long e = ftell(f); fseek(f, p, SEEK_SET); return (int)(e - p); }
  size_t readBytes(char *b, size_t n) { return fread(b, 1, n, f); }
  void close() { if (f) fclose(f); f = nullptr; }
};
struct LittleFST {
  std::string p(const char *x) { return simw::dataDir + x; }
  bool begin(bool) { return true; }
  File open(const char *path, const char *mode) { return File(fopen(p(path).c_str(), mode)); }
  bool exists(const char *path) { FILE *f = fopen(p(path).c_str(), "r"); if (f) fclose(f); return f != nullptr; }
  bool remove(const char *path) { return ::remove(p(path).c_str()) == 0; }
  bool rename(const char *a, const char *b) { return ::rename(p(a).c_str(), p(b).c_str()) == 0; }
};
extern LittleFST LittleFS;

// I2C bus with an optional simulated INA226 at 0x40
struct WireT {
  uint8_t reg = 0; std::vector<uint8_t> tx; uint8_t rx[2]; int rxi = 0; uint8_t addr = 0;
  void begin(int, int) {}
  void end() {}
  void setTimeOut(int) {}
  void beginTransmission(uint8_t a) { addr = a; tx.clear(); }
  void write(uint8_t b) { tx.push_back(b); }
  int endTransmission() {
    if (addr == 0x20) { if (!tx.empty()) simw::ledMask = tx[0]; return 0; }
    if (addr == 0x41) { if (!simw::actInaPresent) return 2; if (!tx.empty()) reg = tx[0]; return 0; }
    if (!simw::inaPresent || addr != 0x40) return 2;
    if (!tx.empty()) reg = tx[0];
    return 0; }
  int requestFrom(int a, int n) {
    if (a == 0x20) { uint8_t v = simw::hiWater ? (simw::ledMask & 0x7F) : (simw::ledMask | 0x80);
      if (!(simw::ledMask & 0x20)) v &= ~0x20;            // pin driven low as a light: reads low
      else if (!simw::warnLow) v &= ~0x20;                // input: warning float closed (water up) pulls it low
      rx[0] = v; rxi = 0; return n; }
    if (a == 0x41) { if (!simw::actInaPresent) return 0;
      uint16_t q = reg == 0xFE ? 0x5449 : reg == 0x01 ? (uint16_t)(int16_t)lround(simw::actAmps * 0.010 / 2.5e-6) : 0;
      rx[0] = q >> 8; rx[1] = q & 0xFF; rxi = 0; return n; }
    if (!simw::inaPresent || a != 0x40) return 0;
    uint16_t v = 0;
    if (reg == 0xFE) v = 0x5449;
    else if (reg == 0x02) v = (uint16_t)lround(simw::battVolts / 0.00125);
    else if (reg == 0x01) v = (uint16_t)(int16_t)lround(simw::battAmps * 0.002 / 2.5e-6);   // 2 milliohm shunt
    rx[0] = v >> 8; rx[1] = v & 0xFF; rxi = 0; return n;
  }
  uint8_t read() { return rx[rxi++ & 1]; }
};
extern WireT Wire;

class WebServer {
 public:
  typedef std::function<void()> Fn;
  struct Route { std::string path; int method; Fn fn; };
  std::vector<Route> routes; Fn notFound;
  std::map<std::string, std::string> args;
  std::string outHead, outBody; int outCode = 0; std::string outType; bool responded = false;
  int listenFd = -1; int port;
  WebServer(int p) : port(p) {}
  void on(const char *path, int method, Fn fn) { routes.push_back({path, method, fn}); }
  void onNotFound(Fn fn) { notFound = fn; }
  void begin();
  void handleClient();
  String arg(const char *k) { return args.count(k) ? String(args[k]) : String(); }
  bool hasArg(const char *k) { return args.count(k) > 0; }
  void sendHeader(const String &k, const String &v) { outHead += k.s + ": " + v.s + "\r\n"; }
  void setContentLength(size_t) {}
  void send(int code, const char *type, const String &body) { outCode = code; outType = type; outBody += body.s; responded = true; }
  void send_P(int code, const char *type, const char *body) { send(code, type, String(body)); }
  void send_P(int code, const char *type, const char *body, size_t n) { outCode = code; outType = type; outBody.append(body, n); responded = true; }
  void sendContent(const String &c) { outBody += c.s; }
  void sendContent(const char *b, size_t n) { outBody.append(b, n); }
  struct Client { bool connected() { return true; } void stop() {} };
  Client client() { return Client(); }
};
