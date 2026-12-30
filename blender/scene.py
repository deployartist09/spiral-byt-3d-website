import bpy, math, random, os, sys
from mathutils import Vector
random.seed(11)
TEX='/tmp/spiral/tex/'
PBR='/home/hatch/workspace/ts-spaces/spiral-byt-3d-building-design/assets/pbr/'
OUT='/tmp/spiral/out/'
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['hero_close']
JOB=argv[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
cy=scene.cycles
cy.samples=40; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.02
cy.max_bounces=5; cy.diffuse_bounces=3; cy.glossy_bounces=3
cy.transmission_bounces=2; cy.transparent_max_bounces=4
cy.caustics_reflective=False; cy.caustics_refractive=False
cy.sample_clamp_indirect=3.0; cy.use_light_tree=True
scene.render.resolution_x=1280; scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-0.1
scene.unit_settings.system='METRIC'

# ---------- materials ----------
def mat(name,color,rough=0.8,metal=0.0,emit=None,emit_str=0.0,alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if emit:
        b.inputs['Emission Color'].default_value=(*emit,1)
        b.inputs['Emission Strength'].default_value=emit_str
    if alpha<1:
        b.inputs['Alpha'].default_value=alpha
        m.surface_render_method='BLENDED'
    return m
def texmat(name,path,rough=0.85,scale=1.0,emit_str=0.0,box=False,tint=(1,1,1)):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord')
    mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale)
    tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(path)
    if box: tx.projection='BOX'; tx.projection_blend=0.25
    nt.links.new(tc.outputs['Object' if box else 'UV'],mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'],tx.inputs['Vector'])
    if tint!=(1,1,1):
        mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
        mix.inputs[2].default_value=(*tint,1)
        nt.links.new(tx.outputs['Color'],mix.inputs[1])
        nt.links.new(mix.outputs['Color'],b.inputs['Base Color'])
        if emit_str: nt.links.new(mix.outputs['Color'],b.inputs['Emission Color'])
    else:
        nt.links.new(tx.outputs['Color'],b.inputs['Base Color'])
        if emit_str: nt.links.new(tx.outputs['Color'],b.inputs['Emission Color'])
    b.inputs['Roughness'].default_value=rough
    try: b.inputs['Specular IOR Level'].default_value=0.18
    except Exception: pass
    if emit_str: b.inputs['Emission Strength'].default_value=emit_str
    return m

M={}
M['cream']=texmat('cream',PBR+'plaster-diff.jpg',0.9,0.35,box=True,tint=(0.96,0.90,0.80))
M['concrete']=texmat('concrete',PBR+'concrete-diff.jpg',0.92,0.4,box=True,tint=(0.82,0.82,0.84))
M['marble']=texmat('marble',PBR+'marble-diff.jpg',0.16,0.55,box=True)
M['asphalt']=texmat('asphalt',PBR+'asphalt-diff.jpg',0.95,0.12,box=True,tint=(0.55,0.56,0.60))
M['wood']=texmat('wood',PBR+'wood-diff.jpg',0.55,0.5,box=True,tint=(0.85,0.66,0.48))
M['wood_dark']=texmat('wood_dark',PBR+'wood-diff.jpg',0.5,0.5,box=True,tint=(0.45,0.30,0.20))
M['brick']=texmat('brick',PBR+'brick-diff.jpg',0.9,0.35,box=True,tint=(0.8,0.62,0.55))
M['sign_main']=texmat('sign_main',TEX+'sign_main.png',0.85,1,emit_str=0.7)
M['sign_pep']=texmat('sign_pep',TEX+'sign_peppers.png',0.85,1,emit_str=0.7)
M['sign_gt']=texmat('sign_gt',TEX+'sign_gt.png',0.5,1,emit_str=0.35)
M['poster']=texmat('poster',TEX+'poster.png',0.6,1,emit_str=0.25)
M['fac_a']=texmat('fac_a',TEX+'facade_a.png',0.9,2.2,emit_str=0.55)
M['fac_b']=texmat('fac_b',TEX+'facade_b.png',0.9,2.2,emit_str=0.55)
M['fac_c']=texmat('fac_c',TEX+'facade_c.png',0.9,2.2,emit_str=0.55)
M['whiteboard']=texmat('whiteboard',TEX+'whiteboard.png',0.35,1,emit_str=0.12)
M['menu']=texmat('menu',TEX+'menu.png',0.5,1,emit_str=0.4)
M['libwall']=texmat('libwall',TEX+'library_wall.png',0.8,1,emit_str=0.08)
M['glass']=mat('glass',(0.05,0.13,0.16),0.06,0.1,emit=(0.45,0.30,0.14),emit_str=0.10,alpha=0.42)
M['glass_cool']=mat('glass_cool',(0.06,0.15,0.19),0.05,0.15,emit=(0.22,0.34,0.40),emit_str=0.10,alpha=0.46)
M['glow_cafe']=texmat('glow_cafe',TEX+'glow_cafe.png',0.9,1,emit_str=1.25)
M['glow_class']=texmat('glow_class',TEX+'glow_class.png',0.9,1,emit_str=1.05)
M['glow_lib']=texmat('glow_lib',TEX+'glow_library.png',0.9,1,emit_str=1.05)
M['warm_in']=mat('warm_in',(0.98,0.80,0.55),0.9,0,emit=(1.0,0.72,0.40),emit_str=1.15)
M['cool_in']=mat('cool_in',(0.85,0.92,0.95),0.9,0,emit=(0.75,0.88,0.95),emit_str=0.85)
M['bronze']=mat('bronze',(0.42,0.30,0.16),0.38,0.85)
M['gold']=mat('gold',(0.79,0.63,0.30),0.32,0.9,emit=(0.5,0.36,0.12),emit_str=0.15)
M['darkmetal']=mat('darkmetal',(0.08,0.09,0.10),0.45,0.75)
M['chrome']=mat('chrome',(0.75,0.78,0.80),0.18,0.95)
M['teal']=mat('teal',(0.035,0.42,0.46),0.32,0.05)
M['teal_dark']=mat('teal_dark',(0.02,0.28,0.32),0.4,0.05)
M['teal_wall']=mat('teal_wall',(0.16,0.48,0.52),0.85)
M['wall']=mat('wall',(0.90,0.91,0.92),0.92)
M['wall_warm']=mat('wall_warm',(0.93,0.87,0.76),0.92)
M['ceil']=mat('ceil',(0.94,0.94,0.93),0.95)
M['red']=mat('red',(0.36,0.055,0.045),0.5)
M['black']=mat('black',(0.05,0.05,0.06),0.6)
M['white']=mat('white',(0.95,0.95,0.94),0.6)
M['leaf']=mat('leaf',(0.045,0.15,0.06),0.95)
M['leaf2']=mat('leaf2',(0.06,0.20,0.075),0.95)
M['trunk']=mat('trunk',(0.23,0.16,0.11),0.95)
M['grass']=mat('grass',(0.07,0.16,0.08),1.0)
M['paver']=texmat('paver',PBR+'concrete-diff.jpg',0.9,0.8,box=True,tint=(0.52,0.48,0.44))
M['roadmark']=mat('roadmark',(0.92,0.92,0.90),0.8,0,emit=(0.9,0.9,0.88),emit_str=0.06)
M['lamp']=mat('lamp',(1,0.85,0.6),0.4,0,emit=(1.0,0.78,0.48),emit_str=3.2)
M['tube']=mat('tube',(1,1,1),0.4,0,emit=(0.95,0.98,1.0),emit_str=2.4)
M['pendant']=mat('pendant',(1,0.8,0.55),0.4,0,emit=(1.0,0.70,0.38),emit_str=2.6)

# ---------- helpers ----------
def box(name,loc,dims,material,rot=(0,0,0),bevel=0.0,parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material: o.data.materials.append(material)
    if bevel>0:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=2
        bpy.ops.object.shade_smooth()
    if parent: o.parent=parent
    return o
def plane(name,loc,size,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.dimensions=(size[0],size[1],0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material: o.data.materials.append(material)
    return o
def cyl(name,loc,r,h,material,rot=(0,0,0),verts=20):
    bpy.ops.mesh.primitive_cylinder_add(location=loc,rotation=rot,vertices=verts,radius=r,depth=h)
    o=bpy.context.object; o.name=name
    if material: o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o
def sphere(name,loc,r,material,scale=(1,1,1)):
    bpy.ops.mesh.primitive_ico_sphere_add(location=loc,radius=r,subdivisions=3)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for v in o.data.vertices:
        n=v.co.normalized(); d=1+random.uniform(-0.16,0.16)
        v.co=n*r*d
        v.co.x*=scale[0]; v.co.y*=scale[1]; v.co.z*=scale[2]
    if material: o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o
def light(name,typ,loc,energy,color,rot=(0,0,0),size=5):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='AREA': ld.shape='RECTANGLE'; ld.size=size; ld.size_y=size*0.5
    if typ=='SUN': ld.angle=0.035
    o=bpy.data.objects.new(name,ld); o.location=loc; o.rotation_euler=rot
    scene.collection.objects.link(o); return o
def cam(loc,look,lens=32):
    cd=bpy.data.cameras.new('cam'); cd.lens=lens; cd.clip_end=600
    cd.dof.use_dof=True; cd.dof.focus_distance=(Vector(loc)-Vector(look)).length
    cd.dof.aperture_fstop=5.6
    o=bpy.data.objects.new('cam',cd); o.location=loc
    d=Vector(look)-Vector(loc)
    o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(o); scene.camera=o; return o
def world(sky_elev,sun_rot,strength):
    w=bpy.data.worlds.new('w'); w.use_nodes=True; scene.world=w
    nt=w.node_tree; bg=nt.nodes['Background']
    sky=nt.nodes.new('ShaderNodeTexSky'); sky.sky_type='MULTIPLE_SCATTERING'
    sky.sun_elevation=math.radians(sky_elev); sky.sun_rotation=math.radians(sun_rot)
    sky.altitude=250; sky.air_density=1.4
    nt.links.new(sky.outputs['Color'],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=strength

# ---------- exterior ----------
def tree(x,y,s=1.0):
    cyl('trunk',(x,y,1.1*s),0.14*s,2.2*s,M['trunk'])
    for i in range(5):
        a=i*1.26; r=0.85*s
        sphere('canopy',(x+math.cos(a)*r*0.75,y+math.sin(a)*r*0.75,(2.9+random.uniform(0,0.7))*s),
               random.uniform(0.95,1.35)*s,random.choice([M['leaf'],M['leaf2']]),(1,1,0.82))
    sphere('canopy',(x,y,3.9*s),1.25*s,M['leaf2'],(1,1,0.85))
def car(x,y,ry,color):
    body=mat('carpaint',color,0.22,0.6)
    g=bpy.data.objects.new('car',None); g.location=(x,y,0); g.rotation_euler=(0,0,ry)
    scene.collection.objects.link(g)
    b=box('carbody',(0,0,0.55),(4.3,1.85,0.72),body,bevel=0.16); b.parent=g
    c=box('cabin',(-0.15,0,1.12),(2.2,1.65,0.62),M['glass_cool'],bevel=0.18); c.parent=g
    for dx in (-1.45,1.45):
        for dy in (-0.85,0.85):
            w=cyl('wheel',(dx,dy,0.34),0.34,0.24,M['black'],rot=(math.pi/2,0,0)); w.parent=g
            h=cyl('hub',(dx,dy*1.02,0.34),0.17,0.26,M['chrome'],rot=(math.pi/2,0,0)); h.parent=g
    for dy in (-0.6,0.6):
        hl=box('headlight',(2.16,dy,0.62),(0.06,0.42,0.16),M['lamp']); hl.parent=g
        tl=box('taillight',(-2.16,dy,0.66),(0.06,0.42,0.14),mat('tail',(0.6,0.05,0.05),0.4,0,emit=(0.9,0.08,0.06),emit_str=1.4)); tl.parent=g
def neighbour(x,y,w,d,h,fac,ry=0):
    o=box('neighbour',(x,y,h/2),(w,d,h),fac,rot=(0,0,ry))
    box('nroof',(x,y,h+0.25),(w+0.5,d+0.5,0.5),M['concrete'],rot=(0,0,ry))
    return o
def streetlight(x,y,flip=1):
    cyl('pole',(x,y,3.4),0.07,6.8,M['darkmetal'])
    box('arm',(x,y+flip*0.85,6.75),(0.09,1.8,0.09),M['darkmetal'])
    box('lamphead',(x,y+flip*1.7,6.68),(0.34,0.8,0.12),M['lamp'],bevel=0.04)

def exterior():
    # ground / road / sidewalk
    plane('ground',(0,18,-0.02),(320,240),M['grass'])
    box('sidewalk',(0,-10.5,0.09),(86,9,0.18),M['paver'])
    box('road',(0,-21.5,0.02),(180,13,0.06),M['asphalt'])
    for x in range(-80,84,8):
        box('lane',(x,-21.5,0.07),(3.4,0.22,0.02),M['roadmark'])
    for i in range(6):  # zebra crossing left
        box('zebra',(-26,-26.5+i*2.0,0.07),(4.6,1.05,0.02),M['roadmark'])
    box('kerb',(0,-14.85,0.14),(86,0.35,0.28),M['concrete'])
    # building shell: 22 x 12, 3 floors x 3.6
    box('shell',(0,0,5.4),(22,12,10.8),M['cream'])
    box('plinth',(0,-0.2,0.28),(22.8,12.8,0.56),M['concrete'])
    # floor slab bands (bronze/wood)
    for i,z in enumerate([3.6,7.2,10.8]):
        box('slab',(0,-6.12,z),(22.5,0.5,0.42),M['wood_dark'])
        box('slabtrim',(0,-6.34,z-0.24),(22.5,0.08,0.07),M['gold'])
    # side walls accent panels
    box('sideR',(11.06,0,5.4),(0.14,12,10.8),M['concrete'])
    box('sideL',(-11.06,0,5.4),(0.14,12,10.8),M['concrete'])
    # glass curtain 1st + 2nd
    for f in (1,2):
        z0=f*3.6
        plane('glow',(0,-6.015,z0+1.8),(21.2,3.1),M['glow_lib'] if f==2 else M['glow_class'],rot=(math.pi/2,0,0))
        for i in range(9):
            x=-9.6+i*2.4
            lit=random.random()<0.75
            gm=M['glass'] if lit else M['glass_cool']
            box('glass',(x,-6.08,z0+1.8),(2.24,0.1,3.05),gm)
        for i in range(10):
            box('mullion',(-10.8+i*2.4,-6.16,z0+1.8),(0.13,0.16,3.2),M['darkmetal'])
        box('rail',(0,-6.16,z0+0.32),(21.8,0.16,0.14),M['darkmetal'])
        box('rail2',(0,-6.16,z0+3.28),(21.8,0.16,0.14),M['darkmetal'])
        pass
    # ground cafe glass + warm interior
    plane('cafe_glow',(0,-6.015,1.72),(21.2,3.15),M['glow_cafe'],rot=(math.pi/2,0,0))
    for i in range(8):
        x=-9.45+i*2.7
        box('cafe_glass',(x,-6.08,1.72),(2.54,0.1,3.15),M['glass'])
        pass
    for i in range(9):
        box('cafe_mull',(-10.8+i*2.7,-6.16,1.72),(0.14,0.16,3.3),M['bronze'])
    # Pepper's fascia + main board + parapet
    box('fascia',(0,-6.28,3.32),(22.4,0.34,0.95),M['black'])
    plane('fascia_tex',(0,-6.47,3.32),(22.2,0.9),M['sign_pep'],rot=(math.pi/2,0,0))
    box('board',(0,-5.4,12.35),(22.6,1.5,3.1),M['black'])
    plane('board_tex',(0,-6.18,12.35),(22.4,3.0),M['sign_main'],rot=(math.pi/2,0,0))
    box('parapet',(0,0.6,11.15),(22.6,11.4,0.7),M['concrete'])
    box('roofbox',(-5,2.5,11.95),(7,4.5,0.9),M['concrete'])
    cyl('tank',(7.5,3.2,12.3),1.15,1.7,M['black'])
    # GT COMPLEX vertical tower right
    box('gttower',(13.1,-4.6,6.4),(2.6,2.2,12.8),M['concrete'])
    plane('gt_tex',(13.1,-5.74,6.4),(2.45,12.5),M['sign_gt'],rot=(math.pi/2,0,0))
    box('gtcap',(13.1,-4.6,13.0),(3.0,2.6,0.4),M['bronze'])
    # left entry gate + poster + stair hint
    for gx in (-17.6,-13.4):
        box('gatepillar',(gx,-6.4,1.9),(0.7,0.7,3.8),M['teal_dark'],bevel=0.05)
        box('gatecap',(gx,-6.4,3.95),(0.95,0.95,0.3),M['gold'])
        sphere('gatelamp',(gx,-6.4,4.35),0.19,M['lamp'])
    for i in range(13):
        cyl('gatebar',(-17.15+i*0.32,-6.4,1.55),0.035,3.1,M['darkmetal'],verts=10)
    box('gaterail',(-15.5,-6.4,3.05),(4.0,0.08,0.12),M['darkmetal'])
    box('gaterail2',(-15.5,-6.4,0.35),(4.0,0.08,0.12),M['darkmetal'])
    box('posterboard',(-19.6,-6.2,2.1),(2.0,0.18,3.4),M['darkmetal'])
    plane('poster_tex',(-19.6,-6.32,2.1),(1.85,3.2),M['poster'],rot=(math.pi/2,0,0))
    # side stair
    for i in range(9):
        box('stair',(-12.3,-4.6+i*0.62,0.35+i*0.4),(1.7,0.66,0.18),M['concrete'])
    # planters + hedges + small trees front
    for x in (-8.5,-3,3,8.5):
        box('planter',(x,-8.6,0.32),(3.6,0.9,0.64),M['concrete'],bevel=0.05)
        for j in range(4):
            sphere('shrub',(x-1.25+j*0.85,-8.6,0.95),0.46,random.choice([M['leaf'],M['leaf2']]),(1,1,0.8))
    tree(-21.5,-9.5,1.15); tree(18.5,-9.0,1.05); tree(24,-13,1.25); tree(-27,-13.5,1.2)
    tree(30,4,1.3); tree(-30,2,1.25); tree(-24,10,1.1); tree(26,12,1.15)
    # streetlights, cars, scooter-ish
    streetlight(-18,-14.2,1); streetlight(2,-14.2,1); streetlight(22,-14.2,1)
    streetlight(-8,-28.6,-1); streetlight(14,-28.6,-1)
    car(-13,-18.6,0,(0.55,0.08,0.07)); car(11,-24.6,math.pi,(0.75,0.76,0.78))
    car(26,-18.4,0,(0.10,0.16,0.28)); car(-30,-24.8,math.pi,(0.85,0.85,0.86))
    # neighbours + distant city
    neighbour(-30,6,16,14,13,M['fac_a']); neighbour(31,8,18,15,16,M['fac_b'])
    neighbour(-42,-44,20,12,10,M['fac_c']); neighbour(48,-46,22,13,12,M['fac_a'])
    neighbour(-52,20,20,16,19,M['fac_b']); neighbour(54,24,22,17,22,M['fac_c'])
    neighbour(-14,34,24,16,15,M['fac_b']); neighbour(18,38,26,18,20,M['fac_a'])
    neighbour(-70,-6,24,18,26,M['fac_c']); neighbour(72,0,24,18,24,M['fac_b'])
    neighbour(0,62,34,20,28,M['fac_a']); neighbour(-58,58,28,20,24,M['fac_b'])
    neighbour(60,62,30,20,30,M['fac_c'])
    for i in range(26):
        x=random.uniform(-95,95); y=random.uniform(-52,80)
        if abs(x)<20 and -16<y<16: continue
        if -30<y<-13: continue
        if 8<x<46 and -58<y<-24: continue
        tree(x,y,random.uniform(0.85,1.45))
    # warm uplight points (few)
    light('up1','POINT',(-7,-8.2,0.6),60,(1,0.72,0.42))
    light('up2','POINT',(7,-8.2,0.6),60,(1,0.72,0.42))
    light('gate_pt','POINT',(-15.5,-8,3.4),40,(1,0.78,0.5))

# ---------- interiors ----------
def room_shell(ox,wall_mat,floor_mat=None,ceil_h=3.5):
    box('floor',(ox,0,-0.06),(21,11.6,0.12),floor_mat or M['marble'])
    box('backwall',(ox,5.8,ceil_h/2),(21,0.25,ceil_h),wall_mat)
    box('leftwall',(ox-10.5,0,ceil_h/2),(0.25,11.6,ceil_h),wall_mat)
    box('rightwall',(ox+10.5,0,ceil_h/2),(0.25,11.6,ceil_h),wall_mat)
    box('ceiling',(ox,0,ceil_h+0.08),(21,11.6,0.16),M['ceil'])
    # front window wall behind camera sides: glowing panels on left wall
    for i in range(4):
        plane('win',(ox-10.34,-3.6+i*2.4,2.0),(1.9,1.7),M['glass_cool'],rot=(math.pi/2,0,math.pi/2))
def fan(ox,x,y,z=3.28):
    cyl('fanrod',(ox+x,y,z+0.18),0.03,0.36,M['darkmetal'])
    cyl('fanhub',(ox+x,y,z),0.16,0.14,M['white'])
    for i in range(3):
        a=i*2.094
        box('fanblade',(ox+x+math.cos(a)*0.62,y+math.sin(a)*0.62,z),(1.05,0.24,0.03),M['white'],rot=(0,0,a))
def tube(ox,x,y,z=3.42):
    box('tube',(ox+x,y,z),(2.4,0.16,0.06),M['tube'])
def chair(ox,x,y,ry=0,seat=None):
    g=bpy.data.objects.new('chair',None); g.location=(ox+x,y,0); g.rotation_euler=(0,0,ry)
    scene.collection.objects.link(g)
    s=box('seat',(0,0,0.48),(0.52,0.5,0.07),seat or M['black'],bevel=0.03); s.parent=g
    b=box('back',(0,0.27,0.88),(0.52,0.06,0.62),seat or M['black'],bevel=0.03); b.parent=g
    for i in range(4):
        sl=box('slat',(0,0.31,0.66+i*0.15),(0.46,0.03,0.07),M['chrome']); sl.parent=g
    for dx in (-0.22,0.22):
        leg=cyl('leg',(dx,0,0.24),0.025,0.48,M['chrome']); leg.parent=g
    base=box('base',(0,0,0.03),(0.52,0.56,0.05),M['chrome']); base.parent=g

def library(ox=200):
    room_shell(ox,M['wall'])
    plane('libwall',(ox,5.65,1.9),(13,2.6),M['libwall'],rot=(math.pi/2,0,0))
    # teal pillars
    for x in (-6.5,0,6.5):
        box('pillar',(ox+x,3.4,1.75),(0.7,0.7,3.5),M['teal_wall'])
    # carrel rows
    for r,y in enumerate([-2.6,0.2,3.0]):
        for i in range(6):
            x=-7.5+i*3.0
            box('carrel_top',(ox+x,y,0.78),(2.85,1.05,0.09),M['teal'],bevel=0.03)
            box('carrel_back',(ox+x,y+0.5,1.18),(2.85,0.08,0.9),M['teal_dark'],bevel=0.03)
            for dx in (-1.42,0,1.42):
                box('divider',(ox+x+dx,y,1.12),(0.07,1.05,0.78),M['teal'],bevel=0.03)
            box('carrel_leg',(ox+x-1.3,y,0.38),(0.09,0.9,0.76),M['teal_dark'])
            box('carrel_leg',(ox+x+1.3,y,0.38),(0.09,0.9,0.76),M['teal_dark'])
            # books + lamp glow dots
            if random.random()<0.8:
                box('book',(ox+x+random.uniform(-0.9,0.9),y-0.1,0.86),(0.34,0.26,0.05),
                    mat('bookc',random.choice([(0.6,0.15,0.12),(0.1,0.25,0.5),(0.85,0.7,0.3),(0.15,0.4,0.3)]),0.8),
                    rot=(0,0,random.uniform(-0.4,0.4)))
            chair(ox,x-0.72,y-1.05,math.pi); chair(ox,x+0.72,y-1.05,math.pi)
    fan(ox,-5,-1); fan(ox,5,-1); fan(ox,0,3.6)
    tube(ox,-5,1.6); tube(ox,5,1.6); tube(ox,0,-3.8)
    # AC + clock
    box('ac',(ox-10.25,2.5,2.5),(0.35,1.3,0.85),M['white'],bevel=0.04)
    cyl('clock',(ox+10.32,1.5,2.6),0.34,0.07,M['white'],rot=(0,math.pi/2,0))
    light('lib_area','AREA',(ox,-1,3.3),900,(0.92,0.96,1.0),rot=(0,0,0),size=14)
    light('lib_area2','AREA',(ox,3.5,3.3),650,(1.0,0.95,0.88),size=12)
    light('lib_fill','POINT',(ox,-4.5,2.4),120,(1,0.9,0.78))
    cam((ox-6.8,-7.6,2.35),(ox+1.5,3.2,1.15),26)

def classroom(ox=260):
    room_shell(ox,M['wall'])
    plane('board',(ox+2.5,5.65,1.95),(7.5,2.2),M['whiteboard'],rot=(math.pi/2,0,0))
    box('pillar',(ox+5.6,1.2,1.75),(0.85,0.85,3.5),M['teal_wall'])
    box('pillar2',(ox-7.5,3.6,1.75),(0.85,0.85,3.5),M['teal_wall'])
    # teacher desk
    box('tdesk',(ox+2.5,4.2,0.5),(2.6,0.9,1.0),M['wood_dark'],bevel=0.04)
    chair(ox,2.5,4.95,0)
    # bench desks teal marble tops
    for r,y in enumerate([-3.2,-1.2,0.8,2.8]):
        for x in (-6.2,-1.6,3.4):
            if x>2 and y>1.5: continue
            box('bench_top',(ox+x,y,0.78),(3.4,0.72,0.09),M['teal'],bevel=0.03)
            for dx in (-1.55,1.55):
                box('bench_leg',(ox+x+dx,y,0.39),(0.08,0.62,0.78),M['black'])
            box('bench_seat',(ox+x,y-0.78,0.46),(3.4,0.42,0.07),M['teal_dark'],bevel=0.03)
            for dx in (-1.55,1.55):
                box('seat_leg',(ox+x+dx,y-0.78,0.23),(0.08,0.36,0.46),M['black'])
            if random.random()<0.7:
                box('notebook',(ox+x+random.uniform(-1.2,1.2),y,0.85),(0.4,0.3,0.03),M['white'],
                    rot=(0,0,random.uniform(-0.5,0.5)))
    fan(ox,-4,0); fan(ox,4.5,-2)
    tube(ox,-4,2.2); tube(ox,4,2.2); tube(ox,0,-3.6)
    # teal window AC + wall fan
    box('ac_teal',(ox-10.25,1.8,2.45),(0.4,1.5,0.95),M['teal'],bevel=0.04)
    cyl('wallfan',(ox+6.15,1.2,2.7),0.42,0.14,M['white'],rot=(0,math.pi/2,0))
    light('cls_area','AREA',(ox,0,3.3),950,(0.94,0.97,1.0),size=14)
    light('cls_fill','POINT',(ox,-4.5,2.4),110,(1,0.92,0.8))
    cam((ox-7.4,-7.8,2.4),(ox+2.2,3.4,1.1),26)

def cafe(ox=320):
    room_shell(ox,M['wall_warm'],floor_mat=M['wood'])
    # back wall wood slats + menu
    for i in range(26):
        box('slat',(ox-9.6+i*0.77,5.62,1.75),(0.34,0.1,3.5),M['wood_dark'] if i%2 else M['wood'])
    plane('menu',(ox+3.4,5.5,2.15),(5.6,2.0),M['menu'],rot=(math.pi/2,0,0))
    # counter
    box('counter',(ox+4.6,3.6,0.58),(8.6,1.15,1.16),M['wood_dark'],bevel=0.05)
    box('counter_top',(ox+4.6,3.6,1.2),(8.9,1.35,0.09),M['marble'],bevel=0.03)
    box('counter_front',(ox+4.6,3.0,0.58),(8.6,0.08,1.05),M['wood'])
    # pizza oven glow arch
    box('oven',(ox-6.8,5.0,1.05),(3.4,1.4,2.1),M['brick'],bevel=0.08)
    cyl('oven_mouth',(ox-6.8,4.28,1.15),0.72,0.15,mat('fire',(1,0.5,0.15),0.6,0,emit=(1,0.42,0.10),emit_str=1.15),rot=(math.pi/2,0,0))
    light('oven_pt','POINT',(ox-6.8,3.6,1.4),90,(1,0.55,0.25))
    # display case
    box('case',(ox+1.2,3.55,1.55),(2.6,0.95,0.65),M['glass'])
    for i in range(4):
        cyl('cake',(ox+0.35+i*0.58,3.55,1.34),0.2,0.18,mat('cakec',random.choice([(0.9,0.75,0.6),(0.45,0.25,0.15),(0.85,0.45,0.5)]),0.7))
    # tables + chairs + pendants
    for (x,y) in [(-7,-2.6),(-3.4,-3.4),(0.4,-2.8),(4.2,-3.4),(7.6,-2.6),(-5.4,0.4),(-1.4,-0.2),(2.6,0.4),(6.4,-0.2)]:
        cyl('table',(ox+x,y,0.76),0.55,0.06,M['wood'],verts=28)
        cyl('tleg',(ox+x,y,0.38),0.05,0.74,M['darkmetal'])
        cyl('pizza',(ox+x,y,0.83),0.34,0.045,mat('pizza',(0.92,0.72,0.42),0.8),verts=28)
        for a in (0.5,2.6,4.4):
            chair(ox,x+math.cos(a)*0.95,y+math.sin(a)*0.95,-a-math.pi/2,seat=M['red'])
        cyl('pend_cord',(ox+x,y,3.05),0.02,0.9,M['black'])
        bpy.ops.mesh.primitive_cone_add(location=(ox+x,y,2.52),radius1=0.30,radius2=0.07,depth=0.34)
        cone=bpy.context.object; cone.data.materials.append(M['darkmetal'])
        sphere('bulb',(ox+x,y,2.38),0.085,M['pendant'])
    # plants
    for x in (-9.6,9.6):
        cyl('pot',(ox+x,-4.6,0.32),0.34,0.64,M['red'])
        sphere('plant',(ox+x,-4.6,1.25),0.62,M['leaf2'],(1,1,1.15))
    light('cafe_area','AREA',(ox,0,3.3),520,(1.0,0.86,0.68),size=13)
    light('cafe_pt','POINT',(ox,-2,2.3),150,(1,0.78,0.52))
    light('cafe_pt2','POINT',(ox+5,2.6,2.4),110,(1,0.8,0.55))
    cam((ox-6.6,-5.2,2.25),(ox+2.6,3.8,0.95),22)


def computer(ox=380):
    room_shell(ox,M['wall'])
    plane('board2',(ox,5.65,2.0),(8.5,2.2),M['whiteboard'],rot=(math.pi/2,0,0))
    box('pillar3',(ox-7.5,3.4,1.75),(0.8,0.8,3.5),M['teal_wall'])
    screen=mat('screen',(0.10,0.35,0.55),0.3,0,emit=(0.25,0.55,0.85),emit_str=1.1)
    screen2=mat('screen2',(0.12,0.45,0.38),0.3,0,emit=(0.30,0.80,0.62),emit_str=0.95)
    for r,y in enumerate([-3.0,-0.8,1.4]):
        for i in range(5):
            x=-7.6+i*3.8
            box('cdesk',(ox+x,y,0.76),(3.3,1.0,0.09),M['teal'],bevel=0.03)
            for dx in (-1.5,1.5):
                box('cleg',(ox+x+dx,y,0.38),(0.09,0.85,0.76),M['teal_dark'])
            for dx in (-0.82,0.82):
                box('monitor',(ox+x+dx,y+0.28,1.22),(1.05,0.06,0.66),M['black'],bevel=0.02)
                plane('scr',(ox+x+dx,y+0.24,1.22),(0.96,0.57),
                      screen if (i+r)%2 else screen2,rot=(math.pi/2,0,0))
                box('stand',(ox+x+dx,y+0.28,0.88),(0.09,0.09,0.2),M['darkmetal'])
                box('keyboard',(ox+x+dx,y-0.18,0.83),(0.78,0.3,0.035),M['black'])
                chair(ox,x+dx,y-1.0,math.pi)
    fan(ox,-4.5,-1); fan(ox,4.5,0.5)
    tube(ox,-4.5,2.4); tube(ox,4.5,2.4); tube(ox,0,-3.8)
    box('ac2',(ox+10.25,2.2,2.5),(0.35,1.4,0.9),M['teal'],bevel=0.04)
    light('comp_area','AREA',(ox,0,3.3),900,(0.92,0.96,1.0),size=14)
    light('comp_fill','POINT',(ox,-4.5,2.4),110,(0.85,0.92,1.0))
    cam((ox-7.2,-7.4,2.4),(ox+2.0,3.2,1.05),26)

# ---------- jobs ----------
if JOB in ('hero_wide','hero_close','hero_golden'):
    exterior()
    if JOB=='hero_golden':
        world(9,215,0.55)
        light('sun','SUN',(-40,-30,26),3.2,(1,0.72,0.45),rot=(math.radians(58),0,math.radians(-128)))
        cam((19,-31,10.5),(-1.5,0,6.2),34)
    elif JOB=='hero_wide':
        world(2.4,232,0.16)
        light('sun','SUN',(-46,-18,14),0.85,(1,0.62,0.38),rot=(math.radians(76),0,math.radians(-112)))
        cam((40,-56,31),(-2,2,4.0),30)
    else:
        world(2.8,232,0.18)
        light('sun','SUN',(-46,-18,15),0.95,(1,0.64,0.40),rot=(math.radians(74),0,math.radians(-112)))
        cam((23,-37,12.5),(-1.5,0,5.4),33)
    light('fill','AREA',(24,-42,20),260,(0.62,0.74,0.92),rot=(math.radians(65),0,math.radians(28)),size=40)
elif JOB=='library':
    world(6,230,0.25); library()
elif JOB=='classroom':
    world(6,230,0.25); classroom()
elif JOB=='cafe':
    world(4,230,0.22); cafe()
elif JOB=='computer':
    world(6,230,0.25); computer()

scene.render.filepath=OUT+JOB+'.png'
bpy.ops.render.render(write_still=True)
print('RENDERED',JOB)
