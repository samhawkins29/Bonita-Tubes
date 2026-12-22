# Bonita Bullets lean prototype L1: one print, two tubes (2026-12-22)

Print it twice to hold four baits. **Status: checked in CAD, nothing printed or water-tested.** Print L1a (fit test) first. Do not print L1b until C1 and C2 pass.

![overview](lean-two-tube.png)

## What it is
- One ASA print: two barrels, two nose cones, two flow straighteners, two 3/4-14 NPT pump ports and the SeaSucker plate.
- 227 x 129 x 312 mm (9.0 x 5.1 x 12.3 in). The H2D is 325 mm tall, so the 14 1/4 in Hank height would not fit.
- About 1 kg of ASA and 20 h per print (sliced in PrusaSlicer at our speeds; Bambu Studio will give its own number). Prints rim down, no supports.
- With an Attwood T800 on a short hose under each tube: about 19.4 in from rim to pump bottom, and about 7 in out from the well wall.

## What we took from the research
| Lesson | Here |
|---|---|
| Single print (That Guy) | Barrel, cone, port and mount are one part |
| Pump threaded to the base (That Guy) | 3/4 NPT port. A T800 Mk2 joins with a 3/4 NPT x 3/4 in barb fitting and a short 3/4 in hose. Its outlet thread is 1-3/8 in with an unconfirmed pitch; once measured, a direct port would save about 3 in |
| Silicone nose cone (BigLiveBait) | Takes the r9b silicone inserts S/M/L unchanged. The medium mold is `../one-tube-bucket-test/B3...` |
| Flow straightener (BigLiveBait) | Built-in 45 deg funnel, 36 x 5 mm holes per tube, point facing the jet. No flat faces to trap bubbles |
| Keep the whole bait inside (Marlin) | 9.7 in inside. The rim takes an optional push-in piece of 4 in SDR 35 pipe: 5 in of pipe makes it 13.7 in |
| Bubbles are dangerous | Mount it with the outlet slots (bottom 2.4 in under the rim, top 1.3 in) fully under water |
| Sliding mounts gave trouble | No sliding fits. Two bolts per cup |

## Fish-side surface (rule M-026)
Bare print must never touch a fish. Before any fish: sand the barrels and cones 120 then 220 grit, wipe, brush on two coats of clear laminating epoxy (such as West System 105/207), cure a week, rinse well. CAD allows 0.3 mm for it. Not covered by a datasheet: long-term saltwater soak and fish safety of the coating, so run the pump test with the coated part first. Keep epoxy off the threads and the rim socket.

## SeaSucker mount (two 4.5 in cups, stacked, 128 mm apart)
1. Take the housing off the cup (4 screws). Put two 1/4-20 x 1-1/2 in 316 bolts through its slots from the inside, with a washer and plain nut outside, and tighten. Check they clear the pump. Refit the housing.
2. Push the four studs through the plate. Washer and nyloc behind the plate; a 7/16 in wrench reaches in from the side.
3. Plate slots accept studs 31 to 62 mm apart. SeaSucker does not publish the spacing, so C2 decides.
4. Tie a tether through the 9 mm holes at the top of the plate. Stick the cups on before filling the well.

## Pump strap (added after a review on 2026-12-22)
Do not let the pumps hang on the hose alone. There are 18 mm between them, and by estimate a 0.45 kg pump swings with about 8 N in side chop. Each neck has a hole on both sides: run one long nylon cable tie (up to 7.6 mm wide, about 24 in) under the pump, up through one hole, round the neck and down through the other, and pull the pump up snug. The hose clamps still do the sealing. The strap has not been tried on a real pump, and nothing keeps the pump off a curved well wall, so check that gap when you mount it.

## Fit test L1a (about 60 g, about 1 1/4 h)
- **C1:** screw in a real 3/4 NPT fitting with thread tape. Want 3 to 5 turns by hand, then snug.
- **C2:** bolt it to a real SeaSucker.
- **C3:** push on real 4 in SDR 35 pipe. Only matters for the extension.

## Loads (Claude's estimates, not tested)
| Case, whole two-tube unit | Down, per cup | Pull on top cup |
|---|---|---|
| Parked, tubes full, out of the water | 25 N | 32 N |
| 5.6 g chop, tubes full, well drained | 138 N | 180 N |
| 5.6 g chop, unit under water | 18 N | 23 N |

SeaSucker's distributor gives 18 kg (177 N) safe per cup, so running rough with a drained well is at the limit. Slosh hits are not in this table (earlier estimate: up to about 90 N per tube). Keep the well full, use the tether and start slow. Highest stress in the print is about 2 MPa; ASA is about 37 MPa along the layers.

## Checks run
- Body and coupons are single watertight solids, reloaded from the saved 3MFs.
- Support audit: only the plate slot roofs (25 mm bridges, not a bearing face) and tiny holes are unsupported.
- Inserts S/M/L, studs, washers, nylocs and wrench: 0 overlap. SDR 35 pipe at 0.4 % shrink: about 0.1 mm rib grip.
- Water speed at 8.3 GPM: 0.74 m/s in the straightener holes, 0.29 at the medium nose opening, 0.32 out of the slots.
- Not done: opened in Bambu Studio, any real print, any water.

Source: `source/lean.py` (sizes are parameters at the top). Needs `tubes3.py`, `pvc3.py` (../v3/) and `push_r9.py`, `push_r9b.py` (../r9b-smooth-tubes/source/).
