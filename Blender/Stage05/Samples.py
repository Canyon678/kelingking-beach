"""Two (maximum) noon samples via Blender Lab MCP. Reload the saved file afterwards.
Supply run_id and frames. Log events with wall time for alignment to GPU counters.
"""
import bpy
from pathlib import Path
import json
import time
import traceback
s=bpy.context.scene
r=s.render
c=s.cycles
state=bpy.app.driver_namespace
assert not bpy.app.is_job_running('RENDER') and not state.get('S05busy')
assert 'Stage05' in bpy.data.filepath and s.name.endswith('05 • 03 Noon')
assert not bpy.data.is_dirty, 'Use a freshly opened animation copy'
assert run_id.isalnum() and 1<=len(frames)<=2 and len(set(frames))==len(frames)
assert all(1<=i<=192 for i in frames)
assert not any(n.bl_idname=='CompositorNodeOutputFile' for t in bpy.data.node_groups for n in t.nodes)
assert not s.compositing_node_group and not r.film_transparent and not r.use_border
assert s.camera.name=='CAM | Kelingking • locked' and s.camera.data.sensor_fit=='HORIZONTAL'
assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
assert r.engine=='CYCLES' and c.device=='GPU' and c.samples==128 and abs(c.adaptive_threshold-.008)<1.e-6
assert c.use_denoising and c.denoiser=='OPENIMAGEDENOISE' and not c.use_animated_seed and c.seed==5974
assert r.use_compositing and (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,50)
assert tuple(s['margin_1080_px'])==(40,16)
p=bpy.context.preferences.addons['cycles'].preferences
assert any(d.type=='OPTIX' and d.use for d in p.get_devices_for_type('OPTIX'))
root=Path(bpy.path.abspath('//../Cache/Stage05')).resolve()/run_id
root.mkdir(exist_ok=False)
names=['Full','Foreground','Land','Coast','Ocean','Sky','Composite']
queue=[(f,i) for f in frames for i in range(7)]
main=s.camera
handles=main.copy()
handles.data=main.data.copy()
handles.name='S05 | Test • border'
handles.data.lens=main.data.lens*1920/2000
next(k for k in s.collection.children if k.name.startswith('05')).objects.link(handles)
orig=(p.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec)
events=[]
state['S05samples']=events
state['S05busy']=True
def path(f,i):
    return root/f'03_Noon_1080p_{names[i]}_{f:04d}.exr'

def record(**values):
    events.append(dict(time=time.time(),**values))
    with (root/'samples.jsonl').open('a',encoding='utf8') as out:
        out.write(json.dumps(events[-1],ensure_ascii=False)+'\n')

def restore():
    s.compositing_node_group=None
    s.camera=main
    r.resolution_x,r.resolution_y=3840,2160
    r.film_transparent=False
    p.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec=orig
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='16'
    for j,v in enumerate(s.view_layers):
        v.use=j==0
    s.frame_set(1)
    state['S05busy']=False

def composite(f):
    group=bpy.data.node_groups['S03 | Noon • recombine plates']
    tree=bpy.data.node_groups.new('S05 • Sample '+str(f),'CompositorNodeTree')
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    out=tree.nodes.new('NodeGroupOutput')
    mix=tree.nodes.new('CompositorNodeGroup')
    mix.node_tree=group
    tree.links.new(mix.outputs[0],out.inputs[0])
    for j in range(1,6):
        im=bpy.data.images.load(str(path(f,j)),check_existing=False)
        assert im.is_float and tuple(im.size)==(2000,1112) and im.channels==4 and im.alpha_mode=='PREMUL'
        node=tree.nodes.new('CompositorNodeImage')
        node.image=im
        tree.links.new(node.outputs['Image'],mix.inputs[j-1])
    assert not any(n.type=='R_LAYERS' for n in tree.nodes)
    s.compositing_node_group=tree

def stop():
    error=traceback.format_exc()
    restore()
    record(event='error',detail=error)

def launch():
    try:
        f,i=queue[0]
        dest=path(f,i)
        assert not dest.exists() and not bpy.app.is_job_running('RENDER')
        record(event='begin',frame=f,layer=names[i])
        s.compositing_node_group=None
        s.camera=main if i==0 else handles
        # Only overscan plates use an expanded gate, same central pixel rays.
        r.resolution_x,r.resolution_y=(3840,2160) if i==0 else (4000,2224)
        if s.frame_current!=f:
            s.frame_set(f)
        r.film_transparent=i in (1,2,3,4)
        for j,v in enumerate(s.view_layers):
            v.use=j==(i if i<6 else 0)
        if i==6: composite(f)
        r.filepath=str(dest)
        op=bpy.ops.render.render('INVOKE_DEFAULT',write_still=True)
        assert 'RUNNING_MODAL' in op,op
        bpy.app.timers.register(finish,first_interval=.35)
    except Exception:
        stop()

def finish():
    if bpy.app.is_job_running('RENDER'): return .15
    try:
        f,i=queue[0]
        dest=path(f,i)
        with dest.open('rb') as file:
            assert file.read(4)==bytes.fromhex('762f3101')
        record(event='end',frame=f,layer=names[i],seconds=round(time.time()-events[-1]['time'],3),size=dest.stat().st_size)
        queue.pop(0)
        if queue:
            bpy.app.timers.register(launch,first_interval=.25)
        else:
            restore()
            record(event='done')
    except Exception:
        stop()

record(event='ready',version=bpy.app.version_string,device='OPTIX',samples=c.samples,
       denoise=c.denoiser,threshold=c.adaptive_threshold,seed=c.seed,frames=frames,
       handles=[40,16],persistent=True,source=Path(bpy.data.filepath).name)
p.compute_device_type='OPTIX'
r.use_persistent_data=True
r.image_settings.file_format='OPEN_EXR'
r.image_settings.color_mode='RGBA'
r.image_settings.color_depth='16'
r.image_settings.exr_codec='ZIP'
launch()
result=dict(path=str(root),log=events)
