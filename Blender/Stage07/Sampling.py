"""One diagnostic full image at 96 samples after the matching 128-sample trial. MCP only."""
import bpy
import time
import json
import traceback
from pathlib import Path
import numpy as np

scripts = Path(bpy.path.abspath('//Stage07'))
helper = scripts/'Plates.py'
exec(compile(helper.read_text(encoding='utf8'),str(helper),'exec'))
assert period in (3,5) and run_id.isalnum() and run_id.isascii()
assert not bpy.app.is_job_running('RENDER') and not bpy.app.driver_namespace.get('S07busy')
assert sha(Path(bpy.data.filepath)) == WORK_SHA
frame = {3:1,5:146}[period]
stem = PERIODS[period-1]
name = filename(period,frame,'Full')
root = scripts.parent.parent/'Cache'/'Stage07'/run_id
assert json.loads((root/'settings.json').read_text(encoding='utf8'))['mode']=='pilot'
baseline,_ = receipt(root/stem,name,[])
target = root/'Test96'/name
target.parent.mkdir(exist_ok=False)
win = bpy.context.window
start = win.scene
s = sorted(bpy.data.scenes,key=lambda t:t.name)[period-1]
prefs = bpy.context.preferences.addons['cycles'].preferences
r,c = s.render,s.cycles
assert s.name.endswith(stem.replace('_',' ')) and s.camera.name=='CAM | Kelingking • locked'
assert c.samples==128 and c.seed==5974 and c.use_adaptive_sampling and abs(c.adaptive_threshold-.008)<1.e-6
assert c.use_denoising and c.denoiser=='OPENIMAGEDENOISE' and not c.denoising_use_gpu
assert [v.use for v in s.view_layers]==[True,False,False,False,False,False]
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,50)
assert not s.compositing_node_group and not r.film_transparent and not r.use_border
assert not any(n.bl_idname=='CompositorNodeOutputFile' for g in bpy.data.node_groups for n in g.nodes)
old = (prefs.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec)
ns = bpy.app.driver_namespace
ns['S07busy'] = True
def restore():
    prefs.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec = old
    c.samples = 128
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    s.frame_set(1)
    win.scene = start
    ns['S07busy'] = False

def read(path):
    im = bpy.data.images.load(str(path),check_existing=False)
    try:
        a = np.empty((1080,1920,4),'f')
        im.pixels.foreach_get(a.ravel())
        assert np.isfinite(a).all()
        if path == target:
            im.save_render(str(path.with_suffix('.png')),scene=s)
        return a[::-1,:,:3]
    finally:
        bpy.data.images.remove(im)

def finish():
    if bpy.app.is_job_running('RENDER'):
        return .15
    seconds = time.perf_counter() - begin
    restore()
    try:
        digest = check_exr(target,'Full')
        diff = np.abs(read(baseline)-read(target))
        report = dict(frame=frame,period=stem,samples=96,seconds=round(seconds,3),sha256=digest,
                      linear_mean=float(diff.mean()),p99=float(np.percentile(diff,99)),maximum=float(diff.max()))
    except Exception:
        report = dict(error=traceback.format_exc())
    ns['S07last'] = report
    with (target.parent/'trial.json').open('x',encoding='utf8') as out:
        json.dump(report,out,indent=2)

try:
    win.scene = s
    prefs.compute_device_type = 'OPTIX'
    r.use_persistent_data = True
    c.samples = 96
    r.filepath = str(target)
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '16'
    r.image_settings.exr_codec = 'ZIP'
    begin = time.perf_counter()
    s.frame_set(frame)
    op = bpy.ops.render.render('INVOKE_DEFAULT',write_still=True,scene=s.name)
    assert 'RUNNING_MODAL' in op,op
    bpy.app.timers.register(finish,first_interval=.35)
    result = dict(test=str(target),frame=frame,samples=c.samples)
except Exception:
    restore()
    raise
