# Flashing and first power-up (Bonita Bullets controller, firmware 0.8.0)

Board: ESP32 DevKit (ESP32-WROOM-32, 4 MB flash). Flash it on the bench, by USB,
**before** the brain goes into its sealed tube. After that, updates go over Wi-Fi.

## Files in the release zip

| File | Use it for |
|---|---|
| `firmware-merged.bin` | First flash by USB. One file, written at address `0x0`. Erases saved settings and logs. |
| `firmware.bin` | Later updates over Wi-Fi (bench page), or by USB at `0x10000`. Keeps settings. |
| `bootloader.bin`, `partitions.bin` | Only if you flash the parts separately (`0x1000`, `0x8000`). |

## First flash by USB (pick one way)

**A. In the browser, nothing to install (Chrome or Edge on a computer)**
1. Plug the ESP32 into the computer with a data USB cable.
2. Open https://espressif.github.io/esptool-js/ and press **Connect**; pick the board's port
   (CP210x or CH340). If it will not connect, hold the board's BOOT button while pressing Connect.
3. Under Flash Address put `0x0`, choose `firmware-merged.bin`, press **Program**.
4. When it says done, press the board's EN (reset) button.

**B. esptool on the command line**

    pip install esptool
    esptool --chip esp32 write-flash 0x0 firmware-merged.bin

**C. Arduino IDE (builds from source)**
Install "esp32 by Espressif Systems" 3.x in Boards Manager, open
`TunaTubeController/TunaTubeController.ino`, Board "ESP32 Dev Module", Partition Scheme
"Default 4MB with spiffs", Upload.

## Check it is alive (USB only, no 12 V yet)

1. Open a serial monitor at 115200 baud (Arduino IDE, or the "Console" in esptool-js).
   Press EN. It prints `Bonita Bullets controller 0.8.0 up ...`.
2. Type `help`, then `status`. Floats and sensors read "missing" until 12 V and the parts are wired; that is fine.
3. A phone should see Wi-Fi `TunaTubes-XXXX` (password `tightlines`).

## Bench bring-up, one part at a time

Join the Wi-Fi and open **http://192.168.4.1/bench** (or use the serial commands in brackets).
Press **Start bench mode** first (`bench on`). Automatic control stops.

1. **12 V on, pumps unplugged.** Scan I2C (`scan`): expect `0x20` (lights chip) and
   `0x40` (battery monitor), plus `0x41` if the auto-tighten servo board is fitted.
   Battery monitor volts should match a meter on the 12 V input within 0.1 V.
2. **Leak probe:** touch a wet finger across the two contacts in the tube. It must read WET.
3. **Floats:** lift each float by hand. "water up" when lifted, "DOWN / open" when hanging.
   Unplug a float: it must read DOWN (that is the fail-safe).
4. **Lights and buzzer:** tick each light, press Beep (`lights 127`, `buzz`).
5. **Each pump in a bucket of water:** Run 10 s at 30 %, then 100 % (`pump 1 100 10`).
   The pump should ramp up over about 6 s, its meter should count pulses, and the battery
   current should rise by about 3 A at full power (Attwood T800).
   Then lift that pump out and run it **dry for 2 s** (`pump 1 100 2 dry`) and note the
   current. Dry current divided by wet current should be well under 0.45; if it is not,
   set "Air-lock below share of normal current" in Setup between the two.
6. **Servo (Pro racks):** End bench mode, then Tighten / Release on the bench page.
7. Press **End bench mode** (`bench off`), then Setup > This rack > **Detect again**
   with all pumps in water. It should find 4 pumps and 4 meters.

Bench mode ends by itself after 10 minutes with nobody there.

## Updating later, over Wi-Fi (brain sealed)

1. Join `TunaTubes-XXXX`, open http://192.168.4.1/bench.
2. Under "Firmware update over Wi-Fi" pick **firmware.bin** (not the merged file), press Upload.
3. Keep the page open about 30 s. The controller checks the file, restarts on the new
   version and keeps its settings. A bad or cut-off upload is refused and the old firmware stays.
   Pumps keep running during the upload and restart within a few seconds afterwards.

If a version's change log says "settings layout changed", settings return to defaults after
the update; the rack finds its own setup again at the next power-up.
