> **SUPERSEDED 2026-12-20 by [r9b smooth tubes](../r9b-smooth-tubes/R9B-SMOOTH-TUBE-DESIGN.md).** Kept for history.

# Bonita Bullets Pro v1, r9: fish-shaped push-fit tubes (DRAFT, 2026-12-20)

**Status: design + paper fit check done. NOT released for print.** Print only the two coupon plates (00d, 00e) first.
Big plates stay on hold until the coupons pass and Samuel says go (FIT-CHECK RULE).

Why: Samuel saw a $699.99 retail 4-tube bucket insert (tubes clustered, flaring into one molded base) and wants that
shape: the tube matches the fish (nose down), and the twist ("slide") lock goes away in favour of a firm straight push.

![overview](r9-push-fit-overview.png)

## What changed (and what did not)

| Part | r8 | r9 |
|---|---|---|
| Lower tube | printed foot + 4 in SDR 35 PVC + printed head, G/flex + 2 #8 screws per joint | **one printed "nose tube"**, 287 mm tall, printed upside down (rim on the bed) |
| Inside of the lower tube | straight 100.6 mm bore + small funnel | **fish cone**: 56 mm at the bottom opening to 100.6 mm over 130 mm (9.7 deg half angle), 36 mm jet throat + 3 nose-guard spokes as r8 |
| Bottom joint (tube to base) | twist lock (tabs, slots, crush ribs) | **push-fit**: 1 x AS568-333 EPDM O-ring on the nose spigot, 0.30 mm click ridge in the socket, 45 deg seat |
| Top joint (upper tube to lower tube) | twist lock | **push-in** onto 6 crush ribs (0.10 mm grip in CAD) |
| Base | 4 twist-lock collars | 4 push-fit sockets that flare into the base (the retail look), same barbs, weep holes, centre hole and pump-cradle tongues |
| Upper tube | bayonet lugs | same part, lugs removed |
| Brace frame, hub, links, carriers, legs, posts, StarBoard plate, pump cradles, overflow | - | **unchanged** |
| Brain (controller) | - | new printed cradle for a Blue Robotics 4 in watertight tube on the old pod tongues (+Y side) |

Removing a tube: take the plate off, lift the upper tube straight out, lift the frame off (as r8), pull a nose tube
straight up. Nothing twists anywhere.

What holds it together: the brace frame sits on the nose-tube rims (as r8) and the legs wedge it in the well, so each
lower tube is trapped between base and frame. The O-ring seals the jet, gives the firm push and the click, and keeps
the tube in place while you assemble. It is not the only thing holding the tube down.

## Does the new shape save space?

**Not at the top in this rack.** The tube tops stay on the 145 mm square (outside ~254 mm, 10 in) because the lever hub
lives in the 36 mm gap between them. A tight retail-style cluster (about 10 mm between tubes, 117 mm square) would make
the tube footprint 226 mm, about 28 mm less per side (~21 % less area), but the hub (95 mm flange) no longer fits, so the
whole lever brace would need a new design.

**What it does save is room low down.** At 60 mm up each nose is 37 mm narrower in diameter than the tube top, and that
is what lets the brain's 4 in tube stand on the +Y side next to the tubes (11.6 mm clear of the tube bodies).
The base outline stays 298 x 291 mm so the r8 pump cradles bolt on unchanged.

## PVC

The taper eats the bottom 160 mm of the tube, so a PVC section would only be 87 mm long between two big printed
sleeves. That saves about 14 h of printing but keeps 8 glue joints, 16 screws and the pipe-cutting step, so r9 prints
the lower tube in one piece and **drops the 4 in SDR 35 pipe, the #8 screws and the PVC fit (coupon K9)**.

## Print time (Claude estimate from mesh volume, 42 g/h on 0.6, not sliced)

| | r8 | r9 |
|---|---|---|
| base | 18.4 h | 27.5 h |
| lower tubes (feet + heads / nose tubes) | 25.1 h | 59.4 h |
| upper tubes | 26.0 h | 26.0 h |
| brain cradle | - | 6.6 h |
| **change** | | **+50 h**: Pro v1 goes from ~115 h to ~165 h |

Thick zones (base bosses, the bottom of the nose) get infill in the slicer, so the real number should come in lower.
Bambu Studio gives the real time. 4 nose tubes fit on one plate (2 x 2).

## Bottom joint numbers (AS568-333: 62.87 mm ID x 5.33 mm cross-section, EPDM 70A)

| Item | Value | Target |
|---|---|---|
| Socket seal bore | 73.50 mm | - |
| Groove root | 64.44 mm (2.5 % stretch) | 1-5 % stretch |
| Squeeze | 13.9 % nominal, 14.6-17.8 % as printed | 10-25 % static |
| Squeeze crossing the click ridge (0.30) | 19.6 % nominal, up to 23.5 % | < 30 % |
| Gland fill | 54 % | < 85 % |
| Spigot lands vs ridge while pushing | 0.45 mm radial | >= 0.35 |
| Spigot lands vs seal bore | 0.75 mm radial (O-ring centres it, 45 deg seat locates it) | - |
| Lead-in | 15 deg from the axis (Parker 15-20 deg) | no O-ring nicking |
| Push force | ~9-23 lbf with silicone grease, about 1.5x over the ridge (estimate, unmeasured) | firm one-hand push |

Grease only with **silicone** O-ring grease. Petroleum grease swells EPDM.

## Top joint numbers

Upper spigot 108.00 in socket 108.50 (+0.25 wall gap, same body fit that measured "fits well" on r5). Six crush ribs,
0.10 mm grip in CAD, expected 0.10-0.28 as printed. 45 deg lead-in on the ribs and a 1 mm mouth chamfer.

## Print orientation and support (checked layer by layer, release check M-014/M-016)

- **Nose tube prints upside down (rim on the bed).** Reason: the O-ring groove wall that takes the push-in load must be
  flat, and printed upright that flat wall would be a 3.8 mm ledge in mid-air (M-021). Upside down it faces up.
  The groove's other wall is 45 deg. The fish cone leans 9.7 deg, the outside narrows at 45 deg or less,
  the top socket floor is a 45 deg cone, spokes are short 36 mm bridges.
- Base prints upright; socket ridge back face 30 deg, chamber roof 45 deg.
- Remaining steep down-facing area: nose 364 mm2, base 458 mm2, upper 330 mm2 (spokes, barb roots, tiny tessellation
  facets; the upper tube number is identical to r8).

## Interference audit (full rack, lever open / mid / locked, shortest and longest legs)

All clear (0 mm3): nose tubes vs base, neighbours, frame, lever mechanism, pump cradles, pumps, overflow; brain cradle and
4 in tube vs all of those. Upper vs nose = 4.2 mm3 total, the intended crush-rib grip. Script: `check_r9.py`,
output `check_r9.txt`.

## Brain mount (constraint from the brain thread, updated 05:00 UTC)

- Blue Robotics 4 in WTE, **200 mm tube**, 236 mm cap face to cap face (brain thread, from BR part dimensions; flange OD 114.3).
- Stands upright on the +Y side at (0, 172). **Bottom cap at 60 mm**: a 60 mm bay under it for the 18-hole M10 bottom cap
  (penetrator heads ~20 mm, 7 mm pump cables need 30-40 mm bend radius). Cables leave through round-cornered (r12)
  windows on both sides and the inboard face, 80 x 42 mm each.
- Top cap at 296 mm = **7.6 in under the plate top** (limit 10 in: OK). Antenna penetrator alone on the top cap, 35 mm
  off centre: its head (to ~316 mm) and a lead straight up to the plate clear the brace bar, end blocks and plate posts
  (checked in CAD).
- A 300 mm tube does not fit here (it would hit the brace frame at 317 mm).
- Printed cradle (inboard half-shell up to 260 mm, seat lip under the bottom cap rim, two 1 in cam straps) bolts to the two
  +Y base tongues the r8 pod cradle used, with the same 1/4-20 x 3/4 thumb screws as the pump cradles. ~261 cm3, ~6.6 h.
- The enclosure reaches y = 229 mm. The well size is still an estimate; check the +Y wall with the cardboard trim template
  before printing the cradle.

## Coupons (print these first; Claude estimate ~2-3 h for 00d, ~1.5-2 h for 00e, about 128 g + 86 g)

**00d bottom joint:** P1/P2/P3 = top of a base socket with click ridge 0.20 / 0.30 / 0.45 mm (1/2/3 notches on the rim).
P4 = nose spigot stub, printed upside down like the real tube (throat bored out to save plastic). Fit one real AS568-333 EPDM O-ring on P4, grease it,
push into each of P1-P3.
- Want: firm one-hand push, a clear click, seated flat on the 45 deg seat, no wobble, does not fall out when turned
  upside down, comes out by hand. Pull it 20 times, then look at the O-ring for nicks.
- Tell me which ridge feels right (or "all too hard/too easy").

**00e top joint:** P5 top-socket ring (6 crush ribs, 0.10 grip) and P7 upper spigot stub. Push P7 into P5.
- Want: pushes in by hand, no rattle, comes out by hand. If it rattles I tighten the ribs before the big plates.

Old coupon pieces that no longer matter: K9 (PVC sleeve), 00b (lock band), 01/01r (twist-lock fit test).

## Print mistakes this design avoids (new log entries)

- **M-021** O-ring groove printed upright = 3.8 mm flat ledge in mid-air on the wall that takes the push load. Fix: nose
  tube prints upside down; that wall faces up, the other wall is 45 deg.
- **M-022** A spigot land wider than the click ridge would jam (rigid ASA on rigid ASA). Fix: lands 72.0 vs ridge 72.9:
  only the O-ring crosses the ridge.
- **M-023** A taper inside a PVC tube leaves an 87 mm pipe stub between two printed sleeves. Fix: one-piece printed
  lower tube, PVC dropped.
- **M-024** A tall brain tube under the brace would hit the frame. Fix: 200 mm tube only, top cap 296 mm, antenna head and lead checked against the brace and posts.

## Open items

1. Samuel: OK the r9 direction (or ask for the tight cluster with a new brace).
2. Print 00d + 00e, report ridge and rib feel; real squeeze and shrink (K12) numbers.
3. Robustness recheck at 80 mph for push-fit retention (frame-wedge load path) before big plates.
4. Nozzle inserts (07) must be redrawn for the 56 mm nose bore; overflow, cradles unchanged.
5. +Y wall clearance for the brain tube (well size still estimated).
6. Assembly guide, Ben docs and the one-stop carts refresh after Samuel's OK.

Files: `/mnt/project-files/tuna-tubes/r9-push-fit/` (coupon 3MFs, draft STLs marked NOT FOR PRINT, `push_r9.py` CAD,
`check_r9.py`, `build_r9.py`, `fig_r9.py`; they import `tubes3/rack3/asm3/pvc3` from `tuna-tubes/v3/`).
