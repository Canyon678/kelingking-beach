"""Native shader advection, breaking crests and short-lived spray. Run via MCP after Motion."""
import bpy
import numpy as np
import math
from pathlib import Path
from mathutils import Vector
base=Path(bpy.path.abspath('//Stage03/Graph.py'))
exec(compile(base.read_text(encoding='utf-8-sig'),str(base),'exec'))
assert 'Stage05' in bpy.data.filepath and '05 • 03 Noon' in s.name
water=next(o for o in s.objects if o.name.startswith('Ocean'))
assert water.active_material.users==1 and s.world.users==1
assert not s.world.node_tree.animation_data
def drive(sock,expr,idx=-1,prop='default_value'):
    d=sock.driver_add(prop,idx).driver
    d.type='SCRIPTED'
    d.expression=expr
    assert d.is_simple_expression,expr

u='((frame-1)/192-floor((frame-1)/192))'
tau='(6.283185307179586*'+u+')'
def graph(tree):
    g=Graph.__new__(Graph)
    g.tree=tree
    g.old=set(tree.nodes)
    return g

def lay_out(g,base):
    for i,n in enumerate(n for n in g.tree.nodes if n not in g.old):
        n.location=(-3500+(i%10)*270,base-(i//10)*610)

def clock(g,name,expr):
    n=g.node('Value',name)
    drive(n.outputs[0],expr)
    return n.outputs[0]

def replace(g,links,out):
    for l in links:
        g.tree.links.new(out,l.to_socket)

def advect(g,groups):
    # Two moving domains. Each wraps at zero weight and zero weight derivative.
    # The luminance variance stays close to constant when the fields decorrelate.
    f=clock(g,'S05 • overlapping drift','.5-.5*cos('+tau+')')
    src={n.label:n for n in g.tree.nodes if n.type=='TEX_NOISE'}
    for labels,step,contrast in groups:
        domains=[]
        for time in ['('+u+'-floor('+u+'+.5))','('+u+'-.5)']:
            n=g.node('CombineXYZ','S05 • moving domain')
            for i,v in enumerate(step):
                if v: drive(n.inputs[i],str(v)+'*'+time)
            domains.append(n.outputs[0])
        for label in labels:
            a=src[label]
            links=list(a.outputs[0].links)
            assert links and not a.outputs[1].links
            co=a.inputs[0].links[0].from_socket
            b=g.node('TexNoise','S05 • '+label)
            b.noise_dimensions=a.noise_dimensions
            b.noise_type=a.noise_type
            b.normalize=a.normalize
            for i,inp in enumerate(a.inputs):
                if i and inp.enabled:
                    assert not inp.is_linked
                    b.inputs[i].default_value=inp.default_value
            for k,off in zip((a,b),domains):
                g.plug(k,0,g.vec(co,off,'ADD'))
            out=g.mix(f,a.outputs[0],b.outputs[0],label='S05 flow • '+label)
            if contrast:
                gain=clock(g,'S05 • crest contrast','1+'+str(contrast)+'*(.5-.5*cos(2*'+tau+'))')
                out=g.add(.5,g.mul(g.add(out,-.5),gain))
            replace(g,links,out)
            if label=='Onshore surge':
                g.surge=out
sky=graph(s.world.node_tree)
advect(sky,[
    (['Cirrus • sheared ice'],(-.065,.014,.005),0),
    (['Trade cumulus','Cloud self-shadow','Billows'],(-.117,.028,.007),.025),
    (['Cumulus • convection','Cumulus • erosion','Cumulus • silver lining'],(-.031,.005,.001),.035)])
lay_out(sky,-8000)
g=graph(water.active_material.node_tree)
advect(g,[
    (['Long swell'],(7.3,12.,.43),.23),
    (['Cross sea'],(2.64,6.72,.45),.35),
    (['Wind chop'],(-.85,2.83,.18),.385),
    (['Offshore capillaries','Offshore wave fronts'],(2.1,9.8,.34),.095),
    (['Wind corridors','Swell trains'],(5.7,9.34,0),0),
    (['Broken undertow'],(-2.9,-.9,.44),.28),
    (['Onshore surge'],(2.8,1.1,.74),.09),
    (['Aerated streamers'],(1.28,.79,.32),.32),
    (['Spume'],(.94,.67,.24),.39)])
# Move the original distorted cellular network as well as the fine white water.
eddies=next(n for n in g.old if n.label=='Eddies')
warp=next(n for n in g.old if n.label=='Retreating foam').inputs[0].links[0].from_node
flow=g.node('CombineXYZ','S05 • orbital foam wake')
for i,expr in enumerate(['.56*sin('+tau+')+.21*sin(3*'+tau+')','.36*cos(2*'+tau+')','.19*sin(3*'+tau+')']):
    drive(flow.inputs[i],expr)
pos=g.vec(eddies.inputs[0].links[0].from_socket,flow.outputs[0],'ADD')
g.plug(eddies,0,pos)
g.plug(warp,0,pos)
old={n.label:n for n in g.old if n.label}
def attr_links(name):
    sock=old[name].outputs['Fac']
    return sock,list(sock.links)
original,crest_links=attr_links('Crest coverage')
air,air_links=attr_links('Entrained air')
wind=old['Windward'].outputs['Fac']
rock=old['Rock distance'].outputs['Fac']
beach=g.attr('S05 Beach')
dist=g.attr('S05 Signed')
theta=clock(g,'S05 • phase',tau)
def pulse(angle,power):
    a=g.op('Math',angle,operation='SINE')
    return g.op('Math',g.add(.5,g.mul(.5,a)),power,operation='POWER')
def ramp(x,start,end):
    return g.op('MapRange',x,start,end,1.,0.,clamp=True,interpolation_type='SMOOTHSTEP')
def add(*values):
    out=values[0]
    for v in values[1:]: out=g.add(out,v)
    return out
def mul(*values):
    out=values[0]
    for v in values[1:]: out=g.mul(out,v)
    return out
wall=g.attr('S05 Strike')
breaking=g.attr('S05 Break')
# The primary run-up breaks first, a frothy fan spreads away from the impact
# and dissolves more slowly. A weaker oblique wave interrupts the fronts.
strike=add(wall,mul(2.,theta))
back=add(strike,mul(-.61,rock),-.88)
arrive=pulse(strike,3.8)
fan=pulse(back,2.4)
wash=pulse(add(mul(3.,theta),mul(.73,wall),-1.4),2.2)
loc=ramp(rock,6.,24.)
wallfoam=add(mul(original,add(.38,mul(.74,arrive),mul(.72,fan),mul(.32,wash))),
             mul(loc,add(.105,mul(.5,wind)),add(mul(.76,fan),mul(arrive,ramp(rock,2.,8.)))))
shorephase=add(breaking,mul(2.,theta))
bore=pulse(add(shorephase,.29),5.2)
trail=pulse(add(shorephase,-.86,mul(-.32,dist)),2.)
near=mul(beach,ramp(dist,11.,23.))
swirl=g.surge
fragment=g.noise(pos,.32,3.5,.62,.42,'S05 • holes in foam')
lace=add(.17,mul(.73,swirl),mul(.69,fragment))
sandfoam=add(mul(original,add(.23,mul(.39,trail))),
             mul(lace,add(mul(.69,bore),mul(.26,trail),mul(.23,ramp(dist,-2.,4.)))))
crest=g.mix(near,wallfoam,sandfoam,label='S05 • swash and drawdown')
replace(g,crest_links,g.op('Math',crest,1.,operation='MINIMUM'))
bubbles=add(mul(air,add(.54,mul(.59,fan),mul(.32,wash))),mul(.42,near,trail),mul(.13,loc,fan))
replace(g,air_links,g.op('Math',bubbles,1.,operation='MINIMUM'))
lay_out(g,-11200)
result=dict(sea=len(g.tree.nodes),sky=len(sky.tree.nodes))
