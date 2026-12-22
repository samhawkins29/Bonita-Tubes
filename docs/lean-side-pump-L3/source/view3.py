from l3 import *; from l3c import pump,sleeve,cup,bait,tie; import trimesh
X=PITCH/2; L,U,D=lower(),upper(),disc(); y1=PAD_Y0+PAD_T+CUP_H
keep=box(-400,-400,-50,X,400,700)
def fish(x):
    b=bait(18.5,x); ztop=41+18.5*25.4
    fin=Manifold()
    for s in (-1,1): fin+=Manifold.hull(box(x-1,-4,ztop-34,x+1,4,ztop-24)+box(x-1,s*50-3,ztop+2,x+1,s*50+3,ztop+5))   # tail, drawn 4 in across (assumed)
    fin+=Manifold.hull(box(x-1,28,270,x+1,30,330)+box(x-1,50,295,x+1,52,297))
    return b+fin
feet=sum((cylz(5,9,-5,sx*(X+36),y) for sx in (-1,1) for y in (-45,110)),Manifold())
P={'lower':L,'upper':U,'disc':D.translate((X,0,0))+D.translate((-X,0,0)),
 'lower_cut':L^keep,'upper_cut':U^keep,'disc_cut':(D.translate((X,0,0))+D.translate((-X,0,0)))^keep,
 'pump_r':pump(X,1),'pump_l':pump(-X,-1),'fit_r':sleeve(X),'fit_l':sleeve(-X),'ties_r':tie(X,1),'ties_l':tie(-X,-1),
 'cup1':cup(CUP_Z[0]),'cup2':cup(CUP_Z[1]),'fish_r':fish(X),'fish_l':fish(-X),'feet':feet,'feet_cut':feet^keep}
s=trimesh.Scene()
for n,m in P.items():
    t=tm(m); t.merge_vertices(); q=trimesh.graph.smooth_shade(t,angle=.6); q.visual=trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=n)); q.vertex_normals
    q.apply_scale(.01); s.add_geometry(q,node_name=n,geom_name=n)
s.export('view/unit.glb',include_normals=True); print('wall y',y1,'tris',sum(len(g.faces) for g in s.geometry.values()))
print('fish tail vs upper overlap',(fish(X)^U).volume(),'ties vs lower',(tie(X,1)^L).volume(),'ties vs pump',(tie(X,1)^pump(X,1)).volume(),'feet',(feet^L).volume())
