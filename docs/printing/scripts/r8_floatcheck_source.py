# layer-by-layer support audit: floating islands and wide unsupported overhangs
import sys,glob,os,re,numpy as np,trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from load3mf import load,D
LH=0.3
def layer(m,z):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    if s is None: return None
    p,_=s.to_2D(to_2D=np.eye(4))
    polys=[q for q in p.polygons_full if q.area>0.01]
    return unary_union(polys) if polys else None
def audit(m,name,verbose=True):
    zs=np.arange(LH/2,m.bounds[1][2],LH)
    prev=None; out=[]
    for z in zs:
        cur=layer(m,z)
        if cur is None: prev=None; continue
        if prev is not None:
            sup=prev.buffer(0.33)   # ~45 deg + a bit
            uns=cur.difference(sup)
            if uns.area>2:
                geoms=list(uns.geoms) if hasattr(uns,'geoms') else [uns]
                for g in geoms:
                    if g.area<2: continue
                    # depth of overhang: max distance from supported region
                    depth=g.buffer(-0.01).hausdorff_distance(sup) if not g.is_empty else 0
                    # floating: touches no supported material in this layer?
                    isl=[c for c in (cur.geoms if hasattr(cur,'geoms') else [cur]) if c.intersects(g)]
                    floating=all(not c.intersects(prev) for c in isl)
                    # bridge? check if the unsupported patch is bounded by support on two opposite sides: approximate by min rotated rect width vs depth
                    mrr=g.minimum_rotated_rectangle; xs,ys=mrr.exterior.xy
                    e=sorted([np.hypot(xs[i+1]-xs[i],ys[i+1]-ys[i]) for i in range(2)])
                    out.append((round(z-LH/2,2),round(g.area),round(depth,1),round(e[0],1),round(e[1],1),floating))
        prev=cur
    return out
if __name__=='__main__':
    seen=set()
    files=sys.argv[1:] or sorted(glob.glob(D+'*.3mf'))
    for f in files:
        objs,c=load(f)
        for n,m,t,meta in objs:
            key=(re.sub(r'_\d+$','',n),round(m.volume,0))
            if key in seen: continue
            seen.add(key)
            r=audit(m,n)
            big=[x for x in r if (x[1]>=40 and x[3]>=2.0) or x[5]]
            if big:
                print(os.path.basename(f)[:5],n)
                # merge by z
                for x in big[:40]: print('    z %6.2f area %5d depth %4.1f rect %5.1f x %5.1f %s'%(x[0],x[1],x[2],x[3],x[4],'FLOATING' if x[5] else ''))
