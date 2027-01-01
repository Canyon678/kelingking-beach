"""Execute through Blender Lab MCP in a clean performance copy. One period at a time."""
import bpy
import json
import time
import shutil
import traceback
from pathlib import Path

scripts = Path(bpy.path.abspath('//Stage07'))
helper = scripts/'Plates.py'
exec(compile(helper.read_text(encoding='utf8'), str(helper), 'exec'))
work = Path(bpy.data.filepath)
ns = bpy.app.driver_namespace
win = bpy.context.window
start = win.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
assert work.name == 'Kelingking_Cliff_Stage06_Perf07.blend' and sha(work) == WORK_SHA
assert not bpy.data.is_dirty and not ns.get('S07busy') and not bpy.app.is_job_running('RENDER')
assert bpy.app.version_string == '5.3.1'
assert not any(n.bl_idname=='CompositorNodeOutputFile' for g in bpy.data.node_groups for n in g.nodes)
assert any(d.use and d.type=='OPTIX' for d in prefs.get_devices_for_type('OPTIX'))
assert run_id.isascii() and run_id.isalnum() and 1 <= period <= 5
assert mode in ('pilot', 'production')
if mode == 'pilot':
    frames = PILOT[period]
    jobs = [(f,i) for f in frames for i in range(7)]
else:
    if globals().get('approved_scope') != (run_id, period, first, last, composites):
        raise PermissionError('Supply only the explicitly approved batch range')
    planner = scripts/'Plan.py'
    schedule = {'__name__':'schedule'}
    exec(compile(planner.read_text(encoding='utf8'),str(planner),'exec'),schedule)
    jobs = schedule['plan'](first,last,composites)
    frames = range(first, last+1)
s = sorted(bpy.data.scenes, key=lambda t:t.name)[period-1]
stem = PERIODS[period-1]
assert s.name == 'Kelingking | 06 • '+stem.replace('_',' ') and s.use_fake_user
r, c, main = s.render, s.cycles, s.camera
assert main.name == 'CAM | Kelingking • locked' and main.data.sensor_fit == 'HORIZONTAL'
assert all(main.lock_location) and all(main.lock_rotation) and main.data.lens == 19.96875
assert tuple(s['margin_1080_px']) == (40,16) and len(s.objects) == 78
assert (s.frame_current,s.frame_start,s.frame_end,s.frame_step) == (1,1,192,1)
assert (r.engine,r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,r.fps_base)==('CYCLES',3840,2160,50,24,1.)
assert not r.use_border and not r.film_transparent and not s.compositing_node_group and r.use_compositing
assert r.image_settings.file_format == 'PNG' and r.image_settings.color_depth == '16'
assert [v.use for v in s.view_layers] == [True,False,False,False,False,False]
assert r.filepath.replace(chr(92),'/') == '//../Previews/Stage06/'+stem+'_1080p_'
assert c.device == 'GPU' and c.samples == 128 and c.use_adaptive_sampling and abs(c.adaptive_threshold-.008)<1e-6
assert c.use_denoising and c.denoiser == 'OPENIMAGEDENOISE' and not c.denoising_use_gpu
assert c.denoising_quality == 'HIGH' and c.seed == 5974 and not c.use_animated_seed
root = work.parent.parent/'Cache'/'Stage07'/run_id
root.mkdir(parents=True, exist_ok=True)
spec = dict(work=WORK_SHA, version=bpy.app.version_string, mode=mode, script=sha(scripts/'Queue.py'),
            helper=sha(helper), device='OPTIX', samples=128, threshold=.008, seed=5974,
            denoise='OIDN CPU HIGH', persistent=True, margin=[40,16], fps=24, layers=list(LAYERS))
if mode == 'production':
    spec.update(composites=composites,planner=sha(planner))
manifest = root/'settings.json'
if manifest.exists():
    assert json.loads(manifest.read_text(encoding='utf8')) == spec, 'Settings changed. Use a new run.'
else:
    with manifest.open('x', encoding='utf8') as out:
        json.dump(spec, out, indent=2)
folder = root/stem
events = root/'samples.jsonl'
old = (prefs.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec)
active = {}
plates = {}
images = []
trees = []

def record(event, **data):
    row = dict(time=time.time(), event=event, period=stem, **data)
    ns['S07last'] = row
    with events.open('a', encoding='utf8') as out:
        out.write(json.dumps(row,ensure_ascii=False)+'\n')

def cleanup():
    s.compositing_node_group = None
    while trees:
        bpy.data.node_groups.remove(trees.pop())
    while images:
        bpy.data.images.remove(images.pop())

def stop(event, **detail):
    try:
        prefs.compute_device_type,r.filepath,r.use_persistent_data,r.image_settings.exr_codec = old
        cleanup()
        s.camera = main
        r.resolution_x,r.resolution_y = 3840,2160
        r.image_settings.file_format = 'PNG'
        r.image_settings.color_mode = 'RGB'
        r.image_settings.color_depth = '16'
        r.film_transparent = False
        for j,v in enumerate(s.view_layers):
            v.use = j==0
        s.frame_set(1)
        win.scene = start
    finally:
        ns['S07busy'] = False
        record(event, **detail)

def composite():
    tree = bpy.data.node_groups.new('S07 | Check plates','CompositorNodeTree')
    trees.append(tree)
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    output = tree.nodes.new('NodeGroupOutput')
    mix = tree.nodes.new('CompositorNodeGroup')
    mix.node_tree = bpy.data.node_groups['S03 | Noon • recombine plates']
    tree.links.new(mix.outputs[0],output.inputs[0])
    for j in range(1,6):
        im = bpy.data.images.load(str(plates[j][0]),check_existing=False)
        images.append(im)
        assert im.is_float and tuple(im.size)==(2000,1112) and im.channels==4 and im.alpha_mode=='PREMUL'
        node = tree.nodes.new('CompositorNodeImage')
        node.image = im
        tree.links.new(node.outputs['Image'],mix.inputs[j-1])
    s.compositing_node_group = tree

def launch():
    try:
        cleanup()
        while jobs:
            if (root/'PAUSE').exists() or ns.get('S07pause'):
                stop('paused')
                return
            f,i = jobs[0]
            name = filename(period,f,LAYERS[i])
            inputs = [plates[j][1] for j in range(1,6)] if i==6 else []
            prior = receipt(folder,name,inputs)
            if prior:
                plates[i] = prior
                record('skip',frame=f,layer=LAYERS[i],path=str(prior[0].relative_to(root)))
                jobs.pop(0)
                continue
            if min(shutil.disk_usage(d).free for d in (root,Path(bpy.app.tempdir).parent)) < 2*2**30:
                stop('paused',reason='Less than 2 GiB free')
                return
            dest = fresh(folder,name)
            assert not bpy.app.is_job_running('RENDER') and win.scene == s
            active.update(t=time.perf_counter(),dest=dest,inputs=inputs)
            record('begin',frame=f,layer=LAYERS[i],path=str(dest.relative_to(root)))
            s.camera = main if i==0 else handles
            r.resolution_x,r.resolution_y = (3840,2160) if i==0 else (4000,2224)
            if s.frame_current!=f:
                s.frame_set(f)
            r.film_transparent = i in (1,2,3,4)
            for j,v in enumerate(s.view_layers):
                v.use = j==(i if i<6 else 0)
            if i==6:
                composite()
            r.filepath = str(dest)
            op = bpy.ops.render.render('INVOKE_DEFAULT',write_still=True,scene=s.name)
            assert 'RUNNING_MODAL' in op, op
            bpy.app.timers.register(finish,first_interval=.35)
            return
        stop('done')
    except Exception:
        stop('error',detail=traceback.format_exc())

def finish():
    if bpy.app.is_job_running('RENDER'):
        return .15
    try:
        f,i = jobs[0]
        dest = active['dest']
        elapsed = time.perf_counter()-active['t']
        plates[i] = dest,commit(dest,LAYERS[i],active['inputs'])
        record('end',frame=f,layer=LAYERS[i],seconds=round(elapsed,3),
               verified=round(time.perf_counter()-active['t'],3),size=dest.stat().st_size)
        jobs.pop(0)
        bpy.app.timers.register(launch,first_interval=.25)
    except Exception:
        stop('error',detail=traceback.format_exc())

win.scene = s
handles = main.copy()
handles.data = main.data.copy()
handles.name = 'S07 | Overscan'
handles.data.lens = main.data.lens*1920/2000
next(k for k in s.collection.children if k.name.startswith('05')).objects.link(handles)
ns['S07busy'],ns['S07pause'] = True,False
record('ready',frames=list(frames))
prefs.compute_device_type = 'OPTIX'
r.use_persistent_data = True
r.image_settings.file_format = 'OPEN_EXR'
r.image_settings.color_mode = 'RGBA'
r.image_settings.color_depth = '16'
r.image_settings.exr_codec = 'ZIP'
launch()
result = dict(root=str(root),last=ns['S07last'])
