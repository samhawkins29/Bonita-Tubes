"""r9b checks: interference, fish-contact audit, print-support audit, volumes vs r8.  python3 check_r9b.py OUT"""
import math, os, sys
import numpy as np
os.environ.setdefault('TT_TIER', 'pro')
from manifold3d import Manifold, OpType
import tubes3 as T, rack3 as R, pvc3, asm3 as A
import push_r9 as P, push_r9b as B
U = lambda ms: Manifold.batch_boolean(list(ms), OpType.Add)
iv = lambda a, b: round((a ^ b).volume(), 2)
rep = ['== r9b interference (mm3; 0 = clear) ==']
base = P.base_r9_with_tongues()
at = lambda m: [m.translate((x, y, 0)) for (x, y) in T.tube_xy()]
foot = B.foot().translate((0, 0, P.ZT)); ins = B.insert('L').translate((0, 0, P.ZT)); dif = B.diffuser().translate((0, 0, P.ZT + B.DIFF_SEAT_Z + 0.5))
lp, up, hd = B.lower_pipe(), B.upper_pipe(), B.head(); rim = B.rim_ring().translate((0, 0, B.Z_PLATE_TOP - 2.0))
F, I, D, LP, UP, H, RM = (U(at(m)) for m in (foot, ins, dif, lp, up, hd, rim))
rep.append(f'feet vs base {iv(F, base)} (O-ring not modelled; 45 deg seat is line contact)   feet vs neighbours {iv(at(foot)[0], U(at(foot)[1:]))}')
rep.append(f'insert vs foot {iv(I, F)}   diffuser vs foot {iv(D, F)}   insert vs diffuser {iv(I, D)}   insert vs lower pipe {iv(I, LP)}')
rep.append(f'lower pipe vs foot {iv(LP, F)}  vs head {iv(LP, H)}   upper pipe vs head {iv(UP, H)}   rim ring vs upper pipe {iv(RM, UP)}  (crush-rib grips only)')
rep.append(f'lower pipe vs upper pipe {iv(LP, UP)}; seam inside the head: lower pipe top {B.lower_pipe_len()[1]:.1f}, upper pipe bottom {B.ZM:.1f} (stop ring {B.STOP_RI - B.PIPE_ID/2:.1f} mm behind the bore)')
Ms = []
for th in (R.TH_OPEN, -15, 0, R.TH_LOCK):
    mech, _ = A.brace_mech(th, L=R.LEG_LENGTHS[0]); Ms += [m.translate((0, 0, A.Z_COL)) for n, m, g, c in mech]
mech, _ = A.brace_mech(R.TH_LOCK, L=R.LEG_LENGTHS[-1]); Ms += [m.translate((0, 0, A.Z_COL)) for n, m, g, c in mech]
frame = [m for n, m, g, c in mech if n == 'brace_frame'][0].translate((0, 0, A.Z_COL))
MECH = U(Ms) - frame
TUB = U([F, LP, UP, H, RM])
rep.append(f'frame vs tubes {iv(frame, TUB)} (head top = frame underside, face contact)   lever mechanism (4 angles, short+long legs) vs tubes {iv(MECH, TUB)}')
acc = A.accessories()
cr = U([m for n, m, *_ in acc if n == 'pump_cradle']); pu = U([m for n, m, *_ in acc if n == 'pump']); ov = U([m for n, m, *_ in acc if n == 'overflow'])
rep.append(f'pump cradles vs tubes {iv(cr, TUB)}  pumps vs tubes {iv(pu, TUB)}  overflow vs tubes {iv(ov, TUB)}')
bc, w = P.brain_cradle(), P.wte()
rep.append(f'brain cradle vs tubes {iv(bc, TUB)}  4 in WTE vs tubes {iv(w, TUB)}; WTE grown 4 mm vs tubes {iv(Manifold.cylinder(P.WTE_L, P.WTE_R + 4, P.WTE_R + 4, 128).translate((0, P.WTE_YC, P.WTE_Z0)), TUB)}')
plate_hole = U([Manifold.cylinder(12.7, 55.0, 55.0, 128).translate((x, y, B.Z_PLATE_TOP - 12.7)) for (x, y) in T.tube_xy()])
rep.append(f'upper pipe radial clearance in the 110 mm StarBoard hole: {55.0 - B.PIPE_OD/2:.2f} mm; in the 110.2 mm frame hole: {R.HOLE_R - B.PIPE_OD/2:.2f} mm')

rep.append('\n== Fish-contact audit (everything the fish can touch, bottom to top) ==')
k = (T.R_IN - B.CONE_R0) / B.CONE_L
for s in 'LMS':
    ro = B.OPENINGS[s] / 2
    wall_b = (B.CONE_R0 - B.INS_CLR) - ro
    rep.append(f'insert {s}: nose opening {2*ro:.0f} mm, cone 96 -> {2*ro:.0f} mm over {B.SEAT_Z - 0.5 - B.PLEN_Z1 - 1.5:.0f} mm '
               f'(half angle {math.degrees(math.atan((B.INS_TOP_ID/2 - ro)/(B.SEAT_Z - 0.5 - B.PLEN_Z1 - 1.5))):.1f} deg), wall {wall_b:.1f} mm at the nose, '
               f'{B.insert(s).volume()/1000:.0f} cm3 silicone (~{B.insert(s).volume()/1000*1.18:.0f} g)')
rep.append('silicone (cast against the smoothed core) -> 2.5 mm step OUT to the PVC bore (faces up: nothing to catch going in or out)')
rep.append(f'lower PVC {B.lower_pipe_len()[0]:.0f} mm -> 5 mm seam (pipe ends deburred and rounded; printed stop ring 1 mm behind the bore) -> upper PVC {B.upper_pipe_len():.0f} mm with {B.WEIR_N} x 3/4 in outlet holes (edges rounded)')
rep.append('diffuser: 10 mm below the insert opening, under the plenum; the nose rests in the silicone cone, not on the diffuser')
rep.append('printed ASA surfaces the fish can touch: NONE')

rep.append('\n== Flow ==')
Q = 8.3 * 3.785 / 60 / 1000    # m3/s per tube
dif_area = 30 * math.pi * 2.5 ** 2
rep.append(f'per tube 8.3 GPM = {Q*1e6:.0f} cm3/s; through the diffuser holes ({dif_area:.0f} mm2) {Q/(dif_area*1e-6):.2f} m/s; '
           + ', '.join(f'nose opening {s} {Q/(math.pi*(B.OPENINGS[s]/2000)**2):.2f} m/s' for s in 'LMS') + f'; in the 4 in bore {Q/(math.pi*(B.PIPE_ID/2000)**2):.2f} m/s')
wa = B.WEIR_N * math.pi * (B.WEIR_D / 2) ** 2
v_out = Q / (wa * 1e-6); dh = (v_out / 0.62) ** 2 / 19.62 * 1000
rep.append(f'outlets: {B.WEIR_N} x 3/4 in holes, {wa:.0f} mm2, all under water: exit {v_out:.2f} m/s, extra head in the tube {dh:.1f} mm')

rep.append('\n== Zero-bubble audit (M-027) ==')
hub = U([m.translate((0, 0, A.Z_COL)) for n, m, *_ in mech if 'hub' in n]) if any('hub' in n for n, *_ in mech) else None
wl = A.water_level()
top_out = B.WEIR_CREST + B.WEIR_D
rep.append(f'well water level (overflow crown rim) {wl:.1f} mm; hub stop disc {A.Z_COL + R.STOP_Z:.0f}; crown vs hub {iv(ov, hub) if hub is not None else "n/a"} mm3')
rep.append(f'outlet holes {B.WEIR_CREST:.0f}-{top_out:.0f} mm: tops {wl - top_out:.1f} mm UNDER the surface -> submerged discharge, no free fall, no splash '
           f'(r9b first draft: crest 400, free fall {400 - 340.6:.0f} mm at ~{math.sqrt(2*9.81*0.0594):.1f} m/s impact = entrains air)')
rep.append(f'outlet holes vs frame top {A.Z_COL + R.BAR_H:.0f}: {B.WEIR_CREST - (A.Z_COL + R.BAR_H):.0f} mm clear; water surface in each tube ~{wl + dh:.0f} mm')
pz0 = R.TAB_T + 1; pz1 = pz0 + 188
rep.append(f'pump intakes (bottom, z ~{pz0:.0f}) {wl - pz0:.0f} mm under the surface, pump tops {wl - pz1:.0f} mm under: no vortex (needs ~50-100 mm at this flow); '
           f'intakes sit outboard at {R.PUMP_CX:.0f} mm, outlets discharge ~{B.WEIR_CREST - pz1:.0f} mm higher and inboard')
rep.append(f'hose run: pump outlet (~z {pz1:.0f}) falls to the base barb (z ~18) with no high loop; at 1.8 m/s in 3/4 in hose start-up air is swept to the tubes')
rep.append(f'O-ring annulus: 4 x {B.VENT_D:.0f} mm vents at z {B.VENT_Z:.1f} (groove root starts {P.GROOVE_Z}): the pocket under the ring vents into the bore')
rep.append(f'diffuser underside: cone, centre {B.DIFF_DROP:.0f} mm low, rises to the hole rings (no flat face down)')
for s in 'LMS':
    ro = B.OPENINGS[s] / 2
    rep.append(f'insert {s} underside rises {B._ins_bottom_z(ro) - B.PLEN_Z1:.1f} mm (20 deg) from the plenum wall to the nose opening: plenum high point = the opening')
rep.append(f'insert bottom bead {B.INS_BEAD} mm over the backing cone for {B.BEAD_L:.0f} mm: seals the plenum corner (no bypass), grips the insert; shows as insert vs foot volume above (intended)')
rep.append('positive pressure everywhere downstream of the pump (diffuser and outlets discharge under water): a leak lets water OUT, never air in; no venturi or spray fittings')

rep.append('\n== Print-support audit (down-facing steeper than 45 deg above the bed, in print orientation) ==')
def down(m):
    mesh = m.to_mesh(); v = np.array(mesh.vert_properties)[:, :3]; f = np.array(mesh.tri_verts)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12); zc = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    bad = (nz < -0.7072) & (zc > 0.3); return f'{ar[bad].sum():.0f} mm2'
def flip(m):
    m = m.rotate((180, 0, 0)); return m.translate((0, 0, -m.bounding_box()[2]))
def bed(m): return m.translate((0, 0, -m.bounding_box()[2]))
cup, core = B.insert_mold('M')
for n, m in (('foot (upside down)', flip(B.foot())), ('head (upright)', bed(B.head())), ('diffuser (upside down)', flip(B.diffuser())), ('rim ring (flat)', B.rim_ring()),
             ('weir jig (lip down)', flip(B.weir_jig())), ('mold cup (upright)', bed(cup)), ('mold core (flange down)', flip(core))):
    rep.append(f'  {n}: {down(m)}')

rep.append('\n== Volumes and print time (Claude estimate from mesh volume, 42 g/h on 0.6, ASA 1.07; Bambu Studio gives the real time) ==')
gh = lambda v: v / 1000 * 1.07 / 42
r8 = {'02 base': R.base2().volume(), '09 feet x4': 4 * pvc3.foot().volume(), '10 heads x4': 4 * pvc3.head().volume(), '11 upper tubes x4': 4 * T.upper_tube().volume()}
r9b = {'base (push-fit)': base.volume(), 'feet x4': 4 * B.foot().volume(), 'heads x4': 4 * B.head().volume(), 'diffusers x4': 4 * B.diffuser().volume(),
       'rim rings x4': 4 * B.rim_ring().volume(), 'brain cradle': bc.volume()}
tools = {'weir drill jig (once)': B.weir_jig().volume(), 'insert mold cup + 3 cores (once)': cup.volume() + sum(B.insert_mold(s)[1].volume() for s in 'LMS')}
for lab, d in (('r8', r8), ('r9b rack', r9b), ('r9b tools', tools)):
    for k_, v in d.items(): rep.append(f'  {lab:10s} {k_:34s} {v/1000:6.0f} cm3 {gh(v):5.1f} h')
dr = sum(r9b.values()) - sum(r8.values())
rep.append(f'  rack parts vs r8: {gh(dr):+.1f} h (includes the new brain cradle); one-time tools +{gh(sum(tools.values())):.1f} h')
sil = sum(B.insert(s).volume() for s in 'LMS') / 1000 * 1.18
rep.append(f'silicone for one L+M+S set: {sil:.0f} g; 4 tubes x 3 sizes: {4*sil/1000:.2f} kg (+10 % waste)')
rep.append(f'PVC: lower {B.lower_pipe_len()[0]:.1f} mm x4, upper {B.upper_pipe_len():.1f} mm x4 = {4*(B.lower_pipe_len()[0]+B.upper_pipe_len())/25.4/12:.1f} ft of 4 in SDR 35')
print('\n'.join(rep)); open(sys.argv[1], 'w').write('\n'.join(rep) + '\n')
