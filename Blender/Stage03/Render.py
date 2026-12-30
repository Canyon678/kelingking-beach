"""Via Blender Lab MCP. Set job, samples and optional layer / camera before exec."""
import bpy
from pathlib import Path
import time

s = bpy.context.scene
assert s.name.startswith('Kelingking | 03') and s.frame_current == 1
assert not bpy.app.is_job_running('RENDER')
assert s.render.engine == 'CYCLES' and s.cycles.device == 'GPU'
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage) == (3840,2160,50)
assert s.camera.name == 'CAM | Kelingking • locked'
assert s.compositing_node_group is None
assert s.render.filepath.replace('\\','/').startswith('//../Previews/Stage03/')
layer = globals().get('layer',0)
target = globals().get('camera',s.camera.name)
mode = globals().get('mode','PNG')
dest = Path(bpy.path.abspath('//../')) / job
assert dest.parent.is_dir() and not dest.exists() and dest.suffix == ('.png' if mode=='PNG' else '.exr')
p = bpy.context.preferences.addons['cycles'].preferences
devices = p.get_devices_for_type('OPTIX')
assert any(d.use and d.type=='OPTIX' for d in devices)
r = s.render
c = s.cycles
orig = p.compute_device_type, r.filepath, c.samples, c.adaptive_threshold, s.camera, r.film_transparent
assert [v.use for v in s.view_layers] == [True,False,False,False,False,False]
start = time.time()


def restore():
    p.compute_device_type, r.filepath, c.samples, c.adaptive_threshold, s.camera, r.film_transparent = orig
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    for i,v in enumerate(s.view_layers):
        v.use = i==0


def finished():
    if bpy.app.is_job_running('RENDER'):
        return 1.
    restore()
    return None


try:
    p.compute_device_type = 'OPTIX'
    r.filepath = str(dest)
    s.camera = s.objects[target]
    c.samples = samples
    c.adaptive_threshold = globals().get('threshold',.019)
    for i,v in enumerate(s.view_layers):
        v.use = i==layer
    r.film_transparent = layer not in (0,5)
    r.image_settings.file_format = mode
    if mode=='OPEN_EXR':
        r.image_settings.color_mode = 'RGBA'
        r.image_settings.color_depth = '16'
        r.image_settings.exr_codec = 'ZIP'
    assert not r.use_border and not c.film_transparent_glass
    settings = [r.filepath,s.camera.name,s.view_layers[layer].name,r.film_transparent,c.samples,c.adaptive_threshold,p.compute_device_type]
    op = bpy.ops.render.render('INVOKE_DEFAULT',write_still=True)
    assert 'RUNNING_MODAL' in op, op
    bpy.app.timers.register(finished,first_interval=2.)
    result = {'settings':settings, 'status':list(op)}
except Exception:
    restore()
    raise
