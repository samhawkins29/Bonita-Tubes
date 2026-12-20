"""Build r9 outputs: push-fit coupon 00d (Bambu project), DRAFT STLs (not for print), section drawing, render."""
import os, sys, math, numpy as np, trimesh
os.environ.setdefault('TT_TIER', 'pro')
import push_r9 as P, tubes3 as T, bambu_write as BW
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); os.makedirs(OUT + '/draft-stl-NOT-FOR-PRINT', exist_ok=True)
BW.OUT_DIR = OUT
tm = lambda m: T.to_trimesh(m)
objs = []
for name, m in P.coupon():
    b = m.bounding_box(); m = m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))
    t = tm(m); assert t.is_watertight and t.body_count == 1, name
    objs.append((name, t))
for n, t in objs: print(n, 'h %.1f' % t.extents[2], 'vol %.1f cm3' % (t.volume / 1000), 'xy %.0f x %.0f' % tuple(t.extents[:2]))
BW.write('00d_PUSH_FIT_COUPON_bottom_joint_r9', 'r9 coupon: base socket + nose spigot', [o for o in objs if o[0][:2] in ('P1','P2','P3','P4')], 30, 0, '00_FIT_COUPON_print_before_big_plates.3mf')
BW.write('00e_PUSH_FIT_COUPON_top_joint_r9', 'r9 coupon: top socket + upper spigot', [o for o in objs if o[0][:2] in ('P5','P7')], 30, 0, '00_FIT_COUPON_print_before_big_plates.3mf')
inv = P.nose_tube().rotate((180, 0, 0)); inv = inv.translate((0, 0, -inv.bounding_box()[2]))
for n, m in (('r9_nose_tube_x4_print_upside_down', inv), ('r9_upper_tube_x4', P.upper_tube()), ('r9_base', P.base_r9_with_tongues())):
    t = tm(m); assert t.is_watertight, n; t.export(f'{OUT}/draft-stl-NOT-FOR-PRINT/{n}.stl')
