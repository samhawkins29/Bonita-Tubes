# Bonita Tubes

Android app for the tuna tube flow controller: gallons per minute on each tube,
per-tube flow control, bait presets, fish trials, logs and battery state, on your phone.

## Get the app on your phone

1. On the phone, open **https://github.com/samhawkins29/Bonita-Tubes/releases/latest**
2. Under **Assets**, tap **TunaTubes.apk**.
3. Open the downloaded file. The first time, Android asks to allow your browser to
   "install unknown apps". Allow it, go back, and tap **Install**.
4. If Play Protect says it does not recognise the app, choose **Install anyway**. That
   message appears for any app that does not come from the Play Store.

To update later, download the newest TunaTubes.apk the same way and install it over the
old one. Your settings in the app are kept.

Needs Android 11 or newer.

## Using it

1. Power up the rack. Its control pod makes a Wi-Fi network named `TunaTubes-XXXX`.
2. Open the app and tap **Connect to rack**. The first time, type the rack's Wi-Fi password
   (it is `WIFI_PASS` in the firmware's `config.h`). Android then shows the rack it found.
   Tap it, then **Connect**.
3. The controls appear. The screen stays on while they are showing.

Next time the app remembers the rack. **Pick a different rack** searches again, which is
how you switch between the two pods of an 8 tube setup.

**Try the demo** shows the same controls running on simulated tubes, with no rack needed.

The rack keeps running the pumps on its own. Closing the app, losing Wi-Fi or a flat
phone battery changes nothing in the well.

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

Release builds are signed with a key held in the repository's Actions secrets
(`TT_KEYSTORE_B64`, `TT_KEYSTORE_PASSWORD`, `TT_KEY_ALIAS`, `TT_KEY_PASSWORD`). Android
only lets a new version install over an old one when both carry the same key, so keep it.

To build on a PC instead: install Android Studio, open this folder, and run the `app` configuration.
