"""Run via official Blender Lab MCP, once on a fresh S04 save-as Stage05 work copy.
All motions are native shape keys and simple-expression drivers. No startup script.
"""
import bpy
import math
import numpy as np
from pathlib import Path
s = bpy.context.scene
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage05_')
assert s.name == 'Kelingking | 04 • 03 Noon' and s.world.users == 1
assert len(bpy.data.scenes)==5 and all(sc.use_fake_user for sc in bpy.data.scenes)
assert not bpy.app.is_job_running('RENDER')
assert s.camera.name=='CAM | Kelingking • locked' and s.compositing_node_group is None
base = Path(bpy.path.abspath('//Stage03/Graph.py'))
exec(compile(base.read_text(encoding='utf-8-sig'),str(base),'exec'))
s.name = 'Kelingking | 05 • 03 Noon'
s.frame_start, s.frame_end, s.frame_step = 1,192,1
s.render.fps, s.render.fps_base = 24,1
s.render.filepath = '//../Previews/Stage05/03_Noon_1080p_'
s.render.use_overwrite = False
s['handoff'] = '//../STAGE05.md'
s['review'] = 'Noon • 24 fps | 1:192, t=(frame-1)/24 | 193 = 1 (test only)'
s['plates'] = 'Stage05/Samples.py • 40/16 px handles • full plus five premultiplied plates'
s['motion_seed'] = 55974
s['shore_note'] = 'Stage05/Motion.py • signed distance derived from the crescent, positive seaward'
s.frame_set(1)
def coords(o):
    v=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',v.ravel())
    return v

def field(o,k):
    a=np.empty(len(o.data.vertices),'f')
    o.data.attributes[k].data.foreach_get('value',a)
    return a

def put(o,k,a):
    assert np.isfinite(a).all()
    at=o.data.attributes.new(k,'FLOAT','POINT')
    at.data.foreach_set('value',np.ascontiguousarray(a,'f'))

def smooth(a,b,t):
    u=np.clip((t-a)/(b-a),0,1)
    return u*u*(3-2*u)

def drive(a,prop,expr,index=-1):
    d=a.driver_add(prop,index).driver
    d.type='SCRIPTED'
    d.expression=expr
    assert d.is_simple_expression,expr

T='(0.032724923474893676*((frame-1)-192*floor((frame-1)/192)))'
def key(ob,name,co,expr):
    k=ob.shape_key_add(name=name,from_mix=False)
    k.slider_min=-1
    k.data.foreach_set('co',np.ascontiguousarray(co,'f').ravel())
    drive(k,'value',expr)
    return k

def pair(ob,p,freq,amp,phase,direction):
    for fn,fn2 in [('cos',np.sin),('sin',np.cos)]:
        delta=direction*(amp*fn2(phase))[:,None]
        key(ob,str(freq)+' • '+fn,p+delta,fn+'('+str(freq)+'*'+T+')')

# The shared collections are left in the other four scenes. Copy only deforming
# meshes, keep unchanged objects linked and restore each collection's ray flags.
copies={}
flags={(v.name,c.name[:2]):(c.exclude,c.indirect_only,c.holdout)
       for v in s.view_layers for c in v.layer_collection.children}
for prev in list(s.collection.children):
    if prev.name[:2] not in ('01','02','03','04'):
        continue
    col=bpy.data.collections.new(prev.name+' • 05')
    s.collection.children.link(col)
    for o in prev.objects:
        if o.type=='MESH' and ('Wind flex' in o.data.attributes or o.name.startswith('Ocean |')):
            z=o.copy()
            z.data=o.data.copy()
            copies[o.name]=z
            col.objects.link(z)
        else:
            col.objects.link(o)
    s.collection.children.unlink(prev)
bpy.context.view_layer.update()
for v in s.view_layers:
    for c in v.layer_collection.children:
        ex,ind,hold=flags[v.name,c.name[:2]]
        c.indirect_only,c.holdout,c.exclude=ind,hold,ex
water=copies['Ocean | extended horizon']
water.active_material=water.active_material.copy()
water.active_material.name='S05 | Indian Ocean • shoaling and spray'
s.world.name='S05 | Noon • drifting trade clouds'
assert len(copies)==25 and len(s.objects)==51
bpy.context.view_layer.update()

def wind(o):
    p=coords(o)
    x,y,z=p.T
    flex=field(o,'Wind flex')
    near=o.name.startswith(('Thicket','Twigs','Shoots'))
    tip=field(o,'Leaf length') if 'Leaf length' in o.data.attributes else np.zeros_like(x)
    # Long gusts run across branch groups. Fine torsion is weighted towards tips.
    if near:
        scale=flex**1.46*(.79+.16*np.sin(.76*x+1.2*z)+.12*np.cos(.58*y-.54*x))
        size=.093
        fast=7
        a=.69*x+.21*y-.22*z+.32*np.sin(.63*y)
        b=1.43*x-.39*y+.66*z
        c=3.6*x+2.24*y+2.1*z+.54*tip
    else:
        scale=flex**1.38*(.84+.2*np.cos(.61*x+.31*y))
        size=.235 if o.name.startswith('Scrub') else (.052 if o.name.startswith('Crevice') else .115)
        fast=5
        a=.32*x+.15*y+.09*z+.38*np.sin(y*.12)
        b=.59*x-.24*y+.26*z
        c=.97*x+.41*y-.34*z
    o.shape_key_add(name='Rooted • rest',from_mix=False)
    pair(o,p,2,size*scale,-a,np.array([1.,.19,-.24],'f'))
    pair(o,p,3,size*.56*scale,-b,np.array([.62,-.47,.76],'f'))
    pair(o,p,fast,size*(.21+.18*tip)*scale,-c,np.array([.46,.18,.98],'f'))
for obj in copies.values():
    if obj!=water:
        wind(obj)

def ocean():
    p=coords(water)
    x,y,z=p.T
    shore=field(water,'Swash distance')
    rock=field(water,'Rock distance')
    windward=field(water,'Windward')
    # Signed shoreline from the original arc. Resolve the local tangent at
    # the nearest segment, smoothly turn into the legacy offshore field.
    arc=coords(s.objects['Tide | crescent'])[2::5,:2]
    ix=np.where((shore<46)&(x>-125)&(y<425)&(y>125)&(x<189))[0]
    loc=p[ix,:2]
    nearest=np.full(len(ix),1.e8,'f')
    sign=np.ones(len(ix),'f')
    for a,b in zip(arc[:-1],arc[1:]):
        dx,dy=b-a
        vx,vy=loc[:,0]-a[0],loc[:,1]-a[1]
        h=np.clip((vx*dx+vy*dy)/(dx*dx+dy*dy+1.e-9),0,1)
        d=(vx-dx*h)**2+(vy-dy*h)**2
        close=d<nearest
        nearest[close]=d[close]
        sign[close]=np.sign((dx*vy-dy*vx)[close])
    dist=shore.copy()
    dist[ix]=np.sqrt(nearest)*sign
    coast=smooth(-113,-72,x)*smooth(404,355,y)*smooth(161,115,x)*smooth(132,161,y)*smooth(40,20,shore)
    # Positive phase gradients travel towards decreasing signed distance.
    jitter=.21*np.sin(x*.34-y*.12)+.16*np.sin(.68*y+.31*x)
    arcphase=.039*y-.021*x+.45*np.sin(.081*y+.022*x)
    beachphase=arcphase+.315*np.maximum(0,dist-1.8)+jitter*.92+.13*np.sin(.99*x+.62*y)
    wallphase=.096*x+.051*y+.305*rock+jitter
    put(water,'S05 Beach',coast)
    put(water,'S05 Signed',np.clip(dist,-46,46))
    put(water,'S05 Break',beachphase)
    put(water,'S05 Strike',wallphase)
    # Remove the sculpted still crest only on this copy. Recreate run-up
    # with a phase delay at the berm and a steeper leading harmonic.
    local=smooth(31,5,rock)
    fall=smooth(7000,1400,y)
    sw=coast*smooth(28,8,shore)
    p[:,2]=z*(.49-.33*local)*(1-sw)+sw*.18+local*.105
    water.data.vertices.foreach_set('co',p.ravel())
    water.data.update()
    water.shape_key_add(name='Mean sea level',from_mix=False)
    spectrum=np.random.default_rng(s['motion_seed']+1)
    for k in (1,2,3,4):
        # Within each exact time harmonic vary propagation direction, refraction
        # and wavelength. Use deep-water dispersion away from the shoreline.
        rays=spectrum.normal([1.19,1.,0.],[.63,.13,1.7],size=(8,3))
        height=(.166,.066,.035,.019)[k-1]*fall*(1-sw)/np.sqrt(len(rays))
        for fn,fn2 in [('cos',np.sin),('sin',np.cos)]:
            u=np.zeros_like(p)
            def wave(ph,am,axis):
                nonlocal u
                u+=np.array(axis,'f')*(am*fn2(ph))[:,None]
            for angle,ratio,delay in rays:
                dx,dy=np.cos(angle),np.sin(angle)
                q=(dx*x+dy*y)*(.06288*k*k*ratio)
                q+=delay+.62*np.sin(.047*dy*x-.043*dx*y+delay)
                wave(q,height,(.12*dx,.12*dy,1.))
            if k==1:
                wave(arcphase*.76-.61,.145*sw,(0,0,1))
            if k==2:
                wave(beachphase,.372*sw,(0,0,1))
                wave(wallphase,(.22+.29*windward)*local*(1-sw),(.05,0,1))
            if k==3:
                wave(arcphase*1.23+.52*dist,.075*sw,(0,0,1))
                wave(.36*rock+.13*x-.19*y,.153*local,(0,.08,1))
            if k==4:
                wave(beachphase*2-.65,.072*sw,(0,0,1))
                wave(2*wallphase-1.37,.127*local*windward,(0,0,1))
            key(water,'Tide '+str(k)+' • '+fn,p+u,fn+'('+str(k)+'*'+T+')')
ocean()
result=dict(objects=len(copies),sea=water.name,scene=s.name)
