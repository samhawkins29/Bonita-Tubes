#!/usr/bin/env python3
"""Rebuild TunaTubeController/web_ui.h from ui/index.html and ui/icons/apple-touch-icon.png,
and TunaTubeController/bench_ui.h from ui/bench.html.
Run:  python3 make_web_ui.py"""
import pathlib
here = pathlib.Path(__file__).resolve().parent
html = (here / "ui" / "index.html").read_text(encoding="utf-8")
icon = (here / "ui" / "icons" / "apple-touch-icon.png").read_bytes()   # 180 x 180, for "Add to Home Screen" on iPhone
delim = "TUNAUI"
assert (")" + delim + '"') not in html
rows = [", ".join("0x%02x" % b for b in icon[k:k + 20]) for k in range(0, len(icon), 20)]
out = ("// Generated from ui/index.html and ui/icons/apple-touch-icon.png by make_web_ui.py. Edit those, not this file.\n"
       "#pragma once\n#include <Arduino.h>\n"
       "static const char WEB_UI[] PROGMEM = R\"" + delim + "(" + html + ")" + delim + "\";\n"
       "static const uint8_t TOUCH_ICON[] PROGMEM = {\n  " + ",\n  ".join(rows) + "\n};\n")
(here / "TunaTubeController" / "web_ui.h").write_text(out, encoding="utf-8")
print("web_ui.h written,", len(html), "bytes of HTML,", len(icon), "bytes of icon")

# Bench test page, served at /bench (firmware only, not part of the app)
bench = (here / "ui" / "bench.html").read_text(encoding="utf-8")
assert (")BENCHUI\"") not in bench
(here / "TunaTubeController" / "bench_ui.h").write_text(
    "// Generated from ui/bench.html by make_web_ui.py. Edit that, not this file.\n"
    "#pragma once\n#include <Arduino.h>\n"
    "static const char BENCH_UI[] PROGMEM = R\"BENCHUI(" + bench + ")BENCHUI\";\n", encoding="utf-8")
print("bench_ui.h written,", len(bench), "bytes of HTML")
