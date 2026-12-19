"""r8 fit coupon pieces. Every piece is cut from the real CAD part and printed the way the real part prints."""
import os,sys,math,numpy as np,trimesh
os.environ['TT_PVC']='1'; os.environ['TT_TIER']='pro'; sys.path.insert(0,'/tmp/cad')
import tubes3 as T, rack3 as R, pvc3 as P, v1parts as V
from manifold3d import Manifold
cyl=lambda h,r,z=0: Manifold.cylinder(h,r,r,T.SEG).translate((0,0,z))
box=R.box
def carrier_slice(body_c, post_c):
    """12 mm slice of a carrier (sliding body + post), radial clearance body_c in the bore, post_c per side in the slot."""
    rb=R.BORE_R-body_c; pw=R.SLOT_W-2*post_c
    c=Manifold.cylinder(10,rb,rb,T.SEG).rotate((0,90,0)).translate((-5,0,0))
    c+=box(-5,-pw/2,0,5,pw/2,R.BAR_H-R.ZC+0.4)
    c-=box(-100,-100,-100,100,-(R.BORE_R-0.45)+R.CAR_FLAT,100)      # same print flat as the real carrier
    return c.rotate((90,0,0))
def pieces():
    p={}
    p['K1_frame_bore_slice']=R.brace_frame() ^ box(77,-40,-1,85,40,80)
    real=(R.carrier() ^ box(-17,-30,-30,-7,30,R.BAR_H-R.ZC+0.4)).rotate((90,0,0))
    assert abs(real.volume()-carrier_slice(0.45,0.45).volume())<60, (real.volume(), carrier_slice(0.45,0.45).volume())
    p['K2_carrier_slice_AS_DESIGNED_0.45']=real
    p['K3_carrier_slice_TIGHT_0.30_has_notch']=carrier_slice(0.30,0.30) - Manifold.cylinder(6,1.5,1.5,24).rotate((0,90,0)).translate((3,0,-4)).rotate((90,0,0))
    hubj=R.hub() ^ (cyl(6,R.JOURNAL_RO+0.01,z=R.JOURNAL_Z0)-cyl(12,R.SLEEVE_RI-0.01,z=R.JOURNAL_Z0-1))
    p['K4_hub_journal_slice']=hubj.rotate((180,0,0))
    p['K5_frame_centre_ring']=R.brace_frame() ^ (cyl(6,R.SLEEVE_RO+0.5+2.6,z=-1)-cyl(12,R.SLEEVE_RO+0.4,z=-2))
    p['K6_hub_collar_ring']=R.hub_collar() ^ cyl(5,R.JOURNAL_RO+0.35+2.6,z=R.COLLAR_Z0)
    p['K7_hub_flange_ring_slice']=(R.hub_ring() ^ (cyl(4,R.JOURNAL_RO+R.RING_C+2.6,z=R.Z_FL1+R.FL_T-4))).rotate((180,0,0))
    # K8 gauge bar: every bolt hole, nut pocket and slot size on the rack
    L,W,H=96.0,14.0,10.0
    g=box(0,-W/2,0,L,W/2,H)
    hole=lambda x,r: Manifold.cylinder(H+2,r,r,48).translate((x,0,-1))
    g-=hole(7,R.BOLT_D/2+0.35)                 # 1/4-20 clearance (hub, links, carriers)
    g-=hole(17,P.PIN_R)                         # #8 screw
    g-=hole(27,2.75)                            # M5 thumb screw (post)
    g-=box(27-4.25,-4.25,2.5,27+4.25,W/2+1,7.5) # M5 nut slot 8.5 x 5.0, slides in from the side like the post
    g-=hole(39,5.15)                            # 3/8-16 stud (outer leg plug)
    g-=hole(52,3.4)+R.hexprism(R.NYLOC_AF,7).translate((52,0,-0.01))   # 1/4 nyloc / bolt-head pocket, on the bed like the frame
    g-=hole(64,2.4)+R.hexprism(7.3,4).translate((64,0,-0.01))          # M4 cross-bolt + nut pocket
    g-=box(76,-W/2-1,-0.01,76+R.KEY_W,W/2+1,H-2.0)                     # lever key slot (1/2 in flat bar), open to the bed like the hub head
    p['K8_bolt_nut_and_key_gauge_bar']=g
    seat=T.H_LOW-P.HEAD_SEAT_FROM_TOP
    p['K9_PVC_4in_sleeve_ring']=P.head() ^ (cyl(7.5,P.SLV_RI+1.95,z=seat-P.SLV_L)-cyl(11,P.PIPE_OD/2-1,z=seat-P.SLV_L-1))
    p['K10_overflow_crown_socket_ring']=(R.overflow_crown() ^ cyl(9,R.OVF_PVC_OD/2+0.45+1.95,z=-0.01)).rotate((180,0,0))
    pl=R._plug_body(12)+Manifold.cylinder(2,R.LEG_OD/2,R.LEG_OD/2,T.SEG).rotate((0,90,0)).translate((-2,0,0))
    p['K11_leg_plug_stub']=pl.rotate((0,-90,0))
    p['K12_shrink_bar_150mm']=box(0,0,0,150,8,2.4)
    return p
def extras():
    p={}
    sector=Manifold.extrude(R.poly([(0,0)]+[(40*math.cos(math.radians(a)),40*math.sin(math.radians(a))) for a in range(-65,66,5)]),20)
    p['X1_foot_funnel_sector_snap_seat']=P.foot() ^ cyl(16,36) ^ sector
    p['X2_nozzle_insert_19mm_real_part']=T.nozzle_insert(19.05)
    stub=cyl(2,17)+R.thread_rod(14.0,3.0,11).translate((0,0,1.99))-cyl(20,9.5,z=-1)
    p['X3_overflow_thread_stub']=stub
    p['X4_overflow_nut_ring']=R.drain_wingnut() ^ cyl(8,19)
    return p
def to_tm(m):
    import regen
    return regen.tm(m)
if __name__=='__main__':
    import floatcheck as F
    for nm,fn in (('PLATE 00',pieces),('PLATE 00c',extras)):
        tot=0; print(nm)
        for k,m in fn().items():
            try: t=to_tm(m)
            except AssertionError as e: print('  ',k,'BODIES',e); continue
            sec=t.section([0,0,1],[0,0,0.15]); a=sum(q.area for q in sec.to_2D(to_2D=np.eye(4))[0].polygons_full)
            r=[x for x in F.audit(t,k) if (x[1]>=30 and x[3]>=2.0) or x[5]]
            tot+=t.volume
            print(f'  {k:42s} {t.volume/1000:5.1f} cm3 ext {np.round(t.extents,1).tolist()} bed {a:5.0f} mm2', [(x[0],x[1],x[3],x[4],'FLOAT' if x[5] else '') for x in r][:3])
        print('  total %.1f cm3 = %.0f g'%(tot/1000,tot/1000*1.07))
