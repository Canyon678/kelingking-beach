"""Read-only Stage 03 checks. Run through Blender Lab MCP in the noon file."""
import math
from pathlib import Path
import bpy
import numpy as np

s = bpy.context.scene
folder = Path(bpy.path.abspath('//'))
assert s.name=='Kelingking | 03 • Noon'
assert not bpy.app.is_job_running('RENDER') and s.camera.name=='CAM | Kelingking • locked'
assert not s.camera.data.shift_x and not s.camera.data.shift_y and s.frame_current==1
assert s.render.filepath.replace(chr(92),'/').startswith('//../Previews/Stage03/')
assert s.render.image_settings.file_format=='PNG' and not s.render.film_transparent
assert not s.animation_data and s.cycles.seed==5974 and s.cycles.samples==128
assert s.view_settings.look=='AgX - Medium High Contrast'
assert abs(s.view_settings.exposure-.047)<1e-5
assert s.world.name.startswith('S03 | Trade wind')
sun = s.objects['Noon • southeast sun']
assert sun.data.type=='SUN' and abs(sun.data.energy-6.2)<1e-5
assert abs(math.degrees(sun.data.angle)-1.56)<1e-4
assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
assert s.view_layers[0].use_pass_cryptomatte_object
assert all(v.use_pass_z for v in list(s.view_layers)[:5])
for i,v in enumerate(s.view_layers):
    assert v.material_override is None
    for c in v.layer_collection.children:
        j = int(c.name[:2])
        assert c.exclude==(i==5 and j in range(1,5))
        assert c.holdout==(i in range(2,5) and j in range(2,5) and i!=j)
        assert c.indirect_only==((i==1 and j in range(2,5)) or (i in range(2,5) and j==1))
tree = bpy.data.node_groups['S03 | Noon • recombine plates']
assert tree.use_fake_user
assert sum(n.bl_idname=='CompositorNodeAlphaOver' for n in tree.nodes)==2
assert not any(n.bl_idname=='CompositorNodeOutputFile' for n in tree.nodes)
for k in ('reference','source_secondary'):
    assert Path(bpy.path.abspath(s[k])).is_file()

# All three cameras, the channel, horizon, beach widths, blind margins and silhouettes.
scope = {}
test = folder/'Stage01_Verify.py'
exec(compile(test.read_text(encoding='utf-8-sig'),str(test),'exec'),scope)
result = scope['result']
assert len(s.objects)==51
assert max(result['max_xy_px'][k][0] for k in ['Shoots','Twigs','Thicket'])<40
assert max(result['max_xy_px'][k][1] for k in ['Shoots','Twigs','Thicket'])<16


def attribute(me,k,limit=1):
    a = me.attributes[k]
    assert a.domain=='POINT' and a.data_type=='FLOAT'
    f = np.empty(len(me.vertices),'f')
    a.data.foreach_get('value',f)
    assert np.isfinite(f).all() and f.max()>f.min()
    if limit:
        assert -.00001<=f.min() and f.max()<=limit+.00001
    return f


count = faces = anchors = crowns = ledges = guides = 0
for ob in s.objects:
    if ob.type!='MESH':
        continue
    me = ob.data
    kind = ob.name.split()[0]
    if kind not in ('Shelf','Crevice'):
        count += len(me.vertices)
        faces += len(me.polygons)
    if kind=='Tide':
        assert ob.hide_viewport and ob.hide_render
        guides += 1
        continue
    assert all(m.name.startswith('S03 |') for m in me.materials)
    if kind in ('Cape','Stack','Ridge','East','Far'):
        assert 'Karst' in me.color_attributes
        for k in ('Scrub cover','Runoff','Seams','Intertidal'):
            attribute(me,k)
        assert np.ptp(attribute(me,'Limestone dip',None))>10
    if kind=='Ledge':
        assert ob['on_surface'] in s.objects
        ledges += ob['outcrops']
    if kind in ('Thicket','Twigs','Shoots','Scrub','Heather'):
        flex = attribute(me,'Wind flex')
        if kind in ('Twigs','Shoots'):
            assert ob['attached_to'] in s.objects and attribute(me,'Parent twig',127).max()<128
        if kind in ('Scrub','Heather'):
            assert ob['on_surface'] in s.objects and flex.min()==0
            crowns += ob.get('crowns',0)
        if kind=='Thicket':
            assert set(np.unique(attribute(me,'Habit',4)))==set(range(5))
            pin = ob.vertex_groups['Root • pin'].index
            roots = [v.index for v in me.vertices if any(g.group==pin and g.weight>.999 for g in v.groups)]
            assert roots and flex[roots].max()==0 and flex.max()>.9
            anchors += len(roots)
    if kind=='Crevice':
        assert ob['on_surface'] in s.objects and len(me.vertices)==ob['tufts']*36
        assert 'Canopy' in me.color_attributes
        assert attribute(me,'Wind flex')[::4].max()==0
        roots = scope['positions'](ob)[::36]
        assert roots[:,2].min()>0 and np.isfinite(roots).all()
        surface = s.objects[ob['on_surface']]
        for root in roots[::25]:
            ok,loc,normal,idx = surface.closest_point_on_mesh(root)
            assert ok and np.linalg.norm(np.array(loc)-root)<.0001
    if kind=='Beach':
        attribute(me,'Shore wash')
    if kind=='Ocean':
        for k in ('Break zone','Lagoon','Foam potential','Windward','Crest coverage','Entrained air'):
            attribute(me,k)
        for k,limit in [('Rock distance',104),('Swash distance',199)]:
            d = attribute(me,k,limit)
            assert d.min()<1 and d.max()>80
        pos = scope['positions'](ob)
        assert np.allclose(pos[:,2],attribute(me,'Rest water level',None))
        depth = attribute(me,'Optical depth m',52)
        assert .08<depth.min()<.12 and depth.max()>51
        nodes = me.materials[0].node_tree.nodes
        ref = next(n for n in nodes if n.bl_idname=='ShaderNodeBsdfRefraction')
        assert abs(ref.inputs['IOR'].default_value-1.333)<1e-5
        assert any(n.bl_idname=='ShaderNodeFresnel' for n in nodes)
        assert any(n.bl_idname=='ShaderNodeBsdfAnisotropic' for n in nodes)
    if kind=='Shelf':
        assert len(me.polygons)==541896 and scope['positions'](ob)[:,2].max()<-.30
assert (count,faces,anchors,crowns,ledges,guides)==(4322404,4009101,1140,25910,1973,10)
tufts = sum(o.get('tufts',0) for o in s.objects if o.name.startswith('Crevice |'))
assert tufts==4146
result['stage03'] = dict(original_vertices=count,original_faces=faces,pins=anchors,tufts=tufts,
    crowns=crowns,outcrops=ledges,depth_m=[float(depth.min()),float(depth.max())],
    sun_elevation=round(90-math.degrees(sun.rotation_euler.x),3),layer_group=tree.name)
