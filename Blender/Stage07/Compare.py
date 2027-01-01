"""Blender Lab MCP only. Supply run_id and period after a finished trial."""
from pathlib import Path
import bpy
import json
import numpy as np

scripts = Path(bpy.path.abspath('//Stage07'))
helper = scripts/'Plates.py'
exec(compile(helper.read_text(encoding='utf8'), str(helper),'exec'))
assert not bpy.app.is_job_running('RENDER') and not bpy.app.driver_namespace.get('S07busy')
assert sha(Path(bpy.data.filepath)) == WORK_SHA
stem = PERIODS[period-1]
s = sorted(bpy.data.scenes,key=lambda t:t.name)[period-1]
assert s.name.endswith(stem.replace('_',' ')) and s.render.image_settings.color_depth == '16'
assert s.render.image_settings.file_format == 'PNG' and s.render.image_settings.color_mode == 'RGB'
base = scripts.parent.parent
root = base/'Cache'/'Stage07'/run_id
proof = base/'Previews'/'Stage07'
proof.mkdir(parents=True,exist_ok=True)
config = json.loads((root/'settings.json').read_text(encoding='utf8'))
assert config['work']==WORK_SHA and config['mode']=='pilot'
assert not (root/'compare.json').exists()

def read(path, layer, target=None):
    im = bpy.data.images.load(str(path),check_existing=False)
    try:
        w,h = im.size
        full = layer=='Full'
        assert im.is_float and im.channels==4 and (w,h)==((1920,1080) if full else (2000,1112))
        values = np.empty((h,w,4),'f')
        im.pixels.foreach_get(values.ravel())
        assert np.isfinite(values).all()
        if target:
            assert not target.exists()
            im.save_render(str(target),scene=s)
            with target.open('rb') as fh:
                assert fh.read(26)[16:26] == bytes.fromhex('00000780000004381002')
        return values[::-1] if full else values[-17:15:-1,40:-40].copy()
    finally:
        bpy.data.images.remove(im)

def compare(frame):
    sources, dependencies = {}, []
    for layer in LAYERS:
        name = filename(period,frame,layer)
        path,digest = receipt(root/stem,name,dependencies if layer=='Composite' else [])
        assert check_exr(path,layer)==digest
        sources[layer] = path
        if layer in LAYERS[1:6]:
            dependencies.append(digest)
    target = proof/f'{stem}_1080p_{run_id}_{frame:04}.png'
    full = read(sources['Full'],'Full',target)
    comp = read(sources['Composite'],'Composite')
    diff = np.abs(full[:,:,:3]-comp[:,:,:3])
    fore = read(sources['Foreground'],'Foreground')[:,:,3]
    contact = (read(sources['Land'],'Land')[:,:,3]>.01)&(read(sources['Ocean'],'Ocean')[:,:,3]>.01)
    edge = (fore>.01)&(fore<.99)
    assert edge.any() and contact.any()
    return dict(frame=frame,png=target.name,png_bytes=target.stat().st_size,sha256=sha(target),
                linear_mean=float(diff.mean()),p99=float(np.percentile(diff,99)),maximum=float(diff.max()),
                alpha_min=float(comp[:,:,3].min()),leaf_edges=float(diff[edge].mean()),
                shore=float(diff[contact].mean()),edge_px=int(edge.sum()),contact_px=int(contact.sum()))

result = dict(period=stem,measurements=[compare(f) for f in PILOT[period]])
with (root/'compare.json').open('x',encoding='utf8') as out:
    json.dump(result,out,indent=2)
