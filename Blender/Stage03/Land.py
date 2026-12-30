"""Noon limestone and foliage. Execute via Blender Lab MCP after Ocean.py."""
from pathlib import Path
import bpy

base = Path(bpy.path.abspath('//Stage03'))
exec(compile((base/'Graph.py').read_text(encoding='utf-8-sig'),str(base/'Graph.py'),'exec'))
assert Path(bpy.data.filepath).stem.startswith('Kelingking_Cliff_Stage03_')
assert s.name.startswith('Kelingking | 03') and s.camera.name == 'CAM | Kelingking • locked'


def stone():
    g = Graph('Bedded calcarenite • karst and salt')
    co = g.co
    z = g.op('SeparateXYZ',co).node.outputs[2]
    dip = g.attr('Limestone dip')
    bed = g.vec(g.vec(co,(.139,.139,0.)),g.op('CombineXYZ',0.,0.,dip),'ADD')
    bedding = g.noise(bed,1.83,3.7,.61,.21,'Fine laminae')
    seams = g.attr('Seams')
    cover = g.attr('Scrub cover')
    runoff = g.attr('Runoff')
    grime = g.noise(g.vec(co,(.37,.37,.046)),.92,4,.73,.52,'Runoff staining')
    eros = g.noise(co,.37,5,.69,.26,'Differential erosion')
    pores = g.noise(co,3.3,3,.63,.46,'Salt pitting')
    vegetated = g.ramp(cover,[(0,0.),(.21,.07),(.6,.95),(.82,1.)],'Vegetated ledges')
    bare = g.add(1.,g.mul(vegetated,-1.))
    strata = g.ramp(bedding,[(.18,.63),(.328,.99),(.374,.41),(.415,.81),(.47,1.18),
        (.57,1.25),(.619,.63),(.642,.29),(.669,.86),(.72,1.16)],'Soft and resistant bands')
    wall = g.mix(g.mul(bare,.79),g.attr('Karst',True),strata,'MULTIPLY')
    scale = g.ramp(eros,[(.265,.35),(.434,.82),(.524,1.20),(.69,1.54)])
    stone = g.mix(.85,wall,scale,'MULTIPLY')
    rust = g.ramp(g.add(g.mul(grime,.72),g.mul(runoff,.28)),
        [(.28,(.552,.51,.48)),(.445,(.897,.914,.94)),(.56,(1.13,1.128,1.125)),
         (.638,(1.,.867,.691)),(.75,(.41,.372,.347))], 'Oxides • rain streaks')
    weather = g.mix(bare,stone,rust,'MULTIPLY')
    salt = g.mix(g.mul(seams,.51),weather,(.48,.455,.48),'MULTIPLY')
    grit = g.ramp(pores,[(.31,.31),(.46,.83),(.579,1.25),(.72,1.64)])
    cut = g.mix(.92,salt,grit,'MULTIPLY')
    # Salt spray and irregular wet rock close to sea level.
    elevation = g.add(z,g.mul(eros,3.8))
    damp = g.ramp(elevation,[(0,1.),(2.4,.93),(4.6,.64),(7.6,.12),(11.,0.)],'Spray height',11.)
    wet = g.add(g.mul(damp,.76),g.mul(g.attr('Intertidal'),.24))
    # Low wind-clipped cover interspersed with dry stems and exposed rock.
    mats = g.noise(co,.18,5,.71,.48,'Salt-tolerant ground cover')
    lichen = g.ramp(g.add(g.mul(mats,.66),g.mul(eros,.34)),[(.34,(.258,.273,.168)),
        (.442,(.451,.484,.25)),(.51,(.686,.606,.47)),(.612,(1.24,1.09,.811)),(.73,(1.36,1.19,.95))])
    canopy = g.mix(g.mul(vegetated,.94),cut,lichen,'MULTIPLY')
    # Small bare pockets in the shrub line and thin grasses down damp gullies.
    residue = g.ramp(g.add(g.mul(grime,.37),g.mul(mats,.63)),
                      [(.366,.92),(.438,.43),(.498,.0),(.59,.03),(.72,.78)])
    pocket = g.mul(g.mul(residue,g.ramp(cover,[(0,.015),(.26,.47),(.59,.62),(1.,.22)])),
                   g.ramp(z,[(0,0.),(3.,0.),(12.,1.)],scale=12.))
    vegetation = g.mix(pocket,canopy,g.mix(1.,(.102,.105,.039),grit,'MULTIPLY'))
    color = g.mix(wet,vegetation,(.54,.616,.68),'MULTIPLY')
    rough = g.mix(wet,g.ramp(grime,[(.36,.69),(.71,.91)]),.225)
    normal = g.bump(strata,g.mul(bare,.62),.22)
    normal = g.bump(eros,.61,.58,normal)
    normal = g.bump(pores,.67,.17,normal)
    rock = g.shader('BsdfPrincipled', 'Weathered limestone', Base_Color=color,Roughness=rough,
                    Specular_IOR_Level=.37,Normal=normal)
    return g.finish(g.air(rock))


def brush():
    g = Graph('Coastal scrub • sun and shelter')
    clump = g.noise(g.co,.132,4,.69,.26,'Clumps on ledges')
    leaf = g.noise(g.co,2.72,3,.61,.29,'Fine foliage')
    variations = g.ramp(clump,[(.29,(.62,.67,.56)),(.48,(.881,.846,.766)),
        (.562,(1.,1.08,.96)),(.74,(1.48,1.31,.95))],'Olive • ochre • forest')
    c = g.mix(.89,g.attr('Canopy',True),variations,'MULTIPLY')
    exposure = g.ramp(g.attr('Wind flex'),[(0,.51),(.5,.97),(1.,1.24)],'Canopy tips')
    fine = g.ramp(leaf,[(.29,.24),(.455,.71),(.61,1.265),(.72,1.62)])
    color = g.mix(.91,g.mix(.68,c,exposure,'MULTIPLY'),fine,'MULTIPLY')
    lit = g.shader('BsdfPrincipled',Base_Color=color,Roughness=.69,Specular_IOR_Level=.218,
                   Normal=g.bump(leaf,.79,.24))
    through = g.shader('BsdfTranslucent',Color=g.mix(.77,color,(1.32,1.39,1.15),'MULTIPLY'))
    return g.finish(g.air(g.blend(.19,lit,through,'Backlit scrub')))


def vine():
    g = Graph('Sea grape • transmitted leaf')
    length = g.attr('Leaf length')
    side = g.op('Math',g.attr('Leaf side'),operation='ABSOLUTE')
    curl = g.op('Math',side,1.385,operation='POWER')
    along = g.add(length,g.mul(curl,-.167))
    rib = g.op('Math',g.mul(along,49.),operation='SINE')
    veins = g.ramp(rib,[(0,0.),(.81,.056),(.979,.32),(1.,.47)],'Secondary veins')
    mid = g.ramp(side,[(0,.975),(.019,.87),(.057,0.)],'Midrib')
    net = g.add(mid,veins)
    fine = g.noise(g.co,116.,3,.65,.21,'Cuticle')
    green = g.noise(g.co,12.8,5,.64,.31,'Mottle')
    bush = g.noise(g.co,.95,3,.56,.34,'Vine populations')
    variation = g.ramp(bush,[(.255,(.598,.827,1.49)),(.48,(.841,.938,1.32)),
        (.57,(.93,1.,.9)),(.713,(1.24,1.07,.7))],'Evergreen to lime')
    pigment = g.mix(.92,g.attr('Leaf pigment',True),variation,'MULTIPLY')
    blotch = g.ramp(green,[(.25,(.31,.37,.34)),(.413,(.748,.754,.72)),(.564,(1.1,1.09,1.13)),
                           (.7,(1.55,1.34,.89))],'Chlorophyll')
    color = g.mix(.93,pigment,blotch,'MULTIPLY')
    edge = g.mul(g.ramp(side,[(0,0.),(.88,0.),(1.,.53)]),g.ramp(fine,[(.42,.07),(.61,.71)]))
    leaf = g.mix(edge,color,(.242,.234,.056))
    albedo = g.mix(g.mul(net,.71),leaf,(.255,.332,.106),label='Vascular network')
    normal = g.bump(fine,.39,.0054)
    normal = g.bump(net,.55,.011,normal)
    normal = g.bump(green,.51,.045,normal)
    surface = g.shader('BsdfPrincipled','Waxy epidermis',Base_Color=albedo,
                       Specular_IOR_Level=.585,Roughness=g.ramp(green,[(.285,.24),(.61,.439)]),
                       Normal=normal,IOR=1.44)
    light = g.mix(.87,albedo,(1.56,1.59,1.34),'MULTIPLY')
    back = g.shader('BsdfTranslucent','Thin leaf tissue',Color=light,Normal=normal)
    weight = g.ramp(g.add(g.mul(green,.58),g.mul(length,.42)),[(.22,.162),(.46,.264),(.77,.406)])
    return g.finish(g.blend(weight,surface,back,'Leaf transmission'))


def twig():
    g = Graph('Twigs • weathered bark')
    n = g.noise(g.co,34.,4,.66,.34)
    bark = g.ramp(n,[(.28,(.046,.024,.009)),(.54,(.167,.109,.051)),(.7,(.33,.264,.12))])
    return g.finish(g.shader('BsdfPrincipled',Base_Color=bark,Roughness=.77,Normal=g.bump(n,.55,.012)))


karst, scrub, leaf_mat, bark_mat = stone(), brush(), vine(), twig()
for ob in s.objects:
    group = ob.name.split()[0]
    if group in ('Cape','East','Ridge','Stack','Far','Ledge'):
        mats = [karst]*len(ob.data.materials)
    elif group in ('Heather','Scrub'):
        mats = [scrub]
    elif group == 'Thicket':
        mats = [leaf_mat,leaf_mat,bark_mat]
    elif group == 'Shoots':
        mats = [leaf_mat]
    elif group == 'Twigs':
        mats = [bark_mat]
    else:
        continue
    assert len(mats) == len(ob.data.materials)
    for i,m in enumerate(mats):
        ob.data.materials[i] = m
bpy.context.view_layer.update()
result = {m.name:[m.users,len(m.node_tree.nodes)] for m in (karst,scrub,leaf_mat,bark_mat)}
