"""Run on the saved Stage 04 scenes through Blender Lab MCP. No renders or edits."""
from pathlib import Path
import math
import bpy
from mathutils import Vector

assert not bpy.app.is_job_running('RENDER')
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage04')
scenes = sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==5
window = bpy.context.window
start = window.scene
cam = start.camera
assert cam.name=='CAM | Kelingking • locked' and not cam.data.shift_x and not cam.data.shift_y
assert tuple(cam.rotation_euler)[1:]==(0.,0.)
assert not any(n.bl_idname=='CompositorNodeOutputFile' for g in bpy.data.node_groups for n in g.nodes)
assert bpy.data.node_groups['S03 | Noon • recombine plates'].use_fake_user
assert len({sc.world for sc in scenes})==len(scenes)
assert len({o.data for sc in scenes for o in sc.objects if o.type=='LIGHT'})==5
common = {o for o in start.objects if o.type!='LIGHT'}
assert len(common)==50
assert sum(o.get('tufts',0) for o in common)==4146
water = start.objects['Ocean | extended horizon'].data.materials[0].node_tree
assert any(n.type=='BSDF_REFRACTION' and abs(n.inputs['IOR'].default_value-1.333)<1e-5 for n in water.nodes)
assert all(any(n.label==tag for n in water.nodes) for tag in
           ('Sea glitter • footprint','Projected haze','Swell trains','Fresnel • 1.333'))
summary = {}
try:
    for i,(sc,period) in enumerate(zip(scenes,['Dawn','Sunrise','Noon','Sunset','Night'])):
        window.scene = sc
        bpy.context.view_layer.update()
        assert bpy.context.scene==sc and sc.camera==cam and sc.frame_current==1
        assert sc.name==f'Kelingking | 04 • {i+1:02d} {period}'
        assert len(sc.objects)==51 and {o for o in sc.objects if o.type!='LIGHT'}==common
        assert not sc.animation_data and not sc.world.animation_data
        assert not any(o.animation_data for o in sc.objects)
        assert sc.render.engine=='CYCLES' and sc.cycles.seed==5974
        assert sc.cycles.samples==128 and abs(sc.cycles.adaptive_threshold-.008)<.00001
        assert sc.cycles.use_denoising and sc.cycles.denoiser=='OPENIMAGEDENOISE'
        assert sc.view_settings.look=='AgX - Medium High Contrast'
        assert sc.render.filepath.replace(chr(92),'/').startswith('//../Previews/Stage04/')
        assert sc.render.image_settings.file_format=='PNG' and sc.render.image_settings.color_depth=='16'
        assert sc.compositing_node_group is None and not sc.render.film_transparent
        assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,50)
        assert [v.use for v in sc.view_layers]==[True,False,False,False,False,False]
        assert sc.view_layers[0].use_pass_cryptomatte_object
        assert all(v.use_pass_z for v in list(sc.view_layers)[:5])
        for k,v in enumerate(sc.view_layers):
            assert v.material_override is None
            for c in v.layer_collection.children:
                j = int(c.name[:2])
                assert c.exclude==(k==5 and j in range(1,5))
                assert c.holdout==(k in range(2,5) and j in range(2,5) and k!=j)
                assert c.indirect_only==((k==1 and j in range(2,5)) or (k in range(2,5) and j==1))
            for key in ('Haze','Marine','Density','Glint','Spray','Backlight','Inward','Halo','Twilight'):
                assert 'S04 '+key in v
        lamp = next(o for o in sc.objects if o.type=='LIGHT')
        assert lamp.data.type=='SUN' and not lamp.hide_render
        vec = lamp.matrix_world.to_quaternion() @ Vector((0.,0.,1.))
        assert (vec + Vector(sc.view_layers[0]['S04 Inward'])).length<.00001
        az = math.degrees(math.atan2(vec.x,vec.y))%360
        alt = math.degrees(math.asin(vec.z))
        expected = [-5.,8.5,56.395,5.6,10.65][i]
        assert abs(alt-expected)<.001
        assert (lamp.data.energy==0)==(i==0)
        assert sc.world.name.startswith('S04 | '+period)
        labels = {n.label for n in sc.world.node_tree.nodes}
        assert {'Sky • elevation','Trade wind • offset','Tower opacity','Integrated skylight'}<=labels
        assert ('Apparent disc' in labels)==(i>=3)
        assert ('Fixed stellar sphere' in labels)==(i==4)
        assert Path(bpy.path.abspath(sc['reference'])).is_file()
        assert Path(bpy.path.abspath(sc['source_secondary'])).is_file()
        summary[period] = [round(az,3),round(alt,3),round(lamp.data.energy,7),round(sc.view_settings.exposure,3)]
finally:
    window.scene = start

# Linked objects mean that the 3-camera projection check is common to all five views.
test = Path(bpy.path.abspath('//Stage01_Verify.py'))
scope = {}
exec(compile(test.read_text(encoding='utf-8-sig'), str(test), 'exec'),scope)
result = {'environments':summary,'shared':len(common),'geometry':scope['result']['view_checks'],
          'tops':scope['result']['tops'],'restored':window.scene.name}
