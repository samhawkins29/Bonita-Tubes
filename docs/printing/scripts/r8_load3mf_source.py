import zipfile,re,json,numpy as np,trimesh,glob,os
D='/mnt/project-files/tuna-tubes/pro-v1-bambu-projects/'
def load(path):
    z=zipfile.ZipFile(path)
    cfg=z.read('Metadata/model_settings.config').decode()
    names=dict()
    for m in re.finditer(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"/>(.*?)</object>',cfg,re.S):
        names[int(m.group(1))]=(m.group(2),m.group(3))
    main=z.read('3D/3dmodel.model').decode()
    items={int(a):[float(x) for x in t.split()] for a,t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"',main)}
    comps={int(o):p for o,p in re.findall(r'<object id="(\d+)"[^>]*>\s*<components>\s*<component p:path="([^"]+)"',main)}
    out=[]
    for oid,p in comps.items():
        s=z.read(p[1:]).decode()
        V=np.array([[float(a),float(b),float(c)] for a,b,c in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s)])
        T=np.array([[int(a),int(b),int(c)] for a,b,c in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',s)])
        out.append((names[oid][0],trimesh.Trimesh(V,T,process=True),items[oid],names[oid][1]))
    return out, json.loads(z.read('Metadata/project_settings.config'))
if __name__=='__main__':
    for f in sorted(glob.glob(D+'*.3mf')):
        objs,c=load(f)
        print('\n##',os.path.basename(f))
        for n,m,t,meta in objs:
            brim=re.findall(r'brim_\w+" value="([^"]*)"',meta)
            print(f'  {n:45s} ext {np.round(m.extents,1).tolist()} z0 {m.bounds[0][2]:.2f} wt {m.is_watertight} brim {brim}')
    for k in ['elefant_foot_compensation','filament_shrink','filament_shrinkage_compensation_z','xy_hole_compensation','xy_contour_compensation','layer_height','initial_layer_print_height','initial_layer_line_width','brim_type','brim_width','brim_object_gap','precise_outer_wall','wall_sequence','outer_wall_line_width','slice_closing_radius','resolution','enable_arc_fitting','precise_z_height','textured_plate_temp_initial_layer','nozzle_temperature','seam_position','wall_generator','elefant_foot_compensation_layers','top_surface_pattern','ironing_type','small_perimeter_speed','filament_flow_ratio','enable_overhang_speed','overhang_reverse','detect_thin_wall','enable_support','bridge_flow','thick_bridges','max_bridge_length','seam_slope_type','wipe_speed','filament_retraction_length','chamber_temperatures','hole_to_polyhole','initial_layer_speed']:
        print(k, c.get(k))
