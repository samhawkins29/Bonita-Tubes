from lean import *
p=pair(); x=PITCH/2
def mv(m,z=0): return m.translate((x,0,z))
for s in 'SML':
    i=mv(B.insert(s),DZ)
    # coated pocket: grow the insert by COAT radially = compare against the CAD pocket shrunk by the coat
    print('insert',s,'overlap bare mm3 %.1f'%(p^i).volume(), 'max OD',B.INS_OD,'vs coated barrel',2*(BORE_R-COAT))
for od in (106.83,107.06,107.29):
  pipe=ring(60,od/2,V.PIPE_ID/2,z=SOCK_Z-(SLV_RI-od/2)+.02)
  print('pipe OD',od,'grip on ribs mm3 %.2f'%(p^mv(pipe)).volume(),'min side gap %.2f; after 0.4%% shrink %.2f'%(SLV_RI-od/2,SLV_RI*.996-od/2), 'pipe step to barrel %.2f'%(V.PIPE_ID/2-(BORE_R-COAT)))
# studs + washers + nylocs + wrench path
for zc in CUP_Z:
  for cc in (31,45,62):
    st=Manifold()
    for s in (-1,1):
      st+=(Manifold.cylinder(40,3.175,3.175,32).rotate((-90,0,0)).translate((s*cc/2,PAD_Y0-9.5,zc)))+(Manifold.cylinder(9.4,8,8,32).rotate((90,0,0)).translate((s*cc/2,PAD_Y0-.1,zc)))
    wr=Manifold.cube((60,5.5,22)).translate((cc/2-2,PAD_Y0-7.5,zc-11))
    print('cup z',zc,'stud spacing',cc,'hardware clash %.2f'%(p^st).volume(),'wrench clash %.1f'%(p^wr).volume())
b=p.bounding_box(); print('envelope W x D x H mm',[round(b[i+3]-b[i],1) for i in range(3)])
# T800 below on a 3/4 NPT x 3/4 barb and short hose
print('pump gap side by side',PITCH-94)
# flow
Q=8.3*3785.41/60*1000  # mm3/s
A=lambda r:math.pi*r*r
print('m/s: neck %.2f, straightener holes %.2f, insert M opening %.2f, barrel %.2f, outlet slots %.2f'%tuple(Q/a/1000 for a in (A(JET_R),36*A(2.5),A(24),A(BORE_R),5*(14*20+49))))
print('bait length inside: %.1f in to the rim; with 5 in of pipe %.1f in'%((H-PL-3)/25.4,(H-PL-3+127-25)/25.4))
# loads
g=9.81; dry=1.05+2*.45+2*.9+2*((A(BORE_R)*(H-60)*.75)/1e6-.9); wet=.05+2*.3
off=.051+(PAD_Y0+PAD_T)/1000
print('mass in air with tubes full %.1f kg, net under water %.2f kg'%(dry,wet))
for lab,F in (('parked, in air, tubes full',dry*g),('5.6 g chop, in air, tubes full',dry*g*5.6),('5.6 g, under water',wet*g*5.6+0)):
  M=F*off; print('%-32s down %.0f N, per cup %.0f N; top cup pull %.0f N (lever to lower cup edge)'%(lab,F,F/2,M/.188))
F=dry*g*5.6; T=F*off/.188; Mb=T/2*(24-WEB_T/2)/1000; print('pad bending %.1f MPa'%(Mb*1000/(60*PAD_T**2/6)),'(ASA about 37 along layers)')
Mw=T*0+F*off; print('web section shear %.2f MPa'%(F/(WEB_T*(H-CUP_Z[1]+34))),'across-layer bending at barrel join %.2f MPa'%(Mw*1000/(WEB_T*(H-CUP_Z[1]+34)**2/6)))
# pump strap: 8 mm cable tie threaded through both holes, clear of neck; pump swing without it
for sx in (-1,1):
  for d in (-STRAP_X,STRAP_X):
    t=Manifold.cube((7.6,24,1.8)).translate((sx*x+d-3.8,-12,10)); print('tie through hole clash %.2f'%(p^t).volume(), 'wall hole-to-neck %.1f, to outer edge %.1f, to pump end %.1f'%(STRAP_X-STRAP_D/2-NECK_R,6.2-STRAP_D/2,11-STRAP_D/2))
W=.45*g  # pump mass is a guess
print('unstrapped side load at 1.7 g %.0f N, moment on hose %.2f Nm; free gap between pumps 18 mm'%(W*1.7,W*1.7*.088)); F=W*(1+5.6)
print('strap load 5.6 g down %.0f N, shear at ear %.2f MPa'%(F,F/2/(6*6.5)))
