"""Still previews only, via Blender Lab MCP. Supply jobs=[(period,relative_png), ...]."""
import bpy
import time
import traceback
from pathlib import Path

root = Path(bpy.path.abspath('//../')).resolve()
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage04')
assert not bpy.app.is_job_running('RENDER')
assert not any(n.bl_idname=='CompositorNodeOutputFile' for t in bpy.data.node_groups for n in t.nodes)
assert len(bpy.data.scenes)==5
assert jobs and len({j[1] for j in jobs})==len(jobs)
p = bpy.context.preferences.addons['cycles'].preferences
assert any(d.use and d.type=='OPTIX' for d in p.get_devices_for_type('OPTIX'))
samples = globals().get('samples',128)
threshold = globals().get('threshold',.008)
state = bpy.app.driver_namespace
assert not state.get('S04_running',False)
log = []
queue = []
for idx,job in jobs:
    s = sorted(bpy.data.scenes,key=lambda sc:sc.name)[idx-1]
    assert s.name.startswith(f'Kelingking | 04 • {idx:02d} ')
    assert s.camera.name=='CAM | Kelingking • locked' and s.frame_current==1
    assert s.world.name.startswith('S04 |') and len([o for o in s.objects if o.type=='LIGHT'])==1
    r = s.render
    assert r.engine=='CYCLES' and s.cycles.device=='GPU' and s.cycles.seed==5974
    assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,50)
    assert not r.film_transparent and not r.use_border and s.compositing_node_group is None
    assert r.image_settings.file_format=='PNG' and r.image_settings.color_depth=='16'
    assert r.filepath.replace(chr(92),'/').startswith('//../Previews/Stage04/')
    assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
    dest = (root/job).resolve()
    assert dest.parent in [root/'Cache/Stage04',root/'Previews/Stage04']
    assert dest.parent.is_dir() and dest.suffix=='.png' and not dest.exists()
    queue.append((s,dest,r.filepath,s.cycles.samples,s.cycles.adaptive_threshold))
orig = p.compute_device_type
state['S04_log'] = log
state['S04_running'] = True
def restore():
    sc,_,prefix,count,noise = queue[0]
    sc.render.filepath,sc.cycles.samples,sc.cycles.adaptive_threshold = prefix,count,noise
    p.compute_device_type = orig

def start():
    sc,dest,*_ = queue[0]
    assert not dest.exists() and not bpy.app.is_job_running('RENDER')
    p.compute_device_type = 'OPTIX'
    sc.cycles.samples,sc.cycles.adaptive_threshold = samples,threshold
    sc.render.filepath = str(dest)
    log.append(dict(start=time.time(),scene=sc.name,file=dest.name,samples=samples,threshold=threshold))
    op = bpy.ops.render.render('INVOKE_DEFAULT',write_still=True,scene=sc.name)
    assert 'RUNNING_MODAL' in op, op
    bpy.app.timers.register(finish,first_interval=2.)

def finish():
    if bpy.app.is_job_running('RENDER'):
        return 1.
    try:
        restore()
        dest = queue[0][1]
        with dest.open('rb') as f:
            header = f.read(26)
        assert header[16:26]==bytes.fromhex('00000780000004381002')
        log[-1].update(seconds=round(time.time()-log[-1]['start'],1),size=dest.stat().st_size)
        queue.pop(0)
        if queue:
            bpy.app.timers.register(launch,first_interval=1.)
        else:
            state['S04_running'] = False
    except Exception:
        log.append(traceback.format_exc())
        state['S04_running'] = False

def launch():
    try:
        start()
    except Exception:
        restore()
        log.append(traceback.format_exc())
        state['S04_running'] = False
        raise
launch()
result = dict(started=log,checked=[item[1].name for item in queue])
