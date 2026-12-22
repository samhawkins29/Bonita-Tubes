"""Bonita Bullets lean prototype L1 (2026-12-22): one printed TWO-TUBE body, printed twice = 4 baits.

Samuel, 2026-12-22: "copy the single print idea", SeaSucker mounts, house battery + plain switch, hold 4, quicker and leaner.
The idea (cone + barrel + pump neck in one print) is borrowed; this geometry is our own.

Units mm. z = 0 is the pump end (bottom in the well), z = H the open rim. y+ faces the well wall. PRINTS UPSIDE DOWN (rim on the bed).
Everything fish-side in ASA must be sanded + epoxy coated before a fish touches it (M-026).
"""
import math, os, sys
os.environ.setdefault('TT_TIER', 'pro')
import numpy as np
from manifold3d import Manifold, CrossSection
import pvc3 as V, push_r9b as B
from tubes3 import cyl, ring, to_trimesh

SEG = 160
# ---- parameters to evolve ----
H = 312.0            # H2D is 325 tall (left nozzle 320): stay under both
PITCH = 112.0        # tube centre to tube centre
BORE_R = 51.0        # 102 mm bare, ~101.4 after two epoxy coats (4 in class, same bait size as r9b)
WALL = 3.3           # 5 lines of 0.65: solid, no infill
COAT = 0.3           # epoxy allowance, radial
# ---- pump neck: 3/4-14 NPT female ----
NPT_P = 25.4 / 14
NPT_E1 = 0.98887 * 25.4 / 2      # pitch radius at the hand-tight plane (ASME B1.20.1)
NPT_H = 0.0571 * 25.4
NPT_CLR = 0.15                   # radial: printed holes come out 0.05-0.25 small on diameter; the taper + tape takes up the rest
NECK_L, NECK_R = 20.0, 20.5
STRAP_X, STRAP_D = 28.0, 8.0     # strap holes either side of each neck: hold the pump up against the hose so it cannot swing
# ---- built-in flow straightener: a perforated 45 deg funnel pointing down at the jet ----
JET_R = 11.0
DIFF_Z0 = 23.0                   # underside apex
DIFF_T = 3.0                     # wall, normal to the cone
CH_R = 30.0
# ---- nose cone pocket: takes the r9b silicone inserts (S/M/L) unchanged ----
PL = 62.0                        # insert bottom (= r9b PLEN_Z1)
DZ = PL - B.PLEN_Z1
CONE_Z1, SEAT_Z = B.CONE_Z1 + DZ, B.SEAT_Z + DZ
K = (B.T.R_IN - B.CONE_R0) / B.CONE_L
# ---- rim socket: optional 4 in SDR 35 extension for baits over ~10 in (r9b P5 joint: 0.6 gap + 6 crush ribs) ----
SOCK_L = 25.0
SOCK_Z = H - SOCK_L
SLV_RI, SOCK_RO = V.SLV_RI, V.SLV_RI + 3.6
SLOT_W, SLOT_H, SLOT_Z = 14.0, 20.0, 258.0     # outlet slots (straight part), work with the rim above or below the water
SLOT_ANG = (0, 40, -40, -90, 78)               # for the +x tube (mirrored on the other): clear of the partner tube and the mount
# ---- SeaSucker mount ----
PAD_Y0, PAD_T, PAD_W = 62.0, 9.0, 84.0
CUP_Z = (H - 50.0, H - 50.0 - 128.0)           # 4.75 in cups, 7 mm between them
BSLOT_X0, BSLOT_X1, BSLOT_H = 11.0, 36.0, 8.0  # 1/4-20 studs: housing slot spacing is unpublished, so 31..62 mm c-c fits (+-7 more in the housing slots)
WEB_T = 8.0


def rev(pts): return Manifold.revolve(CrossSection([pts]), SEG)


def npt_tap(length, z_mouth=0.0, over=2.0):
    """Solid 3/4-14 NPT male form (cut tool). Mouth at z_mouth, going up (+z) and getting smaller."""
    nz, nt = int((length + over) / 0.15) + 1, 128
    z = np.linspace(-over, length, nz); t = np.arange(nt) * 2 * math.pi / nt
    Z, Th = np.meshgrid(z, t, indexing='ij')
    ph = (Z / NPT_P - Th / (2 * math.pi)) % 1.0
    tri = np.abs(ph - 0.5) * 2                                  # 0..1..0
    prof = np.clip((tri - 0.5) * 2 * (0.866 * NPT_P / 2) , -NPT_H / 2, NPT_H / 2)
    R = NPT_E1 + NPT_CLR - Z / 32 + prof
    V3 = np.stack([R * np.cos(Th), R * np.sin(Th), Z + z_mouth], -1).reshape(-1, 3)
    n = len(V3); V3 = np.vstack([V3, [0, 0, z[0] + z_mouth], [0, 0, z[-1] + z_mouth]])
    f = []
    i, j = np.meshgrid(np.arange(nz - 1), np.arange(nt), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j + 1) % nt
    a, b, c, d = i * nt + j, i * nt + j2, (i + 1) * nt + j2, (i + 1) * nt + j
    f = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    jj = np.arange(nt); f = np.vstack([f, np.stack([np.full(nt, n), (jj + 1) % nt, jj], 1), np.stack([np.full(nt, n + 1), (nz - 1) * nt + jj, (nz - 1) * nt + (jj + 1) % nt], 1)])
    from manifold3d import Mesh
    m = Manifold(Mesh(V3.astype(np.float32), f.astype(np.uint32)))
    assert m.volume() > 0, m.status()
    return m


DV = DIFF_T * math.sqrt(2)      # vertical thickness of the 45 deg funnel
R0 = B.CONE_R0 + COAT           # pocket bottom radius


def bore():
    """Everything the water (and fish) fills, as one solid of revolution, minus the funnel."""
    z_ch = NECK_L + (CH_R - JET_R)
    rc = lambda z: R0 + K * (z - PL)
    pts = [(0, NECK_L - 0.5), (JET_R, NECK_L - 0.5), (JET_R, NECK_L), (CH_R, z_ch), (CH_R, PL - (R0 - CH_R)), (R0, PL), (rc(CONE_Z1), CONE_Z1),
           (rc(CONE_Z1), SEAT_Z), (BORE_R, SEAT_Z + (BORE_R - rc(CONE_Z1)) * 2), (BORE_R, SOCK_Z - (SLV_RI - BORE_R)), (SLV_RI, SOCK_Z), (SLV_RI, H + 1), (0, H + 1)]
    f = rev([(0, DIFF_Z0), (CH_R + 1, DIFF_Z0 + CH_R + 1), (CH_R + 1, DIFF_Z0 + CH_R + 1 + DV), (0, DIFF_Z0 + DV)])
    for r, n, off in ((13.0, 8, 0), (19.5, 12, .5), (26.0, 16, 0)):
        for i in range(n):
            a = 2 * math.pi * (i + off) / n
            f -= cyl(80, 2.5, z=0).translate((r * math.cos(a), r * math.sin(a), 0))
    return rev(pts) - f


def shell():
    n = math.sqrt(1 + K * K)
    ro = lambda z: R0 + K * (z - PL) + WALL * n
    z_ch = NECK_L + (CH_R - JET_R)
    RO = BORE_R + WALL
    zt = PL + (RO - R0 - WALL * n) / K
    z1 = NECK_L - 6
    rn = CH_R + 4.2
    s0 = SOCK_Z - (SOCK_RO - RO)
    return rev([(0, 0), (NECK_R, 0), (NECK_R, z1), (rn, z1 + rn - NECK_R), (rn, PL - 6), (ro(PL), PL - 6 + (ro(PL) - rn)), (RO, zt), (RO, s0), (SOCK_RO, SOCK_Z), (SOCK_RO, H), (0, H)])


def oslot():
    """Outlet slot along +x: rounded box with a 45 deg roof on the pump side (the printed 'top', since the part prints rim down)."""
    w, h = SLOT_W / 2, SLOT_H
    cs = CrossSection([[(-w, 0), (w, 0), (w, h), (-w, h)]]) + CrossSection([[(-w, 0), (0, -w), (w, 0)]])
    cs = cs.offset(-3).offset(3)                       # 3 mm corner radii
    m = Manifold.extrude(cs, 40)                       # x=width, y=height, z=depth
    m = m.rotate((90, 0, 90))                          # -> depth along x, height along z
    return m.translate((BORE_R - 12, 0, SLOT_Z))


def pad():
    """Mount rail: a flat vertical plate standing off the barrels on one full-height web, so a 7/16 in wrench reaches the nuts from either side."""
    zlo = CUP_Z[1] - 34
    p = Manifold.cube((PAD_W, PAD_T, H - zlo)).translate((-PAD_W / 2, PAD_Y0, zlo))
    w = Manifold.cube((WEB_T, PAD_Y0 + 1, H - zlo)).translate((-WEB_T / 2, 0, zlo))
    f = Manifold.extrude(CrossSection([[(0, 0), (0, -3), (3, 0)]]), H - zlo).translate((WEB_T / 2 - .01, PAD_Y0 + .01, zlo))
    w += f + f.mirror((1, 0, 0))                       # 45 deg fillets, web to plate
    m = p + w
    for z in CUP_Z:
        for s in (-1, 1):
            a = [Manifold.cylinder(PAD_T + 4, BSLOT_H / 2, BSLOT_H / 2, 32).rotate((-90, 0, 0)).translate((s * x, PAD_Y0 - 2, z)) for x in (BSLOT_X0 + BSLOT_H / 2, BSLOT_X1 - BSLOT_H / 2)]
            m -= Manifold.hull(a[0] + a[1])
    for s in (-1, 1): m -= Manifold.cylinder(PAD_T + 4, 4.5, 4.5, 32).rotate((-90, 0, 0)).translate((s * 32, PAD_Y0 - 2, H - 14))   # tether holes
    return m


def pair():
    zlo = CUP_Z[1] - 34
    s = Manifold()
    for x in (-PITCH / 2, PITCH / 2): s += shell().translate((x, 0, 0))
    s += Manifold.cube((26, 2 * 26, H - SEAT_Z)).translate((-13, -26, SEAT_Z))           # joins the two barrels
    s += Manifold.cube((PITCH, 6, SEAT_Z + 1)).translate((-PITCH / 2, -3, 0))            # rib that ties the cones and necks
    for sx in (-1, 1):                                                                   # outboard strap ears under the chamber shoulder
        s += Manifold.cube((STRAP_X + 6.2, 6, NECK_L + 10)).translate((0 if sx > 0 else -STRAP_X - 6.2, -3, 0)).translate((sx * PITCH / 2, 0, 0))
    s += pad()
    for sx in (-1, 1):
        x = sx * PITCH / 2
        s -= bore().translate((x, 0, 0)) + npt_tap(NECK_L).translate((x, 0, 0))
        s += V._ribs(SOCK_Z, H - 2.0, lead_up=True).translate((x, 0, 0))
        s -= V._mouth(H, up=True).translate((x, 0, 0))
        s -= rev([(0, -1), (NPT_E1 + 2.3, -1), (NPT_E1 + 2.3, 0), (NPT_E1 - .5, 2.8), (0, 2.8)]).translate((x, 0, 0))   # thread lead-in
        for d in (-STRAP_X, STRAP_X):                                                    # pump strap: one long cable tie per pump
            s -= Manifold.cylinder(30, STRAP_D / 2, STRAP_D / 2, 32).rotate((90, 0, 0)).translate((x + d, 15, 11))
        for a in SLOT_ANG: s -= oslot().rotate((0, 0, a if sx > 0 else 180 - a)).translate((x, 0, 0))
    return s


def flip(m):
    m = m.rotate((180, 0, 0)); b = m.bounding_box(); return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def coupon():
    """Small fit test, cut from the real body in the real print orientation: C1 pump thread, C2 SeaSucker plate, C3 rim socket for the pipe."""
    x = PITCH / 2; p = pair()
    c1 = p ^ cyl(NECK_L - 1, NECK_R + 3).translate((x, 0, 0))
    c2 = p ^ Manifold.cube((PAD_W + 2, PAD_T + 8, 34)).translate((-PAD_W / 2 - 1, PAD_Y0 - 7, CUP_Z[1] - 17))
    c3 = p ^ cyl(13, SOCK_RO + .5, z=H - 13).translate((x, 0, 0))
    return [('C1_pump_thread_3-4_NPT', flip(c1)), ('C2_SeaSucker_plate', flip(c2)), ('C3_rim_socket_on_4in_pipe', flip(c3))]
