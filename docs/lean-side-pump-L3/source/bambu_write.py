import os,sys,re,json,uuid,zipfile,numpy as np,trimesh
SRC="/mnt/project-files/tuna-tubes/pro-v1-bambu-projects/"
OUT=None
OUT_DIR="."
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'; U=lambda: str(uuid.uuid4())
BED=(32.0,8.0,343.0,300.0)     # right nozzle reach, clear of the rear probe strip
def pack(objs, gap):
    """shelf packer, centred on the bed window. objs: list of (name, mesh). returns positions (cx, cy)."""
    x0,y0,x1,y1=BED; order=sorted(range(len(objs)),key=lambda i:-objs[i][1].extents[1])
    rows=[]; cur=[]; w=0
    for i in order:
        ex=objs[i][1].extents[0]
        if cur and w+gap+ex>x1-x0: rows.append(cur); cur=[]; w=0
        w+= (gap if cur else 0)+ex; cur.append(i)
    rows.append(cur)
    H=sum(max(objs[i][1].extents[1] for i in r) for r in rows)+gap*(len(rows)-1)
    assert H<=y1-y0, ('plate too full', H)
    pos={}; y=(y0+y1)/2-H/2
    for r in rows:
        rh=max(objs[i][1].extents[1] for i in r); W=sum(objs[i][1].extents[0] for i in r)+gap*(len(r)-1); x=(x0+x1)/2-W/2
        for i in r:
            ex=objs[i][1].extents[0]; pos[i]=(x+ex/2,y+rh/2); x+=ex+gap
        y+=rh+gap
    return [pos[i] for i in range(len(objs))]
def write(fname, pname, objs, infill, brim, settings_from, positions=None, walls=None):
    gap=8.0+(2*brim+2 if brim else 0)
    pos=positions or ([(187.5,160.0)] if len(objs)==1 else pack(objs,gap))
    # plate checks: inside the bed, no two objects closer than the gap allows
    for i,(n,m) in enumerate(objs):
        e=m.extents; assert BED[0]-8<=pos[i][0]-e[0]/2-brim and pos[i][0]+e[0]/2+brim<=BED[2]+8 and 0<=pos[i][1]-e[1]/2-brim and pos[i][1]+e[1]/2+brim<=320,(fname,n,pos[i],e)
        for j in range(i):
            e2=objs[j][1].extents; dx=abs(pos[i][0]-pos[j][0])-(e[0]+e2[0])/2; dy=abs(pos[i][1]-pos[j][1])-(e[1]+e2[1])/2
            assert max(dx,dy)>=2*brim+2,(fname,'objects too close',objs[i][0],objs[j][0],dx,dy)
    z=zipfile.ZipFile(os.path.join(OUT_DIR,fname+'.3mf'),'w',zipfile.ZIP_DEFLATED)
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
    res=[];items=[];rels=[];ms=['<?xml version="1.0" encoding="UTF-8"?>\n<config>'];inst=[]
    for i,(name,t) in enumerate(objs):
        name=f'{name}_{i}' if len(objs)>1 and not re.match(r'[KX]\d',name) else name
        mesh_id=2*i+1; obj_id=2*i+2; part=f'/3D/Objects/object_{i+1}.model'
        vx=''.join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{zz:.5f}"/>\n' for x,y,zz in t.vertices)
        tx=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a,b,c in t.faces)
        z.writestr(part[1:], f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{NS}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="{mesh_id}" p:UUID="{U()}" type="model">\n   <mesh>\n    <vertices>\n{vx}    </vertices>\n    <triangles>\n{tx}    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n')
        rels.append(f' <Relationship Target="{part}" Id="rel-{i+1}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
        res.append(f'  <object id="{obj_id}" p:UUID="{U()}" type="model">\n   <components>\n    <component p:path="{part}" objectid="{mesh_id}" p:UUID="{U()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>')
        items.append(f'  <item objectid="{obj_id}" p:UUID="{U()}" transform="1 0 0 0 1 0 0 0 1 {pos[i][0]:.4f} {pos[i][1]:.4f} 0" printable="1"/>')
        ms.append(f'  <object id="{obj_id}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n    <metadata key="sparse_infill_density" value="{infill}%"/>')
        if walls: ms.append(f'    <metadata key="wall_loops" value="{walls}"/>')
        if brim: ms.append(f'    <metadata key="brim_type" value="outer_only"/>\n    <metadata key="brim_width" value="{brim}"/>')
        ms.append(f'    <part id="{mesh_id}" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="source_file" value="{fname}.3mf"/>\n      <metadata key="source_object_id" value="{i}"/>\n      <metadata key="source_volume_id" value="0"/>\n      <metadata key="source_offset_x" value="0"/>\n      <metadata key="source_offset_y" value="0"/>\n      <metadata key="source_offset_z" value="0"/>\n      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_reversed="0" facets_removed="0" backwards_edges="0"/>\n    </part>\n  </object>')
        inst.append(f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{100+i}"/>\n    </model_instance>')
    tz=zipfile.ZipFile(SRC+settings_from); cfg=tz.read('Metadata/project_settings.config'); oldms=tz.read('Metadata/model_settings.config').decode()
    ext=re.search(r'filament_maps" value="([^"]+)"',oldms).group(1)
    ms.append(f'  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value="{pname}"/>\n    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Manual"/>\n    <metadata key="filament_maps" value="{ext}"/>\n'+'\n'.join(inst)+'\n  </plate>')
    ms.append('  <assemble>')
    for i in range(len(objs)): ms.append(f'   <assemble_item object_id="{2*i+2}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" offset="0 0 0" />')
    ms.append('  </assemble>\n</config>\n')
    z.writestr('3D/_rels/3dmodel.model.rels','<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'+'\n'.join(rels)+'\n</Relationships>\n')
    z.writestr('3D/3dmodel.model', f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{NS}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.04.00.70</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Bonita Bullets Pro v1 - {pname}</metadata>\n <metadata name="Designer">Bonita Bullets</metadata>\n <resources>\n'+'\n'.join(res)+'\n </resources>\n <build p:UUID="'+U()+'">\n'+'\n'.join(items)+'\n </build>\n</model>\n')
    z.writestr('Metadata/model_settings.config','\n'.join(ms)); z.writestr('Metadata/project_settings.config',cfg); z.close()
    g=sum(t.volume for _,t in objs)/1000*1.07
    print(f'{fname}: {len(objs)} objects, ~{g:.0f} g solid, infill {infill}%, brim {brim}')
