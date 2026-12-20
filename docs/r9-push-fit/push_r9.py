"""Bonita Bullets Pro v1 r9 (2026-12-20): fish-shaped nose tubes with push-fit joints. NO twist locks.

Samuel (2026-12-20) after seeing a retail 4-tube bucket insert: tubes taper to match the fish (nose down), cluster into a
flared shared base, and go in with a firm straight push. The top half of the rack (brace frame, hub, links, legs, posts,
StarBoard plate, pump cradles, overflow) is UNCHANGED from r8, so the tube centres stay on the 145 mm square: the lever hub
lives in the 36 mm gap between the tube tops and would not fit a tighter cluster.

Per tube, bottom to top:
  base socket (printed, part of the new base)  <- nose spigot with ONE AS568-333 EPDM O-ring (5.33 mm cross-section)
  lower "nose tube" (printed in ONE piece, replaces PVC foot + SDR 35 pipe + head): fish-shaped cone inside, tapered outside
  upper tube (r8 part minus its bayonet lugs) pushes into the nose tube's top socket onto 6 crush ribs.
What holds things down: the brace frame sits on the nose-tube rims (as on r8) and the legs wedge it in the well, so the
lower tube is trapped between base and frame. The O-ring seals the jet and gives the firm push + click; it is not the
only thing holding the tube.

Units mm, z up, z = 0 on the well floor (base underside). Run: python3 push_r9.py OUTDIR
"""
import math, os, sys, json
import numpy as np
from manifold3d import Manifold, CrossSection
import tubes3 as T
from tubes3 import cyl, ring, revolve, barb

SEG = 160
# ---------------- O-ring gland (bottom joint) ----------------
OR_ID, OR_CS = 62.87, 5.33          # AS568-333: 2.475 in ID x 0.210 in CS (EPDM 70A, verified on Zoro/Marco listings)
SOCK_BORE = 73.50                   # base socket seal bore (dia)
LAND_D = 72.00                      # nose spigot lands above and below the groove: pass the detent ridge with 0.45 radial
GROOVE_D = 64.44                    # groove root dia = 2.5 % stretch on the O-ring ID
GROOVE_W = 7.40                     # flat root width (Parker static 0.281-0.286 in, opened 0.2 for a printed groove)
GROOVE_Z = 8.30                     # groove root starts here above the spigot tip (tip-side wall is 45 deg above that)
RIDGE_H = 0.30                      # detent ridge, radial. Coupon brackets 0.20 / 0.30 / 0.45
SPIG_L = 26.0                       # spigot length tip -> shoulder
SHOULDER = 3.5                      # 45 deg seat shoulder r36 -> r39.5, sits on a matching countersink in the boss
SEAT_R = 36.0 + SHOULDER
LEAD_ANG = 15.0                     # O-ring lead-in (Parker: 15-20 deg from the axis)
# ---------------- tube body ----------------
ZT = 30.0                           # spigot tip height above the well floor when seated
H_LOW = 317.0 - ZT                  # nose tube height: rim stays at 317 mm, where the r8 frame sits (287, H2D max 325)
THROAT_R = T.FUNNEL_R               # 36 mm jet throat, same as r8
BORE0_R = 28.0                      # bore through the spigot (56 mm): 4.2 mm wall under the O-ring groove
CONE_L = 130.0                      # fish cone: r28 -> r50.3 (tube bore) over 130 mm = 9.7 deg half angle
WALL_C = 6.4                        # outside follows the fish cone 6.4 mm out (radial), then the 4 mm body wall
R_IN, BODY_R = T.R_IN, T.BODY_OD / 2
# ---------------- top socket (upper tube push-in) ----------------
UP_SOCK_ID = T.SOCK_ID              # 108.50, as r8 (measured fit on the twist-lock body: good)
UP_SPIG_OD = T.SPIG_OD              # 108.00, upper spigot unchanged, lugs removed
UP_RIB_GRIP = 0.10                  # crush rib tips 0.10 mm inside the spigot, per side (coupon brackets 0.10 / 0.20)
UP_RIB_ANG = (0, 60, 120, 180, 240, 300)
# ---------------- base ----------------
CH_R = 52.0                         # chamber under the spigot (barb jet enters here)
CH_TOP = 20.0                       # chamber roof, 45 deg cone up to the seal bore
BOSS_R0 = T.COLLAR_OD / 2           # 61.25: lower collar, same envelope the r8 pump cradles were checked against
BOSS_Z1 = 24.0                      # collar top (barb roots); 45 deg flare in to BOSS_RTOP, then straight to the rim
BOSS_RTOP = 45.0


def spigot_r(z):
    """Nose outside radius vs nose-local z (for drawings/checks)."""
    if z < SPIG_L:
        return LAND_D / 2
    if z < SPIG_L + SHOULDER:
        return LAND_D / 2 + (z - SPIG_L)
    k = (R_IN - BORE0_R) / CONE_L
    return min(BODY_R, max(SEAT_R - (z - SPIG_L - SHOULDER), BORE0_R + k * (z - SPIG_L) + WALL_C))


# =============== nose tube (lower tube, printed upside down: rim on the bed) ===============
def nose_tube():
    H = H_LOW
    rl = LAND_D / 2
    rg = GROOVE_D / 2
    g0, g1 = GROOVE_Z, GROOVE_Z + GROOVE_W
    z_sh = SPIG_L
    k = (R_IN - BORE0_R) / CONE_L
    zA = SPIG_L + SHOULDER
    zB = (SEAT_R + zA - BORE0_R - WALL_C + k * SPIG_L) / (1 + k)      # 45 deg neck meets the cone-following wall
    z_o1 = SPIG_L + (BODY_R - WALL_C - BORE0_R) / k
    z_c1 = SPIG_L + CONE_L
    hs = H - T.SOCK_D                 # top socket floor
    ch = (T.COLLAR_OD - T.BODY_OD) / 2
    # outside profile (r, z) going up, then inside profile coming down
    outer = [(THROAT_R, 0.0), (rl - 0.8, 0.0), (rl, 0.8),            # 0.8 tip chamfer
             (rl, g0 - (rl - rg)), (rg, g0), (rg, g1), (rl, g1),        # groove: 45 deg tip-side wall, flat shoulder-side wall
             (rl, z_sh), (SEAT_R, zA),                                 # 45 deg seat shoulder
             (SEAT_R - (zB - zA), zB), (BODY_R, z_o1),                 # 45 deg neck, then 6.4 mm wall along the fish cone (BODY_R, hs - ch), (T.COLLAR_OD / 2, hs),  # taper, body, 45 deg collar cone
             (T.COLLAR_OD / 2, H)]
    inner = [(UP_SOCK_ID / 2, H), (UP_SOCK_ID / 2, hs), (R_IN, hs - (UP_SOCK_ID / 2 - R_IN)),   # 45 deg socket floor (prints inverted)
             (R_IN, z_c1), (BORE0_R, SPIG_L), (BORE0_R, BORE0_R - THROAT_R), (THROAT_R, 0.0)]
    pts = outer + inner[:-1]
    t = Manifold.revolve(CrossSection([pts]), SEG)
    # throat spokes (fish nose guard), as r8
    for k in range(3):
        t += Manifold.cube((2 * THROAT_R + 2, 3.0, 2.5)).translate((-THROAT_R - 1, -1.5, 0)).rotate((0, 0, 60 * k))
    # crush ribs in the top socket (push-in grip on the upper tube's spigot), lead-in at the mouth
    rt = UP_SPIG_OD / 2 - UP_RIB_GRIP
    rw = UP_SOCK_ID / 2 + 0.05
    z0, z1 = hs + 1.0, H - 2.5
    for a in UP_RIB_ANG:
        pts3 = [(rw, -0.6, z0), (rw, 0.6, z0), (rw, -0.6, z1), (rw, 0.6, z1), (rt, 0, z0 + (rw - rt)), (rt, 0, z1 - (rw - rt) - 1.0)]
        t += Manifold.hull_points(pts3).rotate((0, 0, a + 30))
    t -= revolve([(UP_SOCK_ID / 2 - 0.01, H - 1.0), (UP_SOCK_ID / 2 + 1.0, H + 0.01), (UP_SOCK_ID / 2 - 0.01, H + 0.01)], seg=SEG)
    # 2 drain/rinse holes at the top socket floor so grit can't pack under the upper spigot
    for a in (90, 270):
        t -= Manifold.cylinder(12, 1.5, 1.5, 24).rotate((0, 90, 0)).translate((R_IN - 2, 0, hs - 3.5)).rotate((0, 0, a))
    return t


def upper_tube():
    """r8 upper tube with the bayonet lugs removed (plain spigot, same 0.8 tip chamfer, same shoulder, weirs and flange)."""
    keep = T.lugs
    T.lugs = lambda z: Manifold()
    try:
        return T.upper_tube()
    finally:
        T.lugs = keep


# =============== base socket (cut + boss) ===============
def socket_profile(ridge=RIDGE_H):
    """Inside profile of the base socket as (r, z) points from the chamber floor up to the rim (absolute z)."""
    rb = SOCK_BORE / 2
    t = math.tan(math.radians(LEAD_ANG))
    z_seat = ZT + SPIG_L                    # where the nose shoulder starts (r36 on the 45 deg line)
    line = lambda r: z_seat + (r - LAND_D / 2)   # the nose's 45 deg shoulder line; the countersink lies on it
    r_or = GROOVE_D / 2 + OR_CS             # free O-ring outer radius on the groove (37.55)
    r_lead = r_or + 0.30                    # lead-in starts just outside the free O-ring
    z_csk_bot = line(r_lead)
    z_lead_bot = z_csk_bot - (r_lead - rb) / t
    # detent ridge just above where the O-ring sits when home; gentle 15 deg entry, steeper 30 deg back face (harder to pull)
    z_or_top = ZT + GROOVE_Z + GROOVE_W     # O-ring rides against this (flat) groove wall on the way in
    rr = rb - ridge
    z_r0 = z_or_top + 1.5                   # back face starts here
    z_r1 = z_r0 + ridge / math.tan(math.radians(30))
    z_r2 = z_r1 + 1.2                       # ridge flat
    z_r3 = z_r2 + ridge / t
    assert z_r3 < z_lead_bot - 0.5, (z_r3, z_lead_bot)
    top = line(SEAT_R)
    prof = [(CH_R, T.PLATE_T), (CH_R, CH_TOP), (rb, CH_TOP + CH_R - rb),
            (rb, z_r0), (rr, z_r1), (rr, z_r2), (rb, z_r3), (rb, z_lead_bot), (r_lead, z_csk_bot), (SEAT_R, top)]
    return prof, top


def boss(ridge=RIDGE_H, z_cut=None):
    prof, top = socket_profile(ridge)
    outer = [(0, T.PLATE_T - 0.01), (BOSS_R0, T.PLATE_T - 0.01), (BOSS_R0, BOSS_Z1), (BOSS_RTOP, BOSS_Z1 + BOSS_R0 - BOSS_RTOP), (BOSS_RTOP, top), (0, top)]
    b = Manifold.revolve(CrossSection([outer]), SEG)
    cut_pts = [(0, T.PLATE_T)] + prof + [(SEAT_R, top + 5), (0, top + 5)]
    cut = Manifold.revolve(CrossSection([cut_pts]), SEG)
    return b, cut, top


def base_r9():
    shank, ridge_d, bore, length = T.BARBS['075']
    b = Manifold()
    cuts = Manifold()
    xy = T.tube_xy()
    for (x, y) in xy:
        b += cyl(T.PLATE_T, T.COLLAR_OD / 2 + 5).translate((x, y, 0))
    p = T.PITCH / 2
    for y in (p, -p):
        b += Manifold.cube((T.PITCH, 24, T.PLATE_T)).translate((-p, y - 12, 0))
    for x in (p, -p):
        b += Manifold.cube((24, T.PITCH, T.PLATE_T)).translate((x - 12, -p, 0))
    for a in (45, 135):
        b += Manifold.cube((2 * p * 1.414, 20, T.PLATE_T)).translate((-p * 1.414, -10, 0)).rotate((0, 0, a))
    b += cyl(20, T.CENTER_R + 7)
    bs, bc, top = boss()
    zr, back = 18.0, 11.0
    for (x, y) in xy:
        b += bs.translate((x, y, 0))
        L = math.hypot(x, y); ux, uy = x / L, y / L
        ang = math.degrees(math.atan2(uy, ux))
        root = (x + ux * (T.COLLAR_OD / 2 - 3), y + uy * (T.COLLAR_OD / 2 - 3), zr)
        bb = barb(shank, ridge_d, bore, length).rotate((0, 45, 0)).rotate((0, 0, ang)).translate(root)
        g = Manifold.cube((ridge_d * 0.9, ridge_d, zr)).translate((-ridge_d * 0.45 + 2, -ridge_d / 2, 0))
        g = g.rotate((0, 0, ang)).translate((x + ux * (T.COLLAR_OD / 2 - 2), y + uy * (T.COLLAR_OD / 2 - 2), 0))
        b += bb + g
        cuts += cyl(length + back + 6, bore / 2 * 0.95, z=-back).rotate((0, 45, 0)).rotate((0, 0, ang)).translate(root)
        cuts += bc.translate((x, y, 0))
    b -= cuts
    for (x, y) in xy:
        L = math.hypot(x, y)
        b -= cyl(20, 1.5, z=-1).translate((x - x / L * 30, y - y / L * 30, 0))   # weep hole
    b -= cyl(200, T.CENTER_R, z=-1)
    b -= Manifold.cube((2000, 2000, 50)).translate((-1000, -1000, -50))
    return b


def base_r9_with_tongues():
    import rack3 as R
    b = base_r9()
    for k, xs in R.TONGUES.items():
        for x in xs:
            b += R.tongue(x).rotate((0, 0, R.FACES[k]))
    return b


# =============== fit coupon 00d (push-fit) ===============
def coupon():
    """Pieces in their real print orientation. Returns list of (name, manifold) already placed on a 300x300 plate."""
    out = []
    # P1a/b/c: top 30 mm of a base socket boss, three ridge heights (upright, as the base prints)
    for i, rh in enumerate((0.20, 0.30, 0.45)):
        bs, bc, top = boss(rh)
        z0 = ZT + 6.0                               # O-ring sits 38-46 mm: inside the slice
        piece = (bs - bc) ^ cyl(top - z0, SEAT_R + 2.0, z=z0)   # thin 4-5 mm ring: same bore, ridge, lead-in and seat, less plastic
        piece = piece.translate((0, 0, -z0))
        # ridge mark: 1, 2 or 3 notches on the rim
        for k in range(i + 1):
            piece -= Manifold.cube((2, 4, 2)).translate((-1 + 5 * k, BOSS_RTOP - 3, piece.bounding_box()[5] - 1.5))
        out.append(('P%d_base_socket_ridge_%.2f' % (i + 1, rh), piece))
    # P4: nose spigot stub, printed INVERTED like the nose tube (shoulder end on the bed)
    nt = (nose_tube() ^ cyl(SPIG_L + SHOULDER + 6, 200, z=-1)) - cyl(100, GROOVE_D / 2 - 2.0, z=-5)   # 2 mm under the groove, throat bored out
    nt = nt + ring(3.0, SEAT_R + 2.0, GROOVE_D / 2 - 2.0, z=SPIG_L + SHOULDER + 2)   # flat ring at the cut so it sits on the bed (45 deg neck above it)
    nt = nt.rotate((180, 0, 0))
    bb = nt.bounding_box(); nt = nt.translate((0, 0, -bb[2]))
    out.append(('P4_nose_spigot_stub_takes_O-ring', nt))
    # P5/P6: top-socket ring slices (inverted, rim on bed) with two rib grips; P7 upper spigot stub (upright)
    global UP_RIB_GRIP
    keep = UP_RIB_GRIP
    for j, gr in enumerate((0.10,)):
        UP_RIB_GRIP = gr
        n = nose_tube()
        z0 = H_LOW - T.SOCK_D - 1.0
        piece = n ^ Manifold.cube((300, 300, H_LOW - z0)).translate((-150, -150, z0))
        piece = piece.rotate((180, 0, 0)); bb = piece.bounding_box(); piece = piece.translate((0, 0, -bb[2]))
        for k in range(j + 1):
            piece -= Manifold.cube((2, 4, 2)).translate((-1 + 5 * k, T.COLLAR_OD / 2 - 3, piece.bounding_box()[5] - 1.5))
        out.append(('P%d_top_socket_ribs_%.2f' % (5 + j, gr), piece))
    UP_RIB_GRIP = keep
    up = upper_tube() ^ cyl(23.0, 200, z=-1)          # spigot only (enters the socket 20 mm)
    out.append(('P7_upper_spigot_stub', up))
    return out


def place(pieces, spacing=6.0, W=300.0):
    """Simple shelf packing on the plate, centred at (0,0)."""
    placed, x, y, rowh = [], 0.0, 0.0, 0.0
    items = sorted(pieces, key=lambda p: -(p[1].bounding_box()[4] - p[1].bounding_box()[1]))
    for name, m in items:
        b = m.bounding_box(); w, d = b[3] - b[0], b[4] - b[1]
        if x + w > W:
            x, y, rowh = 0.0, y + rowh + spacing, 0.0
        placed.append((name, m.translate((x - b[0], y - b[1], -b[2]))))
        x += w + spacing; rowh = max(rowh, d)
    allb = Manifold.batch_boolean([m for _, m in placed], __import__('manifold3d').OpType.Add).bounding_box()
    cx, cy = (allb[0] + allb[3]) / 2, (allb[1] + allb[4]) / 2
    return [(n, m.translate((-cx, -cy, 0))) for n, m in placed], (allb[3] - allb[0], allb[4] - allb[1])


# =============== brain mount (+Y face, where the old pod cradle bolted) ===============
# Blue Robotics 4 in WTE (datasheet RevC.5 May 2026): flange OD 114.3, end caps OD 108, aluminium tube OD 112 / acrylic 114.3,
# 4 in tubes come in 200/300/400 mm. Assembled length of the 200 mm version is NOT on the datasheet: ~245 mm assumed here.
WTE_R = 114.3 / 2
WTE_YC = 172.0               # enclosure centre on the +Y axis (clear of tube bodies 11.6 mm, of the rim collars 4.7 mm)
WTE_Z0 = 60.0                # bottom end-cap face: 60 mm bay (brain thread: 7 mm pump cables need 30-40 mm bend radius under ~20 mm penetrator heads)
WTE_L = 236.0                # cap face to cap face, 200 mm tube (brain thread, from BR part dimensions); top cap 296 mm, antenna penetrator head to ~316
WTE_CLR = 0.6                # radial, printed cradle round a bought (non-shrinking) aluminium/acrylic part


def wte():
    return cyl(WTE_L, WTE_R, z=WTE_Z0).translate((0, WTE_YC, 0))


def brain_cradle():
    import rack3 as R
    ri, ro = WTE_R + WTE_CLR, WTE_R + WTE_CLR + 5.0
    c = Manifold()
    for x in R.TONGUES['pod']:                        # same two 1/4-20 tongues the r8 pod cradle used
        ye = R.pad_edge(x)
        c += R.box(x - 17, ye - 9, 0, x + 17, WTE_YC - 20, R.TAB_T + 8)
    c += R.box(-80, WTE_YC - 75, 0, 80, WTE_YC - 20, 6)                         # floor bar joining the tabs
    back = (cyl(WTE_Z0 + 200, ro) - cyl(WTE_Z0 + 202, ri, z=-1)).translate((0, WTE_YC, 0))
    back = back ^ R.box(-200, WTE_YC - 200, 0, 200, WTE_YC + 10, 400)            # inboard half only; outboard side open for the strap
    c += back
    c += (cyl(5.0, ro) - cyl(7.0, 42.0, z=-1)).translate((0, WTE_YC, WTE_Z0 - 5.0)) ^ R.box(-200, WTE_YC - 200, 0, 200, WTE_YC + 10, 400)  # seat lip under the cap rim
    for zc in (WTE_Z0 + 40, WTE_Z0 + 170):                                     # two 1 in cam-strap slots each side
        for sx in (-1, 1):
            c -= R.box(sx * ro - 4 if sx > 0 else -ro - 3, WTE_YC - 3, zc, sx * ro + 3 if sx > 0 else -ro + 4, WTE_YC + 3, zc + 27)
    # cable windows out of the penetrator bay: big round-cornered slots on both sides and the outboard face (r12 corners)
    def rslot(p0, p1, r, axis):
        a = Manifold.cylinder(300, r, r, 48)
        a = a.rotate((0, 90, 0)).translate((-150, 0, 0)) if axis == 'x' else a.rotate((90, 0, 0)).translate((0, 150, 0))
        return (a.translate((0, p0[0], p0[1])) + a.translate((0, p1[0], p1[1])) + a.translate((0, p0[0], p1[1])) + a.translate((0, p1[0], p0[1]))).hull() if axis == 'x' else \
               (a.translate((p0[0], 0, p0[1])) + a.translate((p1[0], 0, p1[1])) + a.translate((p0[0], 0, p1[1])) + a.translate((p1[0], 0, p0[1]))).hull()
    shell = cyl(400, ro + 1.0, z=-1).translate((0, WTE_YC, 0))                                # windows cut the shell only, never the tabs
    c -= rslot((WTE_YC - 40 + 12, 6 + 12), (WTE_YC + 40 - 12, WTE_Z0 - 6 - 12), 12, 'x') ^ shell   # both sides (along x)
    c -= rslot((-40 + 12, 6 + 12), (40 - 12, WTE_Z0 - 6 - 12), 12, 'y').translate((0, WTE_YC, 0)) ^ shell   # inboard wall
    c -= R.keepout(R.TONGUES['pod'])
    c -= R.screw_holes(R.TONGUES['pod'])
    return max(c.decompose(), key=lambda m: m.volume())
