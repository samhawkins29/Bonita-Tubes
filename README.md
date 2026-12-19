# Bonita Bullets

Bonita Bullets are tuna tubes: a rack of flow-controlled tubes that sits in a live well and
keeps big live baits breathing. The product was first called Tuna Tubes, and a few fixed
names still say so: the download file `TunaTubes.apk`, the rack's Wi-Fi name
`TunaTubes-XXXX`, and the app's internal package name. Those stay as they are so that
updates install over the old app and phones still find the rack.

This is the Android app for the Bonita Bullets flow controller: gallons per minute on each tube,
per-tube flow control, bait presets, fish trials, logs and battery state, on your phone.

## Get the app on your phone

1. On the phone, open **https://github.com/samhawkins29/Bonita-Tubes/releases/latest**
2. Under **Assets**, tap **TunaTubes.apk**.
3. Open the downloaded file. The first time, Android asks to allow your browser to
   "install unknown apps". Allow it, go back, and tap **Install**.
4. If Play Protect says it does not recognise the app, choose **Install anyway**. That
   message appears for any app that does not come from the Play Store.

After that the app updates itself. Each time it opens with internet it checks this
repository's newest release, and if there is one it offers **Update now**, downloads it and
hands it to Android to install. **Check for updates** on the opening screen does the same
on demand. The first time, Android asks you to allow Bonita Bullets to install apps. Your
settings in the app are kept.

Needs Android 11 or newer.

## iPhone

iPhones cannot install apps from outside the App Store, so the iPhone version is a web app
you add to the Home Screen. Open **https://samhawkins29.github.io/Bonita-Tubes/** in Safari,
tap **Share**, then **Add to Home Screen**. It has **Open the rack** (the rack's own page at
`http://192.168.4.1`, after joining its `TunaTubes-XXXX` Wi-Fi) and **Test mode**, which
works with no signal. Its Test mode page is built from this repository's
`app/src/main/assets/index.html` by `web/build_site.py`, and `.github/workflows/pages.yml`
publishes it on every push to main. One-time setup: Settings > Pages > Source: GitHub Actions.

What the iPhone cannot do that the Android app does: join the rack's Wi-Fi by itself (join
it in Settings), keep the screen awake, save CSV logs straight to the phone (the rack page's
download links still work in Safari), and update itself (it simply loads the newest page).
From firmware 0.7.0 the rack page has the same blue theme and a home-screen icon.

## Using it

1. Power up the rack. Its control pod makes a Wi-Fi network named `TunaTubes-XXXX`.
2. Open the app and tap **Connect to rack**. The first time, type the rack's Wi-Fi password
   (it is `WIFI_PASS` in the firmware's `config.h`). Android then shows the rack it found.
   Tap it, then **Connect**.
3. The controls appear. The screen stays on while they are showing.

Next time the app remembers the rack. **Pick a different rack** searches again, which is
how you switch between the two pods of an 8 tube setup.

**Test mode (no rack needed)** shows the same controls running on simulated tubes.

The rack keeps running the pumps on its own. Closing the app, losing Wi-Fi or a flat
phone battery changes nothing in the well.

## Picking a flow for a bait

On each tube, the **Bait** list offers Off, Standby, and the bait species. Pick a species,
then a weight, and the tube holds the flow that fish needs. **Fish in** does the same and
starts a trial timer. How the flows are worked out, with sources, is in
[docs/bait-flow-table.md](docs/bait-flow-table.md). How the rack reports its own setup is
in [docs/rack-self-configuration.md](docs/rack-self-configuration.md).

## How it works

The controller is an ESP32 that serves its own control page at `http://192.168.4.1`
on its own Wi-Fi. The app is a thin native shell around that page:

- It joins the rack's Wi-Fi from inside the app.
- It ties itself to that Wi-Fi. A phone browser often fails here, because Android
  sees that the rack's network has no internet and sends requests over mobile data.
- It shows the page the rack serves, so the app always matches the firmware on the rack.
- It saves the flow log and trial log to the phone's Downloads folder and can share them.
- It lays a blue colour scheme over the page.

The built-in demo is a copy of the controller's page, in `app/src/main/assets/index.html`.
Replace it with the firmware's `ui/index.html` when the page changes.

The rack's Wi-Fi password is not stored in this code. The app asks for it once and keeps it
on the phone. If you change it in the firmware, set the new one under **Rack Wi-Fi password**.

## Building

GitHub builds the app. Nothing needs installing on a PC.

- Every push to `main` builds an APK, kept under the run's **Artifacts** on the Actions tab.
- Changing the number in the `VERSION` file and pushing to `main` publishes a Release
  with `TunaTubes.apk` attached.

Release builds are signed with a key held in the repository's Actions secret
`TT_KEYSTORE_B64` (Settings > Secrets and variables > Actions). Android
only lets a new version install over an old one when both carry the same key, so keep it.

To build on a PC instead: install Android Studio, open this folder, and run the `app` configuration.

## Printing the rack

Print order, what every printed part is for, and the Pro settings: [docs/printing/PRINT-ORDER.md](docs/printing/PRINT-ORDER.md).
Every print problem so far, with its cause, fix and the rule that prevents it: [docs/printing/PRINT-MISTAKES-LOG.md](docs/printing/PRINT-MISTAKES-LOG.md).
Every locking and mating joint with both dimensions, the gap and pass/fail: [docs/printing/FIT-TABLE.md](docs/printing/FIT-TABLE.md).
Print the fit coupon (plate 00) and dry the ASA before any big plate.
