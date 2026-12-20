import os, math, sys; os.environ['TT_TIER']='pro'
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Rectangle
import push_r9 as P, tubes3 as T, rack3 as R
from manifold3d import Manifold
OUT=sys.argv[1]
def section(m, y=0.0):
    """x-z section polygons of a manifold at y (slice of the rotated part)."""
    cs = m.rotate((-90,0,0)).slice(0.0)
    return cs.to_polygons()
fig, ax = plt.subplots(1, 3, figsize=(18, 9), gridspec_kw={'width_ratios':[1.1,1,1.5]})
# 1: full tube stack section
a=ax[0]
base=P.base_r9(); nose=P.nose_tube().translate((0,0,P.ZT)); up=P.upper_tube().translate((0,0,298))
off=T.PITCH/2
for m,col in ((base.translate((-off,-off,0)),'#2f6f8f'),(nose,'#1f5fbf'),(up,'#8fb3d9')):
    for poly in section(m):
        p=np.array(poly); a.fill(p[:,0],p[:,1],color=col,alpha=0.9,lw=0)
a.add_patch(Rectangle((-110,317),220,6,color='#f2a541')); a.text(70,325,'brace frame (r8, unchanged)',fontsize=8)
a.add_patch(Rectangle((-130,477),260,12.7,color='#bbbbbb')); a.text(-128,495,'StarBoard plate (unchanged)',fontsize=8)
a.annotate('fish-shaped cone\n(56 mm -> 100.6 mm\nover 130 mm)',(30,110),(62,150),fontsize=8,arrowprops=dict(arrowstyle='->'))
a.annotate('push-fit: 1 O-ring\n+ click ridge',(36,42),(62,60),fontsize=8,arrowprops=dict(arrowstyle='->'))
a.annotate('push-in + 6 crush ribs',(54,300),(60,270),fontsize=8,arrowprops=dict(arrowstyle='->'))
a.annotate('3/4 in barb from pump',(60,18),(40,-25),fontsize=8,arrowprops=dict(arrowstyle='->'))
a.set_aspect('equal'); a.set_xlim(-130,140); a.set_ylim(-35,505); a.set_title('One tube, cut in half (mm)'); a.grid(alpha=.2)
# 2: joint close-up
a=ax[1]
for m,col in ((base.translate((-off,-off,0)),'#2f6f8f'),(nose,'#1f5fbf')):
    for poly in section(m):
        p=np.array(poly); a.fill(p[:,0],p[:,1],color=col,alpha=0.9,lw=0)
cs=P.OR_CS*(1-0.5*(P.GROOVE_D/P.OR_ID-1)); zc=P.ZT+P.GROOVE_Z+P.GROOVE_W-cs/2-0.1
for sx in (-1,1):
    a.add_patch(Ellipse((sx*(P.GROOVE_D/2+(P.SOCK_BORE-P.GROOVE_D)/4),zc),(P.SOCK_BORE-P.GROOVE_D)/2,cs*1.12,color='#111111'))
a.text(-30,94,'AS568-333 EPDM O-ring (black)\nsqueeze 14-18 %, ridge 0.30 mm above it',fontsize=8)
a.text(-30,20,'chamber: pump jet enters here',fontsize=8,color='w')
a.set_aspect('equal'); a.set_xlim(-60,60); a.set_ylim(0,110); a.set_title('Bottom joint close-up'); a.grid(alpha=.2)
# 3: top view
a=ax[2]
a.add_patch(Ellipse((0,-12.5),762,495,fill=False,ls='--',color='grey')); a.text(-380,-250,'well rim (estimate 30 x 19.5 in)',fontsize=8,color='grey')
for (x,y) in T.tube_xy():
    a.add_patch(Circle((x,y),T.COLLAR_OD/2,fill=False,color='#1f5fbf',lw=1.5))
    a.add_patch(Circle((x,y),P.spigot_r(60),color='#1f5fbf',alpha=.35))
for k in ('pumpsR','pumpsL'):
    for xc in (-50,50):
        ang=math.radians(R.FACES[k]); px,py=xc*math.cos(ang)-R.PUMP_CX*math.sin(ang), xc*math.sin(ang)+R.PUMP_CX*math.cos(ang)
        a.add_patch(Circle((px,py),47,color='#9ec9d3')); a.text(px-14,py-3,'pump',fontsize=7)
a.add_patch(Circle((0,P.WTE_YC),P.WTE_R,color='#f0b429',alpha=.8)); a.text(-38,P.WTE_YC-4,'brain 4 in tube',fontsize=8)
for ang in (0,90,180,270):
    t=math.radians(ang); a.plot([0,250*math.cos(t)],[0,250*math.sin(t)],color='#f2a541',lw=3,alpha=.6)
a.add_patch(Circle((0,0),T.CENTER_R,color='#999999')); a.text(8,-8,'overflow',fontsize=7)
a.text(-370,215,'blue ring = tube top (unchanged, 145 mm square)\nblue fill = fish nose at 60 mm up\norange = lever brace legs',fontsize=8)
a.set_aspect('equal'); a.set_xlim(-390,390); a.set_ylim(-270,265); a.set_title('Top view (+Y = old pod side)'); a.grid(alpha=.2)
fig.suptitle('Bonita Bullets Pro v1 r9: fish-shaped push-fit tubes (DRAFT, not for print until the coupon passes)',fontsize=13)
plt.tight_layout(); plt.savefig(OUT,dpi=110)
