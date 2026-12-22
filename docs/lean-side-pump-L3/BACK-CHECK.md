# L3 back-check against our docs (2026-12-22)

Checked against PRINT-MISTAKES-LOG (M-001 to M-031), FIT-TABLE rules, 3d-printing-best-practices, bait-flow-table, R9B-SMOOTH-TUBE-DESIGN, L1 README, well depth notes and Ben's comparison.

## Problems it found, now fixed
| | Problem | Fix |
|---|---|---|
| M-032 | Pump cable ties ran straight through the pump's outlet nut. The old check only looked at the slots. | Ties and cradle rails moved outboard; ties are now solid bodies in the clash check |
| M-033 | The pump could not slide out sideways past the front cradle rail | Rail lowered; full removal path is now checked |
| M-034 | The straightener spread the jet over the whole cone: 0.2 m/s at the mouth. The flow table wants 0.69 m/s for an 18 in bonito. | New disc sends the flow through a 28 mm ring under the mouth: 0.78 m/s on paper |

## Still broken or not proven
| Rule | State |
|---|---|
| M-026 no print lines on the fish | **Not met as printed.** Needs sanding and two coats of epoxy. Fish and salt safety of the coating is not confirmed |
| M-027 no bubbles | Outlets are under water when the well is full, and the disc has air vents. **Trapped air in the lying pump is untested** (Attwood says outlet up) |
| Every fit proven by a coupon | **All open.** Nothing is printed yet |
| Measure bought parts before the big print | **Open:** pump outlet position and nut, SeaSucker stud spacing and height, well depth |
| Bait flow | 0.78 m/s against 0.69 to 0.73 needed for 18 in fish: almost no margin. At about 5 lb the flow table already calls the pump maxed out |
| SeaSucker load (18 kg safe each) | Fine with the feet on the floor. **Over the limit (256 N against 177 N) if it hangs on the cups alone** in hard chop with a drained well |
| Slices clean in Bambu Studio (M-008) | **Not checked.** Sliced in PrusaSlicer only |
| Inside corners filleted | Only at the SeaSucker plate. Estimated stress is low |

## Passes
| Rule | Result |
|---|---|
| M-002, M-011, M-012, M-030 clashes with bolts, washers, nuts and wrench | 0 overlap, studs 31 to 62 mm apart |
| M-009, M-017, M-018 clearances | joint 0.30 mm a side; bolt holes +0.27 mm radial; pump cradle 0.8 mm; sleeve socket tapers 27.4 to 25.2 mm for a 25.4 mm sleeve |
| M-013, M-028 screw length | #8 x 1/4 (6.35 mm) in 6.9 mm of wall: stops short of the fish |
| M-014, M-016, M-021, M-025 nothing important printed in mid-air | only slot roofs, tie grooves, the web window top and the nut pocket roof are bridges. The nut pulls up on that pocket roof, so P5 tests it |
| M-015 test pieces print like the real part | yes |
| M-019 bed-edge chamfers | nut pocket and rim have them |
| M-020, E-2 closed solids, separate shapes, no overlap | all 9 objects reload watertight |
| M-029 height | 310 and 223 mm, limit 320 |
| M-031 pumps held twice | socket plus two ties |
| 0.30 mm layer heights, walls over 1.3 mm | yes |
| Ben's weak spots | no loose straightener, no tall thin posts, two cups for two tubes |
| M-005 to M-007, M-010, M-022 to M-024, E-1, E-3 to E-5 | settings carried over from the last plate, or a feature L3 does not have. Dry the ASA first |
