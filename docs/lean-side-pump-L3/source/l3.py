"""Bonita Bullets lean prototype L3 (2026-12-22): two OVAL tubes for a 21 in deep well, pumps lying beside the cones.

Samuel, 2026-12-22: 21 in well, as much bait room as possible (18-19 in wished), pump to the side beside the cone, two 2-tube units,
two SeaSuckers each, quick and lean. Two printed pieces per unit because the H2D stops at 325 mm: LOWER (everything that matters)
and UPPER (a plain chimney). Plus one flat straightener disc per tube.

Units mm, LOCAL z = 0 at the skid's underside; 5 mm rubber feet go under it (well floor = -5). y+ faces the well wall. x = along the wall.
Tube centres at x = +-PITCH/2, y = 0. LOWER prints as it stands (skid on the bed). UPPER prints rim down. Discs print flat side down.
Fish-side ASA must be sanded + epoxy coated before a fish touches it (M-026).
"""
import math, numpy as np
from manifold3d import Manifold, CrossSection, Mesh
import trimesh
SEG = 128
WELL, FEET, GAP_TOP = 533.4, 5.0, 10.0
RIM = WELL - GAP_TOP - FEET                 # 518.4 local
PITCH = 110.0
A, B_ = 50.0, 63.0                          # barrel inner half axes: x (across), y (deep): 3.9 x 5.0 in
WALL = 3.3
NOSE_Y = -25.0                              # nose sits forward so the pump tucks in behind the cone
NA, NB = 26.5, 31.5                         # cone bottom half axes (disc drops through it)
SKID = 5.0
Z_LEDGE, Z_DISC, DISC_T, DISC_DROP = 30.0, 33.0, 4.2, 3.0
JET_R, JET_IN = 14.0, 8.4
Z_CONE0, Z_CONE1 = Z_DISC + DISC_T, 137.0
# pump: Attwood T800 Mk2 seacock 5653, lying down, axis along x, motor outward
PUMP_R, PUMP_CY, PUMP_CZ, ANG = 47.0, 81.0, 53.0, 25.0
NUT_H, SOCK_DEEP = 18.0, 18.0               # NUT_H is an assumption; the pump slides on its cradle to suit
SOCK_MOUTH, SOCK_END, BOSS_R = 27.4 / 2, 25.2 / 2, 20.0
# mount
PAD_Y0, PAD_T, PAD_W, WEB_T = 83.0, 9.0, 84.0, 8.0
CUP_Z = (166.0, 290.0)
BS0, BS1, BSH = 11.0, 36.0, 8.0
CUP_H = 45.0                                # standard 4.5 in housing height is not published (41 to 51 quoted): wall = pad face + this
# joint
H1, JOINT_L, JOINT_GAP = 309.9, 15.0, 0.30
SLOT_Z, SLOT_W, SLOT_H = 404.0, 14.0, 20.0  # outlets: top at 424 local = 429 above the floor, under a normal full well


def ell(a, b, z, cx=0.0, cy=0.0, n=SEG):
    t = np.arange(n) * 2 * math.pi / n
    return np.stack([cx + a * np.cos(t), cy + b * np.sin(t), np.full(n, z)], 1)


def loft(*r): return Manifold.hull_points(np.vstack(r))
def prism(a, b, z0, z1, cy=0.0): return loft(ell(a, b, z0, 0, cy), ell(a, b, z1, 0, cy))
def box(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def cylz(h, r, z=0, x=0, y=0, r2=-1): return Manifold.cylinder(h, r, r2, 64).translate((x, y, z))
def cylx(L, r, y, z, x0): return Manifold.cylinder(L, r, r, 96).rotate((0, 90, 0)).translate((x0, y, z))
def cyly(L, r, x, y0, z): return Manifold.cylinder(L, r, r, 32).rotate((-90, 0, 0)).translate((x, y0, z))
def tm(m):
    q = m.to_mesh(); return trimesh.Trimesh(np.array(q.vert_properties)[:, :3], np.array(q.tri_verts), process=False)


def on_pump_axis(m):
    """m drawn along +z with z = distance from the pump axis; put it along the outlet (toward the tube, ANG below level)."""
    return m.rotate((90 + ANG, 0, 0)).translate((0, PUMP_CY, PUMP_CZ))


R_MOUTH = PUMP_R + NUT_H; R_END = R_MOUTH + SOCK_DEEP


def tube_in():
    c = loft(ell(NA, NB, Z_CONE0, 0, NOSE_Y), ell(A, B_, Z_CONE1))
    m = c + prism(A, B_, Z_CONE1 - .01, H1 + 1)
    m += prism(NA, NB, Z_DISC, Z_CONE0 + .01, NOSE_Y)
    m += loft(ell(NA - 3, NB - 3, Z_LEDGE, 0, NOSE_Y), ell(NA - 3, NB - 3, Z_DISC + .01, 0, NOSE_Y))
    m += loft(ell(NA, NB, Z_LEDGE - 3, 0, NOSE_Y), ell(NA - 3, NB - 3, Z_LEDGE + .01, 0, NOSE_Y))       # 45 deg under the ledge
    m += prism(NA, NB, SKID, Z_LEDGE - 2.99, NOSE_Y)
    m += loft(ell(A + WALL + JOINT_GAP, B_ + WALL + JOINT_GAP, H1 - JOINT_L), ell(A + WALL + JOINT_GAP, B_ + WALL + JOINT_GAP, H1 + 1))
    m += loft(ell(A + WALL + JOINT_GAP, B_ + WALL + JOINT_GAP, H1 - 1), ell(A + WALL + JOINT_GAP + 1.2, B_ + WALL + JOINT_GAP + 1.2, H1 + .2))
    # pump socket: 3 parts along the outlet direction
    s = Manifold.cylinder(1.5, SOCK_MOUTH + 1.5, SOCK_MOUTH, 64).translate((0, 0, R_MOUTH)) + Manifold.cylinder(SOCK_DEEP + .01, SOCK_MOUTH, SOCK_END, 64).translate((0, 0, R_MOUTH)) \
        + Manifold.cylinder(14, 11, 11, 64).translate((0, 0, R_END - .01))
    return m + on_pump_axis(s)


def post():
    return cylz(Z_DISC - DISC_DROP - SKID + 1, 9.0, SKID - 1, 0, NOSE_Y)


def post_cut():
    return cylz(60, 3.45, -1, 0, NOSE_Y) + Manifold.cylinder(11, 11.5 / 2 / math.cos(math.pi / 6), -1, 6).translate((0, NOSE_Y, -1)) + Manifold.cylinder(1.7, 7.9, 6.2, 48).translate((0, NOSE_Y, -1))


def tube_out():
    w = WALL
    m = loft(ell(NA + w + .2, NB + w + .8, Z_LEDGE - 3, 0, NOSE_Y), ell(NA + w + .2, NB + w + .8, Z_CONE0, 0, NOSE_Y), ell(A + w, B_ + w, Z_CONE1 + 1))
    m += prism(NA + w + .2, NB + w + .8, 0, Z_LEDGE, NOSE_Y)
    m += prism(A + w, B_ + w, Z_CONE1, H1 - JOINT_L)
    q = w + JOINT_GAP + 3.3
    m += loft(ell(A + w, B_ + w, H1 - JOINT_L - 3.6 - 2), ell(A + q, B_ + q, H1 - JOINT_L - 2)) + prism(A + q, B_ + q, H1 - JOINT_L - 2.01, H1)
    boss = on_pump_axis(Manifold.cylinder(R_END - R_MOUTH + 12, BOSS_R, BOSS_R, 64).translate((0, 0, R_MOUTH)))
    foot = Manifold.extrude(boss.project(), 1)
    return m + Manifold.hull(boss + foot)                       # carried straight down to the skid: no overhang


def web():
    lo = box(-WEB_T / 2, -30, 0, WEB_T / 2, 118, 60)
    lo += Manifold.hull(box(-WEB_T / 2, -30, 59, WEB_T / 2, 118, 60) + box(-WEB_T / 2, -30, 104, WEB_T / 2, PAD_Y0 + PAD_T, 105))
    hi = box(-WEB_T / 2, -25, 104, WEB_T / 2, PAD_Y0 + 1, H1)
    win = cylx(WEB_T + 2, 22, PUMP_CY, PUMP_CZ, -WEB_T / 2 - 1)                   # open between the two pump inlets
    win += Manifold.hull(cylx(WEB_T + 2, 22, PUMP_CY, PUMP_CZ, -WEB_T / 2 - 1) + box(-WEB_T / 2 - 1, PUMP_CY - 3, PUMP_CZ, WEB_T / 2 + 1, PUMP_CY + 3, PUMP_CZ + 29))
    return lo + hi - win


def pad():
    z0 = 104.0; z1 = z0 + PAD_W / 2 - WEB_T / 2
    p = Manifold.hull(box(-WEB_T / 2, PAD_Y0, z0, WEB_T / 2, PAD_Y0 + PAD_T, z0 + 1) + box(-PAD_W / 2, PAD_Y0, z1, PAD_W / 2, PAD_Y0 + PAD_T, H1))
    f = Manifold.extrude(CrossSection([[(0, 0), (0, -3), (3, 0)]]), H1 - z0 - 4).translate((WEB_T / 2 - .01, PAD_Y0 + .01, z0 + 4)); p += f + f.mirror((1, 0, 0))
    for z in CUP_Z:
        for s in (-1, 1): p -= Manifold.hull(cyly(PAD_T + 4, BSH / 2, s * (BS0 + BSH / 2), PAD_Y0 - 2, z) + cyly(PAD_T + 4, BSH / 2, s * (BS1 - BSH / 2), PAD_Y0 - 2, z))
    for s in (-1, 1): p -= cyly(PAD_T + 4, 4.5, s * 32, PAD_Y0 - 2, 228)          # tether holes
    return p


STRAP_DX, STRAP_DY = (25.0, 38.0), 32.0     # both ties outboard of the outlet nut (M-032)
RAIL_DX = (-14.0, 48.0)                    # inner rail under the pump's inlet end, outer rail under the motor
PULL = 19.0                                 # socket depth + 1


def skid():
    s = Manifold.hull(cylz(SKID, 12, 0, -PITCH / 2 - 42, -45) + cylz(SKID, 12, 0, PITCH / 2 + 42, -45) + cylz(SKID, 12, 0, -PITCH / 2 - 42, 110) + cylz(SKID, 12, 0, PITCH / 2 + 42, 110))
    s -= box(-22, -70, -1, 22, -34, SKID + 1)                                      # finger/drain notch, front
    for sx in (-1, 1):                                                             # lightening windows (plastic and hours)
        for x0, x1, y0, y1 in ((8, 23, -20, 60), (33, 77, 64, 98), (88, 103, -28, 40), (8, 21, 72, 108)):
            s -= Manifold.hull(sum((cylz(SKID + 2, 4, -1, a, b) for a in (sx * (x0 + 4), sx * (x1 - 4)) for b in (y0 + 4, y1 - 4)), Manifold()))
    for sx in (-1, 1):
        x = sx * PITCH / 2
        for dx in (sx * RAIL_DX[0], sx * RAIL_DX[1]):                                                       # two cradle rails per pump
            for sy in (-1, 1): s += Manifold.hull(box(x + dx - 4, PUMP_CY + sy * 27 - 9, SKID - 1, x + dx + 4, PUMP_CY + sy * 27 + 9, SKID) + box(x + dx - 4, PUMP_CY + sy * 27 - 9, SKID, x + dx + 4, PUMP_CY + sy * 27 + 9, 21 if sy > 0 else 12.6))   # front rails low so the pump nut slides over
        s -= Manifold.hull(cylx(120, PUMP_R + .8, PUMP_CY, PUMP_CZ, x - 60) + cylx(120, PUMP_R + .8, PUMP_CY + PULL * math.cos(math.radians(ANG)), PUMP_CZ + PULL * math.sin(math.radians(ANG)), x - 60))   # swept path: the pump has to back out of its socket
        for sy in (-1, 1):
            for dx in (sx * STRAP_DX[0], sx * STRAP_DX[1]): s -= box(x + dx - 5, PUMP_CY + sy * STRAP_DY - 2.5 - (1.5 if sy < 0 else 0), -1, x + dx + 5, PUMP_CY + sy * STRAP_DY + 2.5 + (1.5 if sy > 0 else 0), 30)
        for dx in (sx * STRAP_DX[0], sx * STRAP_DX[1]): s -= box(x + dx - 5, PUMP_CY - STRAP_DY, -1, x + dx + 5, PUMP_CY + STRAP_DY, 1.8)    # tie groove under the skid
    return s


def screws(z):
    m = Manifold()
    for sx in (-1, 1):
        for a in (-50, 50): m += Manifold.cylinder(30, 2.4, 2.4, 24).rotate((0, 90, 0)).rotate((0, 0, a if sx > 0 else 180 - a)).translate((sx * (PITCH / 2 + (A - 12) * math.cos(math.radians(a))) , (B_ - 12) * math.sin(math.radians(a)), z))
    return m


def lower():
    m = skid() + web() + pad()
    for sx in (-1, 1): m += tube_out().translate((sx * PITCH / 2, 0, 0))
    for sx in (-1, 1): m -= tube_in().translate((sx * PITCH / 2, 0, 0))
    for sx in (-1, 1): m += (post() ).translate((sx * PITCH / 2, 0, 0))
    for sx in (-1, 1): m -= post_cut().translate((sx * PITCH / 2, 0, 0))
    m -= cylx(PITCH * 3, PUMP_R + .8, PUMP_CY, PUMP_CZ, -PITCH * 1.5) ^ (box(-200, 0, SKID, -14, 200, 200) + box(14, 0, SKID, 200, 200, 200))
    for sx in (-1, 1): m -= on_pump_axis(Manifold.cylinder(30, 20.5, 20.5, 64).translate((0, 0, R_MOUTH - 30)) ^ Manifold.cylinder(60, 60, 60).translate((0, 0, R_MOUTH - 60))).translate((sx * PITCH / 2, 0, 0)) ^ box(-300, -300, SKID, 300, 300, 200)   # room for the pump nut
    m -= screws(H1 - JOINT_L / 2) + box(-300, -300, -50, 300, 300, 0)
    return m


Z_UP0 = H1 - JOINT_L


def upper():
    """In place. Prints rim down."""
    m = Manifold()
    for sx in (-1, 1): m += prism(A + WALL, B_ + WALL, Z_UP0 + .3, RIM).translate((sx * PITCH / 2, 0, 0))
    m += box(-5, -22, H1 + .5, 5, 22, RIM)
    m += Manifold.hull(box(-3, -66, RIM - 6, 3, 66, RIM) ^ box(-3, -40, RIM - 6, 3, 40, RIM))
    for sx in (-1, 1):
        x = sx * PITCH / 2
        m -= prism(A, B_, Z_UP0 - 1, RIM + 1).translate((x, 0, 0))
        m -= loft(ell(A, B_, RIM - 2), ell(A + 1.6, B_ + 1.6, RIM + .01)).translate((x, 0, 0))
        w, h = SLOT_W / 2, SLOT_H
        cs = (CrossSection([[(-w, 0), (w, 0), (w, h), (-w, h)]]) + CrossSection([[(-w, 0), (0, -w), (w, 0)]])).offset(-3).offset(3)
        sl = Manifold.extrude(cs, 60).rotate((90, 0, 90)).translate((25, 0, SLOT_Z))
        for a, (ox, oy) in ((0, (0, 0)), (22, (0, 14)), (-22, (0, -14)), (90, (6, 10)), (-90, (6, -10)), (62, (12, 12)), (-62, (12, -12))):
            aa = a if sx > 0 else 180 - a
            m -= sl.rotate((0, 0, aa)).translate((x + sx * ox, oy, 0))
    return m


def disc():
    """Local z like the body (sits on the ledge). Prints upside down: flat top on the bed."""
    a, b = NA - .5, NB - .5
    d = loft(ell(a - DISC_T, b - DISC_T, 0), ell(a, b, DISC_T)) + loft(ell(3, 3, -DISC_DROP), ell(10, 10, -DISC_DROP), ell(a - DISC_T, b - DISC_T, 0.01))
    # Jet aimed at the mouth: ring of 6 slots inside a 28 mm circle (bait-flow-table.md wants the whole pump flow within about 25 mm for baits over 1 kg). M-034
    sl = cylz(20, JET_R, -10) - cylz(20, JET_IN, -10)
    for i in range(6): sl -= box(0, -1.3, -11, 40, 1.3, 11).rotate((0, 0, 60 * i))
    d -= sl
    for i in range(6): d -= cylz(12, 1.25, -5, .84 * a * math.cos(math.pi * i / 3 + .5), .84 * b * math.sin(math.pi * i / 3 + .5))    # vents: no air pocket under the disc (M-027)
    d -= cylz(20, 3.45, -10) + Manifold.cylinder(3.7, 3.2, 6.9, 64).translate((0, 0, DISC_T - 3.69))    # 1/4-20 flat head, 82 deg
    return d.translate((0, NOSE_Y, Z_DISC))


def bed(m, flip=False):
    if flip: m = m.rotate((180, 0, 0))
    b = m.bounding_box(); return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def coupon():
    L, U = lower(), upper(); x = PITCH / 2
    c1 = L ^ box(x - 21, 2, 0, x + 21, 34, 46)                                       # pump socket, real slope
    c2 = L ^ box(-PAD_W / 2 - 1, PAD_Y0 - 7, CUP_Z[0] - 17, PAD_W / 2 + 1, 130, CUP_Z[0] + 17)
    c3 = (L ^ box(5.2, -80, H1 - JOINT_L - 1, 130, 80, H1 + 1)) - box(0, 60, 0, 5.2, 200, 400)
    c3 = max(c3.decompose(), key=lambda q: q.volume())
    c4 = U ^ box(5.2, -80, Z_UP0, 130, 80, H1 + .4)
    c4 = max(c4.decompose(), key=lambda q: q.volume())
    c5 = L ^ cylz(Z_DISC - DISC_DROP, 13.5, 0, x, NOSE_Y)
    c5 = max(c5.decompose(), key=lambda q: q.volume())
    return [('P1_pump_socket', bed(c1)), ('P2_SeaSucker_plate', bed(c2)), ('P3_joint_socket_lower', bed(c3)), ('P4_joint_spigot_upper', bed(c4, True)), ('P5_disc_post_nut', bed(c5)), ('disc_1', bed(disc(), True))]
