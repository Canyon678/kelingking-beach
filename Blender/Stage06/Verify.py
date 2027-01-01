"""Read back Stage06 via official Blender Lab MCP with no render job active."""
import bpy
import math
import numpy as np
from pathlib import Path
from mathutils import Vector
assert 'Stage06' in bpy.data.filepath and not bpy.app.is_job_running('RENDER')
win=bpy.context.window
start=win.scene
cam=start.camera
assert cam.name=='CAM | Kelingking • locked' and all(cam.lock_location) and all(cam.lock_rotation)
assert not cam.animation_data and not cam.data.animation_data
assert not any(n.bl_idname=='CompositorNodeOutputFile' for g in bpy.data.node_groups for n in g.nodes)
assert bpy.data.node_groups['S03 | Noon • recombine plates'].use_fake_user
scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==len(set(sc.world for sc in scenes))==5
shared={o for o in start.objects if o.type!='LIGHT'}
sea=next(o for o in shared if o.name.startswith('Ocean'))
assert sea.active_material.name.startswith('S05')
moving=sorted([o for o in shared if o.type=='MESH' and o.data.shape_keys],key=lambda o:o.name)
assert len(shared)==77 and len(moving)==52
assert sum(o.name.startswith('Spray') for o in shared)==27
assert sum(o.type=='MESH' and 'Wind flex' in o.data.attributes for o in shared)==24
assert all(o.data.shape_keys.animation_data for o in moving)
expected=['Dawn','Sunrise','Noon','Sunset','Night']
phase={}
summary={}
def sample(sc,f):
    sc.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    pos=[]
    for o in moving:
        v=o.evaluated_get(deps).data.vertices
        pos.extend(tuple(v[i].co) for i in range(0,len(v),max(1,len(v)//101)))
    signals=[tree.path_resolve(curve.data_path) for tree in (sc.world.node_tree,sea.active_material.node_tree)
             for curve in tree.animation_data.drivers]
    a=np.array(pos)
    b=np.array(signals)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    return a,b
try:
    for i,sc in enumerate(scenes):
        win.scene=sc
        bpy.context.view_layer.update()
        name=expected[i]
        assert sc.name==f'Kelingking | 06 • {i+1:02d} {name}'
        assert sc.camera==cam and sc.use_fake_user and sc.compositing_node_group is None
        assert len(sc.objects)==78 and {o for o in sc.objects if o.type!='LIGHT'}==shared
        assert tuple(sc['margin_1080_px'])==(40,16) and sc['motion_seed']==55974
        assert sc.frame_current==1 and (sc.frame_start,sc.frame_end,sc.frame_step)==(1,192,1)
        r=sc.render
        assert (r.engine,r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,r.fps_base)==('CYCLES',3840,2160,50,24,1.)
        assert r.filepath.replace(chr(92),'/')==f'//../Previews/Stage06/{i+1:02d}_{name}_1080p_'
        assert r.image_settings.file_format=='PNG' and r.image_settings.color_depth=='16'
        assert sc.cycles.seed==5974 and sc.cycles.samples==128 and sc.cycles.use_denoising
        assert sc.cycles.denoiser=='OPENIMAGEDENOISE' and abs(sc.cycles.adaptive_threshold-.008)<1.e-6
        assert not sc.cycles.use_animated_seed and not r.use_border and not r.film_transparent
        assert sc.view_settings.look=='AgX - Medium High Contrast'
        assert [v.use for v in sc.view_layers]==[True,False,False,False,False,False]
        assert sc.view_layers[0].use_pass_cryptomatte_object
        for k,v in enumerate(sc.view_layers):
            assert v.material_override is None and (k==5 or v.use_pass_z)
            for c in v.layer_collection.children:
                j=int(c.name[:2])
                assert c.exclude==(k==5 and j in range(1,5))
                assert c.holdout==(k in range(2,5) and j in range(2,5) and k!=j)
                assert c.indirect_only==((k==1 and j in range(2,5)) or (k in range(2,5) and j==1))
            for key in ('Haze','Marine','Density','Glint','Spray','Backlight','Inward','Halo','Twilight'):
                assert 'S04 '+key in v
                assert np.allclose(v['S04 '+key],sc.view_layers[0]['S04 '+key])
        lamp,=[o for o in sc.objects if o.type=='LIGHT']
        vec=lamp.matrix_world.to_quaternion() @ Vector((0,0,1))
        assert not lamp.animation_data and not lamp.data.animation_data
        assert (vec+Vector(sc.view_layers[0]['S04 Inward'])).length<1.e-5
        az=math.degrees(math.atan2(vec.x,vec.y))%360
        alt=math.degrees(math.asin(vec.z))
        assert abs(az-[193,188,129.779,12,338][i])<.001
        assert abs(alt-[-5,8.5,56.395,5.6,10.65][i])<.001
        assert abs(sc.view_settings.exposure-[2.8,1.15,.047,1.35,6.75][i])<1.e-5
        assert abs(lamp.data.energy-[0,2.469426,6.2,1.459326,.00118][i])<1.e-5
        labels={n.label for n in sc.world.node_tree.nodes}
        assert ('Fixed stellar sphere' in labels)==(i==4)
        assert ('Apparent disc' in labels)==(i>=3)
        assert all('S05 flow • '+l in labels for l in ('Cloud self-shadow','Cumulus • silver lining','Cirrus • sheared ice'))
        assert all(Path(bpy.path.abspath(sc[k])).is_file() for k in ('reference','source_secondary'))
        tracks=[sc.world.node_tree,sea.active_material.node_tree]+[ob.data.shape_keys for ob in moving]
        drivers=[d for t in tracks for d in t.animation_data.drivers]
        assert len(drivers)==351
        snaps={}
        for frame in (0,1,2,65,97,150,192,193,194):
            pos,values=sample(sc,frame)
            assert all(not d.mute and d.driver.is_valid and d.driver.is_simple_expression for d in drivers)
            if frame not in phase: phase[frame]=pos,values
            ref,sig=phase[frame]
            assert np.array_equal(pos,ref) and np.allclose(sig,values,atol=1.e-6),(name,frame)
            snaps[frame]=pos
        assert not np.array_equal(snaps[1],snaps[65])
        dp=max(np.abs(snaps[f]-snaps[f+192]).max() for f in (0,1,2))
        dv=np.abs((snaps[2]-snaps[0])-(snaps[194]-snaps[192])).max()*12
        assert dp==0 and dv==0
        sc.frame_set(1)
        summary[name]=dict(az=round(az,3),alt=round(alt,3),ev=round(sc.view_settings.exposure,3),
                         samples=len(pos),position=float(dp),velocity=float(dv),drivers=len(drivers))
finally:
    for sc in scenes:
        if sc.frame_current!=1:sc.frame_set(1)
    win.scene=start
    bpy.context.view_layer.update()
test=Path(bpy.path.abspath('//Stage01_Verify.py'))
scope={}
exec(compile(test.read_text(encoding='utf-8-sig'),str(test),'exec'),scope)
result=dict(scenes=summary,shared=len(shared),views=scope['result']['view_checks'])
