import bpy, math, random, os, sys
from mathutils import Vector
random.seed(11)
TEX='/tmp/spiral/tex/'
PBR='/home/hatch/workspace/ts-spaces/spiral-byt-3d-building-design/assets/pbr/'
OUT='/tmp/spiral/out2/'; os.makedirs(OUT,exist_ok=True)
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['blue','close']
TIME=argv[0]; CAM=argv[1] if len(argv)>1 else 'close'
RES=(810,1440) if CAM=='portrait' else (1440,810)

# time presets: sky zenith, horizon, sky strength, sun energy/color/elev, glow factor, exposure
PRE={
 'day':   dict(zen=(0.20,0.42,0.72),hor=(0.78,0.85,0.92),sky=1.15,sun=4.2,sunc=(1,0.95,0.88),sunel=52,glow=0.25,exp=0.0,amb=0.55),
 'golden':dict(zen=(0.16,0.30,0.58),hor=(0.98,0.58,0.30),sky=0.85,sun=3.4,sunc=(1,0.62,0.34),sunel=9,glow=0.85,exp=0.05,amb=0.34),
 'blue':  dict(zen=(0.030,0.085,0.26),hor=(0.72,0.44,0.30),sky=0.72,sun=0.55,sunc=(1,0.55,0.32),sunel=2,glow=1.35,exp=0.12,amb=0.20),
 'night': dict(zen=(0.012,0.03,0.09),hor=(0.10,0.13,0.22),sky=0.42,sun=0.12,sunc=(0.7,0.8,1.0),sunel=30,glow=1.7,exp=0.18,amb=0.11),
}[TIME]
G=PRE['glow']

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
cy=scene.cycles
cy.samples=40; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.025
cy.max_bounces=5; cy.diffuse_bounces=2; cy.glossy_bounces=3
cy.transmission_bounces=2; cy.transparent_max_bounces=4
cy.caustics_reflective=False; cy.caustics_refractive=False
cy.sample_clamp_indirect=4.0; cy.use_light_tree=True
scene.render.resolution_x,scene.render.resolution_y=RES
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=PRE['exp']
scene.unit_settings.system='METRIC'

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

def texmat(name,path,rough=0.85,scale=1.0,emit_str=0.0,box=False,tint=(1,1,1),coat=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord')
    mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale)
    tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(path)
    if box: tx.projection='BOX'; tx.projection_blend=0.3
    nt.links.new(tc.outputs['Object' if box else 'UV'],mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'],tx.inputs['Vector'])
    src=tx.outputs['Color']
    if tint!=(1,1,1):
        mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1; mix.inputs[2].default_value=(*tint,1)
        nt.links.new(src,mix.inputs[1]); src=mix.outputs['Color']
    nt.links.new(src,b.inputs['Base Color'])
    if emit_str:
        nt.links.new(src,b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value=emit_str
    b.inputs['Roughness'].default_value=rough
    if coat:
        try:
            b.inputs['Coat Weight'].default_value=coat
            b.inputs['Coat Roughness'].default_value=0.12
        except Exception: pass
    return m

def glassmat(name,tint,alpha=0.30):
    # fresnel glossy glass over lit interior: reflections + see-through glow
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    out=nt.nodes['Material Output']
    fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.45
    glossy=nt.nodes.new('ShaderNodeBsdfGlossy')
    glossy.inputs['Color'].default_value=(*tint,1); glossy.inputs['Roughness'].default_value=0.05
    transp=nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value=(0.92,0.96,1.0,1)
    mix=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fres.outputs['Fac'],mix.inputs['Fac'])
    nt.links.new(transp.outputs[0],mix.inputs[1])
    nt.links.new(glossy.outputs[0],mix.inputs[2])
    # constant see-through so interior glow reads even head-on
    mix2=nt.nodes.new('ShaderNodeMixShader'); mix2.inputs['Fac'].default_value=alpha
    nt.links.new(transp.outputs[0],mix2.inputs[1])
    nt.links.new(mix.outputs[0],mix2.inputs[2])
    nt.links.new(mix2.outputs[0],out.inputs['Surface'])
    m.surface_render_method='BLENDED'
    return m

M={}
M['clad']=texmat('clad',TEX+'cladding.png',0.62,0.16,box=True,tint=(0.92,0.88,0.82),coat=0.25)
M['clad_dark']=texmat('clad_dark',TEX+'cladding.png',0.7,0.16,box=True,tint=(0.42,0.44,0.50))
M['concrete']=texmat('concrete',PBR+'concrete-diff.jpg',0.85,0.4,box=True,tint=(0.7,0.7,0.72))
M['asphalt']=texmat('asphalt',PBR+'asphalt-diff.jpg',0.22,0.10,box=True,tint=(0.34,0.35,0.40),coat=0.7)
M['plaza']=texmat('plaza',TEX+'plaza.png',0.46,0.14,box=True,tint=(0.66,0.65,0.68),coat=0.22)
M['wood_dark']=texmat('wood_dark',PBR+'wood-diff.jpg',0.45,0.5,box=True,tint=(0.40,0.27,0.18),coat=0.3)
M['sign_main']=texmat('sign_main',TEX+'sign_main.png',0.6,1,emit_str=0.85*G,coat=0.4)
M['sign_pep']=texmat('sign_pep',TEX+'sign_peppers.png',0.6,1,emit_str=0.8*G,coat=0.4)
M['sign_gt']=texmat('sign_gt',TEX+'sign_gt.png',0.45,1,emit_str=0.42*G,coat=0.4)
M['poster']=texmat('poster',TEX+'poster.png',0.5,1,emit_str=0.4*G)
fac_emit=0.85*G if TIME!='day' else 0.06
M['fac_a']=texmat('fac_a',TEX+'facade_dark_a.png',0.85,3.4,emit_str=fac_emit,tint=(0.27,0.30,0.37))
M['fac_b']=texmat('fac_b',TEX+'facade_dark_b.png',0.85,3.8,emit_str=fac_emit,tint=(0.25,0.28,0.35))
M['fac_c']=texmat('fac_c',TEX+'facade_dark_c.png',0.85,3.0,emit_str=fac_emit,tint=(0.29,0.29,0.35))
M['glow_cafe']=texmat('glow_cafe',TEX+'glow_cafe.png',0.9,1,emit_str=0.72*G)
M['glow_class']=texmat('glow_class',TEX+'glow_class.png',0.9,1,emit_str=0.60*G)
M['glow_lib']=texmat('glow_lib',TEX+'glow_library.png',0.9,1,emit_str=0.60*G)
M['glass']=glassmat('glass',(0.36,0.48,0.62),0.64)
M['glass_warm']=glassmat('glass_warm',(0.58,0.45,0.33),0.58)
M['bronze']=mat('bronze',(0.36,0.25,0.13),0.32,0.9)
M['gold']=mat('gold',(0.79,0.63,0.30),0.28,0.95,emit=(0.5,0.36,0.12),emit_str=0.12*G)
M['led']=mat('led',(1,0.82,0.55),0.4,0,emit=(1.0,0.74,0.42),emit_str=1.55*G)
M['led_cool']=mat('led_cool',(0.85,0.92,1),0.4,0,emit=(0.72,0.85,1.0),emit_str=0.8*G)
M['darkmetal']=mat('darkmetal',(0.06,0.07,0.08),0.4,0.8)
M['chrome']=mat('chrome',(0.75,0.78,0.80),0.15,0.95)
M['teal_dark']=mat('teal_dark',(0.015,0.22,0.26),0.35,0.1,coat:=0) if False else mat('teal_dark',(0.015,0.22,0.26),0.35,0.1)
M['black']=mat('black',(0.03,0.03,0.035),0.55)
M['leaf']=mat('leaf',(0.02,0.07,0.03),0.95)
M['leaf2']=mat('leaf2',(0.03,0.10,0.04),0.95)
M['trunk']=mat('trunk',(0.10,0.07,0.05),0.95)
M['grass']=mat('grass',(0.025,0.06,0.03),1.0)
M['roadmark']=mat('roadmark',(0.85,0.85,0.82),0.5,0,emit=(0.9,0.9,0.88),emit_str=0.05*G)
M['lamp']=mat('lamp',(1,0.85,0.6),0.4,0,emit=(1.0,0.78,0.48),emit_str=4.5*G)
M['trail_w']=mat('trail_w',(1,0.95,0.85),0.4,0,emit=(1.0,0.92,0.78),emit_str=1.5*G,alpha=0.26)
M['trail_r']=mat('trail_r',(0.8,0.1,0.08),0.4,0,emit=(0.95,0.12,0.08),emit_str=1.4*G,alpha=0.26)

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
    bpy.ops.mesh.primitive_ico_sphere_add(location=loc,radius=r,subdivisions=2)
    o=bpy.context.object; o.name=name
    for v in o.data.vertices:
        n=v.co.normalized(); d=1+random.uniform(-0.20,0.20)
        v.co=n*r*d; v.co.x*=scale[0]; v.co.y*=scale[1]; v.co.z*=scale[2]
    if material: o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o
def light(name,typ,loc,energy,color,rot=(0,0,0),size=5):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='AREA': ld.shape='RECTANGLE'; ld.size=size; ld.size_y=size*0.5
    if typ=='SUN': ld.angle=0.02
    o=bpy.data.objects.new(name,ld); o.location=loc; o.rotation_euler=rot
    scene.collection.objects.link(o); return o
def cam(loc,look,lens=32):
    cd=bpy.data.cameras.new('cam'); cd.lens=lens; cd.clip_end=800
    cd.dof.use_dof=True; cd.dof.focus_distance=(Vector(loc)-Vector(look)).length
    cd.dof.aperture_fstop=6.4
    o=bpy.data.objects.new('cam',cd); o.location=loc
    d=Vector(look)-Vector(loc)
    o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(o); scene.camera=o; return o

def world():
    w=bpy.data.worlds.new('w'); w.use_nodes=True; scene.world=w
    nt=w.node_tree; bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord')
    sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    neg=nt.nodes.new('ShaderNodeMath'); neg.operation='MULTIPLY'
    neg.inputs[1].default_value=-1.0
    remap=nt.nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value=-0.08
    remap.inputs['From Max'].default_value=0.55
    remap.inputs['To Min'].default_value=0.0
    remap.inputs['To Max'].default_value=1.0
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.06
    ramp.color_ramp.elements[0].color=(*PRE['hor'],1)
    ramp.color_ramp.elements[1].position=0.62
    ramp.color_ramp.elements[1].color=(*PRE['zen'],1)
    e=ramp.color_ramp.elements.new(0.0); e.color=(*[c*0.55 for c in PRE['hor']],1)
    nt.links.new(tc.outputs['Normal'],sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'],neg.inputs[0])
    nt.links.new(neg.outputs[0],remap.inputs['Value'])
    nt.links.new(remap.outputs['Result'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=PRE['sky']

def tree(x,y,s=1.0):
    cyl('trunk',(x,y,1.3*s),0.13*s,2.6*s,M['trunk'])
    for i in range(9):
        a=i*0.7+random.uniform(-0.2,0.2); r=random.uniform(0.5,1.05)*s
        sphere('canopy',(x+math.cos(a)*r,y+math.sin(a)*r,(3.1+random.uniform(0,1.1))*s),
               random.uniform(0.62,1.0)*s,random.choice([M['leaf'],M['leaf2']]),(1,1,0.85))
    sphere('canopy',(x,y,4.3*s),1.05*s,M['leaf2'],(1,1,0.9))

def car(x,y,ry,color,trail=None):
    body=mat('carpaint',color,0.16,0.65)
    g=bpy.data.objects.new('car',None); g.location=(x,y,0); g.rotation_euler=(0,0,ry)
    scene.collection.objects.link(g)
    b=box('carbody',(0,0,0.52),(4.4,1.85,0.68),body,bevel=0.17); b.parent=g
    c=box('cabin',(-0.18,0,1.08),(2.25,1.66,0.60),M['glass'],bevel=0.20); c.parent=g
    box('roofline',(-0.18,0,1.40),(2.0,1.5,0.06),body,bevel=0.03).parent=g
    for dx in (-1.48,1.48):
        for dy in (-0.86,0.86):
            w=cyl('wheel',(dx,dy,0.34),0.34,0.24,M['black'],rot=(math.pi/2,0,0)); w.parent=g
            h=cyl('hub',(dx,dy*1.03,0.34),0.16,0.26,M['chrome'],rot=(math.pi/2,0,0)); h.parent=g
    for dy in (-0.6,0.6):
        hl=box('headlight',(2.21,dy,0.60),(0.06,0.44,0.15),M['lamp']); hl.parent=g
        tl=box('taillight',(-2.21,dy,0.64),(0.06,0.44,0.13),
               mat('tail',(0.6,0.05,0.05),0.4,0,emit=(0.95,0.08,0.06),emit_str=2.2*G)); tl.parent=g
    if trail and TIME!='day':
        # long-exposure light ribbon trailing behind
        t=box('trail',(-7.5,0,0.55),(11,0.8,0.05),M['trail_w'] if trail=='w' else M['trail_r'])
        t.parent=g

def neighbour(x,y,w,d,h,fac,ry=0):
    box('neighbour',(x,y,h/2),(w,d,h),fac,rot=(0,0,ry))
    box('nroof',(x,y,h+0.3),(w+0.6,d+0.6,0.6),M['clad_dark'],rot=(0,0,ry))

def streetlight(x,y,flip=1):
    cyl('pole',(x,y,3.6),0.07,7.2,M['darkmetal'])
    box('arm',(x,y+flip*0.9,7.15),(0.09,1.9,0.09),M['darkmetal'])
    box('lamphead',(x,y+flip*1.8,7.08),(0.36,0.85,0.12),M['lamp'],bevel=0.04)
    if TIME!='day':
        light('sl_pt','POINT',(x,y+flip*1.8,6.9),55,(1,0.78,0.5))

def exterior():
    plane('ground',(0,30,-0.05),(420,320),M['grass'])
    # plaza forecourt (wet stone) + road
    box('plaza',(0,-10.6,0.09),(96,9.4,0.18),M['plaza'])
    box('road',(0,-22,0.02),(220,13.4,0.06),M['asphalt'])
    for x in range(-104,108,8):
        box('lane',(x,-22,0.07),(3.4,0.20,0.02),M['roadmark'])
    for i in range(6):
        box('zebra',(-27,-27.2+i*2.05,0.07),(4.6,1.05,0.02),M['roadmark'])
    box('kerb',(0,-15.2,0.16),(96,0.4,0.32),M['concrete'])
    box('kerbled',(0,-15.42,0.30),(96,0.04,0.04),M['gold'])
    # ---- main building 22 x 12, floors 3.6 ----
    box('shell',(0,0,5.4),(22,12,10.8),M['clad'])
    box('plinth',(0,-0.2,0.30),(23,13,0.6),M['clad_dark'])
    for z in (3.6,7.2,10.8):
        box('slab',(0,-6.14,z),(22.6,0.55,0.46),M['wood_dark'])
        box('slabled',(0,-6.44,z-0.28),(22.6,0.05,0.06),M['led'])
    # bronze fins between bays (full height, architectural rhythm)
    for i in range(10):
        x=-10.8+i*2.4
        box('fin',(x,-6.30,5.4),(0.16,0.34,10.8),M['bronze'])
    # glass floors 1+2 with lit interiors
    for f in (1,2):
        z0=f*3.6
        plane('glow',(0,-6.02,z0+1.8),(21.4,3.15),M['glow_lib'] if f==2 else M['glow_class'],rot=(math.pi/2,0,0))
        for i in range(9):
            x=-9.6+i*2.4
            box('glass',(x,-6.10,z0+1.8),(2.22,0.08,3.08),M['glass'])
        box('rail',(0,-6.18,z0+0.30),(21.9,0.14,0.13),M['darkmetal'])
        box('rail2',(0,-6.18,z0+3.30),(21.9,0.14,0.13),M['darkmetal'])
    # ground cafe
    plane('cafe_glow',(0,-6.02,1.74),(21.4,3.2),M['glow_cafe'],rot=(math.pi/2,0,0))
    for i in range(9):
        x=-9.6+i*2.4
        box('cafe_glass',(x,-6.10,1.74),(2.22,0.08,3.2),M['glass_warm'])
    # fascia + board + parapet
    box('fascia',(0,-6.32,3.30),(22.6,0.36,0.98),M['black'])
    plane('fascia_tex',(0,-6.52,3.30),(22.4,0.94),M['sign_pep'],rot=(math.pi/2,0,0))
    box('board',(0,-5.35,12.45),(22.8,1.6,3.2),M['black'])
    plane('board_tex',(0,-6.18,12.45),(22.6,3.1),M['sign_main'],rot=(math.pi/2,0,0))
    box('boardled',(0,-6.20,14.10),(22.8,0.06,0.07),M['led'])
    box('parapet',(0,0.7,11.2),(22.7,11.2,0.8),M['clad_dark'])
    box('roofbox',(-5.5,2.8,12.05),(7,4.5,0.9),M['clad_dark'])
    cyl('tank',(7.5,3.4,12.45),1.15,1.7,M['black'])
    for i in range(4):  # roof AC units
        box('acunit',(-8.5+i*3.4,4.6,11.95),(1.6,1.1,0.75),M['concrete'],bevel=0.05)
    # GT tower
    box('gttower',(13.2,-4.6,6.5),(2.7,2.3,13.0),M['clad'])
    plane('gt_tex',(13.2,-5.78,6.5),(2.5,12.7),M['sign_gt'],rot=(math.pi/2,0,0))
    box('gtcap',(13.2,-4.6,13.2),(3.1,2.7,0.42),M['bronze'])
    box('gtled',(11.82,-5.78,6.5),(0.06,0.06,12.9),M['led'])
    box('gtled2',(14.58,-5.78,6.5),(0.06,0.06,12.9),M['led'])
    # left gate: pillars, lamps, bars, poster, stair
    for gx in (-17.7,-13.3):
        box('gatepillar',(gx,-6.4,2.0),(0.75,0.75,4.0),M['teal_dark'],bevel=0.05)
        box('gatecap',(gx,-6.4,4.15),(1.0,1.0,0.3),M['gold'])
        sphere('gatelamp',(gx,-6.4,4.58),0.20,M['lamp'])
    for i in range(14):
        cyl('gatebar',(-17.2+i*0.31,-6.4,1.6),0.035,3.2,M['darkmetal'],verts=10)
    box('gaterail',(-15.5,-6.4,3.15),(4.1,0.08,0.12),M['bronze'])
    box('gaterail2',(-15.5,-6.4,0.4),(4.1,0.08,0.12),M['bronze'])
    box('posterboard',(-19.8,-6.2,2.2),(2.1,0.18,3.6),M['darkmetal'])
    plane('poster_tex',(-19.8,-6.32,2.2),(1.95,3.4),M['poster'],rot=(math.pi/2,0,0))
    for i in range(9):
        box('stair',(-12.35,-4.6+i*0.62,0.35+i*0.4),(1.7,0.66,0.18),M['concrete'])
    # planters, hedges, bollards
    for x in (-8.5,-3,3,8.5):
        box('planter',(x,-8.7,0.34),(3.7,0.95,0.68),M['clad_dark'],bevel=0.05)
        for j in range(5):
            sphere('shrub',(x-1.4+j*0.7,-8.7,1.0),0.42,random.choice([M['leaf'],M['leaf2']]),(1,1,0.8))
    for x in range(-20,24,4):
        cyl('bollard',(x,-13.9,0.42),0.09,0.84,M['darkmetal'],verts=12)
        cyl('bollardtop',(x,-13.9,0.86),0.095,0.07,M['lamp'],verts=12)
    tree(-22,-9.5,1.2); tree(19,-9.2,1.1); tree(25,-13,1.3); tree(-28,-13.5,1.25)
    tree(31,4,1.35); tree(-31,2,1.3); tree(-25,11,1.15); tree(27,13,1.2)
    streetlight(-25,-14.6,1); streetlight(9,-14.6,1); streetlight(27,-14.6,1)
    streetlight(-20,-29.2,-1); streetlight(36,-29.2,-1)
    car(-12,-19.2,0,(0.42,0.05,0.05),trail='r')
    car(-6,-25.0,math.pi,(0.72,0.73,0.75),trail='w')
    car(28,-19.0,0,(0.06,0.10,0.20))
    car(-32,-25.2,math.pi,(0.82,0.82,0.84),trail='w')
    # neighbours: dark silhouettes with lit windows, receding
    neighbour(-38,10,17,15,13,M['fac_a']); neighbour(40,12,19,16,16,M['fac_b'])
    neighbour(-44,-46,21,13,11,M['fac_c']); neighbour(50,-48,23,14,13,M['fac_a'])
    neighbour(-54,22,21,17,20,M['fac_b']); neighbour(56,26,23,18,23,M['fac_c'])
    neighbour(-15,36,25,17,16,M['fac_b']); neighbour(19,40,27,19,21,M['fac_a'])
    neighbour(-72,-4,25,19,27,M['fac_c']); neighbour(74,2,25,19,25,M['fac_b'])
    neighbour(0,66,36,21,30,M['fac_a']); neighbour(-60,62,29,21,25,M['fac_b'])
    neighbour(62,66,31,21,32,M['fac_c'])
    neighbour(-95,40,30,22,34,M['fac_a']); neighbour(98,44,30,22,36,M['fac_b'])
    for i in range(18):
        x=random.uniform(-100,100); y=random.uniform(-54,84)
        if abs(x)<22 and -17<y<17: continue
        if -31<y<-13: continue
        if 8<x<48 and -60<y<-26: continue
        tree(x,y,random.uniform(0.9,1.5))
    if TIME!='day':
        light('up1','POINT',(-7,-8.4,0.7),70,(1,0.72,0.42))
        light('up2','POINT',(7,-8.4,0.7),70,(1,0.72,0.42))
        light('gate_pt','POINT',(-15.5,-8.2,3.6),55,(1,0.78,0.5))
        light('board_pt','POINT',(0,-9.5,12.4),120,(1,0.82,0.58))

world()
exterior()
# sun from left-front, low for golden/blue
el=math.radians(PRE['sunel'])
light('sun','SUN',(-60,-35,60*math.tan(el)+4),PRE['sun'],PRE['sunc'],
      rot=(math.radians(90-PRE['sunel']),0,math.radians(-122)))
light('fill','AREA',(26,-46,22),300*PRE['amb']+40,(0.55,0.68,0.92),
      rot=(math.radians(65),0,math.radians(28)),size=46)
light('rim','AREA',(-34,26,30),220*PRE['amb']+30,(1,0.7,0.45),
      rot=(math.radians(70),0,math.radians(-140)),size=40)

if CAM=='close':
    cam((20.5,-34,8.6),(-2.2,0,6.4),31)
elif CAM=='wide':
    cam((42,-58,30),(-2,3,3.6),29)
elif CAM=='gate':
    cam((-24.5,-21,3.4),(-14.6,-4.5,4.6),30)
elif CAM=='portrait':
    cam((19.5,-40,10.5),(-3.4,0,5.9),32)
elif CAM=='street':
    cam((-30,-27,2.6),(2,-2,7.5),27)

scene.render.filepath=OUT+f'hero_{TIME}_{CAM}.png'
bpy.ops.render.render(write_still=True)
print('RENDERED',TIME,CAM)
