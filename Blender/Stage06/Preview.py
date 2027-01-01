"""Cycles preview queue through Blender Lab MCP. Fixed 20%, no noon, no HD."""
from pathlib import Path
import time
import json
import traceback
import bpy
assert 'Stage06' in bpy.data.filepath and not bpy.app.is_job_running('RENDER')
assert not any(n.bl_idname=='CompositorNodeOutputFile' for t in bpy.data.node_groups for n in t.nodes)
win=bpy.context.window
original=win.scene
state=bpy.app.driver_namespace
assert not state.get('S06busy')
prefs=bpy.context.preferences.addons['cycles'].preferences
assert any(d.use and d.type=='OPTIX' for d in prefs.get_devices_for_type('OPTIX'))
device=prefs.compute_device_type
root=Path(bpy.path.abspath('//../Cache/Stage06')).resolve()
assert run_id.isalnum() and len(set(periods))==len(periods) and set(periods)<={1,2,4,5}
base=root/run_id
base.mkdir(exist_ok=False)
queue=[]
for i in periods:
    s=sorted(bpy.data.scenes,key=lambda sc:sc.name)[i-1]
    assert s.name.startswith(f'Kelingking | 06 • {i:02d} ')
    assert len(s.objects)==78 and s.use_fake_user and s.camera.name=='CAM | Kelingking • locked'
    assert (s.frame_start,s.frame_end,s.frame_step,s.frame_current)==(1,192,1,1)
    r,c=s.render,s.cycles
    assert (r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,r.fps_base)==(3840,2160,50,24,1.)
    assert not s.compositing_node_group and not r.film_transparent and not r.use_border
    assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
    assert r.engine=='CYCLES' and c.device=='GPU' and c.use_denoising and not c.use_animated_seed
    assert r.image_settings.file_format=='PNG' and r.image_settings.color_depth=='16'
    assert c.samples==128 and c.seed==5974 and c.denoiser=='OPENIMAGEDENOISE'
    assert r.filepath.replace(chr(92),'/').startswith('//../Previews/Stage06/')
    stem=s.name.split(' • ')[1].replace(' ','_')
    folder=base/stem
    folder.mkdir()
    queue.append((s,stem,folder,{1:16,2:16,4:24,5:32}[i]))
state['S06busy']=True
state['S06log']=[]
active={}
def event(status,**extra):
    row=dict(status=status,at=time.time(),**extra)
    state['S06log'].append(row)
    with (base/'queue.jsonl').open('a',encoding='utf8') as log:
        log.write(json.dumps(row,ensure_ascii=False)+'\n')
def restore():
    if 'settings' in active:
        sc=active['scene']
        r,c=sc.render,sc.cycles
        (c.samples,c.use_adaptive_sampling,r.resolution_percentage,r.filepath,r.use_persistent_data,
         r.image_settings.color_depth,r.image_settings.compression,sc.frame_end)=active.pop('settings')
        sc.frame_set(1)
    prefs.compute_device_type=device
def stop():
    error=traceback.format_exc()
    restore()
    win.scene=original
    event('stopped',error=error)
    state['S06busy']=False
def launch():
    try:
        sc,stem,folder,spp=queue[0]
        assert not bpy.app.is_job_running('RENDER') and not list(folder.glob('*.png'))
        win.scene=sc
        r,c=sc.render,sc.cycles
        active['scene']=sc
        active['settings']=(c.samples,c.use_adaptive_sampling,r.resolution_percentage,r.filepath,r.use_persistent_data,
                            r.image_settings.color_depth,r.image_settings.compression,sc.frame_end)
        prefs.compute_device_type='OPTIX'
        c.samples=spp
        c.use_adaptive_sampling=False
        r.resolution_percentage=20
        r.image_settings.color_depth='8'
        r.image_settings.compression=12
        r.filepath=str(folder/(stem+'_####'))
        r.use_persistent_data=True
        sc.frame_end=193
        active['start']=time.time()
        event('render',scene=stem,samples=spp)
        op=bpy.ops.render.render('INVOKE_DEFAULT',animation=True,scene=sc.name)
        assert 'RUNNING_MODAL' in op,op
        bpy.app.timers.register(finish,first_interval=2.)
    except Exception:
        stop()
def finish():
    if bpy.app.is_job_running('RENDER'):
        return 1.
    try:
        sc,stem,folder,spp=queue[0]
        restore()
        for i in range(1,194):
            with (folder/f'{stem}_{i:04d}.png').open('rb') as f:
                assert f.read(26)[16:26]==bytes.fromhex('00000300000001b00802')
        event('complete',scene=stem,seconds=round(time.time()-active['start'],2),frames=193)
        queue.pop(0)
        if queue:
            bpy.app.timers.register(launch,first_interval=2.)
        else:
            win.scene=original
            state['S06busy']=False
            event('done')
    except Exception:
        stop()
launch()
result=dict(queue=[j[1] for j in queue],events=state['S06log'])
