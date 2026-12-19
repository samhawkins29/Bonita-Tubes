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

## Fit coupon (plate 00, new in r5)
A small plate (about 61 g, roughly 1-1.5 h by my estimate; Bambu Studio gives the real time) with a slice of every printed sliding, turning or bolted fit. Print it, test each piece below, and report before printing 02 onward.
- **C1 socket band:** use it with the **old tabbed spigot** from plate 01. It should go down, twist, then push into the lock with light resistance and no rattle.
- **C2 frame bore slice + C3 carrier slice:** the carrier slides through the bore and its post runs in the slot, smooth with no wobble.
- **C4 hub journal slice + C5 frame centre ring:** the journal turns freely in the ring without rocking.
- **C6 hub collar ring:** slides onto the journal slice with light resistance.
- **C7 tab:** a 1/4 in bolt goes through the big hole by hand and a #8 screw through the small one.

## Earlier setup issues (2026-12-18, before the first print)
- **E-1 Files set up for the wrong nozzle and colour.** Built for the left nozzle in white, but the AMS feeds the right nozzle and blue was loaded. Rebuilt for the right nozzle and Bambu ASA blue. *Rule:* confirm the nozzle the AMS feeds, the loaded filament and the nozzle size before building files.
- **E-2 Every object showed up as the same shape in Studio.** Mesh ids were reused across object files. Fixed with unique ids per object. *Rule:* open every generated 3MF and check that each object looks right before release.
- **E-3 Walls, infill and solid infill mapped to a filament slot that didn't exist.** Set all to filament 1 (tree support walls 0). *Rule:* release checks include "slices with no errors".
- **E-4 DTP clip "floating cantilever" warning.** The clip's sleeve started 1 mm above the bed. Extended it down to the bed: no supports, same fit. *Rule:* every part has to touch the bed under all its walls (no slicer floating or cantilever warnings).
- **E-5 Clumping-detection warning (ASA at high temperature).** Turned on in every plate except 03, whose part reaches the rear probe strip. Prime tower is off.

## Open items (not yet fixed)
- **Centre adapter (07):** its 1 in side hose barb passes 0.1 mm from two base collars, so a 1 in hose cannot fit between them. It's only needed for an off-centre drain. Don't use it until Ben's drain position is known.
- **StarBoard tube holes:** the drawing leaves 0.2 mm per side. Cut on the line and sand to fit.

## Release checks (run before any plate is sent)
1. Every mating pair in the assembled rack: 0 interference, and minimum gap at or above the target (`check_fits_source.py`, lever open and locked).
2. Every moving joint simulated through its motion (bayonet slide/twist/drop, lever sweep).
3. Clearance targets for ASA on the 0.6 nozzle (measured on prints r4/r5): twist lock 0.25 radial with crush ribs; printed sliding or turning on printed 0.4-0.45 mm per side; printed on metal or PVC ≥ 0.25 mm; epoxy joints 0.2-0.25 mm; screw clearance holes ≥ +0.3 mm radial.
4. Every object has a first-layer footprint (script) and the slicer shows no empty-layer, floating or cantilever warnings.
5. The fit coupon (plate 00) passes before any long plate.
6. ASA is dried (80 °C, 8 h) before every long plate.
7. FIT-TABLE.md is regenerated and shows no FAIL.
