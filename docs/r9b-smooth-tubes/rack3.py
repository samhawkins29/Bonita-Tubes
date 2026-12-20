"""Tuna tube rack v2: one-lever 4-leg brace, plug-in power-cell docks, accessory cradles, overflow kit.
Reuses tube/base geometry from v1 (tubes.py). Units mm. Brace parts are in brace-local coords
(z=0 = top of lower collars, 317 mm off the floor).
"""
import math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType
import tubes3 as T
from tubes3 import cyl, ring, revolve, channel

# ---------------- PARAMS (v3) ----------------
# v3 = v2 + robustness review for 72 mph chop (11.5 g vertical, 3.6 g lateral, 720 N per leg, pivots 1500 N)
# + power cells moved to flat top shelves (plug in above the water).
P = T.PITCH / 2            # 72.5 tube centre offset
HOLE_R = T.BODY_OD / 2 + 0.8
PLATE_POSTS = True
TRIM = 119.0               # rings/webs stay inside this square
BAR_W, BAR_H = 35.0, 40.0  # crown over the teardrop leg bore = 40/2 - 9.9*sqrt2 = 6 mm
BAR_END = 158.0            # >= 50 mm of leg tube inside the bar at lock (80 mph review)
END_W, END_L = 64.0, 26.0  # widened bar ends (shelf brackets bolt here on +-Y, lift handles on +-X)
CENTRE_HALF = 50.0         # centre block half width (carries the hub stops)
LEG_OD = 19.05             # 3/4 in 316 stainless tube, 0.065 in (1.65 mm) wall - bought, cut to length
LEG_ID = 15.75
BORE_R = LEG_OD / 2 + 0.5   # 0.5 mm radial: grit clears
BORE_START = 22.0          # carrier inboard end reaches r 27.1 at full open (standpipe r 24.2)
# toggle linkage (all pivots: 1/4-20 316 bolts in double shear + nyloc)
RP = 38.0                  # pin radius: hub eye (r 9.5) clears the tube bodies (r 49.2 from centre); sleeve notched at the pins
EYE_R = 9.5
LINK = 50.0
TH_OPEN, TH_LOCK = -50.0, 6.0   # open limit: carrier inboard end stays outside the standpipe (r 24.2)
SLEEVE_RI, SLEEVE_RO = 25.75, 28.75
FLANGE_R = 47.4           # r4: was 48.0, ran 0.24 mm from the upper tubes while turning; now ~0.85
FL_T = 8.0                 # hub flange / clevis plate thickness (two plates, link between: double shear, 1800 N)
LINK_T = 10.0              # 80 mph review: 10 mm printed links with 20 mm eyes (or 1/8 x 1/2 in 316 flat bar)
GAP = 0.5
Z_FL1 = BAR_H + GAP                    # lower hub flange / lower clevis plate bottom
Z_LINK = Z_FL1 + FL_T + GAP            # link bottom
Z_FL2 = Z_LINK + LINK_T + GAP          # upper flange / upper clevis plate bottom
LINK_Z = Z_LINK
HANDLE_Z = 108.0           # wing handles (abs ~425 mm)
WING_R = 85.0
WING_T = 10.0
BOLT_D = 6.35
NYLOC_AF = 11.4
# carrier (slides in the bar bore, post rides in the top slot, clevis on top)
CAR_IN, CAR_OUT = 35.5, 14.0   # r4: inboard end was 38 and hit the hub journal at full open (-50 deg)
#   # recheck A: 52 mm body (pivot at 0), roof/floor reactions ~580 N at Pro; frame must stay <= 316 mm for the H2D
CAR_HALF = CAR_OUT
POST_W, POST_L = 12.0, 34.0     # narrow post: the bar crown roofs the body (bolt hole leaves 2.6 mm walls)
SLOT_W = POST_W + 0.9     # r4: 0.45 mm per side sliding (was 0.3)
SPRING_GAP = 3.0           # robustness: 3 mm spring travel, then solid face-to-face
CLEV_R = 14.0
CAR_FLAT = 0.8             # r8: print flat on the carrier's -y side
# shelves and flat power cells (wiring-thread interface)
CELLH_L, CELLH_W, CELLH_H = 235.0, 70.0, 113.0   # outside of shell (L along the face); 113 = DTP cell with 16 mm double-O-ring plug lid
CELLH_WALL = 4.0
SHELF_Y0 = 129.0           # shelf inner wall face (recheck D: 5 mm wall; upper-tube shoulders r 128.8 sit lower)
SHELF_FLOOR = 8.0
SHELF_Z0 = BAR_H + 1.0     # shelf floor bottom (brace-local); floor top = 49 local = 366 mm abs (14.4 in)
BOSS_H = 6.0               # cell standoff pads (drainage under the cell)
LID_PLUG = 16.0
CELL_R_IN = 8.0
CART_R = 6.0              # cartridge outer vertical edge radius           # inside corner radius so the O-rings follow the corners
ORING_CS, GROOVE_W, GROOVE_D = 2.5, 3.0, 1.9
FLANGE_W, FLANGE_T = 10.0, 8.0  # lid screw lugs outside the seal: M4 316 through-bolts + nylocs (recheck 3)
LUGS = [(x, 1) for x in (-95.0, -30.0, 30.0, 95.0)] + [(x, -1) for x in (-25.0, 25.0)]   # (x, side): inboard only near x=0, clear of the tubes
PORT_ZS = (46.0, 67.0, 88.0)   # three M10 ports in the key-end (+x) wall, above the shelf end wall
DTP_W, DTP_D = 36.0, 33.0      # clip pocket for a mated DTP04 pair (check against the bought part)
PIN_SPACING = 40.0
PIN_XC = -50.0             # pin pair centre along the shelf (off-centre = keyed)
LATCH_XS = (-70.0, 70.0)
PLATE_BOSS_XS = (-48.0, 48.0)
SLEEVE_TOP = 113.0        # receiver sleeve walls run up to the top plate's underside, which rests on them (plate 485-490 abs)
LUG_NOTCH_Z = 93.0        # sleeve walls notched from here up where the lid lugs pass
LATCH_POST_H, LATCH_POST_T = BOSS_H + SLEEVE_TOP - 1.0, 4.0   # recheck M1: separate bolt-on latch printed on its side, 4 mm post
LATCH_OVERLAP, LATCH_RAKE = 2.5, 10.0                         # catch overlap and back-rake (up-load pulls it in)   # recheck C: lateral load now on the fixed lip, posts only hold down
LEDGE_Z = 45.0             # catch height above the cell bottom
# pumps / pod (floor)
PUMP_R, PUMP_CX = 50.0, 181.0
POD_W, POD_D, POD_H = 150.0, 80.0, 200.0
POD_Y0 = 134.0
POD_Z0 = TAB_T + 1.0 if False else 15.5
TAB_T = 14.5               # 80 mph review: 14 mm+ anchor tabs, nyloc pocket from below, 6 mm roof
SEG = 96
# Tiers (person, 2026-12-14): NORMAL = prototype, 50 mph chop; PRO = 80 mph chop.  One print set for both:
# the printed parts are already sized for PRO; NORMAL differs only in bought parts and the short printed legs.
TIER = os.environ.get('TT_TIER', 'normal')
FOOT_PAD_R = 25.4 if TIER == 'normal' else 38.1          # 2 in vs 3 in fixed rubber foot pads
PRINTED_LEG_MAX = 135                              # printed ASA legs only up to E135 (wells to ~23 in), longer = 316 tube
# ----------------------------------------


def s_of(th):
    t = math.radians(th)
    return RP * math.cos(t) + math.sqrt(LINK ** 2 - (RP * math.sin(t)) ** 2)


S_OPEN, S_LOCK, S_DC = s_of(TH_OPEN), s_of(TH_LOCK), s_of(0)
LEG_IN_OFF = CAR_HALF + SPRING_GAP     # leg tube inner end sits this far outboard of the pivot
ZC = BAR_H / 2


def poly(pts):
    """CrossSection from a polygon in either winding."""
    c = CrossSection([pts])
    return c if c.area() > 0 else CrossSection([pts[::-1]])


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def along(m, ang):
    return m.rotate((0, 0, ang))


def hexprism(af, h):
    return Manifold.extrude(CrossSection.circle(af / 2 / math.cos(math.pi / 6), 6), h)


# ---------------- brace frame ----------------
def brace_frame():
    b = Manifold()
    for (x, y) in T.tube_xy():
        b += cyl(T.BRACE_T, HOLE_R + 9).translate((x, y, 0))
    for a in (0, 90, 180, 270):
        b += along(box(20, -BAR_W / 2 - 25, 0, 100, BAR_W / 2 + 25, T.BRACE_T), a)
    b += box(-CENTRE_HALF, -CENTRE_HALF, 0, CENTRE_HALF, CENTRE_HALF, BAR_H)
    b = b ^ box(-TRIM, -TRIM, -1, TRIM, TRIM, 200)
    for a in (0, 90):
        b += along(box(-BAR_END, -BAR_W / 2, 0, BAR_END, BAR_W / 2, BAR_H), a)
    for a in (0, 90, 180, 270):
        b += along(box(BAR_END - END_L, -END_W / 2, 0, BAR_END, END_W / 2, BAR_H), a)
    w = T.LUG_W + 1.6
    for (x, y) in T.tube_xy():
        b -= cyl(BAR_H + 2, HOLE_R, z=-1).translate((x, y, 0))
        for k in range(3):
            n = box(T.SPIG_OD / 2 - 1, -w / 2, -1, T.SPIG_OD / 2 + 4, w / 2, BAR_H + 1).rotate((0, 0, 120 * k - T.TWIST))
            b -= n.translate((x, y, 0))
    for (x, y) in T.tube_xy():      # upper-tube shoulder clearance above the plate
        b -= cyl(200, T.BODY_OD / 2 + 3.8, z=T.BRACE_T).translate((x, y, 0))
        # r8: 45 deg countersink; the upper tube's shoulder cone sits T.FRAME_GAP above it (was a flat ledge with 1 mm play)
        b -= Manifold.cylinder(T.FRAME_CH + 0.01, HOLE_R, HOLE_R + T.FRAME_CH + 0.01, SEG).translate((x, y, T.BRACE_T - T.FRAME_CH))
    for a in (0, 90, 180, 270):
        b -= along(channel((BORE_START, 0, ZC), (BAR_END + 5, 0, ZC), BORE_R), a)
        b -= along(box(S_OPEN - POST_L / 2 - 1, -SLOT_W / 2, ZC, S_DC + POST_L / 2 + 1, SLOT_W / 2, BAR_H + 1), a)
    b -= cyl(200, SLEEVE_RO + 0.5, z=-1)
    b -= revolve([(SLEEVE_RO + 0.49, 0.6), (SLEEVE_RO + 1.1, -0.01), (SLEEVE_RO + 0.49, -0.01)])   # r8: bed-side lead-in for the hub journal (elephant foot)
    # visible lever marks on the centre block: long groove = LOCKED, short = OPEN (hub flange notch lines up)
    b -= box(SLEEVE_RO + 3, -0.9, BAR_H - 1.2, 62, 0.9, BAR_H + 1).rotate((0, 0, TH_LOCK + 45))
    b -= box(SLEEVE_RO + 12, -0.9, BAR_H - 1.2, 62, 0.9, BAR_H + 1).rotate((0, 0, TH_OPEN + 45))
    for a in (0, 90, 180, 270):      # rinse/drain holes under each leg bore
        for x in (62, 100, 136):
            b -= along(cyl(ZC + 1, 3.0, z=-1).translate((x, 0, 0)), a)
    # shelf bracket bolt holes in the +-Y end blocks (nut pockets from below), lift handles on +-X ends
    if PLATE_POSTS:                                                                      # plate posts bolt to the +-X end blocks (they replace the lift handles)
        for a in (0, 180):
            for y in (-17.0, 17.0):
                b -= along(cyl(BAR_H + 2, 3.4, z=-1).translate((145.0, y, 0)) + hexprism(NYLOC_AF, 7).translate((145.0, y, -0.01)), a)
    for a in (90, 270):
        for x in (-22, 22):
            hx = along(cyl(BAR_H + 2, 3.4, z=-1).translate((BAR_END - END_L / 2, x, 0)), a)
            nut = along(hexprism(NYLOC_AF, 7).translate((BAR_END - END_L / 2, x, -0.01)), a)
            b -= hx + nut
    for a in ([] if PLATE_POSTS else (0, 180)):
        hd = box(BAR_END - END_L, -END_W / 2, BAR_H - 0.01, BAR_END, -END_W / 2 + 8, BAR_H + 36) \
            + box(BAR_END - END_L, END_W / 2 - 8, BAR_H - 0.01, BAR_END, END_W / 2, BAR_H + 36) \
            + box(BAR_END - END_L, -END_W / 2, BAR_H + 26, BAR_END, END_W / 2, BAR_H + 36)
        b += along(hd, a)
    # r8: the trim square left four loose 17 mm chips of the ring pads (separate bodies on the plate): keep the frame only
    return max(b.decompose(), key=lambda m: m.volume())


JOURNAL_Z0, JOURNAL_RO = -14.0, SLEEVE_RO + 0.1   # r4: 0.4 mm radial (was 0.3) printed-on-printed turning fit   # hub runs 0.3 mm radial clearance in the frame's r29.25 hole
COLLAR_Z0 = -12.5          # r4: 0.5 mm end play under the frame (was 0.3)
STOP_Z = 80.0              # r9b (M-027): local; 397 mm abs. Was 26 (343). Raised so the well runs at ~395 mm and every tube outlet is submerged (no free-fall = no bubbles)
HUB_EXT_Z = 80.0           # hub widens above the frame into a torque tube up to the plate
HUB_EXT_RO, HUB_EXT_RI = 38.0, 22.0   # clear of the tubes (centre gap r 48.2)
HEAD_TOP = 173.0           # local; 490 mm abs = flush with the top plate
HEAD_R = 40.0
KEY_W, KEY_D = 13.4, 12.0   # r8: 0.35 per side on the 1/2 in bar (bar stock runs up to +0.2, the slot prints on the bed)  # slot for the lever key's 1/2 in 316 flat-bar blade


def hub():
    """Two flanges (links between them = double shear), sleeve, and (v3 plate) a torque tube up to a socket head flush with the
    top plate. The lever is a lift-out key: its blade drops into the head slot, swing 56 deg, lift it out, close the lid."""
    # r8 (M-014): the two flanges were free-standing discs on one part, i.e. two flat rings 16-19 mm wide printed in mid-air
    # with supports off, and the gap between them is the link's running fit. Now: the UPPER flange stays on the hub with a
    # 45 deg cone above it (prints upside down, no overhang; nylocs sit captive in radial slots in the cone), and the LOWER
    # flange is a separate flat ring (hub_ring) that slips up the journal against a small shoulder and is clamped there
    # by the four pivot bolts. Same double-shear clevis, nothing printed in mid-air.
    h = ring(FL_T, FLANGE_R, SLEEVE_RI, z=Z_FL2)
    h += revolve([(SLEEVE_RI, Z_FL2 + FL_T - 0.01), (FLANGE_R, Z_FL2 + FL_T - 0.01), (HUB_EXT_RO, Z_FL2 + FL_T + FLANGE_R - HUB_EXT_RO),
                  (HUB_EXT_RO, HUB_EXT_Z + HUB_EXT_RO - SLEEVE_RO - 3 + 0.01), (SLEEVE_RI, HUB_EXT_Z + HUB_EXT_RO - SLEEVE_RO - 3 + 0.01)])
    h += ring(HUB_EXT_Z - Z_FL1, SLEEVE_RO, SLEEVE_RI, z=Z_FL1)
    zs = Z_FL1 + FL_T                                                                       # ring seat
    h += revolve([(SLEEVE_RI, zs), (JOURNAL_RO + RING_SH, zs), (SLEEVE_RO - 0.01, zs + JOURNAL_RO + RING_SH - SLEEVE_RO), (SLEEVE_RI, zs + JOURNAL_RO + RING_SH - SLEEVE_RO)])
    h += ring(zs - Z_FL1 + 0.01, JOURNAL_RO, SLEEVE_RI, z=Z_FL1 - 0.01)                      # journal diameter carries on up through the ring
    h += ring(Z_FL1 - JOURNAL_Z0 + 0.01, JOURNAL_RO, SLEEVE_RI, z=JOURNAL_Z0)              # recheck M2: journal in the frame's centre hole
    h -= cyl(2 * JOURNAL_RO + 2, 2.4).rotate((0, 90, 0)).translate((-JOURNAL_RO - 1, 0, COLLAR_Z0 + 6))   # retaining cross-bolt
    # overflow stop: a perforated disc inside the hub. Anything taller than ~13.6 in (a boat's tall standpipe) stops the rack seating
    disc = cyl(4, SLEEVE_RI + 0.01, z=STOP_Z)
    # r8: the disc was a 51 mm flat bridge across the bore (the hub prints upside down): a 45 deg cone now carries it
    disc += revolve([(6.0, STOP_Z + 3.99), (SLEEVE_RI + 0.01, STOP_Z + 3.99), (SLEEVE_RI + 0.01, STOP_Z + 4 + SLEEVE_RI - 6.0)])
    for k in range(6):
        a = math.radians(60 * k)
        disc -= cyl(40, 4.0, z=STOP_Z - 1).translate((15 * math.cos(a), 15 * math.sin(a), 0))
    h += disc
    h += ring(HUB_EXT_Z - (Z_FL2 + FL_T), SLEEVE_RO + 3, SLEEVE_RI, z=Z_FL2 + FL_T)
    h += revolve([(SLEEVE_RI, HUB_EXT_Z - 0.01), (SLEEVE_RO + 3, HUB_EXT_Z - 0.01), (HUB_EXT_RO, HUB_EXT_Z + HUB_EXT_RO - SLEEVE_RO - 3),
                  (HUB_EXT_RO, HEAD_TOP - 6), (HEAD_R, HEAD_TOP - 6), (HEAD_R, HEAD_TOP), (HUB_EXT_RI, HEAD_TOP),
                  (HUB_EXT_RI, HUB_EXT_Z + 10), (SLEEVE_RI, HUB_EXT_Z + 10 - (SLEEVE_RI - HUB_EXT_RI))])
    h -= box(-HEAD_R - 1, -KEY_W / 2, HEAD_TOP - KEY_D, HEAD_R + 1, KEY_W / 2, HEAD_TOP + 1)          # key slot across the head
    # pointer: a groove on the head top at 45 deg lines up with the LOCK / OPEN marks on the plate
    h -= Manifold.cube((HEAD_R - HUB_EXT_RI - 3, 2.0, 1.5)).translate((HUB_EXT_RI + 1.5, -1.0, HEAD_TOP - 1.5)).rotate((0, 0, 45))
    h -= box(FLANGE_R - 4, -1.5, Z_FL2 - 1, FLANGE_R + 1, 1.5, Z_FL2 + FL_T + 1).rotate((0, 0, 45))   # pointer notch
    for a in (0, 90, 180, 270):      # notch the sleeve between the flanges where each link eye swings
        h -= cyl(LINK_T + 2 * GAP, EYE_R + 1.0, z=Z_LINK - GAP).translate((RP * math.cos(math.radians(a)), RP * math.sin(math.radians(a)), 0))
    for a in (0, 90, 180, 270):
        px, py = RP * math.cos(math.radians(a)), RP * math.sin(math.radians(a))
        h -= cyl(FL_T + 2, BOLT_D / 2 + 0.35, z=Z_FL2 - 1).translate((px, py, 0))
        # r8: captive nyloc slot (flats held by the slot walls), open at the rim; the bolt end stops at 78.4
        h -= box(RP - 6.9, -NYLOC_AF / 2, Z_FL2 + FL_T - 0.01, FLANGE_R + 2, NYLOC_AF / 2, Z_FL2 + FL_T + 12.5).rotate((0, 0, a))
    return h


RING_SH = 2.0              # r8: shoulder on the hub that the lower flange ring seats against
RING_C = 0.25              # r8: ring slips over the journal, radial


def hub_ring():
    """r8 (M-014): lower clevis flange as its own flat ring. Slips up the journal to the hub's shoulder; the four
    1/4-20 x 1-1/2 flat-head pivot bolts come up through its countersinks, through the link eyes and the hub's upper
    flange into the captive nylocs, and clamp it to the shoulder. Prints flat, countersinks up."""
    r = ring(FL_T, FLANGE_R, JOURNAL_RO + RING_C, z=Z_FL1)
    for a in (0, 90, 180, 270):
        px, py = RP * math.cos(math.radians(a)), RP * math.sin(math.radians(a))
        r -= cyl(FL_T + 2, BOLT_D / 2 + 0.35, z=Z_FL1 - 1).translate((px, py, 0))
        r -= Manifold.cylinder(4.1, 6.65, BOLT_D / 2 + 0.35, 48).translate((px, py, Z_FL1 - 0.2))   # 82 deg flat head, 0.2 below flush (M-011)
    ri = JOURNAL_RO + RING_C
    r -= revolve([(ri - 0.01, Z_FL1 + FL_T - 0.6), (ri + 0.6, Z_FL1 + FL_T + 0.01), (ri - 0.01, Z_FL1 + FL_T + 0.01)])   # bed end: elephant foot
    r -= revolve([(ri - 0.01, Z_FL1 + 0.6), (ri + 0.6, Z_FL1 - 0.01), (ri - 0.01, Z_FL1 - 0.01)])
    r -= box(FLANGE_R - 4, -1.5, Z_FL1 - 1, FLANGE_R + 1, 1.5, Z_FL1 + FL_T + 1).rotate((0, 0, 45))   # pointer notch, lines up with the hub's
    return r


def hub_collar():
    """Split-free retaining collar under the frame, pinned to the hub journal with one M4 316 cross-bolt (recheck M2):
    the key can no longer lift the hub."""
    c = ring(12, 38.0, JOURNAL_RO + 0.35, z=COLLAR_Z0)   # r4: was +0.2, printed collar over printed journal
    c -= cyl(90, 2.4).rotate((0, 90, 0)).translate((-45, 0, COLLAR_Z0 + 6))   # r5c: M4 clearance 0.4 radial (was 0.25)
    c -= hexprism(7.3, 4).rotate((0, 90, 0)).translate((34.5, 0, COLLAR_Z0 + 6))
    ri = JOURNAL_RO + 0.35                                                    # r8: 0.6 mm lead-in both ends (one prints on the bed)
    c -= revolve([(ri - 0.01, COLLAR_Z0 + 0.6), (ri + 0.6, COLLAR_Z0 - 0.01), (ri - 0.01, COLLAR_Z0 - 0.01)])
    c -= revolve([(ri - 0.01, COLLAR_Z0 + 12 - 0.6), (ri + 0.6, COLLAR_Z0 + 12.01), (ri - 0.01, COLLAR_Z0 + 12.01)])
    return c


def lever_key():
    """Lift-out lever: 1/2 x 1-1/4 in 316 flat-bar blade (drops in the hub slot) welded or bolted to a 300 mm 316 handle.
    Modelled as the blade + arm envelope for checks; it lives clipped under the well lid."""
    k = box(-HEAD_R + 2, -KEY_W / 2 + 0.3, HEAD_TOP - KEY_D + 0.5, HEAD_R - 2, KEY_W / 2 - 0.3, HEAD_TOP + 10)
    k += box(-200, -10, HEAD_TOP + 10, 200, 10, HEAD_TOP + 22)                         # recheck: T-handle, 2 x 200 mm (two hands, pure couple)
    return k


def link():
    l = cyl(LINK_T, EYE_R) + cyl(LINK_T, EYE_R).translate((LINK, 0, 0)) + box(0, -7, 0, LINK, 7, LINK_T)
    l -= cyl(LINK_T + 2, BOLT_D / 2 + 0.35, z=-1)
    l -= cyl(LINK_T + 2, BOLT_D / 2 + 0.35, z=-1).translate((LINK, 0, 0))
    return l


def carrier():
    """Along +X, pivot at x=0, bore axis at z=0. Body in the bore, post up the slot, clevis (double shear) on top.
    Its outboard face meets the leg tube's inner plug after SPRING_GAP: hard loads go solid, not through the bolt."""
    c = Manifold.cylinder(CAR_IN + CAR_OUT, BORE_R - 0.45, BORE_R - 0.45, SEG).rotate((0, 90, 0)).translate((-CAR_IN, 0, 0))
    c += box(-POST_L / 2, -POST_W / 2, 0, POST_L / 2, POST_W / 2, BAR_H - ZC + GAP + FL_T)
    c -= box(CAR_OUT, -POST_W, -1, POST_L, POST_W, 11.8)                                 # post stays out of the bore past the body end (pro leg plug flange)
    c += box(CAR_OUT - 0.01, -POST_W / 2, 9.8, CAR_OUT + 2, POST_W / 2, 11.81) - Manifold.cylinder(POST_W + 2, 2.0, 2.0, 32).rotate((90, 0, 0)).translate((CAR_OUT + 2, POST_W / 2 + 1, 9.8))   # r2 fillet
    zp1 = BAR_H - ZC + GAP                  # lower clevis plate bottom (local)
    zp2 = zp1 + FL_T + GAP + LINK_T + GAP
    c += cyl(FL_T, CLEV_R, z=zp1) + cyl(FL_T, CLEV_R, z=zp2)
    c += box(CLEV_R - 3, -CLEV_R, zp1, CLEV_R + 4, CLEV_R, zp2 + FL_T)              # outboard web
    # lock stop: the link's side lands on this block when the hub reaches TH_LOCK (just past dead centre)
    hx, hy = RP * math.cos(math.radians(TH_LOCK)) - S_LOCK, RP * math.sin(math.radians(TH_LOCK))
    ang = math.degrees(math.atan2(hy, hx))
    stop = box(-16, 7.6, zp1 + FL_T - 0.01, -9, 14, zp2 + 0.01).rotate((0, 0, ang - 180))
    stop += (cyl(FL_T, 22, z=zp1) + cyl(FL_T, 22, z=zp2)) ^ stop.hull() if False else Manifold()
    plate_ext = (box(-16, 0, zp1, -9, 14, zp1 + FL_T) + box(-16, 0, zp2, -9, 14, zp2 + FL_T)).rotate((0, 0, ang - 180))
    c += stop + plate_ext
    c -= cyl(60, BOLT_D / 2 + 0.35, z=-10)                                              # vertical pivot bolt
    c -= cyl(30, 4.0, z=-30).rotate((0, 90, 0)).translate((CAR_HALF - 6, 0, 0)) if False else Manifold()
    c -= Manifold.cylinder(8, 5.3, 5.3, 48).rotate((0, 90, 0)).translate((CAR_HALF - 7.99, 0, 0))   # spring pocket
    c -= hexprism(NYLOC_AF, 8).translate((0, 0, -BORE_R - 1))                          # nyloc from below
    # r8 (M-015): it prints on its -y side. The clevis (r 14) reached the bed but the sliding body (r 9.6) hung 4.4 mm
    # above it, so its first layers were printed in mid-air. Everything is now cut flat 0.8 mm inside the body.
    c -= box(-100, -100, -100, 100, -(BORE_R - 0.45) + CAR_FLAT, 100)
    return c


def _plug_body(L):
    """r8: plug shank along +X from 0. Welded 3/4 x 0.065 in tube runs 15.4-16.1 mm ID with a weld bead inside, so a plain
    15.25 mm plug can jam or rattle. Core is 0.45 under nominal radius; four crush ribs reach the nominal bore and centre it
    (one flat for the weld seam: turn the plug until it slides). Epoxy fills the rest."""
    rc, rt = LEG_ID / 2 - 0.45, LEG_ID / 2
    p = Manifold.cylinder(L, rc, rc, SEG).rotate((0, 90, 0))
    for a in (45, 135, 225, 315):
        pts = [(x, y, z) for x in (0, L) for (y, z) in ((-0.9, rc - 0.05), (0.9, rc - 0.05))] + [(0, 0, rt), (L - 2.0, 0, rt)]
        p += Manifold.hull_points(pts).rotate((a, 0, 0))
    return p - (Manifold.cylinder(1.01, rc + 1, rc - 0.6, SEG).rotate((0, 90, 0)).translate((L - 1.0, 0, 0)) - Manifold.cylinder(3, rc - 0.6, rc - 0.6, SEG).rotate((0, 90, 0)).translate((L - 2, 0, 0))) if False else p


def leg_plug_inner():
    """Printed plug epoxied into the inner end of the steel leg tube; spring seat. Along +X from the tube end."""
    p = _plug_body(25)
    p += Manifold.cylinder(3, LEG_OD / 2, LEG_OD / 2, SEG).rotate((0, 90, 0)).translate((-3, 0, 0))
    p -= Manifold.cylinder(6, 5.3, 5.3, 48).rotate((0, 90, 0)).translate((-3.01, 0, 0))
    return p


def leg_plug_outer():
    """Printed plug for the outer end with a captive 3/8-16 nut for the fixed rubber foot pad's stud."""
    p = _plug_body(30).mirror((1, 0, 0))
    p += Manifold.cylinder(4, LEG_OD / 2, LEG_OD / 2, SEG).rotate((0, 90, 0))
    p -= Manifold.cylinder(40, 5.15, 5.15, 48).rotate((0, 90, 0)).translate((-35, 0, 0))   # r5c: 3/8 in stud 0.39 radial (was 0.24)
    p -= hexprism(14.6, 9).rotate((0, 90, 0)).translate((-12, 0, 0)) if False else Manifold()
    return p


LEG_LENGTHS = [110 + 25 * k for k in range(9)]   # sizes E110..E310, 25 mm steps; stud adjust (25 mm) bridges each step


def leg_rod_printed(L):
    """NORMAL tier, E080/E120: solid ASA leg printed lying flat (layers along the rod), same envelope as tube + plugs.
    Spring seat at the inner end, captive 3/8-16 nut 12 mm from the outer end for the foot stud."""
    n = L + 4
    r = Manifold.cylinder(n, LEG_OD / 2, LEG_OD / 2, SEG).rotate((0, 90, 0))
    r = r ^ box(-1, -20, -LEG_OD / 2 + 0.6, n + 1, 20, LEG_OD / 2 - 0.6)          # 0.6 mm flats: prints flat, slides free
    r -= Manifold.cylinder(6, 5.3, 5.3, 48).rotate((0, 90, 0)).translate((-0.01, 0, 0))
    r -= Manifold.cylinder(40, 5.0, 5.0, 48).rotate((0, 90, 0)).translate((n - 39.99, 0, 0))
    r -= hexprism(14.6, 8.8).rotate((0, 90, 0)).translate((n - 8.8 + 0.01, 0, 0))   # recheck F: nut pocket from the end face, stud load seats it
    return r


def leg_tube(L):
    t = Manifold.cylinder(L, LEG_OD / 2, LEG_OD / 2, 48).rotate((0, 90, 0))
    return t - Manifold.cylinder(L + 2, LEG_ID / 2, LEG_ID / 2, 48).rotate((0, 90, 0)).translate((-1, 0, 0))


def reach(L):
    """Wall-to-wall span at lock for a leg length L, foot stud screwed in fully (min) to 25 mm out (max)."""
    pad = 15.0
    r0 = S_LOCK + LEG_IN_OFF + L + 4 + 8 + pad
    return 2 * r0 / 25.4, 2 * (r0 + 25) / 25.4


# ---------------- base v3 ----------------
FACES = {'pod': 0.0, 'cells': 180.0, 'pumpsR': -90.0, 'pumpsL': 90.0}
TONGUES = {'pod': [-63.5, 63.5], 'pumpsR': [-50.0, 50.0], 'pumpsL': [-50.0, 50.0]}
PAD_R = T.COLLAR_OD / 2 + 5


def pad_edge(x):
    return P + math.sqrt(PAD_R ** 2 - (abs(x) - P) ** 2)


def tongue(x):
    """12 mm anchor tab, captive 1/4-20 nut pocket opened from below (6 mm roof)."""
    ye = pad_edge(x)
    t = box(x - 13, ye - 8, 0, x + 13, ye + 14, TAB_T)
    t -= hexprism(NYLOC_AF, 8.4).translate((x, ye + 5, -0.01))
    t -= cyl(30, 3.4, z=-1).translate((x, ye + 5, 0))
    return t


def keepout(xs, clr=0.4):
    k = Manifold()
    for (x, y) in ((P, P), (-P, P)):
        k += cyl(T.PLATE_T + clr + 1, PAD_R + clr, z=-1).translate((x, y, 0))
        k += cyl(T.PLATE_T + 30 + clr + 1, T.COLLAR_OD / 2 + clr, z=-1).translate((x, y, 0))
    for x in xs:
        ye = pad_edge(x)
        k += box(x - 13 - clr, ye - 8, -1, x + 13 + clr, ye + 14 + clr, TAB_T + 1.0)   # r8: roof is a 27 mm bridge, 1 mm so sag cannot lift the cradle (was 0.4)
    return k


def screw_holes(xs):
    h = Manifold()
    for x in xs:
        h += cyl(80, 3.4, z=-1).translate((x, pad_edge(x) + 5, 0))
    return h


def base2():
    b = T.base_individual('075')
    for k, xs in TONGUES.items():
        for x in xs:
            b += tongue(x).rotate((0, 0, FACES[k]))
    return b


# ---------------- top shelves and flat power cells (+Y frame, brace-local z) ----------------
SH_X = CELLH_L / 2 + 3.0                  # shelf half-length (cell + guide wall)
CELL_Y0 = SHELF_Y0 + 5.0
CELL_Y1 = CELL_Y0 + CELLH_W
FLOOR_TOP = SHELF_Z0 + SHELF_FLOOR
CELL_Z0 = FLOOR_TOP + BOSS_H              # cell bottom when seated (O-rings squeezed)


def shelf():
    """Bolts to the frame's end block (2 x 1/4-20); ribs underneath carry 2 x 340 N down, 2 x 106 N lateral."""
    s = box(-SH_X, SHELF_Y0, SHELF_Z0, SH_X, CELL_Y1 + 3, FLOOR_TOP)
    # tongue over the end block
    s += box(-END_W / 2, min(BAR_END - END_L, SHELF_Y0 - 1), SHELF_Z0, END_W / 2, SHELF_Y0 + 1, FLOOR_TOP)
    # ribs under the floor, outboard beam
    for x in (-SH_X, -60, 60, SH_X - 6):
        s += box(x, SHELF_Y0, ZC + 2, x + 6, CELL_Y1 + 3, SHELF_Z0 + 0.01)
    s += box(-SH_X, CELL_Y1 - 3, ZC + 2, SH_X, CELL_Y1 + 3, SHELF_Z0 + 0.01)
    # guide walls: inboard wall + end walls
    s += box(-SH_X, SHELF_Y0, FLOOR_TOP - 0.01, SH_X, CELL_Y0, CELL_Z0 + SLEEVE_TOP)  # receiver sleeve: 5 mm inboard wall
    for sx in (-1, 1):                                                                      # recheck D: 6 mm end walls + 45 deg gussets
        s += box(min(sx * (SH_X - 3), sx * (SH_X + 3)), SHELF_Y0, SHELF_Z0, max(sx * (SH_X - 3), sx * (SH_X + 3)), CELL_Y1 + 3, CELL_Z0 + 25)
        for yg in (SHELF_Y0 + 6, SHELF_Y0 + 50):
            g = Manifold.extrude(CrossSection([[(0, 0), (8, 0), (0, CELL_Z0 + 25 - SHELF_Z0)]]), 6).rotate((90, 0, 0))
            g = g.translate((0, yg + 6, SHELF_Z0)) if sx > 0 else g.mirror((1, 0, 0)).translate((0, yg + 6, SHELF_Z0))
            s += g.translate((sx * (SH_X + 2.99), 0, 0))
    # standoff pads (cell sits 6 mm up so the floor drains under it)
    for x in (-100.0, 0.0, 100.0):
        for y in (CELL_Y0 + 8, CELL_Y1 - 26):
            s += box(x - 10, y, FLOOR_TOP - 0.01, x + 10, y + 14, CELL_Z0)
    # one-way key: the -x end wall stands tall, so a cell turned round hits it with its port bosses
    s += box(-SH_X - 3, SHELF_Y0, FLOOR_TOP - 0.01, -SH_X + 3, CELL_Y1 + 3, CELL_Z0 + SLEEVE_TOP)   # closed end of the sleeve (also the one-way key)
    for yg in (140.0, 163.0, 186.0):                                                     # recheck: tall gussets, 20 mm base outward
        s += Manifold.hull_points([(x, y, z) for y in (yg - 3, yg + 3) for (x, z) in ((-SH_X - 2.99, SHELF_Z0), (-SH_X - 23, SHELF_Z0), (-SH_X - 2.99, CELL_Z0 + 90))])
    # DTP clip on the outer face of the +x end wall: mated pair stands upright, dock lead leaves downward,
    # cell cable comes over the end wall, down round the drip hook (low point) and up into the plug
    cx0, cy0 = SH_X + 3, SHELF_Y0 + 6
    clip = box(cx0 - 0.01, cy0, 50, cx0 + DTP_D + 6, cy0 + DTP_W + 6, 87)   # raised 20 mm: receptacle end ~24 mm above the water line
    clip -= box(cx0 + 3, cy0 + 3, 49, cx0 + 3 + DTP_D, cy0 + 3 + DTP_W, 88)
    clip -= box(cx0 + 12, cy0 + 10, 49, cx0 + DTP_D + 7, cy0 + DTP_W - 4, 88)          # open face: snap the pair in from outboard
    for zt in (56, 74):                                                                  # strap slots for a ratchet strap or tie
        clip -= box(cx0 + 3, cy0 - 1, zt, cx0 + 9, cy0 + DTP_W + 7, zt + 6)
    s += clip
    hook = box(cx0 - 0.01, cy0 + DTP_W + 10, 54, cx0 + 14, cy0 + DTP_W + 18, 60) + box(cx0 + 10, cy0 + DTP_W + 10, 54, cx0 + 14, cy0 + DTP_W + 18, 68)
    s += hook
    # recheck 2 S4: tab for a 316 P-clip (1/2 in, M4) that grips the cell cable within 50 mm of the plug clip
    pc = box(cx0 - 0.01, 190, 76, cx0 + 8, 200, 82)
    pc += Manifold.hull_points([(x, y, z) for y in (190, 200) for (x, z) in ((cx0 - 0.01, 64), (cx0 - 0.01, 76.01), (cx0 + 8, 76.01))])
    pc -= cyl(30, 2.25, z=60).translate((cx0 + 4.5, 195, 0))
    pc -= hexprism(7.3, 4.0).translate((cx0 + 4.5, 195, 76 - 4.0))
    s += pc
    # water-level probe boss (wiring thread): two M3 316 screws 10 mm apart, tips 0.5 in under the shelf floor (used on the pod-side shelf)
    pb = box(-102, SHELF_Y0 + 14, FLOOR_TOP - 12.7 + 3, -84, SHELF_Y0 + 26, SHELF_Z0 + 0.01)
    for dx in (-5.0, 5.0):
        pb -= cyl(30, 1.25, z=FLOOR_TOP - 20).translate((-93 + dx, SHELF_Y0 + 20, 0))
    s += pb
    # cable-tie slots in the +-60 ribs: tie the rack leads' slack loops here, clear of the weir spill
    for x in (-60.0, 60.0):
        for yy in (SHELF_Y0 + 20, SHELF_Y0 + 45):
            s -= box(x - 1, yy, ZC + 8, x + 7, yy + 4, ZC + 16)
    # drain slots so the shelf never pools
    for x in (-90, 0, 90):
        s -= box(x - 10, CELL_Y1 - 8, SHELF_Z0 - 1, x + 10, CELL_Y1 - 3, FLOOR_TOP + 1)
    # clearance for the leg tube and its foot running out under the shelf
    s -= Manifold.cylinder(200, 15, 15, 48).rotate((-90, 0, 0)).translate((0, BAR_END - END_L - 1, ZC))
    s -= box(-15, BAR_END, ZC - 40, 15, CELL_Y1 + 10, ZC + 15)
    # bracket bolts into the end block
    for x in (-22, 22):
        s -= cyl(60, 3.4, z=0).translate((x, BAR_END - END_L / 2, 0))
    # latch pads: the latches are separate parts (recheck M1), each held by 2 x M4 316 bolts down through this pad
    for lx in LATCH_XS:
        s += box(lx - 13, CELL_Y1 + 2.99, SHELF_Z0 - 8, lx + 13, CELL_Y1 + 13, FLOOR_TOP)
        for dx in (-7, 7):
            s -= cyl(40, 2.25, z=SHELF_Z0 - 10).translate((lx + dx, CELL_Y1 + 8.5, 0))
            s -= hexprism(7.3, 5.5).translate((lx + dx, CELL_Y1 + 8.5, SHELF_Z0 - 8.01))
    # recheck C: fixed outboard lip, 0.6 mm off the cell face, takes the lateral load (gaps at the latches)
    lip = box(-SH_X, CELL_Y1 - 0.3, FLOOR_TOP - 0.01, SH_X, CELL_Y1 + 3.01, CELL_Z0 + SLEEVE_TOP)   # sleeve outboard wall   # 0.3 mm off the true cell face (c0 inset 0.6)
    for lx in LATCH_XS:
        lip -= box(lx - 13, CELL_Y1 - 1, FLOOR_TOP - 1, lx + 13, CELL_Y1 + 4, CELL_Z0 + SLEEVE_TOP + 1)   # full-height latch slots
    for xr in (-90.0, -48.0, -40.0, 40.0, 48.0, 90.0):                                    # recheck 2 S1: outboard ribs 12 deep, floor to plate (r <= 238)
        lip += box(xr - 3, CELL_Y1 + 3, SHELF_Z0, xr + 3, CELL_Y1 + 15, CELL_Z0 + SLEEVE_TOP)
    s += lip
    for px in PLATE_BOSS_XS:                                                             # top-plate screw bosses (recheck M4): M5 316 thumb screw into a captive nut
        bo = box(px - 7, CELL_Y1 + 2.99, CELL_Z0 + SLEEVE_TOP - 16, px + 7, CELL_Y1 + 14, CELL_Z0 + SLEEVE_TOP)
        bo += Manifold.hull_points([(x, y, z) for x in (px - 7, px + 7) for (y, z) in ((CELL_Y1 + 3, CELL_Z0 + SLEEVE_TOP - 16), (CELL_Y1 + 14, CELL_Z0 + SLEEVE_TOP - 16), (CELL_Y1 + 3, CELL_Z0 + SLEEVE_TOP - 28))])
        bo -= cyl(30, 2.75, z=CELL_Z0 + SLEEVE_TOP - 29).translate((px, CELL_Y1 + 8.5, 0))
        bo -= box(px - 4.1, CELL_Y1 + 8.5 - 4.1, CELL_Z0 + SLEEVE_TOP - 11.5, px + 4.1, CELL_Y1 + 15, CELL_Z0 + SLEEVE_TOP - 7.5)   # M5 nut slides in from outboard
        s += bo
    for tx in (-T.PITCH / 2, T.PITCH / 2):                                              # inboard wall top clears the upper-tube flange cones
        s -= cyl(40, T.FLANGE_R + 1.0, z=PLATE_Z0 - 317.0 - 4.5).translate((tx, T.PITCH / 2, 0))
    for lx, sd in LUGS:                                                                  # notches let the lid lugs drop in flush with the plate
        ya, yb = (CELL_Y1 - 1, CELL_Y1 + 12) if sd > 0 else (SHELF_Y0 - 1, CELL_Y0 + 1)
        s -= box(lx - 9.5, ya, CELL_Z0 + LUG_NOTCH_Z, lx + 9.5, yb, CELL_Z0 + SLEEVE_TOP + 1)
    # flush-port mount: wall + T-rail on the outboard face (the flush manifold slides down onto it, no tools)
    s += box(-FP_HALF, CELL_Y1 + 2.99, SHELF_Z0, FP_HALF, FP_Y_WALL, FP_Z1)
    s += box(-6, FP_Y_WALL - 0.01, FP_Z0, 6, FP_Y_WALL + 2, FP_Z1) + box(-12, FP_Y_WALL + 2, FP_Z0, 12, FP_Y_WALL + 6, FP_Z1)
    return s


def latch(lx):
    """Bolt-on latch (recheck M1), shelf coordinates. Printed on its side so the layers run along the post. 4 mm post,
    2.5 mm catch back-raked 10 deg so an upward pull on the cartridge draws the catch further in; finger tab on top."""
    x0, x1 = lx - 12, lx + 12
    yr = CELL_Y1 + 0.5
    top = FLOOR_TOP + LATCH_POST_H
    l = box(x0, yr, FLOOR_TOP, x1, yr + LATCH_POST_T, top)                               # post
    l += box(x0, yr, FLOOR_TOP, x1, CELL_Y1 + 13, FLOOR_TOP + 8)                         # foot on the pad
    l += Manifold.hull_points([(x, y, z) for x in (x0, x1) for (y, z) in ((yr + LATCH_POST_T, FLOOR_TOP + 8), (CELL_Y1 + 13, FLOOR_TOP + 8), (yr + LATCH_POST_T, FLOOR_TOP + 16))])
    for dx in (-7, 7):
        l -= cyl(20, 2.25, z=FLOOR_TOP - 1).translate((lx + dx, CELL_Y1 + 8.5, 0))
    zc0 = CELL_Z0 + LEDGE_Z
    yt = CELL_Y1 - 0.6 - LATCH_OVERLAP                                                   # catch tip (cell face is at CELL_Y1 - 0.6)
    drop = (yr - yt) * math.tan(math.radians(LATCH_RAKE))
    prof = poly([(yr + 0.01, zc0 - 6), (yt, zc0 - 6 - drop), (yt, zc0 - 3.5), (yr + 0.01, zc0 + 1.5)])
    l += Manifold.extrude(prof, x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))
    l += box(x0, yr, top - 6, x1, CELL_Y1 + 12, top)                                     # finger tab
    return l


FP_HALF = 30.0
FP_Y_WALL = CELL_Y1 + 9.0     # 213
FP_Z0, FP_Z1 = 62.0, 110.0    # above the foot pad (pad top <= 58 local)
FP_THREAD_Y = 222.5


def flush_manifold():
    """Fresh-water flush port: male 3/4 in garden-hose thread on top, four 1/2 in barbs out the sides
    (one line to each pump outlet tee, inline check valve in each). Slides onto the shelf's T-rail. Shelf frame coords."""
    y0, y1, z0, z1 = FP_Y_WALL + 0.4, 234.5, FP_Z0, FP_Z1 + 3
    m = box(-26, y0, z0, 26, y1, z1)
    m += cyl(3, 15, 15, z=z1 - 0.01).translate((0, FP_THREAD_Y, 0))
    m += cyl(14, 26.99 / 2 - 0.8, z=z1 + 2.99).translate((0, FP_THREAD_Y, 0))
    m += thread_rod(26.99 / 2, 25.4 / 11.5, 13, depth=1.3).translate((0, FP_THREAD_Y, z1 + 3.5))
    m -= cyl(z1 + 20 - (z0 + 8), 6.5, z=z0 + 8).translate((0, FP_THREAD_Y, 0))       # 13 mm main bore
    yb = (y0 + y1) / 2 + 2
    for sx in (-1, 1):
        for zb in (z0 + 14, z0 + 34):
            b = T.barb(13.0, 15.0, 8.0, 24).rotate((0, sx * 90, 0)).translate((sx * 25.99, yb, zb))
            m += b
            m -= Manifold.cylinder(60, 4.0, 4.0, 32).rotate((0, sx * 90, 0)).translate((0, yb, zb))
    m -= Manifold.cylinder(50, 4.0, 4.0, 32).rotate((90, 0, 0)).translate((0, FP_THREAD_Y + 1, z0 + 14)) if False else Manifold()
    m -= box(-6.4, FP_Y_WALL - 0.4, z0 - 1, 6.4, FP_Y_WALL + 2.4, FP_Z1 + 0.4)       # T-slot stem
    m -= box(-12.4, FP_Y_WALL + 1.6, z0 - 1, 12.4, FP_Y_WALL + 6.4, FP_Z1 + 0.4)      # T-slot head (closed at top: stops on the rail)
    return m


def rrect(x0, y0, x1, y1, r):
    return CrossSection.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r)).translate((x0 + r, y0 + r)).offset(r, JoinType.Round, quality=48)


def rr_prism(x0, y0, x1, y1, r, z0, z1):
    return Manifold.extrude(rrect(x0, y0, x1, y1, r), z1 - z0).translate((0, 0, z0))


def _cell_box():
    c0 = 0.6
    return -CELLH_L / 2 + c0, CELLH_L / 2 - c0, CELL_Y0 + c0, CELL_Y1 - c0


def cell_h():
    """DTP power cell shell, seated. Battery 215 x 56 x 79 in cut foam; solid floor (no sockets); lid is a 16 mm plug with two
    radial O-rings sealing on the R8 inner wall; 6 x M4 lid screws in flanges outside the seal; three M10 ports
    (potted cable exit, relief valve, test port) in the +x wall."""
    x0, x1, y0, y1 = _cell_box()
    z0, zt = CELL_Z0, CELL_Z0 + CELLH_H
    w = CELLH_WALL
    c = rr_prism(x0, y0, x1, y1, CART_R, z0, zt)                                         # cartridge: rounded vertical edges
    for lx, sd in LUGS:
        ye = y1 if sd > 0 else y0
        yo = ye + sd * FLANGE_W
        c += Manifold.hull_points([(x, y, z) for x in (lx - 8, lx + 8) for (y, z) in ((ye, zt), (yo, zt), (yo, zt - FLANGE_T), (ye, zt - FLANGE_T - FLANGE_W))])
    c -= rr_prism(x0 + w, y0 + w, x1 - w, y1 - w, CELL_R_IN, z0 + 6, zt + 1)
    for lx in LATCH_XS:
        c += box(lx - 15, y1 - w - 3, z0 + 5, lx + 15, y1 - w + 0.01, z0 + LEDGE_Z + 6)   # inner boss behind the latch pocket
        zc0, yr = z0 + LEDGE_Z, CELL_Y1 + 0.5
        tn = math.tan(math.radians(LATCH_RAKE))
        pk = poly([(y1 + 1, zc0 - 5.7 - tn * (yr - y1 - 1)), (y1 - 4.0, zc0 - 5.7 - tn * (yr - y1 + 4.0)), (y1 - 4.0, zc0 + 2), (y1 + 1, zc0 + 2)])
        c -= Manifold.extrude(pk, 26).rotate((90, 0, 90)).translate((lx - 13, 0, 0))
    c -= Manifold.cube((CELLH_L + 2, 8, 8)).rotate((45, 0, 0)).translate((x0 - 1, y1, z0 - 5.66))   # lead-in past the lip
    for lx, sd in LUGS:
        yf = (y1 if sd > 0 else y0) + sd * FLANGE_W / 2
        c -= cyl(30, 2.25, z=zt - 29).translate((lx, yf, 0))                              # M4 clearance
        c -= cyl(22, 4.6, z=zt - FLANGE_T - 22).translate((lx, yf, 0))                    # socket access for the nyloc
        c -= hexprism(7.3, 5.5).translate((lx, yf, zt - FLANGE_T - 0.01)).translate((0, 0, -5.5 + 0.01))
    cy = (y0 + y1) / 2
    for zp in PORT_ZS:
        b = Manifold.cylinder(8, 9.0, 9.0, 48).rotate((0, 90, 0)).translate((x1 - 0.01, cy, z0 + zp))   # outer boss, O-ring face
        c += Manifold.hull(b + box(x1 - 0.01, cy - 0.5, z0 + zp - 12.7, x1 + 0.5, cy + 0.5, z0 + zp))      # teardrop underside, no support
        c -= Manifold.cylinder(30, 4.25, 4.25, 32).rotate((0, 90, 0)).translate((x1 - 12, cy, z0 + zp))  # M10 tap drill
    return c


def cell_h_lid():
    """Lip plate over the flanges + 16 mm hollow plug with two radial O-ring grooves (board lives in the plug cavity)."""
    x0, x1, y0, y1 = _cell_box()
    zt = CELL_Z0 + CELLH_H
    w = CELLH_WALL + 0.25
    l = rr_prism(x0, y0, x1, y1, CART_R, zt, zt + 5)
    for lx, sd in LUGS:
        ye = y1 if sd > 0 else y0
        l += box(lx - 8, min(ye, ye + sd * FLANGE_W), zt, lx + 8, max(ye, ye + sd * FLANGE_W), zt + 5)
    plug = rr_prism(x0 + w, y0 + w, x1 - w, y1 - w, CELL_R_IN - 0.25, zt - LID_PLUG, zt + 0.01)
    plug -= rr_prism(x0 + w + 6, y0 + w + 6, x1 - w - 6, y1 - w - 6, max(CELL_R_IN - 6, 1.0), zt - LID_PLUG - 1, zt - 2)
    for zg in (zt - 5.5, zt - 11.5):                                                     # two O-ring grooves in series
        ring_out = rr_prism(x0 + w - 1, y0 + w - 1, x1 - w + 1, y1 - w + 1, CELL_R_IN, zg - GROOVE_W / 2, zg + GROOVE_W / 2)
        ring_in = rr_prism(x0 + w + GROOVE_D, y0 + w + GROOVE_D, x1 - w - GROOVE_D, y1 - w - GROOVE_D, CELL_R_IN - 0.25 - GROOVE_D, zg - 2, zg + 2)
        plug -= ring_out - ring_in
    plug -= Manifold.cube((CELLH_L, 4, 4)).rotate((45, 0, 0)).translate((-CELLH_L / 2, y0 + w, zt - LID_PLUG - 2.83)) if False else Manifold()
    l += plug
    for lx, sd in LUGS:
        l -= cyl(10, 2.25, z=zt - 1).translate((lx, (y1 if sd > 0 else y0) + sd * FLANGE_W / 2, 0))
    return l


# ---------------- pump cradles and pod cradle (+Y frame, floor) ----------------
def pump_cradle(xc):
    c = cyl(54, PUMP_R + 2.4).translate((xc, PUMP_CX, 0)) - cyl(56, PUMP_R, z=TAB_T + 1).translate((xc, PUMP_CX, 0))
    c -= box(xc - 18, PUMP_CX - 60, 24, xc + 18, PUMP_CX, 56)
    for a in range(0, 360, 60):
        c -= cyl(10, 5, z=-1).translate((xc + 25 * math.cos(math.radians(a)), PUMP_CX + 25 * math.sin(math.radians(a)), 0))
    c -= cyl(10, 6, z=-1).translate((xc, PUMP_CX, 0))
    for sx in (-1, 1):   # strap slots for a 25 mm strap round the pump
        c -= box(xc + sx * (PUMP_R + 2.4) - 6, PUMP_CX - 3, 20, xc + sx * (PUMP_R + 2.4) + 6, PUMP_CX + 3, 48)
    ye = pad_edge(xc)
    c += box(xc - 17, ye - 9, 0, xc + 17, PUMP_CX - PUMP_R + 1, TAB_T + 8)
    c -= keepout([xc])
    c -= screw_holes([xc])
    # r4: neighbouring cradles (x = -50 / +50, r 52.4) overlapped 4.8 mm at x = 0 and could not both sit down. Trim at the midline.
    c = c ^ (box(0.4, -1000, -10, 1000, 1000, 200) if xc > 0 else box(-1000, -1000, -10, -0.4, 1000, 200))
    return c


def pod_cradle():
    y0, y1 = POD_Y0, POD_Y0 + POD_D
    c = box(-POD_W / 2 - 4, y0 - 4, 0, POD_W / 2 + 4, y1 + 4, POD_Z0)
    for x in TONGUES['pod']:
        ye = pad_edge(x)
        c += box(x - 17, ye - 9, 0, x + 17, y0, TAB_T + 8)
    c += box(-POD_W / 2 - 4, y0 - 4, 5.9, POD_W / 2 + 4, y0, 150)
    for sx in (-1, 1):
        c += box(sx * POD_W / 2 + (0 if sx > 0 else -4), y0 - 4, 5.9, sx * POD_W / 2 + (4 if sx > 0 else 0), y1 + 4, 40)
    c += box(-POD_W / 2 - 4, y1, 5.9, POD_W / 2 + 4, y1 + 4, 20)
    for z in (50, 115):
        for sx in (-1, 1):
            c -= box(sx * (POD_W / 2 + 2) - 4, y0 - 5, z, sx * (POD_W / 2 + 2) + 4, y0 + 1, z + 27)
    for x in (-50, 0, 50):           # floor drains: nothing holds water
        for y in (y0 + 20, y1 - 20):
            c -= cyl(POD_Z0 + 2, 5, z=-1).translate((x, y, 0))
    c -= keepout(TONGUES['pod'])
    c -= screw_holes(TONGUES['pod'])
    for (x, y) in T.tube_xy():                                                         # clear the riser and tube collars at any rack height
        c -= cyl(400, T.COLLAR_OD / 2 + 1.0, z=0).translate((x, y, 0))
    return c


# ---------------- overflow kit ----------------
def thread_rod(r_major, pitch, length, depth=1.6, seg=96):
    """Single-start round-profile thread by twisted extrusion of an off-centre circle."""
    cs = CrossSection.circle(r_major - depth / 2, seg).translate((depth / 2, 0))
    return Manifold.extrude(cs, length, int(length / pitch * 24), 360.0 * length / pitch)


def drain_insert_core(sleeve_od):
    """Universal floor-drain insert: a rubber sleeve (bought) on this core is squeezed by the wing nut and
    bulges to seal the drain; the 19 mm bore keeps it draining. sleeve_od picks the drain range."""
    c = cyl(4, sleeve_od / 2) + cyl(30, 12.0, z=3.99)                       # bottom flange + sleeve seat
    c += thread_rod(14.0, 3.0, 30).translate((0, 0, 33.9))                  # M28-ish x 3 thread
    c += cyl(4, 16, z=63.9)
    c += ring(28, 13.6, 9.5, z=67.9)                                        # 1 in hose spigot
    for i in range(3):
        c += revolve([(13.4, 72 + i * 8), (15.2, 72 + i * 8), (13.4, 78 + i * 8)])
    c -= cyl(200, 9.5, z=-1)
    return c


def drain_washer(sleeve_od):
    return ring(4, sleeve_od / 2, 12.4)


def drain_wingnut():
    n = cyl(12, 22) + box(-40, -5, 0, 40, 5, 12)
    n -= thread_rod(14.0, 3.0, 20).translate((0, 0, -4)).rotate((0, 0, 0)) if False else Manifold()
    n -= Manifold.extrude(CrossSection.circle(14.0 - 0.8 + 0.4, 96).translate((0.8, 0)), 14, 14 * 8, 360.0 * 14 / 3.0).translate((0, 0, -1))
    n -= cyl(14, 12.7, z=-1)   # r8: 12.9 grazed the thread cut (min r 12.8) and left a non-manifold seam; 12.7 sits wholly inside the cut
    return n


OVF_PVC_OD = 42.2          # 1-1/4 in sch 40 PVC overflow pipe, cut to the rack's mark
CROWN_H, CROWN_SOCK = 28.0, 20.0


def overflow_crown():
    """Slotted strainer crown on top of the PVC overflow pipe: its rim is the water level. Fits inside the hub (r 23.5)."""
    # r8: socket was +0.25 radial: after ASA shrink that is ~0.1 on a pipe with +-0.13 OD tolerance. Now +0.45 with four
    # crush ribs (tips 0.05 outside the nominal pipe) so it pushes on snug and cannot float off, plus a lead-in.
    c = cyl(CROWN_H, 23.5) - cyl(CROWN_SOCK + 0.01, OVF_PVC_OD / 2 + 0.45, z=-0.01)
    rt, rw = OVF_PVC_OD / 2 + 0.05, OVF_PVC_OD / 2 + 0.5
    for a in (0, 90, 180, 270):
        pts = [(rw, y, z) for y in (-0.9, 0.9) for z in (1.0, CROWN_SOCK)] + [(rt, 0, 1.0 + rw - rt), (rt, 0, CROWN_SOCK)]
        c += Manifold.hull_points(pts).rotate((0, 0, a + 30))
    c -= revolve([(OVF_PVC_OD / 2 + 0.44, 0.8), (OVF_PVC_OD / 2 + 1.25, -0.01), (OVF_PVC_OD / 2 + 0.44, -0.01)])
    c -= cyl(CROWN_H, OVF_PVC_OD / 2 - 3, z=CROWN_SOCK - 0.5)
    for k in range(6):                                                                    # spill slots, 4 mm wide
        c -= box(-2, 0, CROWN_SOCK + 1.5, 2, 30, CROWN_H + 1).rotate((0, 0, 60 * k))
    c += (box(-OVF_PVC_OD / 2, -1.2, CROWN_H - 3, OVF_PVC_OD / 2, 1.2, CROWN_H) + box(-1.2, -OVF_PVC_OD / 2, CROWN_H - 3, 1.2, OVF_PVC_OD / 2, CROWN_H)) ^ cyl(CROWN_H, 22.0)
    for zz in (4.0, 10.0, 16.0):                                                          # depth marks
        c -= (cyl(1.0, 24.0, z=zz) - cyl(1.2, 23.0, z=zz - 0.1))
    return c


def centre_adapter():
    """Drops into the base centre hole: 1 in hose in from the side (above the base hub), 1-1/2 in PVC
    standpipe on top sets the water level."""
    a = cyl(50, T.CENTER_R - 0.5) + cyl(30, 28.5, z=45)
    a -= cyl(31, OVF_PVC_OD / 2 + 0.3, z=45.01)                            # 1-1/4 in PVC socket (fits inside the hub)
    a -= cyl(43, 18, z=3)                                                 # chamber
    sp = Manifold.cylinder(31.5, 13.6, 13.6, 64)
    for i in range(3):
        sp += revolve([(13.4, 10 + i * 8), (15.2, 10 + i * 8), (13.4, 16 + i * 8)])
    sp = sp.rotate((0, 90, 0)).translate((T.CENTER_R - 4, 0, 36))
    a += sp
    a -= Manifold.cylinder(80, 9.5, 9.5, 48).rotate((0, 90, 0)).translate((0, 0, 36))
    return a


if __name__ == '__main__':
    print('S_OPEN %.1f S_DC %.1f S_LOCK %.1f stroke %.1f' % (S_OPEN, S_DC, S_LOCK, S_DC - S_OPEN))
    print('engagement at lock', BAR_END - (S_LOCK + LEG_IN_OFF))
    for L in LEG_LENGTHS: print(L, [round(v, 1) for v in reach(L)])
    for f in (brace_frame, hub, link, carrier, leg_plug_inner, leg_plug_outer, base2, shelf, cell_h, cell_h_lid, flush_manifold, lambda: leg_rod_printed(120)):
        m = f(); print(f.__name__, m.status(), round(m.volume() / 1000, 1), [round(v) for v in m.bounding_box()])


# ---------------- top plate (person 2026-12-14: hide the ugly stuff; tubes and cartridges end flush with it) ----------------
PLATE_TOP = 490.0          # absolute; = upper-tube rim = cartridge lid top
PLATE_T, PLATE_R = 5.0, 238.0
PLATE_Z0 = PLATE_TOP - PLATE_T
FP_HOLE_R = 22.0


def _cart_outline(grow):
    """Cartridge lid outline (rounded box + lug pads) on one shelf, shelf coordinates, grown by `grow`."""
    x0, x1, y0, y1 = _cell_box()
    cs = rrect(x0 - grow, y0 - grow, x1 + grow, y1 + grow, CART_R + grow)
    for lx, sd in LUGS:
        ye = y1 if sd > 0 else y0
        cs += CrossSection.square((16 + 2 * grow, FLANGE_W + 2 * grow)).translate((lx - 8 - grow, (ye if sd > 0 else ye - FLANGE_W) - grow))
    for lx in LATCH_XS:                                                                  # finger access to the latch tabs
        cs += CrossSection.square((26, 14)).translate((lx - 13, CELL_Y1 - 1))
    return cs


def _hatch_rect(grow, west=None, rim=0.0):
    """Hatch over the DTP clip, from the cartridge outline edge (so the port bosses lift out through it) to the plate rim."""
    x0, x1, y0, y1 = _cell_box()
    cx0, cy0 = SH_X + 3, SHELF_Y0 + 6
    wg = grow if west is None else west
    r = CrossSection.square((cx0 + DTP_D + 8 + grow - (x1 + 0.5 - wg), DTP_W + 22 + 2 * grow)).translate((x1 + 0.5 - wg, cy0 - 4 - grow))
    return r ^ CrossSection.circle(PLATE_R - rim, 192)


def _rot_cs(cs, ang):
    return cs.rotate(ang)


def plate_outline():
    cs = CrossSection.circle(PLATE_R, 192)
    for k in ('pod', 'cells'):
        cs -= _rot_cs(_cart_outline(0.5), FACES[k])
    cs -= CrossSection.circle(FP_HOLE_R, 64).translate((0, FP_THREAD_Y)).rotate(FACES['pod'])
    cs -= CrossSection.circle(HEAD_R + 1.0, 96)                                          # lever socket (hub head) in the centre
    return cs


POST_XS = (-145.0, 145.0)    # plate posts on the +-X frame end blocks (recheck M4)
POST_R = 12.0
LAP_W, LAP_T = 8.0, 2.5      # lap joints between quarters
VENT_W, VENT_L = 7.0, 20.0   # vent slots (recheck M4: >= 15 % open)
RIB_XS = (-180.0, -120.0, -60.0, 60.0, 120.0, 180.0)   # recheck 2 M4: step ribs 5 wide x 20 deep, <= 60 mm pitch (the lapped seams at 0 count)
RIB_YS = (-115.0, -60.0, 60.0, 115.0)
RIB_W, RIB_D = 5.0, 20.0
HATCH_SCREW = (140.0, 123.0)  # recheck 2 M3: one captive M5 316 thumb screw per hatch (shelf coordinates)


def _shelf_pt(x, y, face):
    a = math.radians(FACES[face])
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))


def plate_screw_points():
    """(x, y) of every plate thumb screw, absolute: one sleeve boss and one shared post per quarter."""
    pts = [(px, 0.0) for px in POST_XS]
    for k in ('pod', 'cells'):
        for bx in PLATE_BOSS_XS:
            pts.append(_shelf_pt(bx, CELL_Y1 + 8.5, k))
    return pts


def _keepouts():
    """Plate areas where vent slots may not go (absolute)."""
    ko = CrossSection.circle(HEAD_R + 6, 64) + (CrossSection.circle(PLATE_R + 1, 192) - CrossSection.circle(PLATE_R - 7, 192))
    for (x, y) in T.tube_xy():
        ko += CrossSection.circle(T.FLANGE_R + 4.5, 96).translate((x, y))
    for k in ('pod', 'cells'):
        ko += _rot_cs(_cart_outline(6.0), FACES[k]) + _rot_cs(_hatch_rect(9.0, rim=-20), FACES[k])
        ko += _rot_cs(CrossSection.square((2 * SH_X + 12, CELL_Y1 + 20 - SHELF_Y0 + 6)).translate((-SH_X - 6, SHELF_Y0 - 6)), FACES[k])   # over the sleeves
    ko += CrossSection.circle(FP_HOLE_R + 8, 64).translate((0, FP_THREAD_Y)).rotate(FACES['pod'])
    for (x, y) in plate_screw_points():
        ko += CrossSection.circle(13, 48).translate((x, y))
    ko += CrossSection.square((2 * PLATE_R + 2, 2 * LAP_W + 6)).translate((-PLATE_R - 1, -LAP_W - 3))        # seams + laps
    ko += CrossSection.square((2 * LAP_W + 6, 2 * PLATE_R + 2)).translate((-LAP_W - 3, -PLATE_R - 1))
    for c in RIB_XS:                                                                       # step ribs (5 mm) + 2 mm each side, only in the open band
        ko += CrossSection.square((8, 256)).translate((c - 4.0, -128))
    for c in RIB_YS:
        ko += CrossSection.square((2 * PLATE_R, 8)).translate((-PLATE_R, c - 4.0))
    for k in ('pod', 'cells'):
        ko += CrossSection.circle(13, 48).translate(_shelf_pt(*HATCH_SCREW, k))
        ko += _rot_cs(CrossSection.square((22, 22)).translate((HATCH_SCREW[0] - 11, HATCH_SCREW[1] - 11)), FACES[k])
    return ko


def vent_slots():
    """Grid of 6 x 40 mm rounded slots wherever the plate is plain (absolute). Returns (CrossSection, open fraction)."""
    ko = _keepouts()
    solid = plate_outline()
    slot0 = rrect(-VENT_L / 2, -VENT_W / 2, VENT_L / 2, VENT_W / 2, VENT_W / 2 - 0.01)
    out = CrossSection()
    xs = []                                                                              # recheck 2: slots packed into each 60 mm rib bay
    for c in range(-240, 240, 60):
        a = c + 4.5 if c != 0 else LAP_W + 3.5
        b = c + 55.5 if c + 60 != 0 else -LAP_W - 3.5
        n = int((b - a + 3.5) // (VENT_L + 3.5))
        x0 = (a + b) / 2 - (n * (VENT_L + 3.5) - 3.5) / 2 + VENT_L / 2
        xs += [x0 + i * (VENT_L + 3.5) for i in range(n)]
    for x in xs:
        for j in range(-30, 31):
            y = j * (VENT_W + 2.5)
            sl = slot0.translate((x, y))
            if (sl - solid).area() > 0.01 or (sl ^ ko).area() > 0.01:
                continue
            out += sl
    return out, out.area() / solid.area()


_VENTS = None


def plate_quarter(qx, qy):
    """One of four top-plate quarters (absolute coordinates). The upper tubes' 45 deg flanges seat it, and (recheck M4)
    two M5 316 thumb screws hold it to the frame: one into a sleeve boss, one into a post on the frame end block
    (shared with the neighbouring quarter). Lap joints tie it to its neighbours; vent slots let surges through.
    Tabs under it hold the top of each sleeve's inboard wall. Print upside down."""
    global _VENTS
    if _VENTS is None:
        _VENTS = vent_slots()
    q = CrossSection.square((PLATE_R + 5, PLATE_R + 5)).translate((0.25 if qx > 0 else -PLATE_R - 5.25, 0.25 if qy > 0 else -PLATE_R - 5.25))
    qband_x = CrossSection.square((PLATE_R + 5, 2 * PLATE_R + 10)).translate((0.25 if qx > 0 else -PLATE_R - 5.25, -PLATE_R - 5))
    qband_y = CrossSection.square((2 * PLATE_R + 10, PLATE_R + 5)).translate((-PLATE_R - 5, 0.25 if qy > 0 else -PLATE_R - 5.25))
    out_cs = plate_outline()
    cs = out_cs ^ q
    m = Manifold.extrude(cs, PLATE_T).translate((0, 0, PLATE_Z0))
    # laps: the +x quarter laps under the -x one along x = 0; the +y quarter laps under the -y one along y = 0
    if qx > 0:
        lap = out_cs ^ CrossSection.square((LAP_W + 0.25, 2 * PLATE_R + 10)).translate((-LAP_W, -PLATE_R - 5)) ^ qband_y
        m += Manifold.extrude(lap, LAP_T).translate((0, 0, PLATE_Z0))
    rebates = []
    if qx < 0:
        rebates.append(box(-LAP_W - 0.4, -PLATE_R - 5, PLATE_Z0 - 12, -0.24, PLATE_R + 5, PLATE_Z0 + LAP_T + 0.2))
    if qy > 0:
        lap = out_cs ^ CrossSection.square((2 * PLATE_R + 10, LAP_W + 0.25)).translate((-PLATE_R - 5, -LAP_W)) ^ qband_x
        m += Manifold.extrude(lap, LAP_T).translate((0, 0, PLATE_Z0))
    else:
        rebates.append(box(-PLATE_R - 5, -LAP_W - 0.4, PLATE_Z0 - 12, PLATE_R + 5, -0.24, PLATE_Z0 + LAP_T + 0.2))
    # stiffening ribs and skirt, kept to the open band |y| < 126 so they clear the cartridge sleeves
    band = CrossSection.square((2 * PLATE_R, 252)).translate((-PLATE_R, -126))
    sk = (CrossSection.circle(PLATE_R, 192) - CrossSection.circle(PLATE_R - 3, 192)) ^ cs ^ band
    m += Manifold.extrude(sk, 10).translate((0, 0, PLATE_Z0 - 10 + 0.01))
    # recheck 2 M4: step ribs 5 x 20 at <= 60 mm pitch, clear of the tubes, the lever head and the posts
    clr = CrossSection.circle(HEAD_R + 4, 96)
    for (x, y) in T.tube_xy():
        clr += CrossSection.circle(T.BODY_OD / 2 + 4, 96).translate((x, y))
    for px in POST_XS:
        clr += CrossSection.circle(POST_R + 2, 48).translate((px, 0))
    ribs = CrossSection()
    for c in RIB_XS:
        ribs += CrossSection.square((RIB_W, 2 * PLATE_R)).translate((c - RIB_W / 2, -PLATE_R))
    for c in RIB_YS:
        ribs += CrossSection.square((2 * PLATE_R, RIB_W)).translate((-PLATE_R, c - RIB_W / 2))
    ribs = (ribs ^ cs ^ band ^ CrossSection.circle(PLATE_R - 2, 192)) - clr
    m += Manifold.extrude(ribs, RIB_D).translate((0, 0, PLATE_Z0 - RIB_D + 0.01))
    # robustness: every rib bay needs a hole at its high point (the plate) so it cannot trap air or water
    lines_x = sorted(set(RIB_XS) | {0.0, -PLATE_R, PLATE_R})
    lines_y = sorted(set(RIB_YS) | {0.0, -126.0, 126.0})
    ko = _keepouts()
    for xa, xb in zip(lines_x, lines_x[1:]):
        for ya, yb in zip(lines_y, lines_y[1:]):
            bay = CrossSection.square((xb - xa - 6, yb - ya - 6)).translate((xa + 3, ya + 3)) ^ cs ^ band
            if bay.area() < 50 or (bay ^ _VENTS[0]).area() > 1:
                continue
            ok = bay - ko.offset(-1.0, JoinType.Round) if False else bay
            for (cx, cy) in [((xa + xb) / 2, (ya + yb) / 2), (xa + 8, ya + 8), (xb - 8, yb - 8), (xa + 8, yb - 8), (xb - 8, ya + 8)]:
                h = CrossSection.circle(3.0, 32).translate((cx, cy))
                if (h - bay).area() < 0.01 and (h ^ CrossSection.circle(T.FLANGE_R + 3, 64).translate((0, 0))).area() == 0 and \
                        all((h ^ CrossSection.circle(T.FLANGE_R + 3, 64).translate((tx, ty))).area() == 0 for (tx, ty) in T.tube_xy()) and \
                        all((h ^ CrossSection.circle(9, 32).translate(pt)).area() == 0 for pt in plate_screw_points()):
                    m -= cyl(30, 3.0, z=PLATE_Z0 - 15).translate((cx, cy, 0))
                    break
    # recheck 2 M3: nut boss under the plate for each hatch's thumb screw (press-in 316 M5 nyloc, epoxied)
    for k in ('pod', 'cells'):
        hx, hy = _shelf_pt(*HATCH_SCREW, k)
        if (hx > 0) == (qx > 0) and (hy > 0) == (qy > 0):
            bo = _rot_cs(CrossSection.square((14, 14)).translate((HATCH_SCREW[0] - 7, HATCH_SCREW[1] - 7)), FACES[k])
            m += Manifold.extrude(bo, 10).translate((0, 0, PLATE_Z0 - 10 + 0.01))
            m -= hexprism(8.1, 5.0).translate((hx, hy, PLATE_Z0 - 10.01))
    # tabs that hold the top of each sleeve's inboard wall (recheck: tie its top)
    for k in ('pod', 'cells'):
        for (xa, xb) in ((106.0, 116.0), (-116.0, -106.0), (1.0, 12.0), (-12.0, -1.0)):
            tab = _rot_cs(CrossSection.square((xb - xa, 3.0)).translate((xa, SHELF_Y0 - 3.4)), FACES[k]) ^ cs
            m += Manifold.extrude(tab, 10).translate((0, 0, PLATE_Z0 - 10 + 0.01))
    for rb_ in rebates:
        m -= rb_
    # vents
    m -= Manifold.extrude(_VENTS[0], 40).translate((0, 0, PLATE_Z0 - 20))
    # DTP hatch openings (ledge: 2 mm lip at the top), both cartridge faces; tether holes
    for k in ('pod', 'cells'):
        m -= Manifold.extrude(_rot_cs(_hatch_rect(0, rim=5.0), FACES[k]), PLATE_T + 2).translate((0, 0, PLATE_Z0 - 1))
        m -= Manifold.extrude(_rot_cs(_hatch_rect(3, west=0.0, rim=2.0), FACES[k]), 3).translate((0, 0, PLATE_TOP - 2))
        tx, ty = _shelf_pt(125.0, 196.0, k)
        m -= cyl(30, 1.6, z=PLATE_Z0 - 15).translate((tx, ty, 0))
        m -= Manifold.extrude(_rot_cs(_hatch_ear(0.3), FACES[k]), 3).translate((0, 0, PLATE_TOP - 2))
        hx, hy = _shelf_pt(*HATCH_SCREW, k)
        m -= cyl(30, 2.75, z=PLATE_Z0 - 15).translate((hx, hy, 0))
    # thumb-screw holes
    for (x, y) in plate_screw_points():
        m -= cyl(30, 2.75, z=PLATE_Z0 - 15).translate((x, y, 0))
    for ang, ln in ((TH_LOCK + 45, 30.0), (TH_OPEN + 45, 18.0)):                   # LOCK (long) / OPEN (short) marks by the socket
        m -= box(HEAD_R + 3, -1.0, PLATE_TOP - 1.2, HEAD_R + 3 + ln, 1.0, PLATE_TOP + 1).rotate((0, 0, ang))
    for (x, y) in T.tube_xy():
        # cone seat for the tube flange (+0.3 mm), through-hole passes the upper tube's shoulder ring
        d = T.FLANGE_R - T.BODY_OD / 2
        z_cone0 = PLATE_TOP - 2 - d
        seat = revolve([(0, PLATE_Z0 - 12), (T.BODY_OD / 2 + 3.6, PLATE_Z0 - 12), (T.BODY_OD / 2 + 3.6, PLATE_Z0 - 0.01),
                        (T.BODY_OD / 2 + 0.3 + (PLATE_Z0 - z_cone0), PLATE_Z0 - 0.01) if PLATE_Z0 > z_cone0 else (T.BODY_OD / 2 + 3.6, PLATE_Z0),
                        (T.FLANGE_R + 0.3, PLATE_TOP - 2), (T.FLANGE_R + 0.3, PLATE_TOP + 1), (0, PLATE_TOP + 1)])
        m -= seat.translate((x, y, 0))
        for k in range(4):                                                               # drain holes round each tube
            a = math.atan2(y, x) + math.radians(45 + 90 * k)
            m -= cyl(30, 3.0, z=PLATE_Z0 - 15).translate((x + (T.FLANGE_R + 7) * math.cos(a), y + (T.FLANGE_R + 7) * math.sin(a), 0))
    return m


def plate_post():
    """Column on a +-X frame end block (frame-local z, at x = +145): top carries the plate and a captive M5 nut.
    Foot bolts down with 2 x 1/4-20 316 through the end block."""
    z0, z1 = BAR_H, PLATE_Z0 - 317.0
    p = cyl(z1 - z0, POST_R, z=z0) + box(-13, -24, z0, 13, 24, z0 + 8)
    p += revolve([(POST_R - 0.01, z0 + 8), (POST_R + 8, z0 + 8), (POST_R - 0.01, z0 + 20)])
    p -= cyl(20, 2.75, z=z1 - 18)
    p -= box(-4.1, -4.1, z1 - 11.5, 4.1, POST_R + 1, z1 - 7.5)                          # M5 nut slot
    for y in (-17.0, 17.0):
        p -= cyl(20, 3.4, z=z0 - 1).translate((0, y, 0))
    return p.translate((145.0, 0, 0))


def _hatch_ear(grow):
    """Ear on the hatch's inboard edge that carries its thumb screw (shelf coordinates)."""
    hx, hy = HATCH_SCREW
    return rrect(hx - 8 - grow, hy - 7 - grow, hx + 8 + grow, 131.5, 3.0) + rrect(hx - 8 - grow, hy - 7 - grow, hx + 8 + grow, hy + 7 + grow, 7.0 + grow)


def dtp_hatch():
    """Lift-out hatch over a cartridge's DTP plug (shelf coordinates are rotated in by the assembly). Finger notch.
    Recheck 2 M3: held by one captive M5 316 thumb screw through an ear (>> 110 N); the snap fingers only locate it."""
    h = Manifold.extrude(_hatch_rect(-0.3, rim=5.3), PLATE_T - 2 + 0.01).translate((0, 0, PLATE_Z0))
    h += Manifold.extrude(_hatch_rect(2.7, west=-0.3, rim=2.3), 2).translate((0, 0, PLATE_TOP - 2))
    b = _hatch_rect(-0.3, rim=5.3).bounds()
    h -= box(b[0] + 3, b[3] - 0.5 - 12, PLATE_TOP - 2.5, b[0] + 18, b[3] + 3.5, PLATE_TOP + 1)
    # recheck M3: two snap fingers hook under the plate; a 316 lanyard through the hole tethers it to the plate
    for ye, sg in ((b[1], -1), (b[3], 1)):
        f = box(124, ye - sg * 1.6 if sg > 0 else ye, PLATE_Z0 - 3.2, 136, ye if sg > 0 else ye + 1.6, PLATE_Z0 + 0.01)
        hook = Manifold.hull_points([(x, ye + sg * yy, z) for x in (124, 136) for (yy, z) in ((0.0, PLATE_Z0 - 3.2), (0.8, PLATE_Z0 - 2.4), (0.8, PLATE_Z0 - 0.15), (0.0, PLATE_Z0 - 0.15))])
        h += f + hook
    h -= cyl(10, 1.6, z=PLATE_Z0 - 1).translate((b[0] + 10, b[1] + 8, 0))
    h += Manifold.extrude(_hatch_ear(0.0), 2).translate((0, 0, PLATE_TOP - 2))
    h -= cyl(10, 2.75, z=PLATE_TOP - 5).translate((HATCH_SCREW[0], HATCH_SCREW[1], 0))
    return h
