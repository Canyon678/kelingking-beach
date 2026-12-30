"""Small material graph helpers for Stage 03, executed by Noon.py inside Blender."""
import bpy
from mathutils import Vector

s = bpy.context.scene


def rgba(v):
    return (*((v,)*3 if isinstance(v, (int, float)) else v), 1.)


class Graph:
    def __init__(self, title, world=False):
        name = 'S03 | '+title
        if world:
            self.asset = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
            s.world = self.asset
        else:
            self.asset = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        self.asset.use_nodes = True
        self.tree = self.asset.node_tree
        self.tree.nodes.clear()
        self.out = self.node('OutputWorld' if world else 'OutputMaterial', title)
        self.co = self.node('TexCoord').outputs['Normal' if world else 'Object']
        self.path = self.node('LightPath').outputs

    def node(self, kind, label='', **kwargs):
        n = self.tree.nodes.new('ShaderNode'+kind)
        n.label = label
        n.width = 228 if kind in ('BsdfPrincipled', 'ValToRGB') else 180
        for k, v in kwargs.items():
            setattr(n, k, v)
        return n

    def plug(self, n, key, val):
        sock = n.inputs[key]
        if hasattr(val, 'node'):
            self.tree.links.new(val, sock)
        else:
            sock.default_value = rgba(val) if sock.type == 'RGBA' else val

    def op(self, kind, *args, label='', **kwargs):
        n = self.node(kind, label, **kwargs)
        for i, v in enumerate(args):
            if v is not None:
                self.plug(n, i, v)
        return n.outputs[0]

    def attr(self, key, color=False):
        return self.node('Attribute', key, attribute_name=key).outputs['Color' if color else 'Fac']

    def mul(self, a, b, label=''):
        return self.op('Math', a, b, operation='MULTIPLY', label=label)

    def add(self, a, b, label=''):
        return self.op('Math', a, b, operation='ADD', label=label)

    def vec(self, a, b, op='MULTIPLY', label=''):
        return self.op('VectorMath', a, b, operation=op, label=label)

    def mix(self, t, a, b, mode='MIX', label=''):
        return self.op('MixRGB', t, a, b, blend_type=mode, label=label)

    def ramp(self, a, stops, label='', scale=1.):
        n = self.node('ValToRGB', label)
        self.plug(n, 0, self.mul(a, 1/scale) if scale != 1 else a)
        cr = n.color_ramp
        cr.elements.remove(cr.elements[1])
        for i, (k, v) in enumerate(stops):
            e = cr.elements.new(k/scale) if i else cr.elements[0]
            e.position, e.color = k/scale, rgba(v)
        return n.outputs[0]

    def noise(self, vec, scale, detail, rough=.59, distort=0., label=''):
        n = self.node('TexNoise', label)
        for k, v in zip(('Vector','Scale','Detail','Roughness','Distortion'),
                        (vec, scale, detail, rough, distort)):
            self.plug(n, k, v)
        return n.outputs[0]

    def bump(self, height, strength, distance, normal=None):
        n = self.node('Bump')
        for k, v in [('Height', height), ('Strength', strength), ('Distance', distance), ('Normal', normal)]:
            if v is not None:
                self.plug(n, k, v)
        return n.outputs[0]

    def shader(self, kind, label='', **args):
        n = self.node(kind, label)
        for k, v in args.items():
            self.plug(n, k.replace('_',' '), v)
        return n.outputs[0]

    def blend(self, k, a, b, label=''):
        return self.op('MixShader', k, a, b, label=label)

    def air(self, sh, sea=False):
        dist = self.node('CameraData').outputs['View Distance']
        transmission = self.ramp(dist, [(0,0.),(250,.011),(520,.026),(800,.062),
            (1400,.132),(2350,.226),(5400,.426),(12000,.60),(22000,.78),(60000,.97)],
            'Sea air • distance in metres', 60000.)
        color = (.185,.35,.69)
        if sea:
            color = self.ramp(dist, [(0,(.16,.32,.68)), (3000,(.115,.238,.555)),
                (12000,(.083,.187,.48)),(66000,(.193,.39,.92))], 'Marine boundary', 66000.)
        haze = self.shader('Emission', 'Atmospheric light', Color=color, Strength=1.)
        return self.blend(self.mul(self.path['Is Camera Ray'],transmission), sh, haze, 'Aerial perspective')

    def finish(self, sh):
        self.plug(self.out, 0, sh)
        # Space columns by longest path, keeping related inputs together.
        columns = {}
        def walk(n, d):
            if columns.get(n,-1) >= d:
                return
            columns[n] = d
            for i in n.inputs:
                if i.is_linked:
                    walk(i.links[0].from_node, d+1)
        walk(self.out, 0)
        heights = {'BSDF_PRINCIPLED':790, 'TEX_NOISE':510, 'TEX_VORONOI':550,
                   'LIGHT_PATH':530, 'TEX_COORD':335, 'MATH':215, 'ATTRIBUTE':270,
                   'VALTORGB':305, 'BUMP':305, 'VECT_MATH':330}
        for d in set(columns.values()):
            nodes = [n for n,v in columns.items() if v==d]
            h = [heights.get(n.type, 295) for n in nodes]
            y = sum(h)*.5
            for n, dy in zip(nodes,h):
                n.location = 800-277*d, y
                y -= dy
        for n in list(self.tree.nodes):
            if n not in columns:
                self.tree.nodes.remove(n)
        return self.asset
