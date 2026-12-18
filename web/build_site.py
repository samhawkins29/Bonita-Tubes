#!/usr/bin/env python3
"""Builds the iPhone web app (GitHub Pages) into _site/.

app.html is made from the Android app's bundled page (app/src/main/assets/index.html), so
Test mode and the bait picker stay identical on both phones. Served over https, that page
runs its built-in simulator on its own. This adds the home-screen tags, the blue theme the
Android app injects, and a Home link in the demo banner (a home-screen app has no back button).

Usage: python3 web/build_site.py [build id]
"""
import pathlib, re, shutil, sys

root = pathlib.Path(__file__).resolve().parent.parent
web, out = root / "web", root / "_site"
build = sys.argv[1] if len(sys.argv) > 1 else "dev"

if out.exists():
    shutil.rmtree(out)
shutil.copytree(web, out, ignore=shutil.ignore_patterns("build_site.py", "README.md"))

# Same colours as BLUE_CSS in MainActivity.java.
blue = (":root{--bg:#eef3fb;--card:#ffffff;--ink:#0a1f3d;--mute:#566a85;--line:#d3deee;"
        "--accent:#0b5fd1;--accent-ink:#ffffff;--track:#e0e8f5}"
        "@media (prefers-color-scheme: dark){:root{--bg:#061226;--card:#0d2140;--ink:#eef4ff;"
        "--mute:#9db0cc;--line:#213a61;--accent:#4f9dff;--accent-ink:#031530;--track:#17305a}}"
        "#bbHome{color:inherit;font-weight:700;margin-right:6px}")
head = ('<meta name="apple-mobile-web-app-capable" content="yes">\n'
        '<meta name="mobile-web-app-capable" content="yes">\n'
        '<meta name="apple-mobile-web-app-title" content="Bonita Bullets">\n'
        '<link rel="apple-touch-icon" href="icons/icon-180.png">\n'
        '<link rel="icon" href="icons/icon-192.png">\n'
        '<link rel="manifest" href="manifest.webmanifest">\n'
        '<style id="tt-blue">' + blue + '</style>\n')
tail = ('<script>var bb = document.getElementById("demo"); '
        'if (bb) bb.insertAdjacentHTML("afterbegin", \'<a id="bbHome" href="./">&#8249; Home</a>\');</script>\n'
        '<script>if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");</script>\n')

page = (root / "app/src/main/assets/index.html").read_text(encoding="utf-8")
page, n1 = re.subn(r"</head>", head + "</head>", page, count=1)
page, n2 = re.subn(r"</body>", tail + "</body>", page, count=1)
assert n1 == 1 and n2 == 1, "could not find </head> or </body> in the app page"
(out / "app.html").write_text(page, encoding="utf-8")

sw = out / "sw.js"
sw.write_text(sw.read_text().replace("BUILD_ID", re.sub(r"[^\w.-]", "", build)[:40]))
(out / ".nojekyll").write_text("")
print("built", out, "build", build)
