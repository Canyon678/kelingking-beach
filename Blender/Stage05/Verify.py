"""MCP only. Read back the five environments, test evaluated meshes and both seam tangents."""
import bpy
import math
import numpy as np
from pathlib import Path
from mathutils import Vector
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage05')
assert not bpy.app.is_job_running('RENDER')
win=bpy.context.window
s=win.scene
assert '05 • 03 Noon' in s.name
assert len(bpy.data.scenes)==5 and all(sc.use_fake_user for sc in bpy.data.scenes)
assert not any(n.bl_idname=='CompositorNodeOutputFile' for g in bpy.data.node_groups for n in g.nodes)
assert bpy.data.node_groups['S03 | Noon • recombine plates'].use_fake_user
assert (s.frame_start,s.frame_end,s.frame_step,s.render.fps,s.render.fps_base)==(1,192,1,24,1.)
assert list(s['margin_1080_px'])==[40,16]
assert len({sc.world for sc in bpy.data.scenes})==5
env={}
original=None
cam=s.camera
assert cam.name=='CAM | Kelingking • locked' and all(cam.lock_location) and all(cam.lock_rotation)
assert not cam.animation_data and not cam.data.animation_data
assert abs(cam.data.lens-19.96875)<.00001 and cam.data.sensor_width==36 and not (cam.data.shift_x or cam.data.shift_y)
try:
    for idx,period in enumerate(('Dawn','Sunrise','Noon','Sunset','Night'),1):
        sc=next(sc for sc in bpy.data.scenes if sc.name.endswith(f'{idx:02d} {period}'))
        win.scene=sc
        bpy.context.view_layer.update()
        assert sc.camera==cam and sc.frame_current==1
        assert sc.compositing_node_group is None
        r=sc.render
        assert r.engine=='CYCLES' and (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,50)
        assert sc.cycles.samples==128 and abs(sc.cycles.adaptive_threshold-.008)<1.e-5
        assert sc.cycles.use_denoising and sc.cycles.denoiser=='OPENIMAGEDENOISE'
        assert sc.cycles.seed==5974 and not sc.cycles.use_animated_seed
        assert sc.view_settings.look=='AgX - Medium High Contrast'
        assert r.filepath.replace(chr(92),'/').startswith('//../Previews/Stage0'+('5/' if sc==s else '4/'))
        assert not r.film_transparent and not r.use_border
        assert r.image_settings.file_format=='PNG' and r.image_settings.color_depth=='16'
        assert [v.use for v in sc.view_layers]==[True,False,False,False,False,False]
        assert sc.view_layers[0].use_pass_cryptomatte_object
        for i,v in enumerate(sc.view_layers):
            assert v.material_override is None and (i==5 or v.use_pass_z)
            for c in v.layer_collection.children:
                j=int(c.name[:2])
                assert c.exclude==(i==5 and j in (1,2,3,4))
                assert c.indirect_only==((i==1 and j in (2,3,4)) or (i in (2,3,4) and j==1))
                assert c.holdout==(i in (2,3,4) and j in (2,3,4) and i!=j)
            assert all('S04 '+k in v for k in ('Haze','Marine','Density','Glint','Spray','Backlight','Inward','Halo','Twilight'))
        lamp,=[o for o in sc.objects if o.type=='LIGHT']
        assert not lamp.animation_data and not lamp.data.animation_data
        axis=lamp.matrix_world.to_quaternion() @ Vector((0.,0.,1.))
        az=math.degrees(math.atan2(axis.x,axis.y))%360
        alt=math.degrees(math.asin(axis.z))
        assert (axis+Vector(sc.view_layers[0]['S04 Inward'])).length<.00001
        assert abs(alt-[-5,8.5,56.395,5.6,10.65][idx-1])<.001
        assert abs(az-[193,188,129.779,12,338][idx-1])<.001
        assert Path(bpy.path.abspath(sc['reference'])).is_file() and Path(bpy.path.abspath(sc['source_secondary'])).is_file()
        if sc!=s:
            shared={o for o in sc.objects if o.type!='LIGHT'}
            if original is None: original=shared
            assert original==shared and len(shared)==50 and not sc.world.node_tree.animation_data
            assert all(not ob.data.shape_keys for ob in shared if ob.type=='MESH')
        else:
            assert abs(lamp.data.energy-6.2)<1.e-5 and abs(sc.view_settings.exposure-.047)<1.e-5
        env[period]=[len(sc.objects),round(az,3),round(alt,3),round(lamp.data.energy,6)]
finally:
    win.scene=s
    bpy.context.view_layer.update()
moving=[o for o in s.objects if o.type=='MESH' and o.data.shape_keys]
sea=next(o for o in moving if o.name.startswith('Ocean'))
spray=[o for o in moving if o.name.startswith('Spray')]
plants=[o for o in moving if 'Wind flex' in o.data.attributes]
assert len(plants)==24 and len(spray)>=20 and not set(moving)&original
assert len(set(s.objects)&original)==25
trees=[s.world.node_tree,sea.active_material.node_tree]
assert all(t.animation_data for t in trees)
assert all(any(n.label==k for n in trees[1].nodes) for k in ('Sky and cliff reflection','S05 • swash and drawdown','Fresnel • 1.333','Swell trains'))
curves=[f for a in trees+[o.data.shape_keys for o in moving] for f in a.animation_data.drivers]
assert all(f.driver.is_simple_expression and not f.mute for f in curves)
fixed={}
samples={}
for o in moving:
    samples[o.name]=np.linspace(0,len(o.data.vertices)-1,431,dtype=int)
    if o in plants:
        flex=np.empty(len(o.data.vertices),'f')
        o.data.attributes['Wind flex'].data.foreach_get('value',flex)
        fixed[o.name]=np.where(flex==0)[0]
def read(m):
    a=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',a.ravel())
    return a
def snap(f):
    s.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    assert all(d.driver.is_valid for d in curves)
    pos={}
    for ob in moving:
        a=read(ob.evaluated_get(deps).data)
        assert np.isfinite(a).all()
        if ob in plants:
            ix=fixed[ob.name]
            assert np.array_equal(a[ix],read(ob.data)[ix])
        pos[ob.name]=a[samples[ob.name]]
    sockets=np.array([t.path_resolve(d.data_path) for t in trees for d in t.animation_data.drivers])
    return pos,sockets
try:
    pairs=[]
    for f in (0,1,2):
        a,x=snap(f)
        b,y=snap(f+192)
        assert np.allclose(x,y,atol=1.e-6)
        err=max(float(np.max(np.abs(a[k]-b[k]))) for k in a)
        assert err<.0001,(f,err)
        pairs.append((a,b,err))
    def vel(i,k):
        return 12*(pairs[2][i][k]-pairs[0][i][k])
    dv=max(float(np.abs(vel(0,k)-vel(1,k)).max()) for k in pairs[0][0])
    assert dv<.002
    rest=pairs[1][0]
    moved={}
    for f in (15,42,71,105,145,174):
        pos,signals=snap(f)
        for k,v in pos.items():
            tag=k.split(' ')[0]
            moved[tag]=max(moved.get(tag,0.),float(np.linalg.norm(v-rest[k],axis=1).max()))
    assert min(moved.values())>.001
finally:
    s.frame_set(1)
test=Path(bpy.path.abspath('//Stage01_Verify.py'))
scope={}
exec(compile(test.read_text(encoding='utf-8-sig'),str(test),'exec'),scope)
result=dict(environments=env,drivers=len(curves),objects=len(moving),fixed=sum(len(i) for i in fixed.values()),
            max_position_error_m=max(pair[2] for pair in pairs),max_velocity_error_mps=dv,
            sampled_peak_change_m=moved,views=scope['result']['view_checks'])
