from lean import *; import bambu_write as BW, os
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); BW.OUT_DIR=OUT
t=to_trimesh(flip(pair())); C=[(n,to_trimesh(m)) for n,m in coupon()]
for n,m in [('body',t)]+C: assert m.is_watertight and m.body_count==1 and m.volume>0,n; print(n,m.extents.round(1))
assert t.extents[2]<=320
src='00_FIT_COUPON_print_before_big_plates.3mf'
if '--with-coupon' in sys.argv: BW.write('L1a_FIT_TEST_print_first','Lean prototype: fit test',C,25,3,src,walls=5)
BW.write('L1b_TWO_TUBE_BODY_print_after_fit_test_passes','Lean prototype: two-tube body',[('two_tube_body_rim_down',t)],25,6,src,walls=5)
t.export(OUT+'/two_tube_body.stl')
