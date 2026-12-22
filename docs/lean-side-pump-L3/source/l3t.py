from l3 import *
for n,m in [('lower',lower()),('upper',upper()),('disc',disc())]+coupon():
    t=tm(m); print(n,m.status(),'parts',[round(q.volume()/1000,1) for q in m.decompose()],'wt',t.is_watertight,t.extents.round(1),round(m.volume()/1000*1.05),'g')
