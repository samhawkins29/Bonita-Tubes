# Bonita Bullets Pro v1 print order (r8)

```text
BONITA BULLETS PRO v1 - PRINT ORDER  (r8, 2026-12-19)
Bambu Lab H2D, RIGHT nozzle 0.6 mm, Bambu ASA BLUE from the AMS.
Pro v1 = 3/4 in 316 tube legs, PVC SDR 35 lower tubes, 1/2 in StarBoard top plate, boat 12 V.
Every file is already in print orientation: do not re-orient. Sliced time in Bambu Studio is the real number.
Before printing anything: read PRINT-MISTAKES-LOG.md (what went wrong on the first plate and what changed).

WHAT CHANGED IN r8 (full back-check of every slot, channel, lock and bolt; see FIT-TABLE.md, log M-014..M-020)
  NOTHING IS TO BE PRINTED UNTIL SAMUEL SAYS GO. Print order: dry ASA, 00 coupon (+ 00b lock band), report, then 02 onward.
  04 hub is now TWO parts: hub + a flat lower flange ring (the old one-piece hub had flanges printed in mid-air).
     Carriers print on a new small flat. Leg plugs have crush ribs. Lever key slot 13.4 mm.
  03 frame: countersunk tube holes (upper tubes now sit on a cone, 0.4 mm play), loose chips removed.
  09/10 PVC feet + heads: pipe sleeve opened to 0.6 mm with six crush ribs (push on by hand, then G/flex).
  11 upper tubes: cone shoulder, chamfered tip.  05 crown: crush ribs.  06 cradles: more room over the tongue.
  08a posts: no longer overlap on the plate, M5 nut slot 8.5 x 5.0, fillet trimmed.
  09/10/11 are split: print ONE first (09a/10a/11a), try it on the pipe/base/frame, then the other three.
  New coupon 00 (K1-K12) and optional 00c (snap + thread). Unchanged: 00b, 01r, 02, 08b.
  Old r7 files are in _r7-backup. Do not print them.

WHAT CHANGED IN r7: hardware fits. 04 hub: countersink for 1/4-20 x 1-1/2 316 FLAT-head bolts from below,
  nylocs on top (M-011). 08a posts: counterbore for washer + nyloc; 1/4-20 x 2 in bolts go up from below (M-012).
  Hardware list corrected (M-013). Nothing else changed.

WHAT CHANGED IN r6: lock seat snugger (stronger side ribs, radial tip ribs, 0.1 mm floor gap).
  Slide/twist/unlock unchanged. Files: 00, 00b, 01, 01r, 02, 10.

WHAT CHANGED IN r5 (after the r4 fit test: fit good, lock loose, heavy stringing)
  Twist lock tightened (0.25 radial, 0.45 side, 0.35 vertical) + crush ribs that grip the tab in the lock:
  01/01r socket, 02 base, 10 heads. New plate 00 FIT COUPON: print it before any big plate.
  Anti-stringing: nozzle 250 C (first layer 255), retraction 1.4 mm @ 35 mm/s, 70 % retract before wipe,
  Z hop 0.2 mm. DRY THE ASA 80 C / 8 h FIRST.

WHAT CHANGED IN r4 (after the first fit test jammed)
  Fixed: twist-lock slot (01 socket, 02 base, 10 heads), pump cradles overlapped each other (06a/06b),
  PVC pipe sat high in the feet/heads (09/10, and the pipe cut length is now 223.7 mm, not 226.9),
  tight sliding/turning fits on the lever brace (03, 04, 05), carrier ends hit the hub at full open (04).
  Slicer: nozzle 255 C (first layer 260), retraction 1.2 mm, scarf seam on outer walls, seam at the back.
  Unchanged parts: 07, 08a, 08b, 11 and the spigot/DTP clip in 01.

 #    File                                          Print?
 00   00_FIT_COUPON_print_before_big_plates.3mf     FIRST (after drying the ASA). ~50 g, 12 pieces K1-K12.
 00b  00b_LOCK_BAND_ONLY_retest.3mf                 with 00: lock band, test with your OLD tabbed spigot.
 00c  00c_FIT_COUPON_snap_and_thread_extras.3mf     optional, ~26 g: nozzle insert snap + overflow thread.
 01r  01r_REPRINT_socket_only.3mf                   optional: full-height socket.
 01   01_fit_test_PRINT_FIRST.3mf                   optional: fresh full fit test (spigot now has a chamfered tip).
 02   02_base.3mf                                   after the coupon passes
 03   03_brace_frame.3mf
 04   04_hub_ring_links_carriers_leg_plugs.3mf
 05   05_hub_collar_overflow_crown.3mf
 06a  06a_pump_cradle_ONE_fit_check.3mf             drop a real Tsunami T800 in before printing 06b
 06b  06b_pump_cradles_other_3.3mf
 07   07_overflow_kit.3mf                           see the note on the centre adapter below
 08a  08a_starboard_plate_posts_x4.3mf
 08b  08b_cord_clamp_rim_saddle.3mf
 09a  09a_pvc_tube_foot_ONE_first.3mf               try it on the real pipe and in the base, then 09b
 09b  09b_pvc_tube_feet_other_3.3mf
 10a  10a_pvc_tube_head_ONE_first.3mf               try it on the real pipe, then 10b
 10b  10b_pvc_tube_heads_other_3.3mf
 11a  11a_upper_tube_ONE_first.3mf                  try it in a head and through the frame, then 11b
 11b  11b_upper_tubes_other_3.3mf

WHAT EVERY PART IS FOR
 00 fit coupon (test pieces; throw away after). FIT-TABLE.md has the test for each piece.
   K1 frame leg-bore slice | K2 carrier slice (as designed) | K3 carrier slice (tight, notched) | K4 hub journal slice
   K5 frame centre ring | K6 hub collar ring | K7 hub flange ring slice | K8 bolt/nut/key gauge bar
   K9 4 in PVC sleeve ring | K10 overflow crown socket ring | K11 leg plug stub | K12 150 mm shrink bar (measure it)
 00b lock band = short slotted ring; test with the old tabbed spigot (push into the lock, light grip, no rattle).
 00c X1 foot funnel piece + X2 19 mm nozzle insert (should click in), X3 thread stub + X4 nut ring (spin on by hand).
 01 / 01r  fit test (test pieces, not rack parts; throw away after)
   ring with tabs (spigot)      = the bottom end of a tube. Its 3 tabs go into the socket's slots.
   ring with slots (socket)     = the top of a tube / the base collar. TEST: tabs slide straight down,
                                  twist 30 deg, push down ~3 mm into the lock (crush ribs grip it), by hand.
                                  Lift and twist back to release.
   block with round hole        = leg-bore gauge (end of the brace frame). A 3/4 in 316 leg tube should
                                  slide in without wobble. Test when you have a tube; the two hex
                                  pockets hold nylock nuts for the frame bolts.
   small open box               = holder for the waterproof DTP power plug pair. Push the plugs in; they
                                  should seat and stay.
 02 base                        sits on the well floor: 4 twist-lock collars for the tubes, water manifold
                                and hose barbs from the pumps, centre hole for the overflow.
 03 brace frame                 square frame that clamps round the 4 tube heads; carries the 4 legs that
                                push out to the well walls.
 04 hub                         the turning centre of the lever brace (turn it with the key from the top).
    hub ring (NEW)              flat lower flange. BEFORE the hub goes into the frame: slip the ring up onto the
                                hub from below until it seats on the shoulder (pointer notch to the hub's mark),
                                put the four links between ring and hub flange, and bolt through with the four
                                1/4-20 x 1-1/2 flat-head bolts from below (heads flush in the ring). The nylocs
                                slide into the slots in the hub. Then drop the hub through the frame.
    links x4                    connect the hub to the carriers; turning the hub pushes the legs out.
    carriers x4                 slide in the frame's 4 bores; each pushes one leg.
    leg plugs inner x4          epoxy into the inner end of each 316 leg tube (spring seat).
    leg plugs outer x4          epoxy into the outer end; the rubber foot pad's stud goes through it.
 05 hub collar                  slips under the frame onto the hub; one M4 bolt through both stops the hub
                                lifting out.
    overflow crown              slotted cap on top of the 1-1/4 in PVC overflow pipe; its rim = water level.
 06a/06b pump cradles x4        hold one pump each on the base; strap slots for a 25 mm strap. The pairs sit
                                side by side (A next to B).
 07 overflow kit
    insert cores S/L, washers,  universal drain plug: rubber sleeve on the core, wing nut squeezes it to seal
    wing nut                    the boat's drain (S for 1.1-1.3 in drains, L for 1.3-1.6 in).
    centre adapter              ONLY for an off-centre drain. Its side hose barb is too close to the base
                                collars for a 1 in hose (see the mistakes log). Do not use it yet.
    nozzle inserts 19/25 mm     snap into the bottom of a tube to make the water jet smaller for small bait.
    bushing 41.3 mm             centres a 1-5/8 in standpipe in the base's centre hole.
 08a posts x4                   hold the StarBoard top plate up on the brace frame.
 08b cord clamp + rim saddle    clamp the boat 12 V cord under the plate; the saddle protects the cord where
                                it goes over the well rim.
 09 feet x4                     bottom of each lower tube: twist-lock spigot + water funnel; the PVC pipe is
                                pushed onto crush ribs in its top sleeve, then G/flex.
 10 heads x4                    top of each lower tube: glued onto the PVC pipe, twist-lock socket for the
                                upper tube on top.
 11 upper tubes x4              top section with the overflow slots (weirs); its rim sits flush with the plate.

BUY / CUT
  4 in SDR 35 PVC (ASTM D3034, OD 107.06 mm): 4 pieces x 223.7 mm (8.81 in), square cut, deburred.
     If already cut at 226.9 mm: sand a 3.3 mm x 45 deg chamfer on the OUTSIDE edge of the top end.
  StarBoard 29 x 18.5 in ellipse. Tube holes 110 mm: cut on the line (0.7 mm per side).
     Drill the four M5 screw holes 9/32 in (7 mm) LAST, marked from the printed posts on the assembled frame.
  3/4 in 316 tube legs: 2 x E235, 1 x E110, 1 x E85; 3 in rubber foot pads; 1/4 in 316 bolts for the brace.

PRO SETTINGS (baked into every file; presets "Tuna ASA Pro 0.6" + "Tuna ASA Pro" to import)
  0.30 mm layers | 0.65 mm lines | 6 walls | 7 top / 6 bottom | gyroid 50 % load parts, 30 % others
  chamber 60 C, door + lid closed | bed 100 C textured PEI + thin glue | part fan 10-30 %, aux fan off
  nozzle 250 C (first layer 255) | max flow 20 mm3/s | retraction 1.4 mm @ 35 mm/s, 70 % before wipe | wipe 2 mm
  spiral Z hop 0.2 | avoid crossing walls | seam at the BACK with scarf seam on outer walls
  clumping detection ON (all but 03), prime tower OFF | no supports
  Filament: DRY 80 C for 8 h before the coupon and every long plate (fuzzy cobweb strings = damp ASA;
  if the coupon still strings, dry again rather than changing settings).
  After each plate: 20 min cool-down with the door shut before opening.
```
