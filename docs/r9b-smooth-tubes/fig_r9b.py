import os, sys, math; os.environ['TT_TIER']='pro'
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
import push_r9 as P, push_r9b as B, tubes3 as T
OUT = sys.argv[1]
sec = lambda m: [np.array(p) for p in m.rotate((-90, 0, 0)).slice(0.0).to_polygons()]
off = T.PITCH / 2
def draw(a, items):
    for m, col in items:
        for p in sec(m): a.fill(p[:, 0], p[:, 1], color=col, lw=0)
base = P.base_r9().translate((-off, -off, 0))
foot = B.foot().translate((0, 0, P.ZT)); ins = lambda s: B.insert(s).translate((0, 0, P.ZT)); dif = B.diffuser().translate((0, 0, P.ZT + B.DIFF_SEAT_Z + 0.5))
C = dict(base='#2f6f8f', foot='#1f5fbf', pvc='#d9dde3', sil='#e8743b', dif='#7a3fb0', head='#1f5fbf')
fig, ax = plt.subplots(1, 3, figsize=(18, 9.5), gridspec_kw={'width_ratios': [1.1, 1, 1.3]})
a = ax[0]
draw(a, [(base, C['base']), (foot, C['foot']), (B.lower_pipe(), C['pvc']), (B.upper_pipe(), C['pvc']), (B.head(), C['head']), (ins('L'), C['sil']), (dif, C['dif']),
         (B.rim_ring().translate((0, 0, 488)), C['foot'])])
a.add_patch(Rectangle((-112, 317), 224, 6, color='#f2a541')); a.text(66, 326, 'brace frame (unchanged)', fontsize=8)
a.add_patch(Rectangle((-130, 477.3), 260, 12.7, color='#bbbbbb', alpha=.7)); a.text(-128, 494, 'StarBoard plate (unchanged)', fontsize=8)
for t, xy, xyt in (('smooth 4 in PVC (upper)\n10 x 3/4 in outlets UNDER water', (53, 420), (62, 440)), ('head: upper pipe pushes in\n(no glue), frame sits on it', (60, 300), (66, 270)),
                   ('smooth 4 in PVC (lower)', (53, 230), (62, 230)), ('silicone nose insert\n(swap S / M / L)', (40, 140), (62, 165)),
                   ('diffuser disc', (25, 62), (62, 95)), ('push-fit O-ring + click', (37, 42), (62, 55)), ('base (r9)', (60, 15), (70, -20))):
    a.annotate(t, xy, xyt, fontsize=8, arrowprops=dict(arrowstyle='->'))
a.axhline(B.Z_WELL, color='#1b78d0', ls='--', lw=1.2); a.text(-128, B.Z_WELL + 4, f'well water {B.Z_WELL:.0f} mm: outlets 14 mm UNDER (no splash, no bubbles)', fontsize=8, color='#1b78d0')
a.set_aspect('equal'); a.set_xlim(-130, 150); a.set_ylim(-30, 505); a.set_title('One tube cut in half (mm). Orange = silicone, grey = PVC'); a.grid(alpha=.2)
a = ax[1]
draw(a, [(base, C['base']), (foot, C['foot']), (B.lower_pipe(), C['pvc']), (ins('M'), C['sil']), (dif, C['dif'])])
cs = P.OR_CS * (1 - 0.5 * (P.GROOVE_D / P.OR_ID - 1)); zc = P.ZT + P.GROOVE_Z + P.GROOVE_W - cs / 2 - 0.1
for sx in (-1, 1): a.add_patch(Ellipse((sx * (P.GROOVE_D / 2 + (P.SOCK_BORE - P.GROOVE_D) / 4), zc), (P.SOCK_BORE - P.GROOVE_D) / 2, cs * 1.12, color='k'))
a.text(-55, 205, 'Fish nose sits in the soft cone, centred over the\nopening. Water: pump jet -> diffuser holes -> 10 mm\nplenum -> up through the nose opening over the gills.\nZero-bubble: O-ring pocket vented, diffuser and insert\nundersides slope UP to the holes (no trapped air)', fontsize=8)
a.set_aspect('equal'); a.set_xlim(-62, 62); a.set_ylim(0, 225); a.set_title('Bottom 3.5 in close-up (medium insert)'); a.grid(alpha=.2)
a = ax[2]
for i, s in enumerate('LMS'):
    dx = (i - 1) * 115
    for p in sec(B.insert(s)): a.fill(p[:, 0] + dx, p[:, 1], color=C['sil'], lw=0)
    a.text(dx - 40, 30, f'{s}: nose opening {B.OPENINGS[s]:.0f} mm\n{B.insert(s).volume()/1000*1.18:.0f} g silicone', fontsize=9)
for p in sec(B.diffuser()): a.fill(p[:, 0], p[:, 1] - 10, color=C['dif'], lw=0)
a.text(-45, -25, 'diffuser disc: 30 x 5 mm holes, solid centre', fontsize=9)
a.set_aspect('equal'); a.set_xlim(-180, 180); a.set_ylim(-35, 160); a.set_title('Swappable silicone nose inserts (drop in from the top)'); a.grid(alpha=.2)
fig.suptitle('Bonita Bullets Pro v1 r9b: round smooth tubes, fish held still, soft nose cone, gentle diffused flow (DRAFT)', fontsize=13)
plt.tight_layout(); plt.savefig(OUT, dpi=110)
