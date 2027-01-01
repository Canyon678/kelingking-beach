"""Run once via Blender Lab MCP on a Stage06 save-as of approved Stage05_Noon."""
import bpy
from pathlib import Path

noon=bpy.context.scene
assert 'Stage06_' in bpy.data.filepath and noon.name=='Kelingking | 05 • 03 Noon'
assert len(bpy.data.scenes)==5 and not bpy.app.is_job_running('RENDER')
assert all(s.use_fake_user and s.camera==noon.camera for s in bpy.data.scenes)
assert all(s.world.users==1 and len(s.view_layers)==6 for s in bpy.data.scenes)
assert noon.frame_current==1 and len(noon.objects)==78
path=Path(bpy.path.abspath('//Stage05/Surf.py'))
source=path.read_text(encoding='utf-8-sig')
# Use only the original cloud builder and its constants. Do not rebuild the ocean.
cloud=source[source.index('def drive('):source.index('g=graph(water.active_material.node_tree)')]
assert cloud.rstrip().endswith('lay_out(sky,-8000)')
lib=Path(bpy.path.abspath('//Stage03/Graph.py'))
scope={}
exec(compile(lib.read_text(encoding='utf-8-sig'),str(lib),'exec'),scope)
shared=[c for c in noon.collection.children if c.name[:2] in ('01','02','03','04')]
assert len(shared)==4
for i,name in enumerate(['Dawn','Sunrise','Noon','Sunset','Night'],1):
    sc=next(s for s in bpy.data.scenes if s.name.endswith(' • %02d %s'%(i,name)))
    if sc!=noon:
        assert len(sc.objects)==51 and not sc.world.node_tree.animation_data
        for c in list(sc.collection.children):
            if c.name[:2] in ('01','02','03','04'):
                sc.collection.children.unlink(c)
        for c in shared:
            sc.collection.children.link(c)
        for j,v in enumerate(sc.view_layers):
            for c in v.layer_collection.children:
                k=int(c.name[:2])
                c.indirect_only=(j==1 and k in (2,3,4)) or (j in (2,3,4) and k==1)
                c.holdout=j in (2,3,4) and k in (2,3,4) and j!=k
                c.exclude=(j==5 and k in (1,2,3,4))
        scope['s']=sc
        exec(compile(cloud,str(path),'exec'),scope)
        sc.world.name='S06 | '+name+' • drifting trade clouds'
        sc['motion_seed']=noon['motion_seed']
        sc['shore_note']=noon['shore_note']
    sc.name=f'Kelingking | 06 • {i:02d} {name}'
    sc.frame_start,sc.frame_end,sc.frame_step=1,192,1
    sc.render.fps,sc.render.fps_base=24,1.
    sc.render.filepath=f'//../Previews/Stage06/{i:02d}_{name}_1080p_'
    sc.render.use_overwrite=False
    sc['handoff']='//../STAGE06.md'
    sc['review']='S06 | shared phase • frame 1–192 at 24 fps • frame 193 for closure only'
    sc['plates']='Full + Foreground, Land, Coast, Ocean, Sky • S03 recombine plates • 40/16 px'
    assert len(sc.objects)==78
    assert len(sc.world.node_tree.animation_data.drivers)==25
bpy.context.view_layer.update()
result={sc.name:(len(sc.objects),sc.world.name,sc.frame_end,sc.render.filepath) for sc in bpy.data.scenes}
