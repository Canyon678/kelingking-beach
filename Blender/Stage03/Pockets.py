"""Stage 03. Root isolated patches of scrub on exposed ledges, via Blender Lab MCP.
The original terrain and Stage 02 plants are unchanged. Run after Land.py, once per new copy.
"""
import bpy
from pathlib import Path
import numpy as np

s = bpy.context.scene
assert s.name.startswith('Kelingking | 03')
assert not bpy.app.is_job_running('RENDER') and len(s.objects)==48
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage03_')
rng = np.random.default_rng(35975)
placements = {
    'Stack': [(-188,412,33,5,6,5,1.5),(-195,404,33,6,4,4,.9),(-191,407,42,3,4,7,.81),
        (-202,390,22,7,5,4,.75),(-198,395,26,3,6,7,.55),(-197,455,43,5,11,6,.6),
        (-191,431,24,4,6,2,.37),(-215,395,20,8,7,3,.52)],
    'Cape': [(-68,492,55,5,5,11,1.22),(-64,495,64,5,8,6,.82),(-55,498,56,4,6,9,1.12),
        (-51,496,49,3,5,3,.48),(-39,503,62,6,11,7,.68),(-33,510,51,3,6,6,.82),
        (-71,492,43,4,8,4,.7),(-62,490,45,4,8,3,.41),(-25,519,39,3,7,5,.61)],
    'Ridge': [(-93,330,39,5,7,4,.69),(-82,355,35,6,6,7,.72),(-89,322,32,3,6,7,.41),
        (-87,257,52,4,6,6,.63),(-84,266,46,4,6,5,.66),(-82,288,39,5,8,3,.41)]
}


def norm(vec):
    return vec/np.maximum(1e-7,np.linalg.norm(vec,axis=-1,keepdims=True))


def make_patch(kind,parameters):
    surface = next(o for o in s.objects if o.name.startswith(kind+' |'))
    m = surface.data
    p = np.empty((len(m.vertices),3),'f')
    n = np.empty_like(p)
    m.vertices.foreach_get('co',p.ravel())
    m.vertices.foreach_get('normal',n.ravel())
    density = np.zeros(len(p),'f')
    for x,y,z,dx,dy,dz,scale in parameters:
        density += scale*np.exp(-np.sum(((p-[x,y,z])/[dx,dy,dz])**2,axis=1))
    # Bias toward upward facing rest points and weathered cracks. Random
    # gaps preserve white strata even inside the dense portions of the patch.
    cracks = np.zeros(len(p),'f')
    m.attributes['Seams'].data.foreach_get('value',cracks)
    prob = np.clip(.26+n[:,2],.0,.96)*np.clip(density,.0,1.)*(.59+cracks)
    prob *= np.clip(np.sum(n*norm(np.array([0,0,168])-p),axis=1)*4,0.,1.)
    idx = np.flatnonzero(rng.random(len(p)) < prob)
    roots = p[idx]
    count = len(idx)
    normal = n[idx]
    up = norm(normal*.79+np.array([0.,0.,1.]))
    lat = norm(np.cross(up,[1.,0.,0.]))
    fwd = norm(np.cross(up,lat))
    radius = .727*rng.uniform(.15,1.025,(count,1,1))*(.74+np.minimum(density[idx],1.)[:,None,None]*.44)
    if kind=='Ridge':
        radius *= .69
    t = rng.uniform(0,6.283,(count,1,1))+np.arange(9)[None,:,None]*2.39996
    out = (np.sin(t)*fwd[:,None]+np.cos(t)*lat[:,None])
    side = (np.cos(t)*fwd[:,None]-np.sin(t)*lat[:,None])
    size = radius*rng.uniform(.54,1.39,(count,9,1))
    stem = roots[:,None]
    edge = stem + size*(.64*out+.39*up[:,None])
    top = edge+size*(.44*out+rng.uniform(.22,.98,(count,9,1))*up[:,None])
    blades = np.stack((np.broadcast_to(stem,top.shape),edge-.48*size*side,
                        top,edge+size*(side*.48-up[:,None]*.15)),axis=2)
    pts = blades.reshape(-1,3)
    faces = (np.array([[0,1,2],[0,2,3]])[None]+np.arange(9*count)[:,None,None]*4).reshape(-1,3)
    bed = bpy.data.meshes.new('S03 | '+kind+' • cliff plants')
    bed.from_pydata(pts.tolist(),[],faces.tolist())
    bed.update()
    obj = bpy.data.objects.new('Crevice | '+kind,bed)
    surface.users_collection[0].objects.link(obj)
    obj['on_surface'] = surface.name
    obj['seed'] = 35975
    obj['tufts'] = count
    bed.materials.append(bpy.data.materials['S03 | Coastal scrub • sun and shelter'])
    wind = bed.attributes.new('Wind flex','FLOAT','POINT')
    wind.data.foreach_set('value',np.tile(np.array([0.,.37,1.,.43],'f'),count*9))
    c = rng.uniform(0.,1.,(count,1))**1.26
    leaf = np.array([.052,.067,.024])+c*np.array([.151,.138,.049])
    colors = np.ones((len(pts),4),'f')
    colors[:,:3] = np.repeat(leaf,36,axis=0)*np.tile([.36,.98,1.41,.91],9*count)[:,None]
    col = bed.color_attributes.new('Canopy','FLOAT_COLOR','POINT')
    col.data.foreach_set('color',colors.ravel())
    return count


result = {k:make_patch(k,params) for k,params in placements.items()}
bpy.context.view_layer.update()
