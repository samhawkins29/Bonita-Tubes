"""r9 checks: interference audit, print-support audit, O-ring gland numbers, volumes vs r8.  python3 check_r9.py"""
import math, os, sys
import numpy as np
os.environ.setdefault('TT_TIER', 'pro')
from manifold3d import Manifold, OpType
import tubes3 as T, rack3 as R, pvc3, asm3 as A
import push_r9 as P

U = lambda ms: Manifold.batch_boolean(list(ms), OpType.Add)
iv = lambda a, b: round((a ^ b).volume(), 2)
rep = []
Z_UP = A.Z_UP            # upper tube spigot tip, unchanged (298)
base = P.base_r9_with_tongues()
nose = P.nose_tube()
up = P.upper_tube()
noses = [nose.translate((x, y, P.ZT)) for (x, y) in T.tube_xy()]
ups = [up.translate((x, y, Z_UP)) for (x, y) in T.tube_xy()]
NO = U(noses); UPS = U(ups)

rep.append('== Interference (mm3; 0 = clear) ==')
rep.append(f'nose tubes vs base (O-ring not modelled; shoulder-on-countersink is line contact): {iv(NO, base)}')
grip = iv(UPS, NO)
rep.append(f'upper tubes vs nose tubes: {grip}  (intended: crush-rib grip only, 6 ribs x 4 tubes)')
rep.append(f'nose tube vs nose tube (neighbours): {iv(noses[0], U(noses[1:]))}')
mech, s = A.brace_mech(R.TH_LOCK, L=R.LEG_LENGTHS[0])
frame = [m for n, m, g, c in mech if n == 'brace_frame'][0].translate((0, 0, A.Z_COL))
mech_rest = U([m.translate((0, 0, A.Z_COL)) for n, m, g, c in mech if n != 'brace_frame'])
rep.append(f'frame vs nose tubes: {iv(frame, NO)}   frame vs upper tubes: {iv(frame, UPS)}   lever mechanism vs tubes: {iv(mech_rest, NO + UPS)}')
for th in (R.TH_OPEN, -15, 0):
    m2, _ = A.brace_mech(th, L=R.LEG_LENGTHS[0])
    mm = U([m.translate((0, 0, A.Z_COL)) for n, m, g, c in m2 if n != 'brace_frame'])
    rep.append(f'  lever at {th:+.0f} deg: mechanism vs tubes {iv(mm, NO + UPS)}')
acc = A.accessories()
cr = U([m for n, m, *_ in acc if n == 'pump_cradle']); pu = U([m for n, m, *_ in acc if n == 'pump'])
ov = U([m for n, m, *_ in acc if n == 'overflow'])
rep.append(f'pump cradles vs base: {iv(cr, base)}  vs nose tubes: {iv(cr, NO)}   pumps vs base: {iv(pu, base)}  vs nose tubes: {iv(pu, NO)}')
rep.append(f'overflow (adapter + pipe + crown) vs base: {iv(ov, base)}  vs tubes: {iv(ov, NO + UPS)}')
# r8 base envelope: the new base must stay inside what the cradles were checked against (plus barbs, unchanged)

c = P.brain_cradle(); w = P.wte()
M0 = U([m.translate((0, 0, A.Z_COL)) for n, m, g, cc in A.brace_mech(R.TH_OPEN, L=R.LEG_LENGTHS[-1])[0]] + [m.translate((0, 0, A.Z_COL)) for n, m, g, cc in mech])
rep.append(f'brain cradle vs base {iv(c, base)} tubes {iv(c, NO + UPS)} pump cradles {iv(c, cr)} pumps {iv(c, pu)} brace (open+locked, longest legs) {iv(c, M0)}')
rep.append(f'4 in WTE (200 mm tube, ~245 assembled, assumed) vs tubes {iv(w, NO + UPS)} base {iv(w, base)} pumps {iv(w, pu)} brace {iv(w, M0)} cradle {iv(w, c)}; '
           f'grown 4 mm vs tubes {iv(Manifold.cylinder(P.WTE_L, P.WTE_R + 4, P.WTE_R + 4, 128).translate((0, P.WTE_YC, P.WTE_Z0)), NO + UPS)}; top cap {P.WTE_Z0 + P.WTE_L:.0f} mm = {490 - P.WTE_Z0 - P.WTE_L:.0f} mm under the plate top')
rep.append('\n== Seated nose in socket: radial gaps along the spigot (CAD, per side) ==')
prof, top = P.socket_profile()
def bore_r(z):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return None
worst = 9
for zl in np.arange(0.0, P.SPIG_L, 0.25):
    z = P.ZT + zl
    rb = bore_r(z)
    if rb is None: continue
    rs = P.spigot_r(zl)
    if P.GROOVE_Z - (P.LAND_D / 2 - P.GROOVE_D / 2) < zl < P.GROOVE_Z + P.GROOVE_W: continue   # groove
    worst = min(worst, rb - rs)
rep.append(f'min radial gap spigot lands vs socket (excluding the 45 deg seat): {worst:.3f} mm (seat cone touches by design)')
rr = P.SOCK_BORE / 2 - P.RIDGE_H
rep.append(f'lands vs detent ridge while pushing in: {rr - P.LAND_D/2:.2f} mm radial (target >= 0.35 after print)')

rep.append('\n== O-ring gland (AS568-333 EPDM 70A, ID 62.87, CS 5.33) ==')
stretch = P.GROOVE_D / P.OR_ID - 1
cs = P.OR_CS * (1 - 0.5 * stretch)     # cross-section shrinks about half the stretch (Parker rule of thumb)
def sq(bore, groove): return (cs - (bore - groove) / 2) / cs
nom = sq(P.SOCK_BORE, P.GROOVE_D)
# tolerance model (FIT-TABLE r8): holes print 0.05-0.25 small on dia, outside faces 0-0.10 big; shrink 0.4 % +-0.2 on both printed parts
cases = []
for hole in (-0.05, -0.25):
    for out_ in (0.0, 0.10):
        for sh in (0.002, 0.006):
            b = P.SOCK_BORE * (1 - sh) + hole; g = P.GROOVE_D * (1 - sh) + out_
            cases.append(sq(b, g))
rep.append(f'stretch on the groove {stretch*100:.1f} %  (target 1-5 %)')
rep.append(f'squeeze nominal {nom*100:.1f} %, as printed {min(cases)*100:.1f}-{max(cases)*100:.1f} %  (static seal target 10-25 %; low end keeps the push force down)')
ridge_sq = sq(P.SOCK_BORE - 2 * P.RIDGE_H, P.GROOVE_D)
rep.append(f'squeeze while crossing the {P.RIDGE_H} ridge: {ridge_sq*100:.1f} % nominal, up to {(max(cases) + P.RIDGE_H/cs)*100:.1f} % as printed (keep < 30 %)')
area = math.pi / 4 * cs ** 2
gl = (P.SOCK_BORE - P.GROOVE_D) / 2
gland_area = gl * P.GROOVE_W + 0.5 * (P.LAND_D / 2 - P.GROOVE_D / 2) ** 2
rep.append(f'gland fill {area / gland_area * 100:.0f} %  (keep < 85 %)')
free_or = P.GROOVE_D / 2 + cs
rep.append(f'free O-ring OD on the spigot {2*free_or:.2f} mm; lead-in starts at {2*(free_or+0.3):.2f}; seal bore {P.SOCK_BORE}')
# push force estimate: Parker running-friction rule of thumb ~ 1.5-3 lbf per inch of seal circumference at 15 % squeeze, 70A
circ_in = math.pi * P.SOCK_BORE / 25.4
rep.append(f'push force estimate (unmeasured): {1.0*circ_in:.0f}-{2.5*circ_in:.0f} lbf greased with silicone, about 1.5x that crossing the ridge')

rep.append('\n== Top socket crush ribs (upper tube push-in) ==')
rep.append(f'upper spigot {P.UP_SPIG_OD} in socket {P.UP_SOCK_ID}: wall gap +{(P.UP_SOCK_ID-P.UP_SPIG_OD)/2:.2f}, rib grip {P.UP_RIB_GRIP:.2f} CAD, '
           f'{P.UP_RIB_GRIP+0.0:.2f}-{P.UP_RIB_GRIP+0.05+0.125:.2f} as printed (rib tips are a "hole": come out 0.03-0.13 further in; spigot 0-0.05 big per side)')

rep.append('\n== Print-support audit (faces facing down steeper than 45 deg, above the bed) ==')
def down_area(m, label):
    mesh = m.to_mesh(); v = np.array(mesh.vert_properties)[:, :3]; f = np.array(mesh.tri_verts)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    zc = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    bad = (nz < -0.7072) & (zc > 0.3)
    return f'{label}: {ar[bad].sum():.0f} mm2 overhang' + (f' (z {zc[bad].min():.1f}-{zc[bad].max():.1f})' if bad.any() else '')
inv = nose.rotate((180, 0, 0)); inv = inv.translate((0, 0, -inv.bounding_box()[2]))
rep.append(down_area(inv, 'nose tube, printed upside down (rim on bed)'))
rep.append(down_area(base, 'base, upright'))
rep.append(down_area(up, 'upper tube, upright (r8 orientation)'))
rep.append('  (spoke bars across the throat print as short 36 mm bridges in the nose; barb roots as on r8)')

rep.append('\n== Volumes and print time (Claude estimate from mesh volume, 42 g/h on 0.6, ASA 1.07 g/cm3; Bambu Studio gives the real time) ==')
def gh(vol): return vol / 1000 * 1.07 / 42
r8 = {'02 base': R.base2().volume(), '09 PVC feet x4': 4 * pvc3.foot().volume(), '10 PVC heads x4': 4 * pvc3.head().volume(), '11 upper tubes x4': 4 * T.upper_tube().volume()}
r9 = {'base (new)': base.volume(), 'brain cradle (new)': P.brain_cradle().volume(), 'nose tubes x4 (new, one piece)': 4 * nose.volume(), 'upper tubes x4 (lugs removed)': 4 * up.volume()}
for k, v in r8.items(): rep.append(f'  r8 {k:28s} {v/1000:7.0f} cm3  {gh(v):5.1f} h')
for k, v in r9.items(): rep.append(f'  r9 {k:28s} {v/1000:7.0f} cm3  {gh(v):5.1f} h')
d = sum(r9.values()) - sum(r8.values())
rep.append(f'  change: {d/1000:+.0f} cm3 = {gh(d):+.1f} h of printing (and no PVC cutting, gluing or #8 screws)')
H = P.H_LOW
rep.append(f'nose tube height {H:.0f} mm (H2D max Z 325), max dia {nose.bounding_box()[3]*2:.1f}; 4 fit on one plate in a 2x2 at 128 mm pitch: {2*61.25+128 <= 320}')
rep.append(f'base footprint {base.bounding_box()[3]-base.bounding_box()[0]:.0f} x {base.bounding_box()[4]-base.bounding_box()[1]:.0f} mm incl. tongues/barbs; r8 {R.base2().bounding_box()[3]-R.base2().bounding_box()[0]:.0f} x {R.base2().bounding_box()[4]-R.base2().bounding_box()[1]:.0f}')
print('\n'.join(rep))
open(sys.argv[1] if len(sys.argv) > 1 else 'check_r9.txt', 'w').write('\n'.join(rep) + '\n')
