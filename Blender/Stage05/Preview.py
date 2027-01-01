"""Via Blender Lab MCP. run_id, percent, spp, stride, optional last."""
import bpy
import time
from pathlib import Path
s=bpy.context.scene
assert 'Stage05' in bpy.data.filepath and '05 • 03 Noon' in s.name
assert not bpy.app.is_job_running('RENDER') and s.compositing_node_group is None
assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
assert not any(n.bl_idname=='CompositorNodeOutputFile' for t in bpy.data.node_groups for n in t.nodes)
assert run_id.isalnum() and 5<=percent<=25 and 1<=spp<=32
r,c=s.render,s.cycles
assert (r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps)==(3840,2160,50,24)
assert not r.use_border and not r.film_transparent and r.engine=='CYCLES'
assert s.camera.name=='CAM | Kelingking • locked' and s.frame_start==1 and s.frame_end==192
assert c.use_denoising and not c.use_animated_seed and c.device=='GPU'
p=bpy.context.preferences.addons['cycles'].preferences
assert any(d.use and d.type=='OPTIX' for d in p.get_devices_for_type('OPTIX'))
root=Path(bpy.path.abspath('//../Cache/Stage05')).resolve()/run_id
root.mkdir(exist_ok=False)
last=globals().get('last',192)
assert last<=193 and stride>0
state=bpy.app.driver_namespace
orig=(p.compute_device_type,c.samples,r.resolution_percentage,r.filepath,r.use_persistent_data,
      r.image_settings.color_depth,r.image_settings.compression,s.frame_step,s.frame_end,s.frame_current,c.use_adaptive_sampling)
log={'folder':run_id,'start':time.time(),'stride':stride,'last':last,'spp':spp,'percent':percent}
state['S05preview']=log
def restore():
    (p.compute_device_type,c.samples,r.resolution_percentage,r.filepath,r.use_persistent_data,
     r.image_settings.color_depth,r.image_settings.compression,s.frame_step,s.frame_end,f,c.use_adaptive_sampling)=orig
    s.frame_set(f)
def finished():
    if bpy.app.is_job_running('RENDER'): return .5
    restore()
    log.update(seconds=round(time.time()-log['start'],2),frames=len(list(root.glob('*.png'))))
try:
    p.compute_device_type='OPTIX'
    c.samples=spp
    c.use_adaptive_sampling=False
    r.resolution_percentage=percent
    r.image_settings.color_depth='8'
    r.image_settings.compression=12
    r.filepath=str(root/'Noon_####')
    r.use_persistent_data=True
    s.frame_step=stride
    s.frame_end=last
    op=bpy.ops.render.render('INVOKE_DEFAULT',animation=True)
    assert 'RUNNING_MODAL' in op,op
    bpy.app.timers.register(finished,first_interval=1.)
    result=dict(info=log,op=list(op))
except Exception:
    restore()
    raise
