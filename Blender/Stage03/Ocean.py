"""Build the noon shaders. Via Blender Lab MCP only, after Shelf.py on a Stage 03 copy."""
from pathlib import Path
import bpy
import math

base = Path(bpy.path.abspath('//Stage03'))
exec(compile((base/'Graph.py').read_text(encoding='utf-8-sig'),str(base/'Graph.py'),'exec'))
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage03_')
assert s.name.startswith('Kelingking | 03') and s.camera.name == 'CAM | Kelingking • locked'


def sky():
    g = Graph('Trade wind • noon sky', world=True)
    direction = g.vec(g.co, (-1.,-1.,-1.))
    h = g.op('SeparateXYZ', direction).node.outputs[2]
    sky = g.ramp(h,[(0,(.203,.452,1.29)),(.045,(.17,.409,1.21)),
        (.155,(.085,.267,.91)),(.317,(.043,.15,.53)),(.75,(.029,.09,.305))],
        'Marine sky • elevation')
    # Layered angular clouds. Use the same field for illumination, reflections and camera.
    v = g.vec(direction, (1.,1.,1.62))
    coarse = g.noise(v, 4.65, 4, .58, .29, 'Broken cumulus')
    lace = g.noise(v, 17., 5, .605, .34, 'Frayed margins')
    bank = g.noise(g.vec(direction,(.81,1.,5.6)), 4.15, 4, .6, .15, 'High ice')
    q = g.vec(direction, (.414,.879,.259), 'SUBTRACT')
    radius = g.vec(g.vec(q, (1.8,1.,6.15)), (0.,0.,0.), 'LENGTH').node.outputs[1]
    envelope = g.ramp(radius,[(0,.176),(.51,.14),(.79,.067),(1.,0.)], 'Cloud bank • east')
    density = g.add(g.add(g.mul(coarse,.70),g.mul(lace,.30)), envelope)
    body = g.ramp(density,[(.53,0.),(.59,.05),(.657,.35),(.71,.72),(.8,.94)], 'Optical thickness')
    streaks = g.ramp(bank,[(.54,0.),(.63,.083),(.78,.38)])
    k = g.mul(g.add(body,streaks),g.ramp(h,[(0,0.),(.035,.04),(.087,.53),(.18,.91),(.32,1.)]))
    cloud = g.ramp(g.add(g.mul(lace,.71),g.mul(h,.77)),[(.36,(.31,.47,.78)),(.54,(.68,1.04,1.59)),
        (.71,(1.86,2.29,3.08))], 'Sunlit vapour')
    env = g.mix(k, sky, cloud)
    # Hazy lower hemisphere. Lift the diffuse sky to account for scattered fill.
    light = g.mix(g.path['Is Diffuse Ray'],env,(.58,.72,1.02),label='Skylight diffusion')
    g.finish(g.shader('Background', Color=light, Strength=1.))
    sun = next(o for o in s.objects if o.type=='LIGHT')
    sun.name = 'Noon • southeast sun'
    sun.data.name = 'S03 | Marine sunlight'
    sun.rotation_euler = Vector((-.43,.358,-.842)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy = 6.2
    sun.data.angle = math.radians(1.56)
    sun.data.color = (1.,.963,.897)
    s['lighting'] = 'S03 • noon | Shared procedural sky • marine aerosol • directional sunlight'


def bottom():
    g = Graph('Sand shelf • submerged patches')
    n = g.noise(g.co, .087, 5, .69, .24)
    tint = g.ramp(n,[(.29,(.039,.059,.041)),(.39,(.116,.196,.123)),(.47,(.466,.57,.41)),
        (.57,(.73,.82,.68)),(.71,(.82,.865,.712))], 'Patch reef • carbonate sand')
    grit = g.noise(g.co,1.6,3,.58,.45)
    shimmer = g.ramp(grit,[(.34,.76),(.5,.91),(.615,1.22),(.63,.94)])
    submarine = g.mix(.78,tint,shimmer,'MULTIPLY')
    height = g.op('SeparateXYZ',g.co).node.outputs[2]
    sand = g.noise(g.co,.16,4,.68,.23)
    dry = g.ramp(sand,[(.29,(.639,.46,.23)),(.53,(.864,.675,.39)),(.71,(.96,.82,.53))])
    wet = g.attr('Shore wash')
    swash = g.mix(g.mul(wet,.69),dry,(.41,.274,.138),label='Damp sand')
    sub = g.ramp(g.mul(height,-1.),[(0,0.),(.32,.27),(1.64,1.)], 'Submerged beach',1.64)
    sand_color = g.mix(sub,swash,submarine)
    rough = g.ramp(wet,[(0,.73),(.67,.54),(1.,.244)])
    return g.finish(g.shader('BsdfPrincipled',Base_Color=sand_color,Roughness=rough,
                             Normal=g.bump(grit,.37,.044)))


def sea():
    g = Graph('Indian Ocean • water and surf')
    depth = g.attr('Optical depth m')
    crest = g.attr('Crest coverage')
    air = g.attr('Entrained air')
    view = g.node('CameraData').outputs['View Distance']
    # Oriented water normals at three scales. Suppress subpixel sparkle at the horizon.
    p = g.vec(g.co,(.47,1.,.14))
    w = g.noise(p,.32,3,.57,.34,'Cross sea')
    rip = g.noise(g.vec(g.co,(.32,1.,.20)),1.56,2.6,.53,.19,'Wind chop')
    swell = g.noise(g.co,.117,3,.64,.41,'Long swell')
    fade = g.ramp(view, [(0,.53),(405,.69),(850,.96),(1750,1.),(5000,.83),(15000,.38)],'Distance filter',15000.)
    norm = g.bump(swell,fade,.61)
    norm = g.bump(w,fade,.295,norm)
    norm = g.bump(rip,fade,.073,norm)
    fresnel = g.shader('Fresnel',IOR=1.333,Normal=norm)
    glancing = g.ramp(view,[(0,.95),(420,.91),(770,.435),(1300,.275),(2400,.20),(5000,.212),(22000,.195)],'Wind-roughened horizon',22000.)
    glossy = g.shader('BsdfAnisotropic','Sky and cliff reflection',Color=(.94,.977,1.),
                      Roughness=.18,Normal=norm)
    # Attenuated refracted rays meet sand or submerged rock. The tint approximates
    # the down-and-back path through the shelf without a world-sized volume.
    trans = g.ramp(depth,[(0,(.97,.986,.994)),(.8,(.431,.83,.818)),(1.9,(.042,.61,.59)),
        (3.8,(0.,.136,.148)),(6,(0.,.065,.083)),(9,(0.,.037,.052)),
        (14,(0.,.026,.03)),(21,(0.,.004,.007)),(27,(0.,0.,0.))], 'Extinction • metres',27.)
    refraction = g.shader('BsdfRefraction','Snell • seabed', Color=trans, Roughness=.052, IOR=1.333, Normal=norm)
    body = g.ramp(depth,[(0,(0.,.005,.01)),(1.7,(.0,.052,.067)),(5,(0.,.142,.151)),
        (9.,(0.,.139,.152)),(15.,(.0002,.068,.093)),(23.,(.0004,.031,.064)),
        (34.,(.0057,.019,.041)),(52.,(.0115,.021,.045))], 'In-water scattering',52.)
    wind = g.noise(g.vec(g.co,(.48,.94,.08)),.0085,4,.67,.3,'Wind corridors')
    streak = g.noise(g.vec(g.co,(.385,1.,.03)),.083,3,.62,.56,'Offshore capillaries')
    lanes = g.ramp(g.add(g.mul(wind,.54),g.mul(streak,.46)),[(.32,.71),(.47,.95),(.585,1.214),(.67,1.46)],'Gust contrast')
    sea_color = g.mix(.79,body,lanes,'MULTIPLY')
    sea_color = g.mix(.83,sea_color,g.ramp(w,[(.31,.66),(.52,.97),(.7,1.38)]),'MULTIPLY')
    catches = g.ramp(g.add(g.mul(streak,.62),g.mul(w,.38)),[(.495,0.),(.556,.067),(.602,.23),(.695,.82)])
    off = g.ramp(view,[(0,0.),(436,.08),(720,.56),(1210,1.),(2940,.51),(7700,.04)],'Offshore highlights',7700.)
    sea_color = g.mix(g.mul(catches,off),sea_color,(.019,.033,.056),'ADD')
    wakes = g.noise(g.vec(g.co,(1.2,.55,.3)),.42,3,.68,.72,'Broken undertow')
    below = g.mul(air,g.ramp(wakes,[(.31,.062),(.45,.156),(.56,.323),(.69,.68)]))
    colour = g.mix(below,sea_color,(.005,.242,.28),label='Return current')
    # Shallow sand bars lift the cyan under shallow, sunlit water.
    bars = g.ramp(depth,[(0.,0.),(1.2,0.),(4.5,1.),(9.,.94),(16.,.04),(26.,0.)],scale=26.)
    colour = g.mix(bars,colour,(0.,.037,.027),'ADD')
    diffuse = g.shader('BsdfDiffuse','Suspended particles', Color=colour, Roughness=.16, Normal=norm)
    subsurface = g.op('AddShader',diffuse,refraction)
    clear = g.blend(g.mul(glancing,fresnel),subsurface,glossy,'Fresnel • 1.333')
    # Warp a cellular lace field with two independent lengths of turbulent noise.
    curl = g.noise(g.co,.69,4,.675,.71,'Eddies').node.outputs[1]
    warped = g.vec(g.co,g.vec(curl,(1.34,1.34,.12)),'ADD')
    cells = g.node('TexVoronoi','Retreating foam',feature='DISTANCE_TO_EDGE',voronoi_dimensions='2D')
    g.plug(cells,'Vector',warped)
    g.plug(cells,'Scale',.687)
    lace = g.ramp(cells.outputs['Distance'],[(0,.24),(.048,.135),(.114,.023),(.20,0.)], 'Bubble network')
    froth = g.noise(warped,2.31,3,.72,.2,'Spume')
    streaks = g.noise(g.vec(warped,(.83,.46,.2)),.77,4,.61,.43,'Aerated streamers')
    fret = g.add(g.mul(froth,.97),g.mul(streaks,1.27))
    shore = g.attr('Swash distance')
    rocking = g.ramp(g.attr('Rock distance'),[(0.,1.),(12.,1.),(22.,0.)],scale=22.)
    splash = g.noise(g.vec(g.co,(1.1,.39,.2)),.213,3,.69,.44,'Onshore surge')
    fingers = g.ramp(splash,[(.29,.26),(.43,.62),(.51,.9),(.61,1.34),(.77,1.49)])
    pulses = g.ramp(shore,[(0.,.25),(15.,.75),(26.,1.)],scale=26.)
    crest = g.mul(crest,g.mix(g.mul(rocking,pulses),1.,fingers))
    impact = g.mul(g.attr('Windward'),g.ramp(view,[(0.,1.),(399.,1.),(437.,0.)],scale=437.))
    crest = g.add(crest,g.mul(.341,g.mul(air,impact)))
    base = g.ramp(crest,[(0,0.),(.18,.09),(.44,.275),(.8,.453),(1.,.579)],'Breaker cores')
    distant = g.mul(g.ramp(view,[(0,0.),(803,0.),(1200,1.)],scale=1200.),g.ramp(crest,[(0,0.),(.14,.61),(.36,1.)]))
    field = g.add(g.add(base,lace),g.add(fret,g.add(-1.145,g.mul(distant,.287))))
    cover = g.mul(g.ramp(field,[(.15,0.),(.28,.029),(.46,.21),(.587,.78),(.722,1.)],'Broken crests'),
                  g.ramp(crest,[(0,0.),(.058,.018),(.164,.59),(.28,1.)]))
    pigment = g.ramp(froth,[(.26,(.23,.54,.56)),(.47,(.718,.889,.93)),(.62,(.99,1.,1.))])
    foam = g.shader('BsdfDiffuse','White water',Color=pigment, Normal=g.bump(froth,.54,.105,norm),Roughness=.62)
    far_surf = g.shader('Emission','Distant sunlit spray',Color=(.495,.793,.922),Strength=g.mul(distant,.96))
    skin = g.blend(cover,clear,g.op('AddShader',foam,far_surf),'Crests over water')
    # Let sunlight reach submerged surfaces. The attenuation above accounts for the return path.
    lit = g.blend(g.path['Is Shadow Ray'],skin,g.shader('BsdfTransparent',Color=(.92,.971,.99)))
    return g.finish(g.air(lit,sea=True))

sky()
s.objects['Shelf | submerged sand and reef'].data.materials.clear()
s.objects['Shelf | submerged sand and reef'].data.materials.append(bottom())
s.objects['Beach | full hidden arc'].data.materials[0] = s.objects['Shelf | submerged sand and reef'].data.materials[0]
s.objects['Ocean | extended horizon'].data.materials[0] = sea()
s.cycles.max_bounces = 6
s.cycles.glossy_bounces = 3
s.cycles.transmission_bounces = 4
s.cycles.diffuse_bounces = 3
s.cycles.blur_glossy = .54
s.cycles.sample_clamp_indirect = 5.
s.render.filter_size = 1.25
s.view_settings.exposure = .047
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.image_settings.color_depth = '16'
s.cycles.seed = 5974
bpy.context.view_layer.update()
result = {'sky':s.world.name,'water':s.objects['Ocean | extended horizon'].data.materials[0].name,'sun':s['lighting']}
