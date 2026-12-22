# Bonita Bullets lean prototype L3: two oval tubes, pumps beside the cones (2026-12-22)

For a 21 in deep well (planning number, not measured). Two units hold four baits. **Checked in CAD only. Nothing printed or water-tested.** L1 and Ben's files are unchanged; this replaces L1 as the one to build.

3D model: https://claude.ai/artifact/6vXHbvYCu5rM6UK45twpLn (`viewer/` holds its files). Back-check against our docs: [BACK-CHECK.md](BACK-CHECK.md).

## Sizes
- Bait room: 18.8 in straight from nose to rim, 3.9 x 5.0 in oval. 18.5 in is the longest fish shape checked in CAD.
- Rim to lid 0.4 in, rubber feet 0.2 in. Unit is 8.8 in wide (10.6 in across the pump motors) and 8.1 in off the well wall.
- About 2 kg of ASA and 41 h per unit in PrusaSlicer at our speeds. Bambu Studio will give its own number.

## Where it is not the one-print idea
The printer stops at 325 mm, so each unit is two printed bodies: LOWER (base, cones, pump cradles, SeaSucker plate) and UPPER (a plain chimney). Each tube also has a small bolt-in straightener disc.

## Print order
1. `L3a_FIT_TEST_print_first.3mf` (6 pieces, ~100 g, ~3 h). Stop and test.
2. `L3b_LOWER_BODY_print_after_fit_test_passes.3mf` (~27 h).
3. `L3c_UPPER_BODY_AND_DISC_print_after_lower_fits.3mf` (~14 h). The first disc comes from the fit test.

## Fit test: what each piece is for
| Piece | Try it with | Pass |
|---|---|---|
| P1_pump_socket | pump barb cut 16 mm above the nut, with a sleeve of 3/4 ID x 1 in OD vinyl tube | pushes in fully by hand, does not wobble or drip |
| P2_SeaSucker_plate | a real 4.5 in SeaSucker with two 1/4-20 studs | both studs drop in, washers sit flat |
| P3 socket + P4 spigot | each other | slides together dry with slight play (0.30 mm a side, epoxy fills it) |
| P5_disc_post_nut + disc_1 | 1/4-20 nut and 1/4-20 x 1-1/2 flat head | nut drops in and does not spin, head sits flush |

Before cutting the pump barb, check three things on the real pump: distance from inlet face to outlet centre (drawn 42 mm, assumed), nut height (drawn 18 mm, assumed), and body width (94 mm on the data sheet).

## Bucket test before the body print
Lay the pump on its side in a bucket with its outlet pointing 25 degrees down, put it under water and switch on. Attwood's manual says outlet up and no dips, because trapped air can stop the pump priming. If it does not prime within a few seconds, roll it to let the air out. If only that works, the fix is a small vent hole at the top of the pump casing.

## Parts for one unit
2 Attwood T800 Mk2 pumps, 2 SeaSucker 4.5 in, 4 1/4-20 x 1-1/2 316 bolts with 8 washers, 4 plain nuts and 4 nylocs (cups), 2 1/4-20 x 1-1/2 316 flat heads with nuts (discs), 4 #8 x 1/4 316 screws (joint, never longer), 3/4 ID x 1 OD vinyl tube, 4 nylon cable ties up to 7.6 mm wide and about 15 in long, 4 rubber feet 5 mm thick, clear laminating epoxy, tether cord.

## Assembly
1. Sand every fish-side surface (cones, barrels, chimney, disc) 120 then 220. Two coats of clear epoxy. Keep it out of the pump sockets and screw holes. Cure a week, rinse well.
2. Bolt in the discs. Epoxy the upper body into the lower one, add the four #8 x 1/4 screws, wipe the inside seam smooth.
3. Push the sleeved pump barb into the socket. Two cable ties round each pump and through the base slots, outboard of the outlet nut.
4. Bolt on the cups, stick them on in air, tie the tether, stand the feet on the well floor. The floor must carry the weight.
5. Fill the well full first, keep the outlets under water, then switch the pumps on.

## How long four baits last with the boat's fill pump off
About 1.5 minutes before oxygen reaches the danger line (4 mg/L). Basis: 35 gal well, about 107 L of water left around the unit, four 18 in baits at 1.9 kg each, 1,300 mg/kg/h (just-caught skipjack, Gooding 1981), starting at 6.3 mg/L. It ignores air mixing at the surface. Recirculating moves water over the gills but does not add oxygen. Holding 5 mg/L would take about 34 GPM of fresh sea water by the same sums, so four fish this big are likely too many for one well. Fewer or smaller baits need proportionally less.
