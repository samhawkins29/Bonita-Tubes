# reload both issued 3MFs from disk and confirm one watertight body per object, on the bed
import zipfile,re,sys,numpy as np,trimesh
for f in sys.argv[1:]:
    z=zipfile.ZipFile(f)
    for n in sorted(x for x in z.namelist() if 'Objects/' in x):
        s=z.read(n).decode(); v=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s),float); t=np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"',s),int)
        m=trimesh.Trimesh(v,t); print(f[-45:],n,m.is_watertight,m.body_count,m.bounds.round(2).tolist())
