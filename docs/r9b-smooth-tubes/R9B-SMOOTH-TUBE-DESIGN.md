# Bonita Bullets Pro v1, r9b: round smooth tubes, soft nose inserts, diffused flow (DRAFT, 2026-12-20)

**Status: design + paper fit check done. NOT released for print.** Print only coupons 00d and 00e first, after
drying the ASA and when Samuel says go (FIT-CHECK RULE). r9b replaces the r9 "fish-shaped" draft
(`../r9-push-fit/`, superseded).

![overview](r9b-overview.png)

## Samuel's brief (20 Dec, approved "exactly that")

- **Hold the fish still.** No spinning, no swimming. Snug enough that it can't turn, loose enough that it slides in
  without scraping. (Holding it nose-down and still with water running over the gills is how tuna tubes keep bait
  alive. A fish that can turn or swim in a tube rubs its scales and wears itself out.)
- **Round, smooth body.** Only the bottom 3-4 in is a gentle cone that cradles the head and centres the nose over the
  inlet, so the fish isn't resting on its face. Keep the taper at the base.
- **Pristine scales.** Bare printed layer lines must never touch the fish. Use smooth PVC and a smooth cast silicone
  nose cone. No printed TPU sleeve.
- **Diffuser at the inlet** so the water rises gently over the gills instead of jetting at the face.
- **Swappable inserts per bait size.** Keep the large push-fit joints.

## What the fish touches (bottom to top). No printed surface.

1. **Silicone nose insert** (Shore 30A, cast against a sanded and sealed core so it comes out glossy). The cone runs
   from 96 mm down to the nose opening over 94 mm (3.7 in). Its outside is backed by the rigid printed foot, so the
   soft skin can't deform.
2. A 2.5 mm step **outward** into the PVC bore. It faces up, so it can't catch a fin going in or out.
3. **Lower 4 in SDR 35 PVC** (smooth, seamless).
4. **A 5 mm seam inside the head.** The pipe ends are deburred and rounded, and the printed stop ring sits 1 mm behind
   the bore, out of reach.
5. **Upper 4 in SDR 35 PVC**, with 10 x 3/4 in outlet holes drilled through a printed jig. They sit **under the well
   water** (M-027). Round off both edges of every hole.

The diffuser sits 10 mm below the nose opening under a plenum, and the nose rests in the cone, not on the diffuser.

| Insert | Nose opening | Cone half angle | Silicone wall at the nose | Silicone |
|---|---|---|---|---|
| L | 56 mm | 12.0 deg | 3.7 mm | ~97 g |
| M | 48 mm | 14.3 deg | 7.7 mm | ~145 g |
| S | 40 mm | 16.6 deg | 11.7 mm | ~189 g |

Swap: lift the upper tube or just reach down the empty tube with the 316 L-hook. It goes through the nose opening
and catches the insert's bottom rim from the plenum. The insert squeezes up through the pipe (99.5 mm insert in a
100.96 mm bore). Drop the new one in and press it home with a smooth stick.

## Flow (T800 full, 8.3 GPM = 524 cm3/s per tube)

Pump jet -> base chamber -> **diffuser disc** (solid 30 mm centre blocks the jet; 30 x 5 mm holes, 0.9 m/s) -> 10 mm
plenum -> up through the nose opening at **0.21 m/s (L) / 0.29 (M) / 0.42 (S)** -> 0.07 m/s up the 4 in bore -> out
through 10 x 3/4 in outlet holes at 362-381 mm, **14 mm under the well surface** (0.18 m/s, no splash). The diffuser
replaces the r8 nozzle inserts. See "Zero-bubble flow" below.

## Parts per tube

| Part | Made how | Notes |
|---|---|---|
| Foot | printed, **upside down** (pipe sleeve on the bed) | O-ring push spigot (r9 numbers), diffuser seat, 10 mm plenum, insert backing cone, pipe sleeve with 6 crush ribs. Lower pipe glued in (G/flex + 2 x #8). Outside tapers in toward the base. |
| Diffuser disc | printed **upside down** (flat top on the bed) | drops in onto a 45 deg seat, held down by the insert; underside is a shallow cone so no bubble can sit under it |
| Silicone nose insert S / M / L | cast in a printed mold (one cup + one core per size) | displacement cast, see below |
| Lower pipe | 4 in SDR 35, **112.5 mm** | square cut, deburr, round the inside edges |
| Head | printed upright | lower pipe glued in from below; **upper pipe pushes in from above onto 6 crush ribs (no glue)**; brace frame sits on its rim as on r8 |
| Upper pipe | 4 in SDR 35, **203.0 mm** | 10 x 3/4 in outlet holes (submerged) with the jig; passes through the frame (1.6 mm clear) and the StarBoard hole (1.5 mm clear) |
| Rim ring | printed flat, 2 mm | sits in the plate's 2 mm counterbore, closes the gap round the pipe |

Base (r9 push-fit sockets, same barbs, tongues and outline), brace, legs, posts, StarBoard plate, pump cradles,
overflow and the brain cradle are unchanged from the r9 draft and r8.

## Joints and fit numbers

| Joint | Numbers | Status |
|---|---|---|
| Foot into base (push-fit, O-ring) | AS568-333 EPDM, bore 73.50, groove 64.44, squeeze 13.9 % nominal (14.6-17.8 % as printed), 0.30 click ridge, lands 0.45 clear of the ridge, 15 deg lead-in, 45 deg seat | paper PASS; coupon 00d P1-P4 |
| Lower pipe in foot and head (glued) | r8 sleeve: 0.60 wall gap, 6 crush ribs 0.1 mm past the pipe, G/flex + 2 x #8 | same as r8 K9; coupon 00e P7 on the real pipe |
| Upper pipe into head (push-in, removable) | same sleeve, no glue | coupon 00e P5 on the real pipe |
| Rim ring on upper pipe | 0.25 clear, 6 small ribs (0.14 mm3 grip in CAD) | coupon 00e P6 |
| Insert in foot | 0.3 radial clear above, **0.3 radial interference bead on the bottom 8 mm** (seals the plenum, grips the insert), 99.5 drop-through | cast part |
| Diffuser on its seat | 0.5 radial, 45 deg seat | loose by design |

Interference audit (full rack, lever at 4 angles, short and long legs): feet, insert, diffuser, pipes, heads and rim
rings are all clear of the base, frame, mechanism, pump cradles, pumps, overflow, brain cradle and its 4 in tube. The
only contacts are the intended crush ribs and the seat faces. See `check_r9b.txt`.

Print support (down-facing steeper than 45 deg, in print orientation): foot 92 mm2 (insert-seat drain notches + the
roofs of the four 2 mm O-ring vents, both tiny bridges), head 28 mm2, diffuser, rim ring, mold cup and cores 0. The
outlet drill jig has 818 mm2 under its 10 drill bosses. It's a shop tool, so
let the slicer add supports there.

## Casting the inserts (one evening per batch)

1. Print the cup (once) and the core for each size (flange down). Sand each core's cone 220 then 400 grit, then brush on
   XTC-3D, so the fish-side surface is glossy.
2. Before the first real pour, do a 1 h test patch on the coated core. Platinum silicone can stay tacky on some coatings.
3. Spray Ease Release 200 on the cup and core.
4. Mix Mold Star 30 (1A:1B by volume). Pour about 110 % of the insert's weight into the cup (L 105 g, M 160 g, S 210 g).
5. Press the core down slowly until its skirt sits over the cup rim. Air and excess silicone leave through 8 vents.
6. Demold after 6 h. Wash in soapy water and let it air out for a day before any fish touches it.

## Print time (Claude estimate from mesh volume, 42 g/h on 0.6 nozzle, not sliced)

| | r8 | r9b |
|---|---|---|
| Base | 18.4 h | 27.5 h |
| Feet x4 | 11.9 h | 20.6 h |
| Heads x4 | 13.2 h | 11.8 h |
| Upper tubes x4 | 26.0 h | 0 (PVC) |
| Diffusers + rim rings | - | 1.6 h |
| Brain cradle | - | 6.6 h |
| **Rack total change** | | **-1.4 h** (Pro v1 stays ~115 h) |
| Hub (r8 plate 04): stop disc moved up, same print | | 0 |
| One-time tools: outlet drill jig + insert mold (cup + 3 cores) | | +15.7 h |

## Coupons

**00d bottom joint (~127 g):** P1/P2/P3 base socket tops with click ridges 0.20 / 0.30 / 0.45 mm (1/2/3 notches).
P4 is the foot spigot stub, printed upside down like the real foot. Put a greased AS568-333 O-ring on P4 and push it
into each of P1-P3.
- Want: firm one-hand push, clear click, sits flat, no wobble, out by hand. Pull it 20 times and check the O-ring for nicks.
- Tell me which ridge feels right.

**00e PVC joints (~120 g):** these go on your **real SDR 35 pipe**.
- P5 is the head's top socket. The pipe should push in by hand and stay put, with no rattle, and come out by hand.
- P6 is the rim ring. It should slip on and stay.
- P7 is the foot's glued sleeve. It should push on by hand, centred.

## Zero-bubble flow (rule M-027, Samuel 2026-12-20: "it should just be water, no bubbles")

Bubbles come from five places. Each one is closed off:

| Where air could come from | What r9b does |
|---|---|
| **Outflow falling into the well.** The first r9b draft spilled out of holes at 400 mm onto a well surface at 341 mm: a 59 mm fall hitting at ~1.1 m/s, which whips air into the water the pumps then suck up. | Outlets moved down to 362-381 mm and the well now runs at **395 mm**, so every outlet is 14 mm **under water**. Water leaves at 0.18 m/s with no fall and no splash. The hub's overflow stop disc moved up 54 mm (r8 plate 04 hub gets this change) so the overflow crown, which sets the level, sits at 395. |
| **Pump sucking air at the intake** (vortex at low water) | Intakes are 379 mm under the surface (vortexing needs it within ~50-100 mm at this flow). Intakes sit outboard by the well wall; the outlets are 160 mm higher and inboard. The brain should cut the pumps if the water drops (float switch, passed to the brain design). |
| **Leaks drawing air in** (venturi) | Everything after the pump is above the surrounding water pressure, so a leaky joint pushes water OUT, never air in. No venturi or spray fittings anywhere. Do NOT fit the T800's aerator spray head. |
| **Air trapped at assembly** that burps out later | The pocket under the foot O-ring (an upside-down cup) gets 4 x 2 mm vents into the bore. The diffuser's underside is a cone that rises to its holes. The insert's underside rises 20 deg toward the nose opening, so the plenum's high point is the opening. The insert's bottom bead seals the corner. The base chamber's roof is a 45 deg cone up into the spigot. No flat face points down anywhere in the water path. |
| **Air in the hoses at start-up** | Hoses run downhill from the pump outlet to the base barb, with no loop rising above the pump (and the flow meter, if any, mounted low). At 1.8 m/s in the hose any start-up air is swept up the tubes in seconds. |

**Start-up purge (every trip):** fill the well, run all pumps on full for 60 s with NO bait in the tubes, check the
tubes for bubbles, then load bait. Fit inserts and feet underwater where you can, and pack the O-ring groove with
silicone grease.

**Do we need baffles?** No. Baffles fix splash and churn, and with submerged outlets there is none to fix. The water
leaves each tube at 0.18 m/s, 14 mm down, and the pump intakes are 380 mm below that and out by the wall. A baffle
would only add an obstruction in a well that's already tight. What matters instead: smooth, rounded outlet edges, no
sharp parts in the flow path, and keeping the well filled to the overflow (outlets go back above the water below
~381 mm; the brain's low-water warning should trip there).

What this changes: the well runs about 2 in higher (395 mm vs 341 mm), still about 3.8 in under the top plate, which
matches the "normal high water" Samuel asked for. The overflow PVC is cut 372 mm (the 2 ft stick still covers it). The
brain's 4 in tube is fully under water (it's rated for it), but its antenna must reach above 395 mm. Future battery
shelves must sit above the new level.

## Print mistakes avoided (log M-021 to M-027)

- M-021 to M-024 as in r9: groove orientation, land vs ridge, PVC stub, brain tube height.
- **M-025** Foot prints upside down, so the flat pipe seat would have been a 3.8 mm ledge in mid-air. Fix: 45 deg seat.
  The pipe's outer corner beds on it, and the pipe sits 0.6 mm lower.
- **M-026** Rule for every bait-contact surface: no printed layer lines touching the fish. A printed surface that a
  fish could touch must be recessed at least 1 mm behind the bore or covered by PVC or silicone.
- **M-027** Zero-bubble rule: every outlet discharges under water, no flat face points down in the water path, every
  trapped pocket is vented upward into the flow, nothing after the pump can draw air in. See "Zero-bubble flow".

## Open items

1. Samuel's OK on r9b, then coupons 00d and 00e.
2. Robustness recheck at 80 mph: push-fit retention through the frame-wedge load path, and the upper pipe held by
   crush ribs only.
3. A real insert cast: check gloss, tear strength of the 3.7 mm L wall, and fit in the pipe.
4. Assembly guide, Ben docs and one-stop carts refresh after the OK.
5. M-027: re-issue r8 plate 04 with the raised hub stop disc (draft STL in `draft-stl-NOT-FOR-PRINT/`), and the brain
   design adds a low-water float (warn below 381 mm, pumps off near the pump tops) and an antenna above 395 mm.

Files: `/mnt/project-files/tuna-tubes/r9b-smooth-tubes/`. Coupon 3MFs are there; draft STLs (NOT FOR PRINT) are in
`draft-stl-NOT-FOR-PRINT/`. Source is `push_r9b.py`, `check_r9b.py`, `build_r9b.py` and `fig_r9b.py`, plus
`push_r9.py` (base, gland, brain cradle). These import `tubes3/pvc3` from `../v3/`; the r9b copies of `rack3.py` (hub STOP_Z 80) and `asm3.py` (water level
394.6) are in `source/` and must be used instead of the v3 ones.
