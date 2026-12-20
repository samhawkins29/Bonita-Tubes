"""Assemble v3 (TT-4S), run interference checks.  python3 asm3.py OUT"""
import sys, os, json, math
import numpy as np
from manifold3d import Manifold, OpType
import rack3 as R
import tubes3 as T

PVC = os.environ.get('TT_PVC', '0') == '1'           # prototype v1: lower tube bodies are 4 in SDR 35 PVC pipe
RISE_IN = int(os.environ.get('TT_RISE', '0'))          # rack height risers, inches (0-7): plate sits ~1 in under each well's lid
RISERS = ([RISE_IN] if RISE_IN else []) if os.environ.get('TT_TIER', 'normal') == 'pro' else [n for n in (4, 2, 1) if RISE_IN & n]   # Pro: one riser per height (recheck 2, 3/3)
RZ = 25.4 * RISE_IN
Z_BASE_TOP = T.PLATE_T + 30 + 1 - T.SPIG_L            # where the first tube's spigot starts
Z_LOW = Z_BASE_TOP + RZ
Z_COL = Z_LOW + T.H_LOW
Z_UP = Z_COL + 1 - T.SPIG_L
LEG_SHOWN = 120


def union(ms):
    return Manifold.batch_boolean(list(ms), OpType.Add) if ms else Manifold()


def brace_mech(theta, L=LEG_SHOWN, compress=0.0):
    out = []
    s = R.s_of(theta)
    out.append(('brace_frame', R.brace_frame(), 'Lever brace', '#f2a541'))
    out.append(('hub', (R.hub() + R.hub_ring() + R.hub_collar()).rotate((0, 0, theta)), 'Lever brace', '#e0892a'))
    zc = R.ZC
    for phi in (0, 90, 180, 270):
        hp = np.array([R.RP * math.cos(math.radians(theta + phi)), R.RP * math.sin(math.radians(theta + phi))])
        rp = np.array([s * math.cos(math.radians(phi)), s * math.sin(math.radians(phi))])
        d = rp - hp
        ang = math.degrees(math.atan2(d[1], d[0]))
        out.append(('link', R.link().rotate((0, 0, ang)).translate((hp[0], hp[1], R.Z_LINK)), 'Lever brace', '#c46f17'))
        out.append(('carrier', R.carrier().translate((s, 0, zc)).rotate((0, 0, phi)), 'Lever brace', '#888888'))
        x0 = s + R.LEG_IN_OFF - compress
        if R.TIER == 'normal' and L <= R.PRINTED_LEG_MAX:
            leg = R.leg_rod_printed(L).translate((x0, 0, zc))
        else:
            leg = R.leg_tube(L).translate((x0, 0, zc)) + R.leg_plug_inner().translate((x0, 0, zc)) + R.leg_plug_outer().translate((x0 + L, 0, zc))
        out.append(('leg', leg.rotate((0, 0, phi)), 'Lever brace', '#b8c0c8'))
        stud = Manifold.cylinder(25, 4.75, 4.75, 24).rotate((0, 90, 0)).translate((x0 + L + 4, 0, zc))
        pad = Manifold.cylinder(15, R.FOOT_PAD_R, R.FOOT_PAD_R, 48).rotate((0, 90, 0)).translate((x0 + L + 4 + 12, 0, zc))
        out.append(('foot', (stud + pad).rotate((0, 0, phi)), 'Lever brace', '#333333'))
    return out, s


def water_level():
    """Overflow crown rim: 1 in below the shelf floor, so the cartridges sit just above the water (person, 2026-12-14)."""
    # r9b (M-027, zero-bubble rule): the well runs high (~395 mm) so the tube outlets discharge UNDER water.
    # Crown rim sits 2.4 mm under the hub stop disc, as before.
    return Z_COL + R.STOP_Z - 2.4


def pvc_length():
    return water_level() - R.CROWN_H + R.CROWN_SOCK - 45.0 + 30.0     # + 30 mm in the adapter socket


def accessories():
    out = []
    F = R.FACES
    for k in ('cells', 'pod'):
        for lx in R.LATCH_XS:
            out.append(('latch', R.latch(lx).translate((0, 0, Z_COL)).rotate((0, 0, F[k])), 'Latch', '#f07a1a'))
        out.append(('shelf', R.shelf().translate((0, 0, Z_COL)).rotate((0, 0, F[k])), 'Power cell shelf', '#5d8a5d'))
        out.append(('cell', R.cell_h().translate((0, 0, Z_COL)).rotate((0, 0, F[k])), 'Power cell', '#7fbf7f'))
        out.append(('cell_lid', R.cell_h_lid().translate((0, 0, Z_COL)).rotate((0, 0, F[k])), 'Power cell', '#6aa86a'))
    for k in ('pumpsR', 'pumpsL'):
        for xc in (-50, 50):
            out.append(('pump_cradle', R.pump_cradle(xc).rotate((0, 0, F[k])), 'Pump cradle', '#3f7f95'))
            pump = Manifold.cylinder(188, 47.0, 47.0, 48).translate((xc, R.PUMP_CX, R.TAB_T + 1))
            out.append(('pump', pump.rotate((0, 0, F[k])), 'Pump (bought)', '#9ec9d3'))
    out.append(('flush_manifold', R.flush_manifold().translate((0, 0, Z_COL)).rotate((0, 0, F['pod'])), 'Flush port', '#4a90d9'))
    for qx in (1, -1):
        for qy in (1, -1):
            out.append(('top_plate', R.plate_quarter(qx, qy).translate((0, 0, RZ)), 'Top plate', '#f4f4f4'))
    for k in ('pod', 'cells'):
        out.append(('dtp_hatch', R.dtp_hatch().rotate((0, 0, F[k])).translate((0, 0, RZ)), 'Top plate', '#f4f4f4'))
    for sx in (1, -1):
        out.append(('plate_post', R.plate_post().rotate((0, 0, 0 if sx > 0 else 180)).translate((0, 0, Z_COL)), 'Plate post', '#f4f4f4'))
    # rack-owned overflow: centre adapter on the floor, 1-1/4 in PVC cut to the mark, slotted crown = water level
    crest = water_level()
    pvc_top = crest - R.CROWN_H + R.CROWN_SOCK
    out.append(('overflow', R.centre_adapter() + R.ring(pvc_top - 45.0, R.OVF_PVC_OD / 2, R.OVF_PVC_OD / 2 - 3.6, z=45.0)
                + R.overflow_crown().translate((0, 0, pvc_top - R.CROWN_SOCK)), 'Overflow', '#9aa4ad'))
    out.append(('pod_cradle', R.pod_cradle().rotate((0, 0, F['pod'])), 'Control pod', '#c9a84a'))
    pod = R.box(-R.POD_W / 2, R.POD_Y0, R.POD_Z0, R.POD_W / 2, R.POD_Y0 + R.POD_D, R.POD_Z0 + R.POD_H)
    out.append(('pod', pod.rotate((0, 0, F['pod'])), 'Control pod', '#f6d78b'))
    return out


def tubes_parts():
    out = [('base2', R.base2(), 'Base', '#2f6f8f')]
    low, up = T.lower_tube(), T.upper_tube()
    z = Z_BASE_TOP
    if PVC:                                    # prototype v1: PVC pipe bodies, rise taken by a longer pipe, no risers
        import pvc3
        low = pvc3.lower_tube_pvc(RISE_IN)
        for (x, y) in T.tube_xy():
            out.append(('tube_lower', low.rotate((0, 0, -T.TWIST)).translate((x, y, Z_BASE_TOP)), 'Lower tube (PVC)', '#e9eef2'))
            out.append(('tube_upper', up.rotate((0, 0, -2 * T.TWIST)).translate((x, y, Z_UP)), 'Upper tube', '#cfd9e0'))
        return out
    for n in RISERS:
        rs = T.tube_riser(n).rotate((0, 0, -T.TWIST))
        for (x, y) in T.tube_xy():
            out.append(('tube_riser', rs.translate((x, y, z)), 'Riser', '#1d1f22'))
        z += 25.4 * n
    for (x, y) in T.tube_xy():
        out.append(('tube_lower', low.rotate((0, 0, -T.TWIST)).translate((x, y, Z_LOW)), 'Lower tube', '#e9eef2'))
        out.append(('tube_upper', up.rotate((0, 0, -2 * T.TWIST)).translate((x, y, Z_UP)), 'Upper tube', '#cfd9e0'))
    return out


def iv(a, b):
    return round((a ^ b).volume(), 1)


def run_checks():
    rep = []
    tp = tubes_parts()
    base = tp[0][1]
    tubes = union([m for n, m, g, c in tp if n.startswith('tube')])
    acc = accessories()
    for theta in (R.TH_OPEN, -40, -15, 0, R.TH_LOCK):
        mech, s = brace_mech(theta, L=R.LEG_LENGTHS[0])
        g = {}
        for n, m, _, _ in mech: g.setdefault(n, []).append(m.translate((0, 0, Z_COL)))
        frame, hubm = g['brace_frame'][0], g['hub'][0]
        L, C, G = union(g['link']), union(g['carrier']), union(g['leg'])
        rep.append(f'theta {theta:6.1f} s={s:5.1f} links∩tubes {iv(L, tubes)} links∩frame {iv(L, frame)} links∩carriers {round(sum(iv(l, C) for l in g["link"]),1)} '
                   f'hub∩frame {iv(hubm, frame)} hub∩links {iv(hubm, L)} hub∩tubes {iv(hubm, tubes)} carriers∩frame {iv(C, frame)} legs∩frame {iv(G, frame)} legs∩carriers {iv(G, C)} '
                   f'legs∩tubes {iv(G, tubes)} links∩links {sum(iv(g["link"][i], g["link"][j]) for i in range(4) for j in range(i+1, 4))}')
    mech, s = brace_mech(R.TH_LOCK, L=R.LEG_LENGTHS[0])
    frame = mech[0][1].translate((0, 0, Z_COL))
    legs = union([m.translate((0, 0, Z_COL)) for n, m, g, c in mech if n in ('leg', 'foot', 'link', 'carrier', 'hub')])
    rep.append(f'frame∩tubes {iv(frame, tubes)}  frame∩base {iv(frame, base)}')
    allacc = {}
    for n, m, g, c in acc: allacc.setdefault(n, []).append(m)
    for n, ms in allacc.items():
        M = union(ms)
        rep.append(f'{n:12s} ∩base {iv(M, base)}  ∩tubes {iv(M, tubes)}  ∩frame {iv(M, frame)}  ∩mechanism {iv(M, legs)}')
    sh = union(allacc['shelf']); ce = union(allacc['cell'] + allacc['cell_lid'])
    rep.append(f'shelf∩cell {iv(sh, ce)} (0 = sleeve clear of the cartridge; the latches are separate parts now)  pods∩shelf {iv(union(allacc["pod"] + allacc["pod_cradle"]), sh)}')
    for i, k in enumerate(('cells', 'pod')):
        c = allacc['cell'][i] + allacc['cell_lid'][i]
        bb = c.bounding_box()
        sweep = union([c.translate((0, 0, dz)) for dz in range(1, 301, 4)])     # the real part swept straight up
        lifted = c.translate((0, 0, 70))
        rep.append(f'cell on {k} face lift path ∩tubes {iv(sweep, tubes)} ∩frame {iv(sweep, frame)} ∩mechanism {iv(sweep, legs)} ∩top plate {iv(sweep, union(allacc["top_plate"]))}; cell raised 70 mm ∩shelf {iv(lifted, sh)}')
    # top plate: clear of everything, held down by the tube flanges, hatches drop in
    pl = union(allacc['top_plate']); ha = union(allacc['dtp_hatch'])
    others = union([m for n, m, g, c in acc if n not in ('top_plate', 'dtp_hatch')])
    rep.append(f'top plate ∩other accessories {iv(pl, others)}  ∩tubes {iv(pl, tubes)}  quarters overlapping each other {round(sum(iv(allacc["top_plate"][i], allacc["top_plate"][j]) for i in range(4) for j in range(i+1,4)),1)}')
    rep.append(f'top plate lifted 1 mm ∩tubes {iv(pl.translate((0, 0, 1)), tubes)} (must be > 0: the tube flanges hold it down)')
    rep.append(f'DTP hatches ∩plate {iv(ha, pl)}  ∩other accessories {iv(ha, others)}  hatches pulled straight up 60 mm ∩plate (> 0 = the snap fingers hold them) {iv(union([ha.translate((0,0,dz)) for dz in range(1,61,3)]), pl)}')
    fm = union(allacc['flush_manifold']); bb = fm.bounding_box()
    hose = R.cyl(R.PLATE_TOP + RZ + 30 - bb[5], 17.5, z=bb[5]).translate((0, R.FP_THREAD_Y, 0)).rotate((0, 0, R.FACES['pod']))   # 35 mm female hose coupling, straight down
    rep.append(f'flush port: hose coupling (35 mm) down through the plate hole ∩plate {iv(hose, pl)}  (thread top {bb[5]:.0f} mm, {R.PLATE_TOP + RZ - bb[5]:.0f} mm under the plate top)')
    for th in (R.TH_OPEN, R.TH_LOCK):
        hb = R.hub().rotate((0, 0, th)).translate((0, 0, Z_COL)); ky = R.lever_key().rotate((0, 0, th)).translate((0, 0, Z_COL))
        rep.append(f'lever socket at {th:+.0f} deg: hub head ∩plate {iv(hb, pl)}  ∩tubes {iv(hb, tubes)}  ∩frame {iv(hb, frame)}; lever key in the slot ∩plate {iv(ky, pl)} ∩hub {iv(ky, hb)}  ∩tubes {iv(ky, tubes)}')
    c1, l1, s1 = R.cell_h(), R.cell_h_lid(), R.shelf()
    cy = (R.CELL_Y0 + R.CELL_Y1) / 2
    rev = c1.translate((0, -cy, 0)).rotate((0, 0, 180)).translate((0, cy, 0))
    rep.append(f'DTP cell: lid∩shell {iv(c1, l1)}; cell turned end for end ∩shelf {iv(rev, s1)} (must be > 0: keyed); shell genus {c1.genus()} (9 = three M10 ports + six lid-bolt holes through the lugs, outside the seal)')
    allm = [m for n, m, g, c in acc] + [base]
    rmax = 0
    for m in allm:
        v = np.array(m.to_mesh().vert_properties)[:, :3]
        rmax = max(rmax, np.hypot(v[:, 0], v[:, 1]).max())
    rep.append(f'max radius of base+accessories {rmax:.1f} mm  (19 in round well = 241.3, 20 in = 254)')
    top = max(m.bounding_box()[5] for m in allm + [tubes])
    rep.append(f'rack height: {RISE_IN} in of risers {RISERS}; plate top {top:.1f} mm = {top/25.4:.2f} in; fits wells whose lid underside is >= {top/25.4 + 0.5:.1f} in (0.5 in clearance), best at about {top/25.4 + 1:.1f} in')
    wl = water_level()
    rep.append(f'water level (overflow crown rim) {wl:.0f} mm = {wl/25.4:.2f} in; cartridge bottom {Z_COL + R.CELL_Z0:.0f} mm -> {Z_COL + R.CELL_Z0 - wl:.0f} mm above the water; weir crest {Z_UP + T.WEIR_Z0:.0f} mm; PVC overflow pipe cut length {pvc_length():.0f} mm ({pvc_length()/25.4:.2f} in)')
    ov = union(allacc['overflow']); hb = R.hub().translate((0, 0, Z_COL))
    rep.append(f'overflow crown ∩hub {iv(ov, hb)} (crown rim {Z_COL + R.STOP_Z - wl:.1f} mm under the hub stop disc); latches ∩cartridges {iv(union(allacc["latch"]), ce)} (intended: 0.3 mm preload on the back-raked catches, ~18 per latch)')
    pp = union(allacc['plate_post'])
    rep.append(f'plate posts ∩frame {iv(pp, frame)} ∩tubes {iv(pp, tubes)} ∩pumps {iv(pp, union(allacc["pump"]))} ∩plate {iv(pp, pl)}; hub collar ∩frame {iv(R.hub_collar().translate((0,0,Z_COL)), frame)}; vents {R.vent_slots()[1]*100:.1f} % of the plate')
    rep.append(f'highest point (cell lid) {top:.0f} mm = {top/25.4:.1f} in above the well floor; shelf floor top {Z_COL + R.FLOOR_TOP:.0f} mm = {(Z_COL + R.FLOOR_TOP)/25.4:.1f} in')
    rep.append(f'leg tube engagement in the bar at lock {R.BAR_END - (R.S_LOCK + R.LEG_IN_OFF):.1f} mm')
    for Lg in R.LEG_LENGTHS:
        a, b = R.reach(Lg); rep.append(f'leg tube {Lg} mm: wall-to-wall {a:.1f} – {b:.1f} in at lock')
    rep.append(f'retract stroke per foot {R.S_DC - R.S_OPEN:.1f} mm')
    return rep


if __name__ == '__main__':
    out = sys.argv[1]
    rep = run_checks()
    print('\n'.join(rep))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'check_v3.txt'), 'w').write('\n'.join(rep))
