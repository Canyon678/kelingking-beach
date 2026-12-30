"""Stage 03. Run once via Blender Lab MCP on a new work copy of Stage 02.
Build a submerged apron and derive wave exposure from the original rock distances.
All distances and the depth approximation use scene metres.
"""
import bpy
import numpy as np
from pathlib import Path

s = bpy.context.scene
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage03_')
assert s.name.startswith("Kelingking | 02") and not s.compositing_node_group
water = s.objects['Ocean | extended horizon']
mesh = water.data
assert 'Optical depth m' not in mesh.attributes
xyz = np.empty((len(mesh.vertices), 3), 'f')
mesh.vertices.foreach_get('co', xyz.ravel())
x, y, z = xyz.T
nx, ny = len(np.unique(x)), len(np.unique(y))
assert nx*ny == len(x) and (x[:nx][1:] > x[:nx][:-1]).all()
assert np.all(x.reshape(ny, nx) == x[:nx])


def field(key):
    out = np.empty(len(x), 'f')
    mesh.attributes[key].data.foreach_get('value', out)
    return out


def put(name, value):
    assert np.isfinite(value).all()
    attr = mesh.attributes.new(name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.ascontiguousarray(value, dtype='f'))


def sat(t):
    return np.clip(t, 0., 1.)


def smooth(a, b, t):
    k = sat((t-a)/(b-a))
    return k*k*(3-2*k)


def bell(v):
    return np.exp(-np.square(v))


def patch(cx, cy, w, h):
    return bell((x-cx)/w) * bell((y-cy)/h)


# Seeded, rotated grids give broad variations of colour and wave energy.
table = np.random.default_rng(35974).uniform(-1, 1, 262144).astype('f')


def noise(a, b, seed, angle=.33):
    cos, sin = np.float32(np.cos(angle)), np.float32(np.sin(angle))
    u, v = (x*cos-y*sin)/a, (x*sin+y*cos)/b
    i, j = np.floor(u), np.floor(v)
    h = i.astype('i')+j.astype('i')*349+1051*seed
    u, v = smooth(0, 1, u-i), smooth(0, 1, v-j)
    def row(k):
        return table[k & 262143]*(1-u)+table[(k+1) & 262143]*u
    return row(h)*(1-v)+row(h+349)*v


shore = field('Swash distance')
rock = field('Rock distance')
lagoon = field('Lagoon')
breaks = field('Break zone')
trace = field('Foam potential')
large = noise(36., 29., 9, 1.05)
medium = noise(12., 16., 28, -.63)
splash = noise(3.7, 5.8, 42, -.92) + .48*noise(1.7, 1.5, 119)
shoals = large + .6*medium + .32*noise(5.5, 5., 31, 1.6) + .14*splash
# A shallow sand fan, an outer pocket under the cape and a deeper central channel.
fan = smooth(-128, -64, x)*smooth(495, 325, y)*smooth(245, 96, x)
cove = patch(-37, 447, 64, 36)
sand = np.minimum(41., .134*shore + .00054*shore**2)
sand += (1-fan)*19*smooth(17, 110, shore)
sand += (4.1*shoals + 3.0*(.7-lagoon))*smooth(12, 78, shore)
sand += 12.*patch(30, 336, 61, 37) + 4.2*patch(40, 303, 35, 31)
shelf = 35 - 29*cove - 9.2*lagoon + 4.6*shoals
depth = np.maximum(.09, np.minimum(sand, np.maximum(3.8, shelf)))
depth += 3.8*smooth(22, 1, rock)*smooth(15., 60., shore)
depth = np.minimum(52., depth+smooth(560, 1600, y)*19.)
put('Optical depth m', depth)
# Use the ocean grid to meet the existing submerged beach. End well beyond
# the range where the transmitted bottom is visible through the water.
subset = ((x > -390) & (x < 488) & (y > 78) & (y < 698))
gx = np.unique(x[subset])
gy = np.unique(y[subset])
co = np.column_stack((x[subset], y[subset], -depth[subset]-.23))
w = len(gx)
idx = np.arange(len(co), dtype='i').reshape(len(gy), w)[:-1, :-1].ravel()
faces = idx[:, None] + np.array([0, 1, w+1, w], 'i')
bed = bpy.data.meshes.new('S03 | Sand apron and reef')
bed.vertices.add(len(co))
bed.vertices.foreach_set('co', co.ravel())
bed.loops.add(faces.size)
bed.loops.foreach_set('vertex_index', faces.ravel())
bed.polygons.add(len(idx))
bed.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4, dtype='i'))
bed.polygons.foreach_set('use_smooth', np.ones(len(idx), dtype=bool))
bed.update(calc_edges=True)
reef = bpy.data.objects.new('Shelf | submerged sand and reef', bed)
water.users_collection[0].objects.link(reef)
reef['source'] = 'S03 | Approximate bathymetry, derived from shore distances and photo'
# Exposure follows the seaward normal of the rock line. Shoreward facets
# are sheltered. A displaced crest, return current and entrained air have
# different footprints and do not share an edge.
dy, dx = np.gradient(rock.reshape(ny, nx), np.unique(y), np.unique(x))
face = sat(.49+.32*dx.ravel()-.36*dy.ravel())
stack = patch(-209, 389, 33, 24)
head = patch(-26, 387, 15, 35)
east = patch(217, 344, 49, 64)
outer = patch(-12, 511, 21, 38)
lee = patch(-65, 490, 58, 26)
impact = sat(.08+.38*face+.21*large+.48*medium+.14*splash +
             .82*stack + .95*head + .67*east + .48*outer - .29*lee)
width = (2.2+13*impact)*(1+.29*medium+.21*splash)
run = np.maximum(0., rock+1.28*splash+1.46*medium)
band = bell((run-width*.43)/(1.+width*.32))
hiss = bell((run-width*.95)/(1.5+width*.65))
crest = (.17+.66*impact)*band + (.07+.29*impact)*hiss
crest += .16*breaks*impact + .10*smooth(3.5, 0, rock)
crest *= smooth(50, 21, rock)
# Windward white water, interrupted by several longershore gaps.
wash = (shore + 1.28*splash + 1.94*medium)
arc = 4.5+3.6*noise(17, 23, 53)+2.3*large
coast = smooth(417, 371, y)*smooth(-115, -69, x)
beach = coast*(.56*bell((wash-arc)/3.3)+.36*bell(wash/3.1)+.19*breaks)
beach *= .83+.31*noise(18, 19, 92)+.22*medium
outlying = smooth(680, 925, y)*sat(trace*1.14)*(.76+.51*medium)
white = sat(crest+beach+outlying+.18*trace*smooth(13, 34, rock)+
            .105*splash*smooth(33, 6, rock))
plume = sat(hiss*(.31+.8*impact)+smooth(16, 1, shore)*coast*.43+
            .56*outlying+.24*trace+.39*impact*bell((run-width*1.21)/12.))
# Leeward side of the stack and the lee of the cape. The long swell
# separates from the rock and breaks again in narrow fingers down-current.
lee_side = sat(.82*patch(-177,416,24,31)+.7*patch(-182,389,11,10)
               +.66*patch(-237,414,14,16)+.66*patch(-51,359,17,13)
               +.61*patch(-16,545,21,39)+.55*patch(-29,357,13,16))
white *= 1-.90*lee_side
plume *= 1-.91*lee_side
bore = sat(.81*patch(-223,389,15,14)+.83*patch(-192,380,10,10)
           +.91*patch(-26,390,18,28)+.64*patch(227,353,40,56))
swell = noise(3.4,10.,151,-.72)+.37*splash
jet = bell((rock-14.-2.3*swell-4.8*medium)/3.6)
white = sat(white*(.845+.21*swell) + bore*(.38+.42*swell)*jet +
            .26*coast*bell((wash-arc-3)/3.2) + .17*outlying)
plume = sat(.89*plume + .61*bore*jet)
put('Crest coverage', white)
put('Entrained air', plume)
put('Windward', impact)
mesh.update()
s.name = 'Kelingking | 03 • Noon'
s.view_layers[0].name = '00 • Noon | Full'
s.render.filepath = '//../Previews/Stage03/Study_'
s['review'] = 'Stage 03 | Noon • material and layer review'
s['handoff'] = '//../STAGE03.md'
s['shore_note'] = 'S03 | Measured shore distances, inferred depth in m, windward exposure, crest coverage and entrained air. Rebuild after shoreline changes.'
bpy.context.view_layer.update()
result = {'bottom_faces':len(bed.polygons), 'depth_m':[float(depth.min()),float(depth.max())],
          'white_pixels_over_half':int(np.sum(white>.5)), 'above_water':int(np.sum(co[:,2]>=0))}
