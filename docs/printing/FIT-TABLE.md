# Bonita Bullets Pro v1 fit table: every slot, channel, lock and bolt (r8, 2026-12-19)

Every number is read from the CAD in `tuna-tubes/v3/` and cross-checked three ways: the full-rack interference audit (50 parts, lever locked and open and at six lever angles: only the intended crush-rib grips touch), a twist-lock motion simulation (slide 0, twist 0, grip only in the last 2 mm of the drop), and a new layer-by-layer check that every mating face is actually printed on something.

**40 joints. 11 were changed in r8. 2 cannot pass until a real bought part is tried (DTP plug, T800 pump). Nothing fails on paper.**

"Gap" is per side (radial for round parts). A negative gap is intended grip from crush ribs. On the two PVC joints the rib tips are drawn just clear of the pipe because the printed ring shrinks onto them. "Expected as printed" is my estimate, not a measurement: ASA shrink 0.4 % (+-0.2 %), printed holes come out 0.05-0.25 mm small on diameter, outside faces 0-0.10 mm big, on the 0.6 nozzle at 0.30 mm layers. Printed-on-printed joints shrink together. Printed-on-bought joints (PVC pipe, 316 tube, StarBoard) do not, which is where r7 was wrong.

"Coupon" says what has been proven on a real print. MEASURED = you tested it. OPEN = piece on plate 00 (K1-K12), 00b or 00c that proves it. Only the twist lock body is proven so far.

| Joint | Part A | A (mm) | Part B | B (mm) | CAD gap per side | Expected as printed | Target (ASA, 0.6 nozzle) | Result | Coupon status |
|---|---|---|---|---|---|---|---|---|---|
| Twist lock body (foot to base, upper to head) | spigot OD | 108.00 | socket ID | 108.50 | +0.25 | +0.15 to +0.30 | 0.20-0.30 radial | PASS | MEASURED r5: fits well |
| Twist lock tab width | tab | 12.00 | slot | 12.90 | +0.45 | +0.35 to +0.50 | 0.40-0.50 per side | PASS | MEASURED r4/r5: slides |
| Twist lock tab height | tab | 6.00 | twist slot | 6.70 | +0.35 | +0.20 to +0.40 | 0.30-0.45 each face | PASS | MEASURED r4/r5 |
| Twist lock tab tip | tip dia | 112.00 | slot bottom dia | 113.50 | +0.75 | +0.6 to +0.8 | >= 0.5 radial | PASS | - |
| Lock side crush ribs (grip) | tab | 12.00 | between ribs | 11.40 | -0.30 grip | -0.25 to -0.40 | 0.25-0.35 grip per side | PASS on paper | OPEN: plate 00b + old spigot |
| Lock radial tip ribs (seat only) | tip dia | 112.00 | across ribs | 111.70 | -0.15 grip | -0.10 to -0.25 | 0.10-0.20 grip | PASS on paper | OPEN: plate 00b |
| Lock seat floor (locked) | tab bottom | - | notch floor | - | +0.10 | 0 to +0.15 | 0.05-0.15 | PASS on paper | OPEN: plate 00b |
| Spigot tip lead-in (r8) | tip chamfer | 0.8 x 45 deg | socket mouth | - | - | brim and first-layer flare stay inside the chamfer | chamfer on every bed-side entry | FIXED r8 | 01 or 11a |
| Upper tube shoulder on brace frame (r8) | 45 deg cone | - | frame countersink | 2.5 x 45 deg | +0.40 vertical | +0.2 to +0.5 | 0.3-0.5 (tube must not rattle up and down) | FIXED r8 (was a 3 mm flat ledge printed in mid-air, 1.0 gap) | 11a in 03 |
| Carrier in frame bore | carrier dia | 19.15 | bore dia | 20.05 | +0.45 | +0.30 to +0.50 | 0.40-0.50 radial | PASS | OPEN: K2 in K1 (K3 = tight 0.30 bracket) |
| Carrier post in frame slot | post | 12.00 | slot | 12.90 | +0.45 | +0.35 to +0.50 | 0.40-0.50 per side | PASS | OPEN: K2 in K1 |
| Carrier print face (r8) | flat on -y side | 0.8 deep | bore wall | - | - | flat faces away from the lock stop | part must sit on the bed | FIXED r8 (sliding body floated 4.4 mm above the bed) | K2 prints the same way |
| Hub journal in frame centre hole | journal OD | 57.70 | hole | 58.50 | +0.40 | +0.25 to +0.45 | 0.35-0.45 radial (turning) | PASS | OPEN: K4 in K5 |
| Hub collar on journal | journal OD | 57.70 | collar ID | 58.40 | +0.35 | +0.20 to +0.40 | 0.30-0.40 radial | PASS | OPEN: K6 on K4 |
| Hub collar end play | - | - | - | - | +0.50 | +0.4 to +0.6 | 0.4-0.6 axial | PASS | - |
| Hub lower flange ring on journal (r8, new part) | journal OD | 57.70 | ring ID | 58.20 | +0.25 | +0.10 to +0.30 | 0.20-0.30 radial (slip on, bolted, does not turn on the hub) | PASS on paper | OPEN: K7 on K4 |
| Hub ring against hub shoulder (r8) | shoulder | 2.0 wide | ring top face | - | 0 (seated) | seated | flat seat, clamped by 4 bolts | PASS | - |
| Hub flange to upper tubes (turning) | flange dia | 94.80 | tube gap | - | +0.85 | +0.7 to +0.9 | >= 0.6 | PASS | - |
| 1/4 in 316 bolt in hub, ring, link, carrier | bolt | 6.35 | hole | 7.05 | +0.35 | +0.22 to +0.33 | 0.30-0.40 radial | PASS | OPEN: K8 |
| 1/4 in nyloc in hub slot and carrier pocket | nut AF 7/16 in | 11.11 | slot AF | 11.40 | +0.15 | +0.05 to +0.15 | 0.10-0.20 per flat (captive) | PASS | OPEN: K8 hex pocket |
| M4 cross-bolt in hub + collar | bolt | 4.00 | hole | 4.80 | +0.40 | +0.28 to +0.38 | 0.30-0.40 radial | PASS | OPEN: K8 |
| M4 nut in collar pocket | nut AF | 7.00 | pocket AF | 7.30 | +0.15 | +0.05 to +0.15 | 0.10-0.20 per flat | PASS | OPEN: K8 |
| 3/4 in 316 leg tube in frame bore | tube OD | 19.05 | bore | 20.05 | +0.50 | +0.38 to +0.48 (bought tube does not shrink) | 0.40-0.60 radial (grit) | PASS | OPEN: K1 with the real tube |
| Leg plug in 316 tube (r8) | plug core / ribs | 14.85 / 15.75 | tube ID | 15.75 nominal (welded tube 15.4-16.1) | +0.45 core, 0 at ribs | ribs crush 0 to 0.2; epoxy fills the rest | centred by 4 crush ribs, epoxy bond | FIXED r8 (plain 15.25 plug could jam or rattle) | OPEN: K11 in the real tube |
| 3/8 in stud through outer leg plug | stud | 9.53 | bore | 10.30 | +0.39 | +0.27 to +0.37 | 0.30-0.45 radial | PASS | OPEN: K8 |
| Lever key (1/2 in flat bar) in hub slot (r8) | bar | 12.70 | slot | 13.40 | +0.35 | +0.22 to +0.33 | 0.20-0.35 per side on steel | FIXED r8 (13.2 would print about 0.12) | OPEN: K8 key slot |
| PVC pipe in foot and head sleeves (r8) | pipe OD | 107.06 (D3034 allows +-0.23) | sleeve ID / across ribs | 108.26 / 107.26 | +0.60 wall, +0.10 at rib tips | wall +0.25 to +0.55; rib tips grip about 0.1 (0 to 0.3) once the ring shrinks | pipe pushes on by hand against 6 crush ribs, epoxy fills the gap | FIXED r8 (0.20 would print as a 0.1-0.2 press on a 107 mm ring) | OPEN: K9 on your real pipe |
| #8 screw through sleeves | screw | 4.17 | hole | 4.80 | +0.31 | +0.2 to +0.3 | 0.25-0.40 radial | PASS | OPEN: K8 |
| Overflow crown on 1-1/4 in PVC (r8) | pipe OD | 42.20 | socket / across ribs | 43.10 / 42.30 | +0.45 wall, +0.05 at rib tips | wall +0.3; rib tips grip 0 to 0.15 once the ring shrinks | push-on snug, cannot float off | FIXED r8 (0.25 plain could print tight) | OPEN: K10 on your real pipe |
| Centre adapter in base hole | adapter OD | 53.00 | hole | 54.00 | +0.50 | +0.4 to +0.5 | 0.40-0.60 radial | PASS | - |
| Bushing in base hole | bushing OD | 53.40 | hole | 54.00 | +0.30 | +0.2 to +0.3 | 0.25-0.40 radial (drop-in) | PASS | - |
| Overflow insert thread / wing nut | thread major | 28.00 | nut major | 28.80 | +0.40 | +0.25 to +0.40 | 0.30-0.45 radial (3 mm pitch) | PASS on paper | OPEN: X3 + X4 on plate 00c |
| Nozzle insert snap bead in foot groove | bead r | 0.70 | groove r | 0.80 | -0.20 grip | unknown: the bead starts as a small overhang | 0.15-0.30 snap | PASS on paper | OPEN: X2 in X1 on plate 00c |
| Pump cradle tongue under base (r8) | tongue | - | pocket roof | - | +1.0 vertical | +0.4 to +0.9 (22 x 26 mm bridge sags) | >= 0.4 after bridge sag | FIXED r8 (0.4 left no room for sag) | 06a |
| M5 nut in top-plate post slot (r8) | M5 hex nut | 8.0 AF x 4.0 (up to 4.7 for some makes) | slot | 8.5 x 5.0 | +0.25 flats, +0.5 height | +0.15 flats, +0.2 to +0.4 height | nut slides in by hand, cannot spin | FIXED r8 (4.0 slot had zero height margin) | OPEN: K8 |
| M5 thumb screw through StarBoard (r8) | screw | 5.00 | hole in plate | 7.00 (9/32 in drill) | +1.00 | +1.0 (StarBoard does not shrink; frame under the posts shrinks about 0.6) | >= 0.8 radial, or mark the holes from the posts | FIXED r8 (5.5 holes left 0.25) | drill last |
| Top-plate post foot on frame (r8) | post fillet | clipped to 26 mm foot | - | - | - | no 6.5 mm overhang | no unsupported fillet | FIXED r8 | 08a |
| StarBoard tube holes (hand cut) | upper tube OD | 108.6 | hole | 110.0 | +0.70 | +0.7 to +0.9 | 0.5-1.0 (cone flange centres the tube) | PASS (old table said 109.0: that row was stale) | cut on the line |
| DTP plug pair in clip pocket | DTP04/DTP06 pair | not measured | pocket | 36.0 x 33.0 | ? | ? | snug | UNVERIFIED | push the real plug pair into the plate 01 clip |
| Tsunami T800 in pump cradle | pump body | 94 wide (Attwood datasheet), not measured | cradle bore | 100.0 | about +3 | ? | 0.5-1.5 radial | UNVERIFIED (looks loose on the datasheet number) | drop a real pump into 06a before printing 06b |

## Coupon plate 00 (12 pieces, about 50 g, my estimate 1.2 h; Bambu Studio gives the real time)
Every piece is printed in the same direction as the real part it stands for.

| Piece | What it is | Test |
|---|---|---|
| K1 | Slice of the brace frame leg bore and slot | K2 slides through with no wobble; the real 3/4 in tube slides through |
| K2 | Carrier slice as designed (0.45 gap) | Smooth in K1, post runs in the slot |
| K3 | Carrier slice, tight version (0.30 gap, has a notch) | Tells us which way to move if K2 is loose or tight |
| K4 | Hub journal slice | Turns freely in K5 without rocking |
| K5 | Frame centre hole ring | See K4 |
| K6 | Hub collar ring | Slides onto K4 with light resistance |
| K7 | Hub lower flange ring slice (new part) | Slips onto K4 by hand, no rattle |
| K8 | Gauge bar for bolts, nuts and the lever key | 1/4-20 bolt, #8 screw, M5 screw, M4 bolt and 3/8 stud pass by hand; M5 nut slides into its slot; nyloc and M4 nut press into their hex pockets; 1/2 in flat bar slides in the key slot |
| K9 | Ring of the 4 in PVC sleeve with crush ribs | Pushes onto your real SDR 35 pipe by hand and stays put |
| K10 | Overflow crown socket ring | Pushes onto your real 1-1/4 in PVC and stays put |
| K11 | Leg plug stub | Pushes into the real 3/4 in tube, centred, no rattle |
| K12 | 150.00 mm shrink bar | Measure the length with calipers. This one number tells me the real shrink |

Plate 00b (lock band only) retests the r6 lock seat with your old spigot. Plate 00c (optional, about 26 g) tests the nozzle insert snap (X2 in X1) and the overflow thread (X4 on X3).

## How to check with calipers
1. Let the parts cool fully (20 min with the door shut). Trim strings first.
2. K12 length first. Then each pair: smallest reading for outside sizes, largest for holes, 3 places each.
3. Gap = (hole - pin) / 2 for round fits, (slot - tab) / 2 for flat fits.
4. If a gap is more than 0.1 mm from the "expected" column, or a feel test fails, send the numbers. I change that one joint before the big plates. Don't sand or glue to make it fit.
