import sys
from l3 import *
from shapely.geometry import Polygon; from shapely.ops import unary_union
def lay(m,z):
    e=Polygon()
    for p in sorted((Polygon(p) for p in map(np.array,m.slice(z).to_polygons())),key=lambda q:-q.area): e=e.symmetric_difference(p)   # even-odd: keeps islands inside holes
    return e
def audit(n,m):
    prev=None; bad=[]
    for z in np.arange(.15,m.bounding_box()[5],.3):
        c=lay(m,z)
        if prev is not None:
            un=c.difference(prev.buffer(.36))
            for g in getattr(un,'geoms',[un]):
                if g.area>3 and not g.buffer(-.4).is_empty:
                    comp=[k for k in getattr(c,'geoms',[c]) if k.intersects(g)]
                    bad.append((round(float(z),1),round(g.area),[round(v) for v in g.centroid.coords[0]],'FLOAT' if all(not k.intersects(prev) for k in comp) else ''))
        prev=c
    print(n,'first layer mm2',round(lay(m,.15).area),'unsupported:',bad[:40] or 'none')
w=sys.argv[1]
if w=='L': audit('lower (offset x)',bed(lower()))
if w=='U': audit('upper',bed(upper(),True)); audit('disc',bed(disc(),True))
if w=='C': [audit(n,m) for n,m in coupon()]
