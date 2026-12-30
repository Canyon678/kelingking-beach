"""Build shared Stage 04 environments on a fresh copy via Blender Lab MCP.
Azimuth starts on the +Y horizon and grows towards camera right (+X).
Colour values are linear. EV compensation is folded out of lamp and sky radiance.
"""
from pathlib import Path
from math import sin, cos, radians, degrees, atan2, asin
import bpy
from mathutils import Vector

base = Path(bpy.path.abspath('//Stage03'))
exec(compile((base/'Graph.py').read_text(encoding='utf-8-sig'), str(base/'Graph.py'), 'exec'))
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage04_')
assert s.camera.name == 'CAM | Kelingking • locked' and not bpy.app.is_job_running('RENDER')
assert s.frame_current == 1 and s.compositing_node_group is None
names = ['Dawn', 'Sunrise', 'Noon', 'Sunset', 'Night']
# Solar azimuth, elevation, direct irradiance, angular diameter, colour, EV, diffuse dome.
keys = [
    (193.,-5.,0.,1.,(1.,.32,.12),2.8,(.127,.188,.318)),
    (188.,8.5,5.48,1.24,(1.,.443,.143),1.15,(.224,.312,.505)),
    (degrees(atan2(.43,-.358)),degrees(asin(.842/Vector((.43,-.358,.842)).length)),
        6.2,1.56,(1.,.963,.897),.047,(.58,.72,1.02)),
    (12.,5.6,3.72,1.04,(1.,.309,.065),1.35,(.213,.186,.264)),
    (7.,-19.,0.,.91,(1.,.16,.036),6.75,(.075,.123,.223))
]
# Altitude colour stops, cloud shade / sunlit base / bright tips, deck offset, cover bias.
sky_keys = [
    ([(.224,.249,.391),(.62,.332,.356),(.222,.203,.366),(.078,.142,.283),(.021,.052,.148),(.006,.018,.073)],
     (.061,.082,.161),(.352,.217,.312),(.945,.443,.424),-.39,.018),
    ([(.712,.598,.562),(1.48,.664,.295),(.898,.468,.416),(.269,.392,.697),(.051,.182,.433),(.024,.074,.192)],
     (.237,.214,.362),(1.546,.673,.301),(2.66,1.534,.871),-.21,.004),
    ([(.203,.452,1.29),(.17,.409,1.21),(.135,.354,1.1),(.085,.267,.91),(.043,.15,.53),(.029,.09,.305)],
     (.324,.483,.83),(.982,1.29,1.92),(2.45,2.86,3.41),0.,-.022),
    ([(.889,.322,.087),(1.164,.325,.085),(.701,.158,.091),(.294,.114,.206),(.061,.084,.226),(.03,.048,.15)],
     (.091,.057,.105),(.652,.136,.066),(2.38,.631,.122),.29,.024),
    ([(.049,.081,.152),(.036,.061,.126),(.019,.036,.087),(.008,.018,.053),(.003,.007,.024),(.001,.002,.009)],
     (.009,.015,.033),(.026,.044,.088),(.079,.125,.197),.53,-.044)
]
# Aerosol scattering RGB, optical range scale, far spray, sea reflection scale.
air_keys = [
    ((.219,.245,.337),1.44,.173,1.28),
    ((.343,.392,.551),1.21,.41,1.17),
    ((.185,.35,.69),1.,1.,1.),
    ((.414,.181,.158),1.26,.245,1.14),
    ((.063,.111,.204),1.34,.098,1.16)
]
moon = (-22.,10.65,.127,.89,(.553,.745,1.))
def direction(az,el):
    a,e = radians(az),radians(el)
    return Vector((sin(a)*cos(e),cos(a)*cos(e),sin(e)))

def new_scene_set():
    assert len(bpy.data.scenes)==1 and s.name=='Kelingking | 03 • Noon'
    noon = s
    noon.world.use_fake_user = True
    noon.name = 'Kelingking | 04 • 03 Noon'
    light_collection = noon.collection.children[5]
    lamp = light_collection.objects[0]
    light_collection.name = '05 | Noon'
    for i, name in enumerate(names):
        if i==2:
            continue
        other = noon.copy()
        # Scene.copy() can produce a zero-user scene. Preserve it across reopen.
        other.use_fake_user = True
        other.name = f'Kelingking | 04 • {i+1:02d} {name}'
        assert other.collection!=noon.collection and other.collection.children[5]==light_collection
        other.collection.children.unlink(light_collection)
        local = bpy.data.collections.new('05 | '+name)
        other.collection.children.link(local)
        light = lamp.copy()
        light.data = lamp.data.copy()
        local.objects.link(light)
    # Share original material trees and make only the atmospheric inputs scene-dependent.
    for mat in [m for m in bpy.data.materials if m.name.startswith('S03 |')]:
        tree = mat.node_tree
        nodes = {n.label:n for n in tree.nodes if n.label}
        if 'Atmospheric light' not in nodes:
            continue
        def attr(key, x, y, channel='Fac'):
            node = tree.nodes.new('ShaderNodeAttribute')
            node.label = node.attribute_name = 'S04 '+key
            node.attribute_type = 'VIEW_LAYER'
            node.location = (x,y)
            return node.outputs[channel]
        def multiply(socket, control, offset=0):
            src = socket.links[0].from_socket
            node = tree.nodes.new('ShaderNodeMath')
            node.operation = 'MULTIPLY'
            node.label = control
            node.location = socket.node.location+Vector((-250.,-370.-offset))
            tree.links.new(src,node.inputs[0])
            tree.links.new(attr(control,node.location.x-240,node.location.y),node.inputs[1])
            tree.links.new(node.outputs[0],socket)
        haze = nodes['Atmospheric light']
        multiply(nodes['Sea air • distance in metres'].inputs[0],'Density')
        x,y = haze.location
        if 'Marine boundary' in nodes:
            marine = nodes['Marine boundary']
            mix = tree.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.label = 'Aerosol spectrum over water'
            mix.location = (x-240,y-360)
            mix.inputs[0].default_value = 1.
            tree.links.new(marine.outputs[0],mix.inputs[1])
            tree.links.new(attr('Marine',x-480,y-360,'Color'),mix.inputs[2])
            tree.links.new(mix.outputs[0],haze.inputs[0])
            multiply(nodes['Distant sunlit spray'].inputs[1],'Spray')
            fresnel = nodes['Fresnel • 1.333']
            multiply(fresnel.inputs[0],'Glint',180)
        else:
            tree.links.new(attr('Haze',x-240,y-310,'Color'),haze.inputs[0])

def offshore():
    mat = s.objects['Ocean | extended horizon'].data.materials[0]
    g = Graph.__new__(Graph)
    g.tree = mat.node_tree
    nodes = {n.label:n for n in g.tree.nodes if n.label}
    if 'Sea glitter • footprint' in nodes:
        return
    # Resolve the slope of long offshore wave fronts beyond the pixel footprint
    # of the near-field normals. Reduce peak response very close to the horizon.
    original = set(g.tree.nodes)
    distance = g.node('CameraData').outputs['View Distance']
    glint = nodes['Glint']
    profile = g.ramp(distance,[(0.,1.),(616.,1.),(1030.,.86),(1490.,.53),
                (2350.,.23),(4000.,.122),(9000.,.045),(22000.,.028)],'Sea glitter • footprint',22000.)
    control = g.node('Attribute','S04 Backlight',attribute_name='S04 Backlight',attribute_type='VIEW_LAYER').outputs['Fac']
    old = glint.inputs[0].links[0].from_socket
    g.plug(glint,0,g.mul(old,g.mix(control,1.,profile)))
    co = g.node('TexCoord').outputs['Object']
    w = g.noise(g.vec(co,(.46,1.,.12)),.058,2.4,.55,.29,'Offshore wave fronts')
    weight = g.ramp(distance,[(0.,0.),(585.,0.),(960.,.33),(1530.,.74),
                    (2600.,1.),(7800.,.66),(17800.,.1)],'Long waves',17800.)
    spec = nodes['Sky and cliff reflection']
    fresnel = next(n for n in g.tree.nodes if n.type=='FRESNEL')
    normal = g.bump(w,g.mul(weight,control),1.51,spec.inputs['Normal'].links[0].from_socket)
    for nd in (spec,fresnel):
        g.plug(nd,'Normal',normal)
    for j,n in enumerate(n for n in g.tree.nodes if n not in original):
        n.location = (-2800+(j%5)*270,-3800-(j//5)*580)

def marine_air():
    g = Graph.__new__(Graph)
    g.tree = s.objects['Ocean | extended horizon'].data.materials[0].node_tree
    nodes = {n.label:n for n in g.tree.nodes if n.label}
    if 'Projected haze' in nodes:
        return
    original = set(g.tree.nodes)
    def parameter(key,kind):
        return g.node('Attribute',key,attribute_name='S04 '+key,attribute_type='VIEW_LAYER').outputs[kind]
    inward = g.node('NewGeometry').outputs['Incoming']
    delta = g.vec(inward,parameter('Inward','Vector'),'DISTANCE').node.outputs[1]
    falloff = g.ramp(delta,[(0.,1.),(.16,.76),(.29,.366),(.52,.119),(.97,0.)],'Projected haze')
    view = g.node('CameraData').outputs['View Distance']
    fade = g.ramp(view,[(0.,0.),(520.,.05),(1340.,.35),(2500.,.81),(4700.,1.)],'Horizon glow',4700.)
    colour = nodes['Aerosol spectrum over water'].outputs[0]
    mist = g.mix(g.mul(falloff,fade),colour,parameter('Halo','Color'),'ADD','Light along sightline')
    g.plug(nodes['Atmospheric light'],'Color',mist)
    # Account for unresolved capillary slopes at grazing angles, preserving the near sea.
    wind = nodes['Wind corridors'].outputs[0]
    roughness = g.ramp(wind,[(.282,.168),(.442,.192),(.53,.233),(.687,.278)],'Gust slope')
    rough = g.mix(g.mul(parameter('Backlight','Fac'),fade),.18,roughness)
    spec = nodes['Sky and cliff reflection']
    g.plug(spec,'Roughness',rough)
    # Additional long swells: the short wave normals already filter out at this distance.
    co = g.node('TexCoord').outputs['Object']
    w = g.noise(g.vec(co,(.29,1.,.12)),.014,2.5,.55,.24,'Swell trains')
    weight = g.mul(parameter('Backlight','Fac'),fade)
    normal = g.bump(w,weight,6.2,spec.inputs['Normal'].links[0].from_socket)
    for nd in (spec,next(n for n in g.tree.nodes if n.type=='FRESNEL')):
        g.plug(nd,'Normal',normal)
    for j,n in enumerate(n for n in g.tree.nodes if n not in original):
        n.location = (-2800+(j%5)*270,-6000-(j//5)*610)

def horizon():
    # Thin the high-altitude scattering lobe near the unlit horizon at blue hour.
    g = Graph.__new__(Graph)
    g.tree = s.objects['Ocean | extended horizon'].data.materials[0].node_tree
    nodes = {n.label:n for n in g.tree.nodes if n.label}
    if 'Twilight boundary' in nodes:
        return
    original = set(g.tree.nodes)
    d = g.node('CameraData').outputs['View Distance']
    loss = g.node('Attribute','Twilight boundary',attribute_name='S04 Twilight',attribute_type='VIEW_LAYER')
    far = g.ramp(d,[(0.,0.),(9200.,0.),(22000.,.22),(47000.,.7),(66000.,1.)],'Offshore mist',66000.)
    k = g.mul(far,loss.outputs['Fac'])
    g.plug(nodes['Atmospheric light'],'Color',g.mix(k,nodes['Light along sightline'].outputs[0],0.))
    for j,n in enumerate(n for n in g.tree.nodes if n not in original):
        n.location = (-2770+(j%5)*270,-9100-(j//5)*520)

class Dome(Graph):
    def __init__(self, scene, name):
        self.asset = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
        scene.world = self.asset
        self.asset.use_nodes = True
        self.tree = self.asset.node_tree
        self.tree.nodes.clear()
        self.out = self.node('OutputWorld',name)
        self.co = self.node('TexCoord').outputs['Normal']
        self.path = self.node('LightPath').outputs

    def radius(self, vector, centre):
        return self.vec(vector,centre,'DISTANCE').node.outputs[1]

    def light(self,k,base,col,label=''):
        return self.mix(k,base,col,'ADD',label=label)

def environment(scene,i,source,ev,fill,diameter):
    g = Dome(scene,'S04 | '+names[i]+' • offshore sky')
    sky,shadow,lit,tips,drift,bias = sky_keys[i]
    ray = g.vec(g.co,(-1.,-1.,-1.))
    h = g.op('SeparateXYZ',ray).node.outputs[2]
    env = g.ramp(h,list(zip((0.,.04,.093,.166,.319,.74),sky)),'Sky • elevation')
    r = g.radius(ray,source)
    evening,night = i==3,i==4
    if evening or night:
        scatter = g.ramp(r,[(0.,1.),(.035,.71),(.07,.46),(.125,.26),(.20,.139),(.32,.073),(.55,.021),(.92,0.)],'Forward scattering')
        env = g.light(scatter,env,(5.65,2.05,.427) if evening else (.104,.172,.284))
        core = g.ramp(r,[(0.,1.),(.012,.71),(.018,.41),(.029,.14),(.057,.031),(.121,0.)],'Aureole')
        env = g.light(core,env,(14.,6.4,1.58) if evening else (.55,.76,.98))
    if night:
        stars = g.node('TexVoronoi','Fixed stellar sphere',voronoi_dimensions='3D')
        g.plug(stars,'Vector',ray)
        g.plug(stars,'Scale',107.)
        size = g.ramp(stars.outputs['Distance'],[(0.,1.),(.033,.82),(.067,.16),(.106,0.)],'Stellar profile')
        mag = g.op('SeparateXYZ',stars.outputs['Color']).node.outputs
        bright = g.ramp(mag[0],[(0.,.014),(.64,.055),(.92,.196),(.98,.494),(1.,1.)])
        clear = g.mul(g.ramp(h,[(0.,0.),(.058,.008),(.2,.92),(.32,1.)]),g.ramp(r,[(0.,0.),(.08,.05),(.34,1.)]))
        env = g.light(g.mul(g.mul(bright,size),clear),env,g.mix(mag[1],(3.1,3.7,5.4),(4.3,3.52,2.71)),'Stars • extinction')
    # Intersect a thin layer above the horizon. The softened reciprocal also compresses
    # the texture towards the horizon. Wind offsets are in units of cloud-base height.
    slope = g.op('Math',1.,g.add(g.op('Math',h,0.,operation='MAXIMUM'),.076),operation='DIVIDE')
    uv = g.vec(ray,g.op('CombineXYZ',slope,slope,.0))
    uv = g.vec(uv,(drift,0.,2.73),'ADD','Trade wind • offset')
    def layer(v,scale,d,rough,distort,label):
        return g.noise(v,scale,d,rough,distort,label)
    cirrus = layer(g.vec(uv,(.57,2.55,.4)),1.45,6.3,.57,.63,'Cirrus • sheared ice')
    streak = g.ramp(cirrus,[(.538,0.),(.61,.033),(.683,.128),(.814,.38)])
    horizon = g.ramp(h,[(0.,0.),(.019,.12),(.071,.76),(.18,1.)],'Cloud visibility')
    env = g.mix(g.mul(streak,horizon),env,g.mix(.51,lit,tips))
    # Two correlated noise fields with a second lookup displaced towards the light.
    # Approximate shadow penetration, fine sunlit rims and optical thickness independently.
    v = g.vec(uv,(1.,1.23,1.))
    mass = layer(v,1.03,5.,.57,.29,'Trade cumulus')
    edge = layer(v,5.2,5.4,.625,.26,'Billows')
    field = g.add(g.add(g.mul(mass,.76),g.mul(edge,.24)),bias)
    body = g.ramp(field,[(.502,0.),(.537,.036),(.562,.265),(.589,.752),(.641,.974),(.723,1.)],'Condensed water')
    ahead = g.vec(v,(source.x*.18,source.y*.21,.092),'ADD')
    density = layer(ahead,1.03,4.2,.56,.29,'Cloud self-shadow')
    penetration = g.ramp(density,[(.29,1.),(.427,.91),(.518,.47),(.621,.06),(.736,.0)])
    thin = g.ramp(field,[(.49,1.),(.58,.84),(.66,.105),(.77,0.)])
    factor = g.add(g.mul(penetration,.68),g.mul(thin,.39))
    colour = g.mix(factor,shadow,lit)
    crest = g.ramp(g.add(g.mul(edge,.66),g.mul(penetration,.34)),[(.416,0.),(.578,.12),(.706,.895),(.842,1.)])
    colour = g.mix(crest,colour,tips,label='Cloud top illumination')
    if evening or night:
        colour = g.light(g.mul(scatter,g.add(.13,g.mul(thin,.92))),colour,(9.,3.15,.76) if evening else (.29,.39,.56))
    cover = g.mul(horizon,g.mul(body,.73))
    env = g.mix(cover,env,colour,label='Broken maritime deck')
    # Low, vertically developed trade-wind towers sit under the higher, flatter deck.
    axis = g.vec(ray,(1.,1.,2.17))
    q = g.vec(axis,(drift*.26,0.,.12),'ADD')
    big = layer(q,4.75,5.,.54,.31,'Cumulus • convection')
    fleck = layer(q,21.,5.6,.617,.26,'Cumulus • erosion')
    d = g.radius(g.vec(ray,(1.53,1.,5.35)),(.53+drift*.63,.9,1.226))
    envelope = g.ramp(d,[(0.,.172),(.44,.132),(.66,.047),(.92,.0)],'Tower group • east')
    thick = g.add(g.add(g.mul(big,.72),g.mul(fleck,.28)),envelope)
    bank = g.ramp(g.add(thick,bias),[(.539,0.),(.571,.048),(.616,.423),(.671,.889),(.741,1.)],'Tower opacity')
    height = g.ramp(h,[(0.,0.),(.063,.04),(.118,.476),(.172,1.)])
    bank = g.mul(bank,height)
    towards = g.vec(q,(source.x*.041,source.y*.041,.084),'ADD')
    occlusion = layer(towards,4.75,4.6,.56,.27,'Cumulus • silver lining')
    rim = g.ramp(g.add(g.mul(occlusion,.72),g.mul(big,.28)),[(.369,1.),(.52,.722),(.613,.164),(.69,0.)])
    modelling = g.add(g.mul(fleck,.56),g.mul(rim,.44))
    tower = g.mix(g.ramp(modelling,[(.26,0.),(.495,.41),(.694,1.)]),shadow,lit)
    tower = g.mix(g.ramp(modelling,[(.514,0.),(.646,.32),(.754,1.)]),tower,tips)
    if evening or night:
        tower = g.light(g.mul(scatter,g.add(.055,rim)),tower,(7.5,2.1,.392) if evening else (.15,.265,.4))
    env = g.mix(bank,env,tower,label='Cumulus beneath cirrus')
    if evening or night:
        radius = radians(diameter)*.5
        disk = g.ramp(r,[(0.,1.),(.81*radius,.99),(.979*radius,.87),(1.023*radius,0.)],'Apparent disc')
        tint = (83.,46.,13.) if evening else (5.9,6.34,6.57)
        if night:
            maria = layer(ray,219.,4.,.64,.28,'Lunar relief')
            tint = g.mix(g.ramp(maria,[(.28,0.),(.73,.91)]),tint,(1.34,1.81,2.38))
        # The SUN lamp already supplies the compact specular source.
        visibility = g.mul(g.add(1.,g.mul(cover,-.92)),g.add(1.,g.mul(bank,-.96)))
        env = g.light(g.mul(disk,g.mul(visibility,g.path['Is Camera Ray'])),env,tint,'Disc behind veil')
    diffuse = g.mix(g.path['Is Diffuse Ray'],env,fill,label='Integrated skylight')
    return g.finish(g.shader('Background',Color=diffuse,Strength=2.**-ev))

def configure(i):
    scene = bpy.data.scenes[f'Kelingking | 04 • {i+1:02d} {names[i]}']
    scene.use_fake_user = True
    az,el,energy,angle,col,ev,fill = keys[i]
    scene['Sun azimuth'],scene['Sun elevation'] = az,el
    if i==4:
        az,el,energy,angle,col = moon
    source = direction(az,el)
    lamp = next(o for o in scene.objects if o.type=='LIGHT')
    lamp.name = names[i]+(' • Moon' if i==4 else ' • Sun')
    lamp.data.name = 'S04 | '+lamp.name
    lamp.rotation_euler = (-source).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy = energy*2.**-ev
    lamp.data.color = col
    lamp.data.angle = radians(angle)
    scene.view_settings.exposure = ev
    scene.view_layers[0].name = '00 • '+names[i]+' | Full'
    scene.render.filepath = f'//../Previews/Stage04/Study_{i+1:02d}_{names[i]}_'
    scene['lighting'] = f'S04 | {lamp.name} • az {az:.3f}° • alt {el:.3f}°'
    scene['handoff'] = '//../STAGE04.md'
    scene['review'] = 'Stage 04 | 1080p stills • phase 0'
    scene['plates'] = 'S03 recombine plates retained • relight all plates before reuse'
    scene['Cloud offset'] = sky_keys[i][4]
    haze,density,spray,glint = air_keys[i]
    # Keep the approved noon intensities exactly, including the +0.047 EV baseline.
    gain = 2.**(.047-ev)
    if i==2:
        lamp.data.energy = energy
    for layer in scene.view_layers:
        layer['S04 Haze'] = [v*gain for v in haze]
        layer['S04 Marine'] = [v*gain/ref for v,ref in zip(haze,air_keys[2][0])]
        layer['S04 Density'] = density
        layer['S04 Spray'] = spray*gain
        layer['S04 Glint'] = glint
        layer['S04 Twilight'] = (.33,.04,0.,0.,.58)[i]
        layer['S04 Backlight'] = (0.,0.,0.,1.,1.)[i]
        layer['S04 Inward'] = list(-source)
        halo = [(0.,0.,0.),(0.,0.,0.),(0.,0.,0.),(1.06,.374,.06),(.035,.061,.107)][i]
        layer['S04 Halo'] = [v*gain for v in halo]
    environment(scene,i,source,0. if i==2 else ev,fill,angle)
    return [scene.name,scene.world.name,lamp.name,lamp.data.energy,len(scene.objects)]

if len(bpy.data.scenes)==1:
    new_scene_set()
offshore()
marine_air()
horizon()
result = {'scenes':[configure(idx) for idx in globals().get('periods',range(5))]}
bpy.context.view_layer.update()
