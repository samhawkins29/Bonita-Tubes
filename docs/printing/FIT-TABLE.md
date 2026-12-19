# Pro v1 fit table: every locking and mating joint (r6, 2026-12-19)

The numbers come straight from the CAD (`fit_table_source.py`) and were cross-checked against the full-assembly interference audit (`check_fits_source.py`, lever open and locked: no unintended contact). "Gap per side" is clearance on each side (radial for round parts). A negative gap is intended grip.

**29 of 29 checked joints pass.** Two joints depend on parts nobody has measured yet (DTP plugs, T800 pump) and are marked UNVERIFIED until you test them with the real parts.

r6 (after the coupon: lock seat had a little play): side crush ribs 0.2 → 0.3 mm per side, two new radial ribs against the tab tip (0.15 mm), notch floor gap 0.35 → 0.1 mm. These act only in the last ~2 mm of the drop, so slide-in, twist and unlock are unchanged (simulated). Retest with 00b (lock band only) and your old spigot.

r5c fixes made while building this table: M4 cross-bolt holes in the hub and collar opened from 0.25 to 0.4 radial, and the 3/8 in stud bore in the outer leg plugs opened from 0.24 to 0.39 radial (plate 04 and 05 files updated).

| Joint | Part A | A (mm) | Part B | B (mm) | Gap per side (mm) | Target (ASA, 0.6 nozzle) | Result | Measure on the coupon/parts |
|---|---|---|---|---|---|---|---|---|
| Twist lock body (foot→base, upper→head) | spigot OD | 108.00 | socket ID | 108.50 | +0.25 | 0.20-0.30 radial | PASS | Old spigot OD (3 places); C1 band ID |
| Twist lock tab width | tab width | 12.00 | slot width | 12.90 | +0.45 | 0.40-0.50 per side | PASS | Tab width on old spigot; slot width on C1 |
| Twist lock tab height | tab height | 6.00 | twist slot height | 6.70 | +0.35 | 0.30-0.45 each face | PASS | Tab height; slot height at outer wall on C1 |
| Twist lock tab tip | tab tip dia | 112.00 | slot bottom dia | 113.50 | +0.75 | >= 0.5 radial | PASS | - |
| Lock crush ribs (grip) | tab width | 12.00 | width between ribs | 11.40 | -0.30 (grip) | 0.25-0.35 interference per side (r6, after coupon play) | PASS | Width between the two ribs in a C1 notch |
| Lock radial ribs on tab tip (seat only) | tab tip dia | 112.00 | dia across ribs | 111.70 | -0.15 (grip) | 0.10-0.20 interference radial | PASS | - |
| Lock seat floor (locked, vertical) | tab bottom | - | notch floor | - | +0.10 | 0.05-0.15 | PASS | - |
| Lock drop (lift to unlock) | - | - | - | - | +3.00 | 3 mm | PASS | - |
| Carrier in frame bore | carrier dia | 19.15 | bore dia | 20.05 | +0.45 | 0.40-0.50 radial | PASS | C3 round body dia; C2 bore dia (side to side) |
| Carrier post in frame slot | post width | 12.00 | slot width | 12.90 | +0.45 | 0.40-0.50 per side | PASS | C3 post width; C2 slot width |
| Hub journal in frame centre hole | journal OD | 57.70 | hole dia | 58.50 | +0.40 | 0.35-0.45 radial (turning) | PASS | C4 OD; C5 ID |
| Hub collar on journal | journal OD | 57.70 | collar ID | 58.40 | +0.35 | 0.30-0.40 radial | PASS | C4 OD; C6 ID |
| Hub collar end play | - | - | - | - | +0.50 | 0.4-0.6 axial | PASS | - |
| Hub flange to upper tubes (turning) | flange dia | 94.80 | tube gap | - | +0.85 | >= 0.6 | PASS | - |
| 1/4 in 316 bolt in hub/link/carrier | bolt | 6.35 | hole | 7.05 | +0.35 | 0.30-0.40 radial | PASS | C7 big hole; bolt passes by hand |
| M4 cross-bolt in hub + collar | bolt | 4.00 | hole | 4.80 | +0.40 | 0.30-0.40 radial | PASS | - |
| 1/4 in nyloc in carrier pocket | nut AF (7/16 in) | 11.11 | pocket AF | 11.40 | +0.15 | 0.10-0.20 per flat (press) | PASS | - |
| M4 nut in collar pocket | nut AF | 7.00 | pocket AF | 7.30 | +0.15 | 0.10-0.20 per flat (press) | PASS | - |
| 3/4 in 316 leg tube in frame bore | tube OD | 19.05 | bore dia | 20.05 | +0.50 | 0.40-0.60 radial (grit) | PASS | Leg-bore block on plate 01 (when the tube arrives) |
| Leg plugs in 316 tube (epoxy) | plug OD | 15.25 | tube ID | 15.75 | +0.25 | 0.15-0.30 radial (epoxy) | PASS | Measure the real tube ID first |
| 3/8 in stud through outer leg plug | stud | 9.53 | bore | 10.30 | +0.39 | 0.30-0.45 radial | PASS | - |
| Lever key (1/2 in flat bar) in hub slot | bar width | 12.70 | slot | 13.20 | +0.25 | 0.20-0.30 per side (steel) | PASS | - |
| PVC pipe in foot/head sleeves (epoxy) | pipe OD | 107.06 | sleeve ID | 107.46 | +0.20 | 0.15-0.25 radial (epoxy) | PASS | Measure your pipe OD in 3 places |
| #8 screw through sleeves | screw | 4.17 | hole | 4.80 | +0.31 | 0.25-0.40 radial | PASS | C7 small hole |
| Overflow crown on 1-1/4 in PVC | pipe OD | 42.20 | crown socket | 42.70 | +0.25 | 0.20-0.30 radial | PASS | Measure the pipe OD |
| Centre adapter in base hole | adapter OD | 53.00 | hole | 54.00 | +0.50 | 0.40-0.60 radial | PASS | - |
| Bushing in base hole | bushing OD | 53.40 | hole | 54.00 | +0.30 | 0.25-0.40 radial (drop-in) | PASS | - |
| Overflow insert thread / wing nut | thread major dia | 28.00 | nut major dia | 28.80 | +0.40 | 0.30-0.45 radial (3 mm pitch) | PASS | Spin the wing nut on by hand |
| Nozzle insert snap bead in foot groove | bead r | 0.70 | groove r | 0.80 | -0.20 (grip) | 0.15-0.30 snap interference | PASS | Pushes in with a click, pulls out by hand |
| DTP plug pair in clip pocket | DTP04/DTP06 mated pair | not measured | pocket | 36.0 x 33.0 | ? | snug | UNVERIFIED | Push your real plug pair into the plate 01 clip |
| Tsunami T800 in pump cradle | pump body | not measured | cradle bore | 100.0 | ? | 0.5-1.5 radial | UNVERIFIED | Drop a real pump into 06a before printing 06b |
| StarBoard tube holes (hand cut) | upper tube OD | 108.6 | hole | 109.0 | +0.21 | sand to fit | NOTE | Cut on the line, sand until each tube drops in |

## How to check the coupon with calipers
1. Let the parts cool fully (20 min with the door shut). Trim any strings first.
2. Measure each "Measure" item 3 times around the part and write down the smallest reading for outside sizes and the largest for holes.
3. Work out the gap: (hole − pin) ÷ 2 for round fits, (slot − tab) ÷ 2 for flat fits.
4. If any gap is more than 0.1 mm away from the CAD value, send me the numbers. I'll adjust that one joint before the big plates. Don't sand or glue to make it fit.
5. Feel tests: C1 slides down, twists and pushes into the lock with light grip, no rattle. C3 slides in C2 without wobble. C4 turns in C5 without rocking. C6 slides onto C4. The bolt and screw pass through C7 by hand.
