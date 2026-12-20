import os, sys, numpy as np, trimesh
os.environ.setdefault('TT_TIER', 'pro')
import push_r9 as P, push_r9b as B, tubes3 as T, rack3 as R, bambu_write as BW
OUT = sys.argv[1]; S = OUT + '/draft-stl-NOT-FOR-PRINT'; os.makedirs(S, exist_ok=True); BW.OUT_DIR = OUT
objs = []
for name, m in B.coupon():
    b = m.bounding_box(); m = m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))
    t = T.to_trimesh(m); assert t.is_watertight and t.body_count == 1, name; objs.append((name, t))
    print(name, 'h %.1f vol %.1f cm3 xy %.0f' % (t.extents[2], t.volume / 1000, t.extents[0]))
BW.write('00d_PUSH_FIT_COUPON_bottom_joint_r9b', 'r9b coupon: base socket + foot spigot', [o for o in objs if o[0][:2] in ('P1', 'P2', 'P3', 'P4')], 30, 0, '00_FIT_COUPON_print_before_big_plates.3mf')
BW.write('00e_PVC_FIT_COUPON_r9b', 'r9b coupon: PVC push-in, rim ring, foot sleeve', [o for o in objs if o[0][:2] in ('P5', 'P6', 'P7')], 30, 0, '00_FIT_COUPON_print_before_big_plates.3mf')
flip = lambda m: m.rotate((180, 0, 0)).translate((0, 0, 0))
def bed(m): return m.translate((0, 0, -m.bounding_box()[2]))
cup, _ = B.insert_mold('M')
parts = [('r9b_base', P.base_r9_with_tongues()), ('r9b_foot_x4_print_upside_down', bed(flip(B.foot()))), ('r9b_head_x4', bed(B.head())),
         ('r9b_diffuser_x4_print_upside_down', bed(flip(B.diffuser()))), ('r9b_rim_ring_x4', B.rim_ring()), ('r9b_outlet_hole_drill_jig_10x3-4in_print_lip_down', bed(flip(B.weir_jig()))),
         ('r9b_brain_cradle', P.brain_cradle()), ('r9b_hub_REPLACES_r8_plate04_hub_stop_disc_raised_print_upside_down', bed(flip(R.hub()))), ('r9b_insert_mold_cup', bed(cup))]
for s in 'LMS':
    parts.append((f'r9b_insert_mold_core_{s}_print_flange_down', bed(flip(B.insert_mold(s)[1]))))
    parts.append((f'r9b_silicone_insert_{s}_REFERENCE_cast_not_printed', bed(B.insert(s))))
for n, m in parts:
    t = T.to_trimesh(m); assert t.is_watertight, n; t.export(f'{S}/{n}.stl')
print('stl', len(parts))
