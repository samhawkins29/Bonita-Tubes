"""Object name -> mesh in print orientation, from the CAD in /tmp/cad (r8)."""
import os,sys,re,math,numpy as np,trimesh
os.environ['TT_PVC']='1'; os.environ['TT_TIER']='pro'; sys.path.insert(0,'/tmp/cad')
import tubes3 as T, rack3 as R, pvc3 as P, v1parts as V
from manifold3d import Manifold
def bed(m):
    b=m.bounding_box(); return m.translate((-(b[0]+b[3])/2,-(b[1]+b[4])/2,-b[2]))
def _rt(m):
    g=m.to_mesh(); return trimesh.Trimesh(np.round(np.array(g.vert_properties)[:,:3],5),np.array(g.tri_verts),process=True)
def tm(m):
    """trimesh on the bed, exactly as it will be written to the 3MF (5 decimals). One watertight body or it is refused."""
    m=bed(m); assert len(m.decompose())==1, 'more than one body'
    for tol in (None,0.005,0.01,0.02):
        t=_rt(m if tol is None else m.simplify(tol))
        if t.is_watertight and len(t.split(only_watertight=False))==1: return t
    raise AssertionError('not a clean volume after rounding')
lt=lambda: T.lower_tube()
CAND={
 'fittest_spigot':[lambda: lt()^R.box(-100,-100,0,100,100,32)],
 'fittest_socket':[lambda: lt()^R.box(-100,-100,T.H_LOW-36,100,100,T.H_LOW)],
 'base_4pump':[lambda: R.base2(), lambda: T.base_individual('075')],
 'brace_frame':[lambda: R.brace_frame()],
 'brace_hub_upside_down':[lambda: R.hub().rotate((180,0,0))],
 'brace_link':[lambda: R.link()],
 'brace_carrier_on_side':[lambda: R.carrier().rotate((90,0,0))],
 'brace_hub_ring':[lambda: R.hub_ring().rotate((180,0,0))],
 'leg_plug_inner':[lambda: R.leg_plug_inner().rotate((0,-90,0)), lambda: R.leg_plug_inner().rotate((0,90,0))],
 'leg_plug_outer':[lambda: R.leg_plug_outer().rotate((0,90,0)), lambda: R.leg_plug_outer().rotate((0,-90,0))],
 'hub_collar':[lambda: R.hub_collar()],
 'overflow_crown_upside_down':[lambda: R.overflow_crown().rotate((180,0,0))],
 'pump_cradle_A':[lambda: R.pump_cradle(-50), lambda: R.pump_cradle(50)],
 'pump_cradle_B':[lambda: R.pump_cradle(50), lambda: R.pump_cradle(-50)],
 'overflow_insert_core_S_1.1-1.3in':[lambda: R.drain_insert_core(32.0)],
 'overflow_insert_core_L_1.3-1.6in':[lambda: R.drain_insert_core(36.0)],
 'overflow_washer_S':[lambda: R.drain_washer(30.0)],
 'overflow_washer_L':[lambda: R.drain_washer(36.0)],
 'overflow_wingnut':[lambda: R.drain_wingnut()],
 'overflow_centre_adapter':[lambda: R.centre_adapter()],
 'nozzle_insert_19mm':[lambda: T.nozzle_insert(19.05)],
 'nozzle_insert_25mm':[lambda: T.nozzle_insert(25.4)],
 'bushing_41.3mm':[lambda: T.bushing(41.3)],
 'pvc_foot_lower_tube':[lambda: P.foot()],
 'pvc_head_lower_tube':[lambda: P.head()],
 'tube_upper_186_weirs':[lambda: T.upper_tube()],
 'post_x':[lambda: V.v1_post('x')], 'post_y':[lambda: V.v1_post('y')],
 'cord_clamp':[lambda: V.cord_clamp().rotate((180,0,0))], 'rim_saddle':[lambda: V.rim_saddle_1()],
}
_c={}
def mesh(base, ref=None):
    """ref: existing trimesh; picks the candidate orientation whose bbox matches best."""
    if base in _c: return _c[base]
    best=None
    for f in CAND[base]:
        t=tm(f())
        if ref is None: best=t; break
        d=np.abs(t.extents-ref.extents).sum()+abs(t.center_mass-ref.center_mass+ (ref.bounds.mean(0)-t.bounds.mean(0))).sum()*0.1
        if best is None or d<best[0]: best=(d,t)
    if ref is not None: best=best[1]
    _c[base]=best; return best
