"""Compare a saved five-plate composite with a full Cycles reference via MCP.
Run on noon after Samples has restored PNG settings. Supply run_id and frames."""
import bpy
import numpy as np
from pathlib import Path
s=bpy.context.scene
assert 'Stage05' in bpy.data.filepath and '05 • 03 Noon' in s.name
assert not bpy.app.is_job_running('RENDER')
assert s.render.image_settings.file_format=='PNG' and s.render.image_settings.color_depth=='16'
cache=Path(bpy.path.abspath('//../Cache/Stage05')).resolve()/run_id
proof=Path(bpy.path.abspath('//../Previews/Stage05')).resolve()
def read(f,layer):
    path=cache/f'03_Noon_1080p_{layer}_{f:04d}.exr'
    im=bpy.data.images.load(str(path),check_existing=True)
    w,h=im.size
    full=layer=='Full'
    assert im.is_float and im.channels==4 and (w,h)==((1920,1080) if full else (2000,1112))
    a=np.empty((h,w,4),'f')
    im.pixels.foreach_get(a.ravel())
    assert np.isfinite(a).all()
    if full:
        target=proof/f'03_Noon_1080p_{run_id}_{f:04d}.png'
        if not target.exists():
            im.save_render(str(target),scene=s)
        with target.open('rb') as fh:
            assert fh.read(26)[16:26]==bytes.fromhex('00000780000004381002')
    return a[::-1] if full else a[-17:15:-1,40:-40].copy()
def compare(f):
    full=read(f,'Full')
    composite=read(f,'Composite')
    assert full.shape==composite.shape
    diff=np.abs(full[:,:,:3]-composite[:,:,:3])
    fore=read(f,'Foreground')[:,:,3]
    shore=(read(f,'Land')[:,:,3]>.01)&(read(f,'Ocean')[:,:,3]>.01)
    edge=(fore>.01)&(fore<.99)
    assert edge.any() and shore.any()
    return dict(linear_mean=float(diff.mean()),linear_p99=float(np.percentile(diff,99)),
                max=float(diff.max()),leaf_edges=float(diff[edge].mean()),shore=float(diff[shore].mean()),
                alpha_min=float(composite[:,:,3].min()),near_edges=int(edge.sum()),contact=int(shore.sum()))
result={str(f):compare(f) for f in frames}
