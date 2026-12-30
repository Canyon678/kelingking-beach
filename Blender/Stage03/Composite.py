"""Rebuild the five noon plates via Blender Lab MCP, without feeding the full frame into the graph.
Set run_id to an unused name for a new comparison. The EXRs are in Cache/Stage03/Layers28.
"""
import bpy
import numpy as np
from pathlib import Path

s = bpy.context.scene
assert not bpy.app.is_job_running('RENDER') and s.name.startswith('Kelingking | 03')
assert s.render.engine=='CYCLES' and s.compositing_node_group is None
assert s.camera.name=='CAM | Kelingking • locked' and s.frame_current==1
assert s.render.filepath.replace(chr(92),'/').startswith('//../Previews/Stage03/')
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(3840,2160,50)
root = Path(bpy.path.abspath('//../')).resolve()
cache = root / 'Cache' / 'Stage03' / globals().get('layer_dir','Layers28')
preview = root / 'Previews' / 'Stage03'
output = cache / (run_id+'_Composite.exr')
png = preview / (run_id+'_Composite.png')
assert not output.exists() and not png.exists()
plates = ['01_Foreground','02_Land','03_Coast','04_Ocean','05_Sky']
assert all((cache / (name+'.exr')).is_file() for name in plates+['00_Full'])
assert s.render.image_settings.file_format=='PNG' and s.render.image_settings.color_depth=='16'
r = s.render
initial_path = r.filepath
group = bpy.data.node_groups['S03 | Noon • recombine plates']
tree = bpy.data.node_groups.new('S03 | QA • '+run_id,'CompositorNodeTree')
tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
out = tree.nodes.new('NodeGroupOutput')
out.location = (580,0)
combo = tree.nodes.new('CompositorNodeGroup')
combo.node_tree = group
combo.width = 255
combo.location = (180,0)
tree.links.new(combo.outputs[0],out.inputs[0])
images = {}


def load(name):
    f = cache / (name+'.exr')
    image = bpy.data.images.load(str(f),check_existing=False)
    assert image.is_float and tuple(image.size)==(1920,1080) and image.channels==4
    assert image.alpha_mode=='PREMUL', (name,image.alpha_mode)
    images[name] = image
    return image


for i,name in enumerate(plates):
    n = tree.nodes.new('CompositorNodeImage')
    n.location = (-380,540-i*305)
    n.image = load(name)
    tree.links.new(n.outputs['Image'],combo.inputs[i])
assert all(n.bl_idname!='CompositorNodeOutputFile' for t in (tree,group) for n in t.nodes)
assert len(combo.inputs)==5 and all(i.is_linked for i in combo.inputs)
assert not any(n.bl_idname=='CompositorNodeRLayers' for n in tree.nodes)
try:
    s.compositing_node_group = tree
    r.filepath = str(output)
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '16'
    r.image_settings.exr_codec = 'ZIP'
    assert r.use_compositing and r.filepath==str(output)
    op = bpy.ops.render.render(write_still=True)
    assert 'FINISHED' in op and output.is_file()
    r.filepath = str(png)
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    im = next(x for x in bpy.data.images if x.type=='RENDER_RESULT')
    im.save_render(str(png),scene=s)
    assert png.is_file()
finally:
    r.filepath = initial_path
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    s.compositing_node_group = None


def pixels(im):
    arr = np.empty((1080,1920,4),'f')
    im.pixels.foreach_get(arr.ravel())
    assert np.isfinite(arr).all()
    return arr[::-1]


full = pixels(load('00_Full'))
comp = pixels(load(run_id+'_Composite'))
fore, land, coast, ocean, sky = [pixels(images[k]) for k in plates]
middle = land+coast+ocean
bg = middle[:,:,:3] + sky[:,:,:3]*(1-np.clip(middle[:,:,3:],0,1))
expected = fore[:,:,:3] + (1-fore[:,:,3:])*bg
delta = np.abs(full[:,:,:3]-comp[:,:,:3])
consistency = np.abs(expected-comp[:,:,:3])
edge = (fore[:,:,3]>.01) & (fore[:,:,3]<.99)
shared = (ocean[:,:,3]>.01) & (land[:,:,3]>.01)
assert edge.any() and shared.any()
assert comp[:,:,3].min()>.999 and full[:,:,3].min()>.999
result = dict(files=[str(output),str(png)],alpha=[round(float(a[:,:,3].mean()),6) for a in (fore,land,coast,ocean,sky)],
              math_error_mean=float(consistency.mean()),math_error_max=float(consistency.max()),
              mean=float(delta.mean()),rms=float(np.sqrt((delta**2).mean())),
              p99=float(np.percentile(delta,99)),leaf_edge=float(delta[edge].mean()),
              beach_and_rock_edge=float(delta[shared].mean()),max=float(delta.max()),
              worst_yx=[int(k) for k in np.unravel_index(delta.mean(axis=2).argmax(),delta.shape[:2])])
