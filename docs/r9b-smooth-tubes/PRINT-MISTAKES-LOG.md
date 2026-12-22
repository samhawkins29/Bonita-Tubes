# Tuna Tube print mistakes log

Every print problem goes here: what failed, why, the fix, and the check that would have caught it before plastic was spent.
Rule: no plate is released until every check in the "Release checks" list at the bottom passes.

## M-001 Twist-lock tabs bigger than the slots (plate 01, 2026-12-18)
- **What happened:** On the first fit test, the spigot's 3 tabs would not go into the socket's slots.
- **Cause:** CAD error, not the printer. A wrong term in the slot formula (`hz_bot` had `+ SLOT_ROOF` added) made the twist slot 3.1 mm tall at the outer wall for a 6 mm tab. Simulating the slide, twist and drop showed 220-290 mm³ of collision at every step.
- **Fix (r4):** Slot heights now come straight from where the tab actually sits. Clearance is 0.45 mm above and below and 0.7 mm each side; radial clearance at the tab tip is 0.85 mm. Re-simulated: 0 collision along the whole path, still 0 with the tab grown 0.4 mm on every face. Affects 01 socket, 02 base, 10 heads. Spigots (01, 09, 11) were unchanged.
- **Check that catches it:** a motion check (slide, twist, drop) of every bayonet joint, plus a "grown part" check at the target clearance (`check_bayonet_source.py`).
- **Also found:** the snap bumps meant to click in the lock notch were erased by the twist-slot cut, so there was never a click. The lock is the 3 mm drop into the notch: lift and twist to release. No self-tappers on tool-free joints (Samuel, 2026-12-19).

## M-002 Pump cradles overlapped each other (plates 06a/06b, found in audit before printing)
- **Cause:** Neighbouring cradles at x = -50 / +50 mm have 52.4 mm outer radius, so they overlapped by 4.8 mm (2,708 mm³). They could not both sit on the base.
- **Fix (r4):** Each cradle is trimmed at the midline, leaving a 0.8 mm gap. The pump still clears the neighbouring cradle by 0.6 mm.
- **Check:** interference check of the whole assembled rack (every part against every other part).

## M-003 PVC pipe sat 3.2 mm high in the heads and 1.5 mm high on the feet (plates 09/10, audit)
- **Cause:** The head's 45° print ledge catches the pipe's outer corner, and the foot's funnel lip stood 1.5 mm into the pipe end. The pipe cut length ignored both.
- **Fix (r4):** The foot's funnel is trimmed at the pipe seat. The pipe cut length is now **223.7 mm** (was 226.9). If pipe is already cut, sand a 3.3 mm × 45° chamfer on the outside edge of the top end. The #8 screw holes in the sleeves were opened from r 2.1 to r 2.4 mm, because they had no clearance.

## M-004 Tight sliding/turning fits on the lever brace (plates 03/04/05, audit)
- Hub flange ran 0.24 mm from the upper tubes while turning: flange r 48.0 → 47.4 (~0.85 mm).
- Hub journal in the frame was 0.3 mm radial → 0.4. Hub collar over the journal was 0.2 → 0.35. Collar end play was 0.3 → 0.5.
- Carrier in the frame bore was 0.35 → 0.45. Carrier post in the frame slot was 0.3 → 0.45 per side.
- 1/4 in bolt holes in the hub, links and carriers were +0.2 → +0.35 radial.
- Leg plugs in the 316 tube (epoxy) were 0.15 → 0.25 radial, allowing for tube ID tolerance.
- **Carriers hit the hub at full open (-50°)** (392 mm³ each): carrier inboard end shortened 2.5 mm, now 0 at every lever angle.
- **Check:** interference and minimum-gap check with the lever at open, mid and lock.

## M-005 Stringing, whiskers, rough tops and a blobby seam (plate 01 photos, 2026-12-19)
- **Seen:** fine hairs inside the clip frames and nut-block holes, whiskers on the table, rough top skins, and a blob line on the ring.
- **Likely causes:** damp ASA, too little retraction (an earlier override cut it from 1.4 to 0.8 mm), and a 260 °C nozzle.
- **Fix (r4 settings):** nozzle 255 °C (first layer 260), retraction 1.2 mm, scarf seam on outer walls, seam at the back. Dry ASA at 80 °C for 8 h before long plates and keep it in the AMS with fresh desiccant.
- **Check:** print 01r (socket only, short) and look for hairs before starting the base.

## M-006 Heavy fuzzy stringing again (r4 plate 01, 2026-12-19)
- **Seen:** cobweb strings across the whole plate between parts and inside rings, even with r4 settings. Fit was good.
- **Cause:** almost certainly damp blue ASA (fuzzy, hairy strings on every travel move). Settings help but can't stop a wet spool from oozing.
- **Fix (r5 settings in every file):** nozzle 250 °C (first layer 255), retraction 1.4 mm at 35 mm/s (the H2D default length), 70 % of retraction done before the wipe, Z-hop cut from 0.4 to 0.2 mm (a tall hop drags strings), wipe on, avoid crossing walls on, seam at the back with scarf seam.
- **Rule:** dry ASA at 80 °C for 8 h before the coupon and before every long plate, and keep it in the AMS with fresh desiccant. If the coupon still strings, the spool is still wet: dry it again, don't change settings.

## M-007 Bottom twist lock too loose once seated (r4 plate 01, 2026-12-19)
- **Seen:** the r4 lock went together, but the tube slid and rattled once it was locked.
- **Cause:** r4 swung the other way after M-001: 0.35 mm radial body gap, 0.7 mm per side at the tabs, 0.45 mm above and below, and nothing holding the tab in the notch (the old snap bumps had never existed, see M-001).
- **Fix (r5):** radial gap 0.25 mm, tab side gap 0.45 mm, vertical gap 0.35 mm. A crush rib on each wall of the lock notch, below the twist slot, grips the tab with 0.2 mm interference per side over the last ~2 mm of the drop. That gives a firm push into the lock, no rattle, and a pull to release. Simulated: 0 contact on the slide and twist, then grip only on the final drop (0.03 → 0.77 mm³ as it seats). Affects the 01/01r socket, 02 base and 10 heads. Spigots are unchanged, so the old spigot still works for testing.
- **Answer to "should I glue it":** no. The joints must come apart; the ribs do the holding.
- **Rule:** fits get tested on a small coupon (plate 00) before any big plate. Targets now come from measured prints, not just CAD numbers.

## M-008 Fit coupon C3 carrier slice "empty initial layer / floating regions" (r5 plate 00, 2026-12-19)
- **Cause:** the carrier slice was turned to the real carrier's print orientation, which balanced it on the curved edge of its cylinder: only 1-2 mm² touched the bed.
- **Fix (r5b):** it now lies flat on its cut face (423 mm² on the bed). Every other coupon piece was checked and sits flat (418-1,450 mm² first layer). Every object on every plate was checked too: none has less than 60 mm² on the first layer.
- **Rule:** before files go out, every object must have a real first-layer footprint (checked by script: `check_bed_contact`) and must slice in Bambu Studio with no empty-layer, floating or cantilever warnings. Turning a part "like the real one" never overrides sitting flat on the bed.

## M-009 Two bolt holes too tight for 0.6-nozzle ASA (found building the fit table, r5c)
- **Cause:** the M4 cross-bolt holes in the hub and collar had 0.25 radial clearance, and the 3/8 in stud bore in the outer leg plugs had 0.24. A 0.6 nozzle prints holes slightly undersize.
- **Fix:** opened to 0.4 and 0.39 radial (plates 04, 05).
- **Rule:** every joint is in FIT-TABLE.md with both dimensions, the gap and the target. A FAIL blocks release.

## M-010 Lock seat still had a little play (coupon C1, 2026-12-19)
- **Seen:** C1 slid in, twisted and locked well and didn't come out easily, but there was slight play once seated.
- **Cause:** the 0.2 mm side ribs print a little soft, the tab had 0.35 mm free below it, and nothing took up the 0.75 mm radial gap at the tab tip.
- **Fix (r6):** side ribs 0.3 mm per side, two radial ribs on the notch back wall pressing the tab tip (0.15 mm), notch floor gap 0.1 mm. All of it sits below the twist slot, so slide-in, twist and unlock feel the same. Simulated: 0 contact on the slide and twist, grip builds over the last 2 mm of the drop (to 1.75 mm³). Affects 01/01r socket, 02 base, 10 heads.
- **Retest:** print 00b_LOCK_BAND_ONLY_retest (C1 alone) and try it with the old spigot before 02.
- **Rule:** tighten only the zone that showed play, and re-simulate the full motion so nothing else changes.

## M-011 Hub link bolts had no room under the hub (plate 04, found building Ben's hardware list, r7)
- Cause: the lower hub flange sits only 0.5 mm above the frame top. Any bolt head or nut under it hit the frame (about 3,700 mm3 per angle). The audit only checked printed parts, not the steel hardware.
- Fix: the lower flange now has a countersink, so a 1/4-20 x 1-1/2 in 316 flat-head bolt comes up from below and sits flush. The nyloc goes on top of the upper flange, in a small relief cut into the hub ring. Checked at -50, -25, 0 and +6 deg: 0 overlap with the frame or the hub.
- Rule: the fit audit must include every bolt head, nut and washer as solid bodies, at every lever angle.

## M-012 Top-plate post bolts could not seat (plate 08a, r7)
- Cause: the bolt holes sit 17 mm (X posts) and 22 mm (Y posts) from the post centre. A 7/16 in head or nut there overlapped the post body and its fillet, leaving no flat face.
- Fix: a 1/4-20 x 2 in hex bolt now goes up from below, with its head locked in the frame's existing hex pocket. The washer and nyloc sit in a 16.8 mm counterbore in the post foot (floor 5 mm above the frame), open to the side for a 7/16 in wrench. Checked: 0 overlap; the bolt end is 3.3 mm above the nut.
- Rule: same as M-011. Also check that every fastener has a flat seat and room for a tool.

## M-013 Hardware sizes in the old list were wrong (v7 list vs current CAD, r7)
- M5 thumb screws must be 25 mm (20 mm stops 0.2 mm short of the post nut). M5 nuts must be plain hex (the 4 mm slot won't take a nyloc). Pump cradle thumbscrews must be 3/4 in (1 in sticks 2.9 mm out under the base). The hub collar cross-bolt must be M4 x 80 (x 70 ends 2.5 mm short of the nut).
- Rule: work out every bolt length from the CAD stack (parts + washer + nut + 1 to 3 mm), never copy it from an older list.

## M-014 Hub flanges were printed in mid-air (plate 04, found in the r8 back-check, never printed)
- Cause: the hub had two wide flat flanges (16-19 mm wide rings, 3,700 and 4,300 mm2) starting in mid-air with no supports, plus a 51 mm flat bridge under the stop disc. The link bolts clamp on those faces. They would have printed as drooping spaghetti.
- Fix: the hub is now two parts. The hub keeps the upper flange, with a 45 deg cone under it and under the stop disc. The lower flange is a separate flat ring (new part on plate 04) that slips over the journal (0.25 radial) against a 2 mm shoulder and is clamped by the four 1/4-20 flat-head link bolts. The nylocs now sit captive in slots in the hub.
- Rule: run the layer-by-layer support check on every part. No mating or clamping face may sit on a bridge, an overhang past 45 deg or supports.

## M-015 Carrier sliding body floated above the bed (plate 04 and old coupon C3)
- Cause: the carrier was laid on its post, so the round sliding body started 4.4 mm above the bed with nothing under it. The old coupon C3 was also not printed the way the real part is, so it could not have caught this.
- Fix: a 0.8 mm flat on the carrier's -y side (away from the lock stop) and the part prints on that flat (bed contact 952 mm2). Coupon K2/K3 print the same way.
- Rule: coupon pieces print in the same orientation as the real part. Every part needs real bed contact under its main body, not just a footprint.

## M-016 Flat ledges on tube and post parts (plates 08a, 09, 11)
- Cause: the upper tube's 3 mm shoulder (the face that sits on the brace frame), the foot's 2.9 mm sleeve step and the post's fillet (6.5 mm past the foot) were flat overhangs.
- Fix: 45 deg cones instead of flat steps. The frame's tube holes got a matching countersink, and the tube's up-and-down play in the frame went from 1.0 to 0.4 mm. Post fillet clipped to the foot.
- Rule: any step wider than 1.5 mm that faces the bed becomes a 45 deg cone or chamfer.

## M-017 Shrink ignored where a printed part meets a bought part (plates 04, 05, 08a, 09, 10)
- Cause: clearances were set as if both parts shrink together. ASA shrinks about 0.4 %; PVC pipe, 316 tube and StarBoard do not. The 4 in pipe sleeve (0.20 radial in CAD) would have printed as a press fit that needs a mallet. The crown socket, the leg plugs (welded tube ID varies 15.4-16.1), the lever key slot and the StarBoard screw holes (frame shrinks about 0.6 mm across the posts) had the same fault.
- Fix: pipe sleeve 0.6 radial with six crush ribs and a lead-in; crown 0.45 with four ribs; leg plugs with four crush ribs; key slot 13.4; StarBoard holes 7 mm (9/32 in), drilled last or marked from the posts.
- Rule: printed-on-bought fits are sized for the printed part after shrink and the bought part's full tolerance. Use crush ribs where the joint must be snug without glue.

## M-018 M5 nut slot had no height margin (plate 08a)
- Cause: slot 4.0 mm tall for a 4.0 mm nut (some M5 nuts are 4.7), under a bridged roof that sags.
- Fix: slot 8.5 x 5.0 mm.
- Rule: nut slots get +0.5 mm on height and +0.25 per flat, and are on the coupon gauge bar.

## M-019 No lead-in where a part enters from the bed side (plates 01, 09, 10, 11)
- Cause: spigot tips and sleeve mouths were sharp at the bed. Brim stubs and the squashed first layer sit exactly where the parts must enter each other.
- Fix: 0.8 mm chamfer on the spigot tip, 1 mm on the sleeve mouths, chamfers on the hub ring, collar and frame centre hole.
- Rule: every mating edge on the bed gets a 0.5-1 mm chamfer.

## M-020 File faults found by the best-practices check (plates 01, 03, 07, 08a)
- Faults: the two posts on 08a overlapped each other on the plate; the brace frame carried four loose 17 mm chips; plate 01's leg-bore block had loose slivers; the wing nut and the adapter barb rings were not one closed solid.
- Fix: all corrected. The builder now refuses any object that is not one watertight body, and checks plate overlap and the bed window.
- Rule: release checks 8-11 below.

## Fit coupon (plate 00, rebuilt in r8)
Twelve small pieces (K1-K12, about 50 g) with a slice of every printed sliding, turning, pushed-on or bolted fit, each printed the way the real part is. The piece-by-piece guide and the caliper steps are in FIT-TABLE.md. Plate 00b retests the lock seat; plate 00c tests the nozzle snap and the overflow thread. Print 00 and report before printing 02 onward.

## Earlier setup issues (2026-12-18, before the first print)
- **E-1 Files set up for the wrong nozzle and colour.** Built for the left nozzle in white, but the AMS feeds the right nozzle and blue was loaded. Rebuilt for the right nozzle and Bambu ASA blue. *Rule:* confirm the nozzle the AMS feeds, the loaded filament and the nozzle size before building files.
- **E-2 Every object showed up as the same shape in Studio.** Mesh ids were reused across object files. Fixed with unique ids per object. *Rule:* open every generated 3MF and check that each object looks right before release.
- **E-3 Walls, infill and solid infill mapped to a filament slot that didn't exist.** Set all to filament 1 (tree support walls 0). *Rule:* release checks include "slices with no errors".
- **E-4 DTP clip "floating cantilever" warning.** The clip's sleeve started 1 mm above the bed. Extended it down to the bed: no supports, same fit. *Rule:* every part has to touch the bed under all its walls (no slicer floating or cantilever warnings).
- **E-5 Clumping-detection warning (ASA at high temperature).** Turned on in every plate except 03, whose part reaches the rear probe strip. Prime tower is off.

## Open items (not yet fixed)
- **Centre adapter (07):** its 1 in side hose barb passes 0.1 mm from two base collars, so a 1 in hose cannot fit between them. It's only needed for an off-centre drain. Don't use it until Ben's drain position is known.
- **StarBoard tube holes:** 110 mm for a 108.6 mm tube (0.7 per side). Cut on the line.
- **Two-piece hub (M-014):** needs Samuel's OK and a strength recheck of the ring and its four bolts.
- **T800 pump:** the datasheet says 94 mm wide and the cradle bore is 100 mm. Try a real pump in 06a before printing 06b.
- **Insert-core ring ledges (07) and the carrier post side face:** small bridges left as they are; watch them on the first print.

## Release checks (run before any plate is sent)
1. Every mating pair in the assembled rack: 0 interference, and minimum gap at or above the target (`check_fits_source.py`, lever open and locked).
2. Every moving joint simulated through its motion (bayonet slide/twist/drop, lever sweep).
3. Clearance targets for ASA on the 0.6 nozzle (measured on prints r4/r5): twist lock 0.25 radial with crush ribs; printed sliding or turning on printed 0.4-0.45 mm per side; printed on metal or PVC ≥ 0.25 mm; epoxy joints 0.2-0.25 mm; screw clearance holes ≥ +0.3 mm radial.
4. Every object has a first-layer footprint (script) and the slicer shows no empty-layer, floating or cantilever warnings.
5. The fit coupon (plate 00) passes before any long plate.
6. ASA is dried (80 °C, 8 h) before every long plate.
7. FIT-TABLE.md is regenerated and shows no FAIL, and its coupon column says which joints are proven on a real print.
8. Layer-by-layer support check (`r8_floatcheck_source.py`): no mating or clamping face on a bridge, overhang or island.
9. Every object is one watertight body after export (`r8_verify_source.py`), with a plain-English name.
10. No two objects overlap on a plate, and everything sits inside the bed window.
11. Printed-on-bought fits are checked at 0.2-0.6 % shrink and the bought part's tolerance. Coupon pieces print in the real part's orientation, and the plate carries a shrink bar.

## r9 push-fit redesign (2026-12-20, caught in design, never printed)
Details in R9-PUSH-FIT-DESIGN.md.
- **M-021** O-ring groove printed upright would be a 3.8 mm flat ledge in mid-air on the wall that takes the push-in load. Fix: nose tube prints upside down; that wall faces up, the other wall is 45 deg.
- **M-022** A spigot land wider than the click ridge would jam rigid ASA on rigid ASA. Fix: lands 72.0 mm vs ridge 72.9 mm; only the O-ring crosses the ridge.
- **M-023** A fish taper inside a PVC tube leaves an 87 mm pipe stub between two printed sleeves. Fix: one-piece printed lower tube, PVC dropped.
- **M-024** A tall brain tube under the brace would hit the frame at 317 mm. Fix: 200 mm Blue Robotics tube only, top cap 296 mm, 60 mm cable bay.
- Twist-lock entries M-001, M-007, M-010 no longer apply in r9 (no twist locks).

## r9b smooth tubes (2026-12-20 13:xx UTC, caught in design)
- **M-025** Foot now prints upside down, so its flat PVC seat would be a 3.8 mm ledge in mid-air. Fix: 45 deg seat; the pipe's outer corner beds on it (pipe 0.6 mm lower).
- **M-026** Bait-contact rule (Samuel): no printed layer lines may touch the fish. Every fish-side surface is PVC or cast silicone; any printed face must sit at least 1 mm behind the bore.
- r9 fish-shaped one-piece nose tube superseded by r9b (M-023 reversed: PVC is back as the smooth bait surface).
- **M-027** Zero-bubble rule (Samuel, 15:17 UTC: "bubbles kill baits", "it should just be water no bubbles"). Caught in design: the r9b weirs at 400 mm spilled 59 mm onto a 341 mm well surface (~1.1 m/s impact, entrains air for the pumps); the O-ring annulus, the flat diffuser underside and the flat insert underside could each hold an air pocket. Fix: well level 395 (hub stop disc 343 -> 397), 10 x 3/4 in outlets at 362-381 (14 mm submerged), 4 x 2 mm O-ring vents, cone diffuser underside (prints upside down), 20 deg insert underside + 0.3 mm sealing bead, hoses downhill, no aerator heads, 60 s purge before bait. Check for every future water-path part: outlets below water, no down-facing flat face, every pocket vented up.

## Bucket-test check (2026-12-22, caught in design, never built)
- **M-028** The pipe-sleeve screws (#8 x 1/2 in) are too long. Through the 3.5 mm sleeve, 0.6 mm gap and 3.05 mm pipe wall, the tip ends about 5.5 mm inside the 4 in bore, right where the fish sits (foot screws at z 185 mm, above the nose insert). Same sleeve on r8 feet and heads. Fix: #8 x 1/4 in, whose tip stops about 0.8 mm short of the bore. Rule: check every fastener tip against the fish bore, not just against other parts.

## Lean two-tube prototype L1 (2026-12-22, caught in design, never printed)
- **M-029** Copying a retail body height (14 1/4 in = 362 mm) would not fit the H2D (325 mm, left nozzle 320). Fix: body 312 mm, pipe extension for long baits. Rule: check total print height against 320 mm before drawing.
- **M-030** SeaSucker slot spacing is unpublished, so fixed bolt holes would be a guess. The first slotted plate also clashed with washers at close spacing (311 mm3). Fix: slots for 31 to 62 mm, smaller web fillet, coupon C2 on a real cup. Rule: model the washer, nut and wrench, not just the bolt.
- **M-031** The first L1b let each pump hang from 3 in of hose, free to swing into its neighbour (18 mm gap). Caught by the test-plan thread before printing. Fix: strap holes either side of each neck. Rule: every hung part needs a second hold that is not its hose.

## Lean side-pump version L3 (2026-12-22, caught in design, never printed)
- **M-032** Pump cable ties ran through the pump's outlet nut (seen in the 3D model). The check only tested the slots, not the tie's path. Fix: ties and rails outboard of the nut. Rule: model ties, hoses and clamps as solid bodies.
- **M-033** The pump could back out of its socket but then hit the front cradle rail. Fix: lower front rails. Rule: check the whole removal path, not just the first move.
- **M-034** The wide straightener gave 0.2 m/s at the mouth; bait-flow-table.md needs about 0.7 m/s for an 18 in bonito. Fix: slots inside a 28 mm circle under the nose. Rule: check mouth speed against the flow table whenever the nozzle or cone changes.
