# Pro v1 print files checked against the best-practices guide

Checked 2026-12-19 against [`3d-printing-best-practices.md`](3d-printing-best-practices.md). Files checked: the r7 Bambu Studio projects (`pro-v1-bambu-projects/`, plates 00 to 11), the presets "Tuna ASA Pro 0.6" and "Tuna ASA Pro", `FIT-TABLE.md` and `PRINT-MISTAKES-LOG.md`.

How it was checked: every mesh was read out of every 3MF and tested by script (solid and watertight, number of bodies, overlap between parts on the plate, bed-edge chamfer, nozzle reach, circle faceting), and the settings stored in each file were read. Nothing was sliced, because Bambu Studio is not available here, and nothing was printed.

## Must fix before these plates print

| # | Plate | Gap | Evidence |
|---|---|---|---|
| G1 | 08a StarBoard posts | **Posts overlap each other on the plate** and would print fused together. | Post 1 and post 2 share 527 mm³; post 3 and post 4 share 96 mm³ |
| G2 | 03 brace frame | **Four loose pieces** sit inside the frame opening, each about 17 x 17 x 6 mm, attached to nothing. They are not in the "what every part is for" list. | 680 to 719 mm³ each, 59 mm from the frame |
| G3 | 01 fit test, leg-bore block | **Two loose slivers** 1 mm thick, about 12 x 6 mm, 10 mm from the block. | 61 and 73 mm³ |
| G4 | 07 overflow kit, wing nut | Mesh is **not a valid solid** (non-manifold). The slicer may repair it or may print it wrong. | trimesh: not watertight, not a volume |
| G5 | 07 overflow kit, centre adapter | The three hose-barb rings **touch the body but are not fused** to it (zero overlap). They can print as separate shells with a weak joint. | 3 bodies of 426 mm³, 0 mm³ overlap |
| G6 | Project files | The **original 2026-12-18 print pack and the r4 to r6 zips are still in the shared folder**. The original has the twist lock that jammed. | `pro-v1-print-pack/`, `tuna-tube-pro-v1-print-pack.zip`, `...-r4.zip` to `...-r6.zip` |

G2 and G3 are the kind of unexplained piece that turned up on the first plate.

## Settings

| # | Setting | Ours | Guide | Gap |
|---|---|---|---|---|
| S1 | Nozzle temperature | 250 °C (first layer 255) | Bambu stock for H2D 0.6 is 270 °C; data sheet 240 to 270 | Lowered three times to fight stringing that was a wet spool. Lower temperature weakens the bond between layers, which is the weak direction on load parts. Go back to 260 to 270 °C once the spool is dry and confirm on the coupon. |
| S2 | Shrinkage | 100 % (never measured) | calibrate per spool | 0.6 % shrink would be 0.65 mm on the 108 mm twist-lock rings, more than the 0.5 mm total clearance. One 150 mm bar settles it. |
| S3 | Drying | "80 °C for 8 h" in the print order | same | Correct, but an AMS 2 Pro only reaches 65 °C. The print order should say which dryer and for how long. |
| S4 | Flow dynamics calibration | not mentioned | per spool and nozzle | Add to the print order. |
| S5 | Walls / shells / infill | 6 walls, 7 top, 6 bottom, 50 % on load parts | 5 to 6 walls and 25 %; avoid over 50 %; thick solid bottoms add warp | Strength is fine. Warp risk is high on the base (298 x 291 mm) and frame (316 x 316 mm). 30 % infill with the same walls loses little strength. |
| S6 | Brace frame placement | 2 mm from the bed edge on both sides in Y, 1.5 mm brim | bed is about 7 °C cooler at the edges | Corners most likely to lift. Heat soak 30 min and watch the first layers. |
| S7 | Preset names inside the 3MFs | stock names with our values stored as changes | must accept "Use Modified Value" on open | If that prompt is declined the file prints at stock settings. Never sliced by script, so warnings and times are unknown. |

In line with the guide: chamber 60 °C, bed 100 °C with glue, part fan 10 to 30 %, aux fan off, Classic walls, elephant foot 0.15, seam at the back with scarf, avoid crossing walls, retraction 1.4 mm, flow cap 20 mm³/s, no supports.

## Design

| # | Gap | Detail |
|---|---|---|
| D1 | **No bed-edge chamfers** on most parts | Base, frame, hub, collar, heads, sockets, cradles, posts, coupon rings C1, C2, C5, C6, C7 have identical outlines at 0.05 and 0.95 mm. Only the slicer's 0.15 mm compensation stands between the first layer and the fits. The feet, nozzle inserts and carriers do have a taper. |
| D2 | Coupon tests **one clearance per joint** | The guide says bracket 3 or 4 values so one print finds the right one. Each miss so far cost a reprint (r4, r5, r6). |
| D3 | Coupon C3 is **not in the real print orientation** | The carrier slice prints flat; the real carriers print on their side. A pass on C3 does not fully carry over. C2 is in the real orientation. |
| D4 | Horizontal 20 mm bores in the frame have **round roofs** | No teardrop or flat top, no supports. The roof sags into a sliding bore. C2 will show how much. |
| D5 | **Layer direction against load** on the hub and posts | The hub prints 187 mm tall and the posts 120 mm tall, standing up, so twisting and side loads cross the layers, where ASA keeps about 12 % of its impact toughness. This is read from the print orientation only; no stress numbers were run. |
| D6 | Parts named `geometry_0` to `geometry_3` on plates 08a and 08b | No plain names in Studio and no part ID embossed on any part. |
| D7 | Fit table has no "coupon verified" status per row | 29 rows pass on CAD numbers; only the twist lock, carrier, hub and bolt rows have been printed. |

## Passed

- All other parts are single, watertight solids (64 of 71 objects clean).
- Circles are finely faceted (270 to 390 segments on the rings), so faceting does not change the fits.
- Every part is inside the right nozzle's reach (X 25 to 350, Y 0 to 320) and sits flat on the bed.
- Fit-table clearances agree with the researched ranges: 0.40 to 0.45 mm per side for printed sliders, 0.25 mm and up on metal and PVC, crush ribs on the lock.
- The mistakes log, fit table, coupon plate and release checks already exist and match the guide's process.

## Not checked

Slicer warnings and sliced times, walls thinner than 1.3 mm, overhang angles, and the export tolerance in the CAD scripts.
