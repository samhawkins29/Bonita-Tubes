"""r8: rebuild every Bambu Studio project plate from the CAD (settings are copied from the r7 file of the same plate)."""
import os,sys,re,json,uuid,zipfile,shutil,numpy as np,trimesh
import regen, coupon
from load3mf import load
SRC='/mnt/project-files/tuna-tubes/pro-v1-bambu-projects/'; OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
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
def write(fname, pname, objs, infill, brim, settings_from, positions=None):
    gap=8.0+(2*brim+2 if brim else 0)
    pos=positions or ([(187.5,160.0)] if len(objs)==1 else pack(objs,gap))
    # plate checks: inside the bed, no two objects closer than the gap allows
    for i,(n,m) in enumerate(objs):
        e=m.extents; assert BED[0]-8<=pos[i][0]-e[0]/2-brim and pos[i][0]+e[0]/2+brim<=BED[2]+8 and 0<=pos[i][1]-e[1]/2-brim and pos[i][1]+e[1]/2+brim<=320,(fname,n,pos[i],e)
        for j in range(i):
            e2=objs[j][1].extents; dx=abs(pos[i][0]-pos[j][0])-(e[0]+e2[0])/2; dy=abs(pos[i][1]-pos[j][1])-(e[1]+e2[1])/2
            assert max(dx,dy)>=2*brim+2,(fname,'objects too close',objs[i][0],objs[j][0],dx,dy)
    z=zipfile.ZipFile(os.path.join(OUT,fname+'.3mf'),'w',zipfile.ZIP_DEFLATED)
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
M=regen.mesh; LOAD,LIGHT=50,30
def n(base,k): return [(base,M(base))]*k
def legacy(fn,idx):
    name,m,_,_=load(SRC+fn)[0][idx]; parts=m.split(only_watertight=False)
    m=max(parts,key=lambda q:q.volume) if len(parts)>1 else m
    m=m.copy(); m.apply_translation(-np.append(m.bounds.mean(0)[:2],m.bounds[0][2])); return (re.sub(r'_\d+$','',name),m)
cp=[(k,coupon.to_tm(m)) for k,m in coupon.pieces().items()]
cx=[(k,coupon.to_tm(m)) for k,m in coupon.extras().items()]
write('00_FIT_COUPON_print_before_big_plates','00 Fit coupon r8 - print first',cp,LIGHT,0,'00_FIT_COUPON_print_before_big_plates.3mf')
write('00c_FIT_COUPON_snap_and_thread_extras','00c Fit coupon extras - snap + thread',cx,LIGHT,0,'00_FIT_COUPON_print_before_big_plates.3mf')
shutil.copy(SRC+'00b_LOCK_BAND_ONLY_retest.3mf',OUT); shutil.copy(SRC+'01r_REPRINT_socket_only.3mf',OUT); shutil.copy(SRC+'02_base.3mf',OUT); shutil.copy(SRC+'08b_cord_clamp_rim_saddle.3mf',OUT)
write('01_fit_test_PRINT_FIRST','01 Fit test (legacy)',[('fittest_spigot',M('fittest_spigot')),('fittest_socket',M('fittest_socket')),legacy('01_fit_test_PRINT_FIRST.3mf',2),legacy('01_fit_test_PRINT_FIRST.3mf',3)],LIGHT,0,'01_fit_test_PRINT_FIRST.3mf')
write('03_brace_frame','03 Brace frame',n('brace_frame',1),LOAD,1.5,'03_brace_frame.3mf')
write('04_hub_ring_links_carriers_leg_plugs','04 Hub, hub ring, links, carriers, leg plugs',n('brace_hub_upside_down',1)+n('brace_hub_ring',1)+n('brace_link',4)+n('brace_carrier_on_side',4)+n('leg_plug_inner',4)+n('leg_plug_outer',4),LOAD,0,'04_hub_links_carriers_leg_plugs.3mf')
write('05_hub_collar_overflow_crown','05 Hub collar + overflow crown',n('hub_collar',1)+n('overflow_crown_upside_down',1),LIGHT,0,'05_hub_collar_overflow_crown.3mf')
write('06a_pump_cradle_ONE_fit_check','06a One pump cradle - fit check',n('pump_cradle_A',1),LOAD,0,'06a_pump_cradle_ONE_fit_check.3mf')
write('06b_pump_cradles_other_3','06b Other 3 pump cradles',n('pump_cradle_A',1)+n('pump_cradle_B',2),LOAD,0,'06b_pump_cradles_other_3.3mf')
write('07_overflow_kit','07 Overflow kit',[(b,M(b)) for b in ('overflow_insert_core_S_1.1-1.3in','overflow_insert_core_L_1.3-1.6in','overflow_washer_S','overflow_washer_L','overflow_wingnut','overflow_centre_adapter','nozzle_insert_19mm','nozzle_insert_19mm','nozzle_insert_25mm','nozzle_insert_25mm','bushing_41.3mm')],LIGHT,0,'07_overflow_kit.3mf')
write('08a_starboard_plate_posts_x4','08a StarBoard plate posts',[('plate_post_X_end',M('post_x'))]*2+[('plate_post_Y_end',M('post_y'))]*2,LOAD,0,'08a_starboard_plate_posts_x4.3mf')
for num,base,pn in (('09','pvc_foot_lower_tube','PVC tube foot'),('10','pvc_head_lower_tube','PVC tube head'),('11','tube_upper_186_weirs','Upper tube')):
    old={'09':'09_pvc_tube_feet_x4.3mf','10':'10_pvc_tube_heads_x4.3mf','11':'11_upper_tubes_x4.3mf'}[num]
    short={'09':'pvc_tube_foot','10':'pvc_tube_head','11':'upper_tube'}[num]
    write(f'{num}a_{short}_ONE_first',f'{num}a One {pn.lower()} first',n(base,1),LIGHT,5,old)
    write(f'{num}b_'+{'09':'pvc_tube_feet','10':'pvc_tube_heads','11':'upper_tubes'}[num]+'_other_3',f'{num}b Other 3: {pn.lower()}',n(base,3),LIGHT,5,old)
