from l3 import *
L,U,D=lower(),upper(),disc(); X=PITCH/2
def pump(x,s):   # motor outward (s = side), axis along x; outlet over the tube centre. Outlet position along the body is assumed 42 mm from the inlet face.
    b=cylx(100,PUMP_R,PUMP_CY,PUMP_CZ,x-(20 if s>0 else 80)); i=cylx(22,13,PUMP_CY,PUMP_CZ,x-42 if s>0 else x+20)
    n=on_pump_axis(Manifold.cylinder(NUT_H+4,19,19,6).translate((0,0,R_MOUTH-NUT_H-4))).translate((x,0,0)); return b+i+n
def sleeve(x): return on_pump_axis(ring_(16,12.7,8).translate((0,0,R_MOUTH))).translate((x,0,0))
def ring_(h,ro,ri): return Manifold.cylinder(h,ro,ro,64)-Manifold.cylinder(h+2,ri,ri,64).translate((0,0,-1))
def cup(z):
    y=PAD_Y0+PAD_T; return (Manifold.cylinder(CUP_H-4,35,35,96)+Manifold.cylinder(12,56,60,96).translate((0,0,CUP_H-12))).rotate((-90,0,0)).translate((0,y+.05,z))
def bait(Lin,x,clear=0):
    # rough bonito: superellipse profile, depth .24 L, width .17 L (estimate), nose down, on the line from the nose hole to the rim centre
    Lm=Lin*25.4; zs=np.linspace(0,1,40); r=np.where(zs<.42,np.sqrt(np.clip(1-((.42-zs)/.42)**2,0,1)),np.clip(np.cos((zs-.42)/.58*math.pi/2),0,1)**.9)
    z0=41; H=RIM-z0; m=Manifold()
    P=[ell(max(.17*Lm/2*k,1),max(.24*Lm/2*k,1),z0+u*Lm,0,NOSE_Y*(1-min(1,(u*Lm)/(.42*Lm)))) for u,k in zip(zs,r)]
    for a,b in zip(P,P[1:]): m+=loft(a,b)
    return m.translate((x,0,0))
def tie(x,s,g=.4):   # cable ties round pump and skid, 7.6 wide
    m=Manifold()
    for d in STRAP_DX:
        dx=x+s*d
        o=Manifold.hull(cylx(7.6,PUMP_R+2+g,PUMP_CY,PUMP_CZ,dx-3.8)+box(dx-3.8,PUMP_CY-STRAP_DY-1,-.3,dx+3.8,PUMP_CY+STRAP_DY+1,1))
        i=Manifold.hull(cylx(9,PUMP_R+g,PUMP_CY,PUMP_CZ,dx-4.5)+box(dx-4.5,PUMP_CY-STRAP_DY+1,1.5,dx+4.5,PUMP_CY+STRAP_DY-1,2))
        m+=o-i
    return m
if __name__=='__main__':
    parts={'lower':L,'upper':U,'disc':D.translate((X,0,0)),'pump+':pump(X,1),'pump-':pump(-X,-1),'ties+':tie(X,1),'ties-':tie(-X,-1),'cupLo':cup(CUP_Z[0]),'cupHi':cup(CUP_Z[1]),'bait18.5':bait(18.5,X)}
    n=list(parts)
    for i in range(len(n)):
        for j in range(i):
            v=(parts[n[i]]^parts[n[j]]).volume(); g=parts[n[i]].min_gap(parts[n[j]],20)
            if g<20: print(f'{n[j]:9}{n[i]:9} overlap {v:7.2f} mm3  min gap {g:.2f}')
    q=parts['lower']^parts['pump+'];  q=parts['bait18.5']
    for f in (-1,1): print('bait max half width/depth',[round(v,1) for v in q.bounding_box()]);break
    print('joint radial gap %.2f; if the two prints shrink 0.2 percent apart the ends move %.2f mm'%(JOINT_GAP,.002*(PITCH/2+A+WALL)))
    w=max((L^pump(X,1).translate((0,t*math.cos(math.radians(ANG)),t*math.sin(math.radians(ANG))))).volume() for t in (0,5,10,15,19))
    v=max((L^pump(X,1).translate((dx,19*math.cos(math.radians(ANG)),19*math.sin(math.radians(ANG))))).volume() for dx in range(0,170,10)); print('pump backing out of the socket: clash %.2f; then sliding out sideways: clash %.2f'%(w,v))
    for sx in (-1,1):
        for dx in (sx*STRAP_DX[0],sx*STRAP_DX[1]):
            for sy in (-1,1): assert (L^box(sx*X+dx-3.8,PUMP_CY+sy*STRAP_DY-1,-.5,sx*X+dx+3.8,PUMP_CY+sy*STRAP_DY+1,40)).volume()<.01
    print('cable ties (7.6 x 2) pass')
    for z in CUP_Z:
        for cc in (31,45,62):
            st=Manifold()
            for s in (-1,1): st+=cyly(40,3.175,s*cc/2,PAD_Y0-9.5,z)+cyly(9.4,8,s*cc/2,PAD_Y0-9.5,z)
            wr=box(cc/2-2,PAD_Y0-7.5,z-11,cc/2+80,PAD_Y0-2,z+11); print('cup',z,'spacing',cc,'hardware %.2f wrench %.2f'%((L^st).volume(),(L^wr).volume()))
    print('sleeve squeeze %.0f mm3'%(L^sleeve(X)).volume(), 'nut to skid gap in list above (pump/lower)')
    nose=Z_CONE0+3; bt=RIM-nose; print('BAIT nose %.0f to rim %.0f = %.0f mm = %.1f in; nose above floor %.1f in'%(nose,RIM,bt,bt/25.4,(nose+FEET)/25.4))
    b=(L+U).bounding_box(); wall=PAD_Y0+PAD_T+CUP_H; print('envelope x %.0f, from wall %.0f mm (%.1f in), pump back to wall %.1f'%(b[3]-b[0],wall-b[1],(wall-b[1])/25.4,wall-PUMP_CY-PUMP_R),'with motors sticking out x %.0f'%(2*(X+80)))
    print('screw reach: walls',WALL*2+JOINT_GAP+3.3-WALL,'vs screw 6.35')
    Q=8.3*3785.41/60*1000; ar=lambda *q:Q/1000/sum(q); hol=math.pi*(JET_R**2-JET_IN**2)-6*2.6*(JET_R-JET_IN)+6*math.pi*1.25**2; sl=7*329
    print('m/s disc slots %.2f open nose %.2f barrel %.2f outlets %.2f (Attwood 498 GPH at 3.3 ft)'%(ar(hol),ar(math.pi*NA*NB),ar(math.pi*A*B_),ar(sl)))
    core=1-6*math.pi*1.25**2/hol; print('jet average over the %.0f mm circle at the mouth %.2f m/s; 18 in little tunny needs %.2f (1.5 lengths/s), 18.8 in %.2f, 18 in skipjack %.2f; disc loss %.2f ft'%(2*JET_R,ar(math.pi*JET_R**2)*core,.457*1.5,.4775*1.5,.457*1.6,1.5*.5*(Q/1000/hol)**2/9.81*3.281))
    print('disc lift N about %.1f'%(1.5*.5*1025*(Q/1000/hol)**2*math.pi*NA*NB*1e-6))
    g=9.81; asa=(L.volume()+U.volume()+2*D.volume())*1.05e-6; wat=2*math.pi*A*B_*(SLOT_Z-100)*1e-6+2*.2
    dry=asa+.9+wat; wet=asa*.05+.6; off=.001*wall
    print('ASA %.2f kg, full in air %.1f kg, net under water %.2f kg'%(asa,dry,wet))
    # skid carries weight; cups hold it to the wall. Sideways 1.7 g at half height, tipping about the skid front edge or roll edge
    for lab,m in (('drained, tubes full',dry),('under water',wet)):
        F=m*1.7*g; h=.23; print('%-22s down 5.6 g on the feet %.0f N; 1.7 g off the wall %.0f N, per cup pull about %.0f N; without floor contact per cup shear %.0f N'%(lab,m*5.6*g,F,F*1.3/2,m*5.6*g/2))
    o=lambda lb: lb
    for wellgal in (35,):
        V=wellgal*3.785-25; M=4*1.81e-5*45.7**3.028
        for mg in (1300,2600): print('O2: %d gal well, water %.0f L, 4 baits %.1f kg, %d mg/kg/h: %.1f min from 6.3 to 4 mg/L; fresh water to hold 5 mg/L %.0f GPM'%(wellgal,V,M,mg,60*V*2.3/(M*mg),M*mg/1.3/60/3.785))
