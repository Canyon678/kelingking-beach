"""Ballistic sheets and droplets near exposed rock. Via MCP after Surf.py."""
import bpy
import numpy as np
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
assert 'Stage05' in bpy.data.filepath and '05 • 03 Noon' in s.name
assert not any(o.name.startswith('Spray |') for o in s.objects)
s.frame_set(1)
col=next(c for c in s.collection.children if c.name.startswith('04'))
rng=np.random.default_rng(s['motion_seed'])
mat=bpy.data.materials.new('S05 | Aerated lip')
mat.use_nodes=True
bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Base Color'].default_value=(.73,.91,.96,1)
bs.inputs['Roughness'].default_value=.42
bs.inputs['Transmission Weight'].default_value=.14
bs.inputs['IOR'].default_value=1.333
dirs=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],'f')
faces=np.array([[4,0,2],[4,2,1],[4,1,3],[4,3,0],[5,2,0],[5,1,2],[5,3,1],[5,0,3]])
sites=[]
for name,origin,targets in [
    ('Stack',(-201,312),[(x,400) for x in (-222,-216,-212,-209,-206,-201,-197,-194,-190)]),
    ('Ridge',(48,318),[(x,394) for x in (-92,-82,-73,-68,-62,-57,-54)]),
    ('Cape',(95,504),[(-89,y) for y in (473,493,511,529,546,563)]),
    ('East',(110,269),[(x,368) for x in (256,262,269,275,283,292)])]:
    cliff=next(o for o in s.objects if o.name.startswith(name))
    for xy in targets:
        a=Vector((*origin,.48))
        ray=(Vector((*xy,.48))-a).normalized()
        ok,loc,_,_=cliff.ray_cast(a,ray)
        if not ok or (loc-a).length>208: continue
        if any((loc-l).length<2.2 for l in sites): continue
        sites.append(loc)
        x,y=loc.xy
        phase=.096*x+.051*y+.21*np.sin(.34*x-.12*y)+.16*np.sin(.68*y+.31*x)
        # Launch as the crest arrives, the next group follows the same wave.
        peak=((np.pi/2-phase)*2/np.pi+.27+rng.uniform(-.18,.18))%4
        side=np.array([-ray.y,ray.x,0])
        out=-np.array(ray)
        count=168
        base=np.array([x,y,-.63])+rng.normal(0,1.08,(count,1))*side+rng.uniform(.45,2.35,(count,1))*out
        blank=np.repeat(base,6,axis=0)
        mesh=bpy.data.meshes.new('S05 | fan')
        mesh.from_pydata(blank.tolist(),[],(faces+6*np.arange(count)[:,None,None]).reshape(-1,3).tolist())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        mesh.materials.append(mat)
        ob=bpy.data.objects.new('Spray | '+name+' • '+str(len(sites)).zfill(2),mesh)
        col.objects.link(ob)
        ob.shape_key_add(name='Rest • below surface',from_mix=False)
        def shape(label,target,expr):
            k=ob.shape_key_add(name=label,from_mix=False)
            k.data.foreach_set('co',np.ascontiguousarray(target,'f').ravel())
            k.slider_min=-1.
            d=k.driver_add('value').driver
            d.expression=expr
            assert d.is_simple_expression,expr
        for i in range(2):
            strength=rng.uniform(.54,1.08)
            dur=rng.uniform(.64,.91)
            top=rng.uniform(.8,3.9,(count,1))*strength
            radius=(.037+.187*rng.random((count,1))**2)*(1.21-.16*top)
            launch=out*rng.uniform(.1,1.83,(count,1))+side*rng.normal(0,.87,(count,1))
            apex=base+launch+top*np.array([0,0,1])
            crest=apex[:,None,:]+radius[:,:,None]*dirs*np.array([.93,.92,1.45])
            # Compact pulse, smoothed below water. Paired horizontal term carries
            # the fan offshore as it falls, without reversing near its summit.
            offset=peak+4*i
            t=f'max(-1,min(1,(fmod(frame+{287-24*offset:.5f},192)-96)/{24*dur:.5f}))'
            shape('Run '+str(i+1),crest.reshape(-1,3),'1-'+t+'*'+t)
            shape('Drift '+str(i+1),blank+np.repeat(launch*.88,6,axis=0),t+'*(1-'+t+'*'+t+')')
        ob['impact_s']=peak
bpy.context.view_layer.update()
result=dict(sites=len(sites),drops=len(sites)*168)
