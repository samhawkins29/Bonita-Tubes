"""Bonita Bullets Pro v1 r9b (2026-12-20 13:xx UTC): round smooth tubes, fish held still, swappable nose inserts.

Samuel's spec (voice, approved "exactly that"):
  * fish is held still (no spinning/swimming): snug, slides in without scraping
  * main body round and smooth; only the bottom 3-4 in is a gentle cone that cradles the head and centres the nose
  * NO bare ASA layer lines anywhere the fish touches: smooth PVC body + smooth-cast silicone nose cone
  * a diffuser at the inlet so the water rises gently over the gills
  * swappable inserts per bait size; keep the big push-fit joints; keep the taper at the base

Fish-side surfaces in r9b: silicone insert (cast against a smoothed core) -> 4 in SDR 35 PVC (lower) -> 5 mm recessed seam
inside the head (fish can't reach the printed ring: it sits 1 mm behind the pipe bore) -> 4 in SDR 35 PVC (upper, weir holes
drilled and rounded). Nothing printed touches the fish.

Per tube, bottom to top (z = 0 on the well floor):
  base socket (r9, unchanged)  <- FOOT spigot with one AS568-333 EPDM O-ring (push-fit, click ridge)
  FOOT (printed, prints upside down): diffuser seat, insert backing cone, PVC sleeve (glued)
     DIFFUSER disc (printed flat, drops in) -> plenum -> SILICONE NOSE INSERT (drops in from the top, S/M/L)
  LOWER PIPE (SDR 35, glued into foot and head)
  HEAD coupling (printed): frame sits on it as on r8; upper pipe pushes in onto 6 crush ribs (no glue)
  UPPER PIPE (SDR 35, 10 x 3/4 in outlet holes, SUBMERGED per M-027, drilled with a printed jig) through the frame and the StarBoard plate
  RIM RING (printed) in the plate counterbore
"""
import math, os
from manifold3d import Manifold, CrossSection
import tubes3 as T, pvc3 as V
import push_r9 as P
from tubes3 import cyl, ring, revolve

SEG = 160
PIPE_OD, PIPE_ID = V.PIPE_OD, V.PIPE_ID          # 107.06 / 100.96 (ASTM D3034 SDR 35)
SLV_RI, SLV_RO, SLV_L = V.SLV_RI, V.SLV_RO, V.SLV_L   # 54.13 / 57.63 / 30 (r8 sleeve, K9 coupon)
# ---- foot interior (foot-local z from the spigot tip; spigot, groove, seat = r9 numbers) ----
BORE0_R = P.BORE0_R                                # 28: spigot bore
DIFF_SEAT_Z = P.SPIG_L                             # 26: 45 deg seat r28 -> r32 for the diffuser disc
DIFF_DROP = 3.0                                    # M-027 cone underside: centre 3 mm lower than the rim (6 deg rise)
DIFF_R, DIFF_T = 32.0, 4.0                         # disc rests on the cone at z 26..30, top at 34
PLEN_Z1 = 44.0                                     # 10 mm plenum over the disc: the flow spreads before the insert
CONE_R0, CONE_L = 32.0, 90.0                       # backing cone r32 at z44 -> r50.3 at z134 (3.5 in long, 11.5 deg half angle)
CONE_Z1 = PLEN_Z1 + CONE_L
SEAT_Z = CONE_Z1 + 6.0                             # 140: lower pipe bottom / insert top
WALL = 4.0
# ---- insert (silicone, Shore 30A) ----
INS_CLR = 0.3                                      # radial, silicone in the printed backing cone (it is pressed in, soft)
INS_OD = 99.5                                      # drops through the pipe bore (100.96, +-0.5) and the pocket (100.6)
INS_TOP_ID = 96.0                                  # top lip 1.75 mm: the pipe bore above is bigger, so no edge faces DOWN at the fish on the way out
OPENINGS = {'L': 56.0, 'M': 48.0, 'S': 40.0}       # nose opening per bait size
# ---- head coupling (head-local z = absolute) ----
Z_HEAD_TOP = 317.0                                 # frame sits here (r8)
ZM = Z_HEAD_TOP - SLV_L                            # 287: upper pipe bottom sits on the stop ring top
STOP_RI = PIPE_ID / 2 + 1.0                        # stop ring 1 mm behind the pipe bore: printed face out of the fish's reach
Z_PLATE_TOP = 490.0
Z_WELL = 317.0 + 80.0 - 2.4                        # r9b M-027: design well water level 394.6 (overflow crown rim, hub stop disc at 397)
WEIR_CREST = 362.0                                 # M-027: bottom of the outlet holes, 5 mm above the frame top (357)
WEIR_D, WEIR_N = 19.05, 10                         # 10 x 3/4 in holes, tops at 381 = 13.6 mm UNDER the well surface (submerged outlets)
VENT_D, VENT_Z = 2.0, P.GROOVE_Z + 1.0             # M-027: 4 vents from the groove root (under the O-ring) into the spigot bore


def foot():
    rl, rg = P.LAND_D / 2, P.GROOVE_D / 2
    g0, g1 = P.GROOVE_Z, P.GROOVE_Z + P.GROOVE_W
    k = (T.R_IN - CONE_R0) / CONE_L
    zA = P.SPIG_L + P.SHOULDER
    out_r = lambda z: CONE_R0 + k * (z - PLEN_Z1) + WALL
    zB = zA + (P.SEAT_R - (CONE_R0 + WALL)) / 1.0          # 45 deg neck from the seat in to the plenum wall (r36)
    z_o1 = PLEN_Z1 + (T.BODY_OD / 2 - CONE_R0 - WALL) / k  # outside reaches r54.3
    s0 = SEAT_Z - 6.0
    outer = [(BORE0_R, 0.0), (rl - 0.8, 0.0), (rl, 0.8), (rl, g0 - (rl - rg)), (rg, g0), (rg, g1), (rl, g1),
             (rl, P.SPIG_L), (P.SEAT_R, zA), (CONE_R0 + WALL, zB), (CONE_R0 + WALL, PLEN_Z1), (T.BODY_OD / 2, z_o1),
             (T.BODY_OD / 2, s0 - (SLV_RO - T.BODY_OD / 2)), (SLV_RO, s0), (SLV_RO, SEAT_Z + SLV_L)]
    # pipe seat is a 45 deg ledge (the foot prints upside down, so a flat seat would be a 3.8 mm ledge in mid-air);
    # the pipe's outer corner beds on it 0.6 mm below SEAT_Z
    inner = [(SLV_RI, SEAT_Z + SLV_L), (SLV_RI, SEAT_Z), (T.R_IN, SEAT_Z - (SLV_RI - T.R_IN)), (T.R_IN, CONE_Z1),
             (CONE_R0, PLEN_Z1), (DIFF_R, DIFF_SEAT_Z + (DIFF_R - BORE0_R)), (BORE0_R, DIFF_SEAT_Z)]
    f = Manifold.revolve(CrossSection([outer + inner]), SEG)
    f += V._ribs(SEAT_Z - 0.01, SEAT_Z + SLV_L - 2.0, lead_up=True)
    f -= V._mouth(SEAT_Z + SLV_L, up=True)
    f -= V._pins(SEAT_Z + SLV_L / 2)
    for a in (0, 90, 180, 270):  # M-027: the annulus under the O-ring is an upside-down cup that would hold an air bubble;
        # these vents let it out into the flow at start-up (then it stays full of water)
        f -= Manifold.cylinder(9.0, VENT_D / 2, VENT_D / 2, 24).rotate((0, 90, 0)).translate((BORE0_R - 2.0, 0, VENT_Z)).rotate((0, 0, a + 45))
    for a in (0, 120, 240):      # 3 drain notches in the insert seat so trapped air/water escapes when the insert drops in
        f -= Manifold.cube((8, 3, 6)).translate((T.R_IN - 1.5, -1.5, CONE_Z1 - 3)).rotate((0, 0, a))
    return f


def diffuser():
    """Disc, printed UPSIDE DOWN (flat top on the bed; M-027 cone underside). Solid 30 mm centre blocks the jet; 30 x 5 mm holes on two rings spread it.
    45 deg bevel under the rim sits on the foot's cone seat. Hole area 589 mm2 (jet ~0.9 m/s through the holes, then
    ~0.2-0.4 m/s across the gills in the insert opening)."""
    # M-027: the underside is a shallow cone, lowest in the middle and rising out to the hole rings, so a bubble under
    # the disc slides up and out through a hole instead of sitting under a flat face. Prints UPSIDE DOWN (flat top on bed).
    d = Manifold.revolve(CrossSection([[(0, -DIFF_DROP), (DIFF_R - 0.5 - DIFF_T, 0), (DIFF_R - 0.5, DIFF_T), (0, DIFF_T)]]), SEG)
    for (r, n) in ((20.0, 12), (26.0, 18)):
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if r > 21 else 0)) / n
            d -= cyl(DIFF_T + DIFF_DROP + 2, 2.5, z=-DIFF_DROP - 1).translate((r * math.cos(a), r * math.sin(a), 0))
    # (M-027: lift slot dropped: it would be a bridge on the bed face; lift the disc with the L-hook through any hole)
    return d


INS_BEAD, BEAD_L = 0.3, 8.0       # M-027: bottom 8 mm of the insert is 0.3 mm OVER the backing cone (soft seal + grip)
INS_SLOPE = math.tan(math.radians(20))   # M-027: insert underside rises 20 deg toward the nose opening (no air pocket in the plenum)


def _ins_outer_pts(k):
    z_band = CONE_Z1 - ((T.R_IN - INS_CLR) - INS_OD / 2) / k       # where the clearance cone meets the drop-through diameter
    rb = CONE_R0 + INS_BEAD + k * BEAD_L
    z_join = PLEN_Z1 + (rb - (CONE_R0 - INS_CLR)) / k + 0.2            # bead runs back into the clearance cone (no undercut)
    return [(CONE_R0 + INS_BEAD, PLEN_Z1), (rb, PLEN_Z1 + BEAD_L), (CONE_R0 - INS_CLR + k * (z_join - PLEN_Z1), z_join),
            (INS_OD / 2, z_band), (INS_OD / 2, SEAT_Z - 0.5)]


def _ins_bottom_z(ro):
    return PLEN_Z1 + (CONE_R0 - ro) * INS_SLOPE


def insert(size='L'):
    """Silicone nose insert, insert-local z = foot-local z. Outside = backing cone - INS_CLR (capped at the 99.5 mm
    drop-through size); inside = straight cone from the 96 mm top lip down to the nose opening."""
    ro = OPENINGS[size] / 2
    k = (T.R_IN - CONE_R0) / CONE_L
    zb = _ins_bottom_z(ro)
    outer = [(ro, zb)] + _ins_outer_pts(k)
    inner = [(INS_TOP_ID / 2, SEAT_Z - 0.5), (ro, zb + 1.5)]
    # removal: a 316 L-hook goes down through the nose opening and catches the insert's bottom rim from the 10 mm plenum
    return Manifold.revolve(CrossSection([outer + inner]), SEG)


def insert_mold(size='L'):
    """Displacement cast in a printed CUP (one for all sizes) + CORE (one per size). Pour the measured silicone into the
    cup, press the core down slowly until its flange sits on the cup rim; air and excess leave through 8 vents over the
    top lip. The core's cone is the fish-side surface: sand 220 -> 400 and seal with XTC-3D before casting (or vapour-
    smooth it); spray mold release on both parts."""
    k = (T.R_IN - CONE_R0) / CONE_L
    ro = OPENINGS[size] / 2
    W, z0, ztop = 3.0, PLEN_Z1 - 4.0, SEAT_Z - 0.5
    pts = _ins_outer_pts(k)
    cup_out = [(0, z0), (CONE_R0 - INS_CLR + W, z0), (pts[1][0] + W, pts[1][1] - 2), (INS_OD / 2 + W, ztop), (0, ztop)]
    cup = Manifold.revolve(CrossSection([cup_out]), SEG)
    # cavity floor = the insert's 20 deg underside, a cone rising to the middle (same for every size)
    cav = Manifold.revolve(CrossSection([[(0, _ins_bottom_z(0)), pts[0], pts[1], pts[2], pts[3], (INS_OD / 2, ztop + 1), (0, ztop + 1)]]), SEG)
    cup -= cav
    fl_r = INS_OD / 2 + W + 3.0
    zb = _ins_bottom_z(ro)
    core = Manifold.revolve(CrossSection([[(0, _ins_bottom_z(0)), (ro, zb), (ro, zb + 1.5), (INS_TOP_ID / 2, ztop),
                                           (fl_r, ztop), (fl_r, ztop + 4.0), (0, ztop + 4.0)]]), SEG)
    core += ring(3.0, fl_r, INS_OD / 2 + W + 0.3, z=ztop - 3.0)                 # registration skirt round the cup rim
    core -= Manifold.revolve(CrossSection([[(0, zb + 4 + (ro - 3)), (ro - 3, zb + 4), (INS_TOP_ID / 2 - 3, ztop - 1),
                                            (INS_TOP_ID / 2 - 3, ztop + 5), (0, ztop + 5)]]), SEG)   # hollow core, 3 mm skin
    for i in range(8):
        core -= cyl(10, 0.8, z=ztop - 1).translate(((INS_TOP_ID + INS_OD) / 4, 0, 0)).rotate((0, 0, 45 * i))
    return cup, core


def head():
    """Coupling: lower pipe glued in from below (ribs + G/flex + 2 #8), upper pipe pushes in from above onto 6 crush ribs."""
    zb = ZM - 5.0 - SLV_L                 # sleeve bottom
    z_stop_bot = ZM - 3.0
    outer = [(SLV_RI, zb), (SLV_RO, zb), (SLV_RO, Z_HEAD_TOP - 22 - (T.COLLAR_OD / 2 - SLV_RO)), (T.COLLAR_OD / 2, Z_HEAD_TOP - 22),
             (T.COLLAR_OD / 2, Z_HEAD_TOP)]
    inner = [(SLV_RI, Z_HEAD_TOP), (SLV_RI, ZM), (STOP_RI, ZM), (STOP_RI, z_stop_bot), (SLV_RI, z_stop_bot - (SLV_RI - STOP_RI))]
    h = Manifold.revolve(CrossSection([outer + inner]), SEG)
    # lower (glued) sleeve ribs + pins, upper (push-in) ribs, lead-in chamfers
    h += V._ribs(zb + 2.0, z_stop_bot - (SLV_RI - STOP_RI) - 0.5, lead_up=False)
    h += V._ribs(ZM + 0.01, Z_HEAD_TOP - 2.0, lead_up=True)
    h -= V._mouth(zb, up=False)
    h -= V._mouth(Z_HEAD_TOP, up=True)
    h -= V._pins(zb + SLV_L / 2 - 2)
    return h


def lower_pipe_len():
    # lower pipe outer corner (r53.53) beds on the stop ring's 45 deg underside
    z_top = (ZM - 3.0) - ((SLV_RI - STOP_RI) - (SLV_RI - PIPE_OD / 2))
    return z_top - (P.ZT + SEAT_Z - (SLV_RI - PIPE_OD / 2)), z_top


def upper_pipe_len():
    return Z_PLATE_TOP - ZM


def upper_pipe():
    L = upper_pipe_len()
    p = ring(L, PIPE_OD / 2, PIPE_ID / 2, z=ZM)
    zc = WEIR_CREST + WEIR_D / 2
    for i in range(WEIR_N):
        p -= Manifold.cylinder(30, WEIR_D / 2, WEIR_D / 2, 48).rotate((0, 90, 0)).translate((PIPE_ID / 2 - 5, 0, zc)).rotate((0, 0, 360 * i / WEIR_N + 18))
    return p


def lower_pipe():
    L, zt = lower_pipe_len()
    return ring(L, PIPE_OD / 2, PIPE_ID / 2, z=zt - L)


def rim_ring():
    """2 mm trim ring in the plate's 2 mm counterbore: covers the 1.5 mm gap between pipe and plate hole."""
    r = ring(2.0, T.FLANGE_R - 0.3, PIPE_OD / 2 + 0.25)
    for a in range(0, 360, 60):
        r += Manifold.hull_points([(PIPE_OD / 2 + 0.3, y, z) for y in (-0.6, 0.6) for z in (0, 2)] + [(PIPE_OD / 2 - 0.05, 0, 0), (PIPE_OD / 2 - 0.05, 0, 2)]).rotate((0, 0, a))
    return r


def weir_jig():
    """Slides down over the upper pipe's top end until its lip sits on the pipe end; 10 guide bushes for a 1/4 in
    pilot drill, then open each pilot with a 3/4 in hole saw or step bit and round both edges (M-027: smooth outlets)."""
    H = (Z_PLATE_TOP - WEIR_CREST - WEIR_D / 2) + 25.0
    j = ring(H, PIPE_OD / 2 + 0.6 + 4.0, PIPE_OD / 2 + 0.6)
    j += ring(4.0, PIPE_OD / 2 + 4.6, PIPE_ID / 2 + 1.0, z=H)    # lip sits on the pipe end
    zc = H - (Z_PLATE_TOP - WEIR_CREST - WEIR_D / 2)
    for i in range(WEIR_N):
        a = 360 * i / WEIR_N + 18
        boss = Manifold.cylinder(14, 9, 9, 32).rotate((0, 90, 0)).translate((PIPE_OD / 2 + 0.6 + 1, 0, zc))
        boss = Manifold.hull(boss + Manifold.cube((1, 18, 1)).translate((PIPE_OD / 2 + 3.5, -9, zc + 9 + 14)))   # 45 deg web: prints lip-down without support
        j += boss.rotate((0, 0, a))
        j -= Manifold.cylinder(30, 3.35, 3.35, 24).rotate((0, 90, 0)).translate((PIPE_OD / 2 - 5, 0, zc)).rotate((0, 0, a))
    j -= cyl(H + 1, PIPE_OD / 2 + 0.6, z=-1)
    return j


def coupon():
    """00d bottom joint (P1-P3 base socket ridges as r9, P4 foot spigot stub) + 00e PVC joints (P5 head top socket slice,
    P6 rim ring, P7 foot pipe-sleeve slice): try P5/P6/P7 on the REAL SDR 35 pipe."""
    out = [(n, m) for n, m in P.coupon() if n[:2] in ('P1', 'P2', 'P3')]
    st = (foot() ^ cyl(P.SPIG_L + P.SHOULDER + 6, 200, z=-1)) - cyl(100, P.GROOVE_D / 2 - 2.0, z=-5)
    st = st + ring(3.0, P.SEAT_R + 2.0, P.GROOVE_D / 2 - 2.0, z=P.SPIG_L + P.SHOULDER + 2)
    st = st.rotate((180, 0, 0)); st = st.translate((0, 0, -st.bounding_box()[2]))
    out.append(('P4_foot_spigot_stub_takes_O-ring', st))
    h = head() ^ cyl(Z_HEAD_TOP - (ZM - 1.0) + 1, 200, z=ZM - 1.0)
    out.append(('P5_head_top_socket_push_in_on_real_pipe', h.translate((0, 0, -h.bounding_box()[2]))))
    out.append(('P6_rim_ring_on_real_pipe', rim_ring()))
    f = foot() ^ cyl(SLV_L + 1.0, 200, z=SEAT_Z)
    f = f.rotate((180, 0, 0)); f = f.translate((0, 0, -f.bounding_box()[2]))
    out.append(('P7_foot_pipe_sleeve_slice_on_real_pipe', f))
    return out
