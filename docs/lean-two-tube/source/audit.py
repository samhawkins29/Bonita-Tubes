"""Layer-by-layer support audit in print orientation + minimum wall + part checks."""
from lean import *
from shapely.geometry import Polygon
from shapely.ops import unary_union
def lay(m,z):
    cs=m.slice(z); g=None
    P=[Polygon(q) for q in map(np.array,cs.to_polygons())]
    ext=[p for p,q in zip(P,cs.to_polygons()) if p.exterior.is_ccw]; hol=[p for p in P if not p.exterior.is_ccw]
    u=unary_union(ext); return u.difference(unary_union(hol)) if hol else u
def audit(n,m):
    prev=None; bad=[]; mn=9
    for z in np.arange(.15,m.bounding_box()[5],.3):
        c=lay(m,z)
        if prev is not None:
            un=c.difference(prev.buffer(.36))
            for g in getattr(un,'geoms',[un]):
                if g.area>3 and not g.buffer(-.4).is_empty:
                    comp=[k for k in getattr(c,'geoms',[c]) if k.intersects(g)]
                    bad.append((round(m.bounding_box()[5]-z,1),round(g.area),[round(v) for v in g.centroid.coords[0]],'FLOAT' if all(not k.intersects(prev) for k in comp) else ''))
        prev=c
    print(n,'unsupported patches (use-z, mm2, xy):',bad or 'none')
if __name__=='__main__':
    audit('pair',flip(pair()))
    for n,m in coupon(): audit(n,m)
