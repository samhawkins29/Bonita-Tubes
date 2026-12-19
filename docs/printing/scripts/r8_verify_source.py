import sys,glob,os,re,numpy as np,trimesh
import load3mf, floatcheck as F
D=sys.argv[1]; seen={}; bad=0
for f in sorted(glob.glob(D+'*.3mf')):
    objs,c=load3mf.load(f); fn=os.path.basename(f); boxes=[]
    for n,m,t,meta in objs:
        ok=m.is_watertight and m.volume>0
        nb=len(m.split(only_watertight=False))
        sec=m.section([0,0,1],[0,0,0.15]); a=sum(p.area for p in sec.to_2D(to_2D=np.eye(4))[0].polygons_full)
        key=(re.sub(r'_\d+$','',n),round(m.volume))
        if key not in seen:
            r=F.audit(m,n); seen[key]=[x for x in r if (x[1]>=60 and x[3]>=14.0) or (x[5] and x[1]>=60)]
        fl=seen[key]
        b=m.bounds+np.array([t[9],t[10],0]); boxes.append((n,b))
        flag='' if (ok and nb==1 and a>=60 and not fl and abs(m.bounds[0][2])<1e-3) else '  <-- CHECK'
        if flag: bad+=1; print(fn[:28],n,'watertight',ok,'bodies',nb,'bed mm2',round(a),'overhang/float',[(x[0],x[1],x[3],x[4],x[5]) for x in fl][:4],flag)
    for i in range(len(boxes)):
        for j in range(i):
            a,b=boxes[i][1],boxes[j][1]
            gap=max(max(a[0][0]-b[1][0],b[0][0]-a[1][0]),max(a[0][1]-b[1][1],b[0][1]-a[1][1]))
            if gap<2: bad+=1; print(fn,'OVERLAP/too close',boxes[i][0],boxes[j][0],round(gap,1))
    allb=np.array([b for _,b in boxes]); print(f'{fn:48s} {len(objs):2d} obj  x {allb[:,0,0].min():5.0f}..{allb[:,1,0].max():5.0f}  y {allb[:,0,1].min():5.0f}..{allb[:,1,1].max():5.0f}  h {allb[:,1,2].max():5.0f}')
print('flags:',bad)
