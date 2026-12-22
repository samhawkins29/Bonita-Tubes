from l3 import *; import bambu_write as BW, os, sys
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); BW.OUT_DIR=OUT; src='00_FIT_COUPON_print_before_big_plates.3mf'
Lo,Up,D=tm(bed(lower())),tm(bed(upper(),True)),tm(bed(disc(),True)); C=[(n,tm(m)) for n,m in coupon()]
for n,m in [('lower',Lo),('upper',Up),('disc',D)]+C: assert m.is_watertight and m.body_count==1 and m.volume>0 and m.extents[2]<=320,n
BW.write('L3a_FIT_TEST_print_first','Lean 21 in version: fit test',C,25,3,src,walls=5)
BW.write('L3b_LOWER_BODY_print_after_fit_test_passes','Lean 21 in version: lower body',[('lower_body',Lo)],25,6,src,walls=5)
BW.write('L3c_UPPER_BODY_AND_DISC_print_after_lower_fits','Lean 21 in version: upper body + second straightener',[('upper_body_rim_down',Up),('straightener_disc_2',D)],25,5,src,walls=5,positions=[(187.5,175.0),(187.5,60.0)])
for n,m in (('lower_body',Lo),('upper_body',Up),('straightener_disc',D)): m.export(f'{OUT}/{n}.stl')
Lo.export('L.stl'); Up.export('U.stl')
