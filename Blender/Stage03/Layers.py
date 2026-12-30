"""Blender Lab MCP. Configure physically interacting plates and a reusable compositor group."""
import bpy
from pathlib import Path

s = bpy.context.scene
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage03_')
assert s.name.startswith('Kelingking | 03') and not bpy.app.is_job_running('RENDER')
assert s.compositing_node_group is None and len(s.view_layers)==6
# Indirect-only geometry remains in reflection and shadow rays. Holdouts
# at the waterline preserve complementary coverage of intersecting meshes.
for i,v in enumerate(s.view_layers):
    v.use = i==0
    for c in v.layer_collection.children:
        j = int(c.name[:2])
        c.exclude = False
        c.indirect_only = (i==1 and j in (2,3,4)) or (i in (2,3,4) and j==1)
        c.holdout = i in (2,3,4) and j in (2,3,4) and i!=j
        if i==5 and j in (1,2,3,4):
            c.exclude = True
name = 'S03 | Noon • recombine plates'
tree = bpy.data.node_groups.get(name) or bpy.data.node_groups.new(name,'CompositorNodeTree')
tree.use_fake_user = True
tree.nodes.clear()
tree.interface.clear()
tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
for v in list(s.view_layers)[1:]:
    tree.interface.new_socket(name=v.name,in_out='INPUT',socket_type='NodeSocketColor')


def node(kind, label, x, y):
    n = tree.nodes.new(kind)
    n.label = label
    n.width = 196
    n.location = (x,y)
    return n


src = node('NodeGroupInput','Linear • premultiplied',-1160,210)
dst = node('NodeGroupOutput','Full colour',918,165)
link = tree.links.new
separate = []
for i in range(3):
    n = node('CompositorNodeSeparateColor',s.view_layers[i+2].name,-872,330-i*267)
    n.mode = 'RGB'
    link(src.outputs[i+1],n.inputs[0])
    separate.append(n)
rebuild = node('CompositorNodeCombineColor','Land + coast + sea',-25,100)
rebuild.mode = 'RGB'
for j,k in enumerate(['Red','Green','Blue','Alpha']):
    a = node('ShaderNodeMath',k+' • land and coast',-595,416-j*232)
    b = node('ShaderNodeMath',k+' • add water',-327,416-j*232)
    a.operation = b.operation = 'ADD'
    b.use_clamp = j==3
    link(separate[0].outputs[j],a.inputs[0])
    link(separate[1].outputs[j],a.inputs[1])
    link(a.outputs[0],b.inputs[0])
    link(separate[2].outputs[j],b.inputs[1])
    link(b.outputs[0],rebuild.inputs[j])
clouds = node('CompositorNodeAlphaOver','Coast over sky',253,118)
leaf = node('CompositorNodeAlphaOver','Leaves over clean plate',587,160)
for n in [clouds,leaf]:
    n.inputs['Straight Alpha'].default_value = False
    n.inputs['Factor'].default_value = 1.
link(src.outputs[4],clouds.inputs['Background'])
link(rebuild.outputs[0],clouds.inputs['Foreground'])
link(clouds.outputs[0],leaf.inputs['Background'])
link(src.outputs[0],leaf.inputs['Foreground'])
link(leaf.outputs[0],dst.inputs[0])
s.cycles.samples = 128
s.cycles.adaptive_threshold = .008
s.render.film_transparent = False
s['plates'] = 'Stage03/Render.py • layers 1–4 transparent, 5 opaque. Linear premultiplied EXR → '+name
bpy.context.view_layer.update()
result = {'group':tree.name,'nodes':len(tree.nodes),'layers':{v.name:[(c.name[:2],c.holdout,c.indirect_only) for c in v.layer_collection.children if c.holdout or c.indirect_only] for v in s.view_layers}}
