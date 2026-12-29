# Stage 01. Read-only check for the active scene, via Blender Lab MCP.
import bpy
import math
import numpy as np
from mathutils import Vector
s=bpy.context.scene
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
master=s.camera
cams=[master]+sorted([o for o in s.objects if o.type=='CAMERA' and o!=master],key=lambda c:c.location.x)
assert len(cams)==3 and all(master.lock_location) and all(master.lock_rotation)
assert abs(master.location.z-168)<.0001 and abs(master.location.x)+abs(master.location.y)<.0001
assert abs(90-math.degrees(master.rotation_euler.x)-10.1758)<.0001
assert s.render.engine=='CYCLES'
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(3840,2160,50)
assert s.compositing_node_group is None and s.render.filepath.startswith('//')
assert all(abs(c.data.lens-19.96875)<.0001 and abs(c.data.sensor_width-36)<.0001 for c in cams)
for i,c in zip((-1,1),cams[1:]):
    assert abs(c.location.x-i*.32)<.0001 and abs(c.location.z-168-i*.084)<.0001
    assert abs(math.degrees(c.rotation_euler.x-master.rotation_euler.x)-i*.052)<.0001
f=master.data.lens*1920/master.data.sensor_width
def project(points,cam):
    inv=np.array(cam.matrix_world.inverted())
    local=points@inv[:3,:3].T+inv[:3,3]
    return local[:,:2]*np.array([-f,f])/local[:,2:3]+(960,540)
def positions(obj):
    data=np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.data.vertices.foreach_get("co",data.ravel())
    matrix=np.array(obj.matrix_world)
    return data@matrix[:3,:3].T+matrix[:3,3]
def hit(x,y,cam):
    ray=cam.matrix_world.to_3x3() @ Vector(((x-960)/f,(540-y)/f,-1))
    ok,p,n,idx,obj,m=s.ray_cast(deps,cam.location,ray.normalized(),distance=cam.data.clip_end)
    return obj.name.split(' ')[0] if ok else 'Sky'
def gap(y,cam):
    row=[hit(x,y,cam) for x in range(460,660)]
    a=max(i for i,v in enumerate(row) if v=='Stack')
    b=row.index('Ridge')
    assert a<b
    return b-a-1,row[a+1:b].count('Ocean')
rows={}
for c in cams:
    valley=np.array([gap(y,c) for y in range(650,757)])
    assert min(valley[:,1])>10
    beach=[sum(hit(x,y,c)=='Beach' for x in range(611,831)) for y in (850,900,950,980)]
    assert min(beach)>40
    assert hit(1675,445,c)=='Far' and hit(1800,694,c)=='East'
    assert hit(200,314,c)=='Sky'
    assert not any(hit(x,y,c)=='Sky' for y in range(365,1081,18) for x in range(-40,1961,20))
    rows[c.name]={'channel_min_px':int(min(valley[:,0])),'water_only_min_px':int(min(valley[:,1])),'sand_width_px':beach,'horizon_y':next(y for y in range(338,369) if hit(960,y,c)=='Ocean')}
movement={}
tops={}
for ob in s.objects:
    if ob.type!='MESH':continue
    group=ob.name.split(' ')[0]
    xyz=positions(ob)
    P=project(xyz,master)
    if group in {'Cape','Ridge','Stack'}:
        tops[group]=np.round(P[np.argmin(P[:,1])],2).tolist()
    mask=(P[:,0]>-48)&(P[:,0]<1968)&(P[:,1]>-24)&(P[:,1]<1104)&(xyz[:,2]>-1)
    if not mask.any():continue
    for cam in cams[1:]:
        delta=np.abs(P[mask]-project(xyz[mask],cam)).max(axis=0)
        movement[group]=np.maximum(movement.get(group,[0,0]),delta).tolist()
# Compare the projected boundary of the sea in the centre of the frame.
horizon=master.location+Vector((0,84000,-master.location.z))
movement['Ocean']=np.max([np.abs(project(np.array([horizon]),cam)-project(np.array([horizon]),master))[0] for cam in cams[1:]],axis=0).tolist()
assert abs(tops["Cape"][0]-(665*1.08+32))<10 and abs(tops["Cape"][1]-(567*1.08-108))<10
assert abs(tops["Stack"][0]-(398*1.08+32))<14 and abs(tops["Stack"][1]-(648*1.08-108))<10
assert all(abs(metrics['horizon_y']-352)<=1 for metrics in rows.values())
assert movement['Thicket'][0]<40 and movement['Thicket'][1]<16
result={'view_checks':rows,'tops':tops,'max_xy_px':{k:np.round(v,2).tolist() for k,v in movement.items()},'cam_position':list(master.location),'lens':master.data.lens,'pitch_down':round(90-math.degrees(master.rotation_euler.x),4),'objects':len(s.objects)}
