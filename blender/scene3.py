"""Spiral BYT / GT Complex — FULL Blender efficiency pass.
Cycles path tracing, modelled interiors behind physical glass, procedural
PBR node graphs, instanced detail (books/windows/leaves), volumetrics,
Nishita/gradient sky + cloud layer, compositor glare+vignette, AgX.
Usage: blender -b --python scene3.py -- <time> <cam> [samples]
time: day|golden|blue|night   cam: close|wide|gate|portrait|street|
      library|classroom|computer|cafe|reception
"""
import bpy, math, random, os, sys
from mathutils import Vector, Euler
random.seed(23)
TEX = '/tmp/spiral/tex3/'
PBR = '/home/hatch/workspace/ts-spaces/spiral-byt-3d-building-design/assets/pbr/'
OUT = '/tmp/spiral/out3/'; os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['blue', 'close']
TIME = argv[0]; CAM = argv[1] if len(argv) > 1 else 'close'
SAMPLES = int(argv[2]) if len(argv) > 2 else 160
RES = (720, 1280) if CAM == 'portrait' else (1280, 720)

PRE = {
 'day':    dict(zen=(0.16,0.38,0.72), hor=(0.74,0.83,0.92), sky=1.25, sun=4.8, sunc=(1,0.96,0.90), sunel=54, sunaz=-55, glow=0.22, exp=0.12,  fog=0.0016, cloud=(0.95,0.96,0.98), cloud_a=0.55),
 'golden': dict(zen=(0.13,0.27,0.56), hor=(1.05,0.55,0.26), sky=1.05, sun=3.8, sunc=(1,0.60,0.32), sunel=8,  sunaz=-68, glow=0.85, exp=0.22, fog=0.0030, cloud=(1.0,0.72,0.55),  cloud_a=0.5),
 'blue':   dict(zen=(0.07,0.16,0.42), hor=(1.12,0.58,0.34), sky=1.15, sun=0.7, sunc=(1,0.55,0.32), sunel=1.5, sunaz=-70, glow=1.25, exp=0.52, fog=0.0032, cloud=(0.50,0.52,0.72), cloud_a=0.62),
 'night':  dict(zen=(0.008,0.02,0.06), hor=(0.08,0.11,0.20), sky=0.62, sun=0.14, sunc=(0.7,0.8,1.0), sunel=34, sunaz=-40, glow=1.6, exp=0.40, fog=0.0036, cloud=(0.10,0.13,0.24), cloud_a=0.4),
}[TIME]
G = PRE['glow']; INTERIOR = CAM in ('library','classroom','computer','cafe','reception')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
cy = scene.cycles
cy.samples = SAMPLES
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_prefilter = 'FAST'
cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 5
cy.transmission_bounces = 3; cy.transparent_max_bounces = 6
cy.volume_bounces = 2
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.sample_clamp_indirect = 3.5; cy.use_light_tree = True
cy.volume_step_rate = 2.5
try:
    cy.volume_max_steps = 48
except Exception: pass
try:
    cy.use_fast_gi_approximation = True
    cy.ao_bounces_render = 1
except Exception: pass
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = int(__import__('os').environ.get('SPIRAL_RESPCT','100'))
scene.render.image_settings.file_format = 'PNG'
scene.render.use_motion_blur = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = PRE['exp']
scene.unit_settings.system = 'METRIC'
# mist for depth cueing in compositor
vl = bpy.context.view_layer
vl.use_pass_mist = True
scene.world = None

# ---------------- material builders (procedural node graphs) ----------------
def principled(nt):
    return nt.nodes['Principled BSDF']

def mat(name, color, rough=0.8, metal=0.0, emit=None, emit_str=0.0, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m.node_tree)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_str
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.14
    return m

def noise_variation(m, scale=6.0, rough_lo=0.55, rough_hi=0.95, bump=0.25, tint_amt=0.16):
    """Add procedural roughness/bump/colour variation to a material."""
    nt = m.node_tree; b = principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 6.0
    nz.inputs['Roughness'].default_value = 0.75
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = 0.25; ramp.inputs['From Max'].default_value = 0.8
    ramp.inputs['To Min'].default_value = rough_lo; ramp.inputs['To Max'].default_value = rough_hi
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Value'])
    nt.links.new(ramp.outputs['Result'], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.12
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def pbr_mat(name, base, scale=0.35, tint=(1,1,1), rough_mul=1.0, coat=0.0, disp=0.0):
    """Real PBR set (diff/nor/rough) box-projected in object space."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def tex(suffix, srgb=True):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(PBR + base + suffix)
        t.projection = 'BOX'; t.projection_blend = 0.35
        if not srgb: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    diff = tex('-diff.jpg'); nor = tex('-nor.jpg', False); rgh = tex('-rough.jpg', False)
    src = diff.outputs['Color']
    if tint != (1, 1, 1):
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1; mix.inputs[2].default_value = (*tint, 1)
        nt.links.new(src, mix.inputs[1]); src = mix.outputs['Color']
    nt.links.new(src, b.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.9
    nt.links.new(nor.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if rough_mul != 1.0:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        mm.inputs[1].default_value = rough_mul
        nt.links.new(rgh.outputs['Color'], mm.inputs[0])
        nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    else:
        nt.links.new(rgh.outputs['Color'], b.inputs['Roughness'])
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.12
    if disp:
        out = nt.nodes['Material Output']
        d = nt.nodes.new('ShaderNodeDisplacement')
        d.inputs['Scale'].default_value = disp; d.inputs['Midlevel'].default_value = 0.5
        nt.links.new(rgh.outputs['Color'], d.inputs['Height'])
        nt.links.new(d.outputs['Displacement'], out.inputs['Displacement'])
        m.displacement_method = 'BUMP'
    return m

def img_mat(name, path, rough=0.6, emit_str=0.0, coat=0.0, alpha_img=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = principled(nt)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if alpha_img:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        m.surface_render_method = 'BLENDED'
    if emit_str:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_str
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.15
    return m

def glass_mat(name, tint=(0.75, 0.86, 0.94)):
    """Physical glass: fresnel reflection + transmission tint, slight
    roughness variation so reflections break up like real facade glass."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(principled(nt))
    out = nt.nodes['Material Output']
    fres = nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value = 1.5
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 0.03; mr.inputs['To Max'].default_value = 0.11
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    glossy = nt.nodes.new('ShaderNodeBsdfGlossy')
    glossy.distribution = 'GGX'
    glossy.inputs['Color'].default_value = (*tint, 1)
    nt.links.new(mr.outputs['Result'], glossy.inputs['Roughness'])
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.93, 0.97, 1.0, 1)
    # fresnel mix, then a constant see-through so the lit interior reads
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fres.outputs['Fac'], mix.inputs['Fac'])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(glossy.outputs[0], mix.inputs[2])
    mix2 = nt.nodes.new('ShaderNodeMixShader'); mix2.inputs['Fac'].default_value = 0.88
    nt.links.new(transp.outputs[0], mix2.inputs[1])
    nt.links.new(mix.outputs[0], mix2.inputs[2])
    nt.links.new(mix2.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    return m

def cladding_mat():
    """ACP panel cladding: brick-node panel grid + brushed noise + coat."""
    m = bpy.data.materials.new('cladding'); m.use_nodes = True
    nt = m.node_tree; b = principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Color1'].default_value = (0.42, 0.40, 0.37, 1)
    brick.inputs['Color2'].default_value = (0.36, 0.34, 0.32, 1)
    brick.inputs['Mortar'].default_value = (0.10, 0.10, 0.11, 1)
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.012
    brick.inputs['Brick Width'].default_value = 1.6
    brick.inputs['Row Height'].default_value = 0.9
    nt.links.new(mp.outputs['Vector'], brick.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14
    nz.inputs['Detail'].default_value = 5
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.35
    nt.links.new(brick.outputs['Color'], mix.inputs[1])
    nt.links.new(nz.outputs['Color'], mix.inputs[2])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    bp.inputs['Distance'].default_value = 0.05
    nt.links.new(brick.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Metallic'].default_value = 0.35
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.2
    return m

def asphalt_mat():
    """Wet asphalt: PBR + noise puddle mask driving roughness to mirror."""
    m = pbr_mat('asphalt', 'asphalt', 0.09, tint=(0.30, 0.31, 0.36), coat=0.5)
    nt = m.node_tree; b = principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.55; nz.inputs['Detail'].default_value = 6
    nz.inputs['Roughness'].default_value = 0.8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.52
    ramp.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1)   # damp asphalt
    ramp.color_ramp.elements[1].position = 0.66
    ramp.color_ramp.elements[1].color = (0.03, 0.03, 0.03, 1)   # puddle mirror
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    # disconnect PBR roughness, drive from puddle ramp
    for lk in list(nt.links):
        if lk.to_socket == b.inputs['Roughness']:
            nt.links.remove(lk)
    nt.links.new(ramp.outputs['Color'], b.inputs['Roughness'])
    return m

M = {}
M['clad'] = cladding_mat()
M['clad_dark'] = noise_variation(mat('clad_dark', (0.13, 0.14, 0.16), 0.55, 0.3, coat=0.3), 8, 0.4, 0.7, 0.2)
M['concrete'] = pbr_mat('concrete', 'concrete', 0.4, tint=(0.62, 0.62, 0.64), disp=0.02)
M['plaster'] = pbr_mat('plaster', 'plaster', 0.5, tint=(0.92, 0.88, 0.80))
M['plaster_teal'] = pbr_mat('plaster_teal', 'plaster', 0.5, tint=(0.30, 0.55, 0.56))
M['brick'] = pbr_mat('brick', 'brick', 0.45, tint=(0.75, 0.68, 0.62), disp=0.03)
M['asphalt'] = asphalt_mat()
M['plaza'] = pbr_mat('plaza', 'concrete', 0.16, tint=(0.52, 0.52, 0.55), rough_mul=0.55, coat=0.35)
M['wood'] = pbr_mat('wood', 'wood', 0.55, tint=(0.72, 0.55, 0.40), coat=0.25)
M['wood_dark'] = pbr_mat('wood_dark', 'wood', 0.5, tint=(0.38, 0.26, 0.18), coat=0.35)
M['marble'] = pbr_mat('marble', 'marble', 0.42, tint=(1.3, 1.26, 1.18), rough_mul=0.5, coat=0.4)
M['sign_main'] = img_mat('sign_main', TEX+'sign_main.png', 0.5, emit_str=0.85*G, coat=0.4)
M['sign_pep'] = img_mat('sign_pep', TEX+'sign_peppers.png', 0.5, emit_str=0.85*G, coat=0.4)
M['poster'] = img_mat('poster', TEX+'poster.png', 0.55, emit_str=0.30*G)
M['whiteboard'] = img_mat('whiteboard', TEX+'whiteboard.png', 0.25, emit_str=0.05, coat=0.5)
M['menu'] = img_mat('menu', TEX+'menu.png', 0.5, emit_str=0.35*G)
M['screen'] = img_mat('screen', TEX+'screen.png', 0.3, emit_str=0.9)
M['glass'] = glass_mat('glass')
M['glass_warm'] = glass_mat('glass_warm', (0.92, 0.80, 0.64))
M['bronze'] = noise_variation(mat('bronze', (0.34, 0.23, 0.12), 0.34, 0.9), 18, 0.26, 0.45, 0.12)
M['gold'] = mat('gold', (0.79, 0.60, 0.27), 0.26, 0.95, emit=(0.45, 0.32, 0.10), emit_str=0.22*G)
M['led'] = mat('led', (1, 0.82, 0.55), 0.4, 0, emit=(1.0, 0.72, 0.40), emit_str=1.15*G)
M['led_cool'] = mat('led_cool', (0.85, 0.92, 1), 0.4, 0, emit=(0.70, 0.84, 1.0), emit_str=0.7*G)
M['darkmetal'] = noise_variation(mat('darkmetal', (0.05, 0.055, 0.06), 0.42, 0.8), 20, 0.35, 0.55, 0.1)
M['chrome'] = mat('chrome', (0.78, 0.81, 0.84), 0.13, 0.95)
M['teal'] = noise_variation(mat('teal', (0.012, 0.30, 0.35), 0.34, 0.08, coat=0.45), 26, 0.28, 0.44, 0.1)
M['teal_dark'] = noise_variation(mat('teal_dark', (0.010, 0.19, 0.23), 0.38, 0.1, coat=0.35), 26, 0.3, 0.48, 0.1)
M['black'] = noise_variation(mat('black', (0.028, 0.028, 0.032), 0.52, 0.1), 30, 0.42, 0.62, 0.14)
M['white'] = noise_variation(mat('white', (0.88, 0.87, 0.84), 0.6), 22, 0.5, 0.72, 0.08)
M['ceil'] = mat('ceil', (0.90, 0.90, 0.88), 0.85)
M['ceil_light'] = mat('ceil_light', (1, 0.97, 0.92), 0.5, 0, emit=(1.0, 0.94, 0.85), emit_str=2.6 if TIME != 'day' else 1.4)
M['ceil_light_cool'] = mat('ceil_light_cool', (0.95, 0.98, 1), 0.5, 0, emit=(0.88, 0.95, 1.0), emit_str=2.4 if TIME != 'day' else 1.3)
M['red_vinyl'] = noise_variation(mat('red_vinyl', (0.42, 0.045, 0.045), 0.42, 0, coat=0.55), 34, 0.34, 0.52, 0.16)
M['leaf'] = img_mat('leaf', TEX+'leaf.png', 0.9, alpha_img=True)
# translucency for foliage
_nt = M['leaf'].node_tree
_b = principled(_nt); _b.inputs['Subsurface Weight'].default_value = 0.35
_b.inputs['Subsurface Radius'].default_value = (0.06, 0.14, 0.05)
M['trunk'] = noise_variation(mat('trunk', (0.09, 0.065, 0.045), 0.95), 9, 0.85, 1.0, 0.5)
M['grass'] = noise_variation(mat('grass', (0.022, 0.055, 0.026), 1.0), 3.5, 0.9, 1.0, 0.3)
M['roadmark'] = noise_variation(mat('roadmark', (0.80, 0.80, 0.77), 0.55), 30, 0.45, 0.7, 0.1)
M['lamp'] = mat('lamp', (1, 0.85, 0.6), 0.4, 0, emit=(1.0, 0.76, 0.46), emit_str=3.2*G)
M['headlamp'] = mat('headlamp', (1, 0.95, 0.85), 0.3, 0, emit=(1.0, 0.93, 0.80), emit_str=2.6*G)
M['taillamp'] = mat('taillamp', (0.6, 0.05, 0.05), 0.35, 0, emit=(0.95, 0.08, 0.06), emit_str=1.9*G)
M['win_lit'] = [mat('win_lit%d' % i, c, 0.4, 0, emit=c, emit_str=s*G) for i, (c, s) in enumerate(
    [((1.0, 0.78, 0.48), 1.5), ((1.0, 0.86, 0.62), 1.1), ((0.85, 0.92, 1.0), 0.9), ((1.0, 0.70, 0.40), 1.8)])]
M['win_dark'] = mat('win_dark', (0.045, 0.07, 0.10), 0.12, 0.4, coat=0.6)
M['nb_wall'] = [noise_variation(mat('nb%d' % i, c, 0.85), 5, 0.7, 0.95, 0.3) for i, c in enumerate(
    [(0.30, 0.29, 0.28), (0.26, 0.25, 0.27), (0.33, 0.29, 0.25), (0.24, 0.26, 0.30)])]
BOOK_COLS = [(0.45,0.06,0.06),(0.02,0.32,0.38),(0.55,0.38,0.12),(0.06,0.16,0.45),
             (0.05,0.32,0.12),(0.30,0.12,0.42),(0.80,0.78,0.74),(0.62,0.25,0.04),
             (0.10,0.10,0.12),(0.55,0.45,0.30)]
M['books'] = [mat('book%d' % i, c, 0.7) for i, c in enumerate(BOOK_COLS)]
M['shop'] = {n: img_mat('shop_'+n, TEX+'shop_'+n+'.png', 0.5, emit_str=0.5*G)
             for n in ('mart', 'tea', 'mobile', 'bakery', 'pharma', 'salon')}
M['shop_glow'] = mat('shop_glow', (1, 0.85, 0.6), 0.6, 0, emit=(1.0, 0.80, 0.52), emit_str=0.85*G)

for _m in bpy.data.materials:
    try: _m.cycles.emission_sampling = 'NONE'
    except Exception: pass

# ---------------- geometry helpers (cached shared meshes, no bpy.ops) ----------------
def link(o):
    scene.collection.objects.link(o); return o

def _assign(o, material):
    if not material: return
    if not o.data.materials:
        o.data.materials.append(material)
    else:
        o.material_slots[0].link = 'OBJECT'
        o.material_slots[0].material = material

_mesh_cache = {}
def _cube_mesh(dims):
    key = ('cube', tuple(round(d, 3) for d in dims))
    if key not in _mesh_cache:
        x, y, z = dims[0]/2, dims[1]/2, dims[2]/2
        verts = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        faces = [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        me = bpy.data.meshes.new('cube')
        me.from_pydata(verts, [], faces); me.update()
        uv = me.uv_layers.new(name='UV')
        for loop in me.loops:
            v = verts[loop.vertex_index]
            uv.data[loop.index].uv = ((v[0]/dims[0]+0.5) if dims[0] else 0,
                                      (v[2]/dims[2]+0.5) if dims[2] else 0)
        _mesh_cache[key] = me
    return _mesh_cache[key]

def _plane_mesh(size):
    key = ('plane', tuple(round(v, 3) for v in size))
    if key not in _mesh_cache:
        x, y = size[0]/2, size[1]/2
        me = bpy.data.meshes.new('plane')
        me.from_pydata([(-x,-y,0),(x,-y,0),(x,y,0),(-x,y,0)], [], [(0,1,2,3)])
        me.update()
        uv = me.uv_layers.new(name='UV')
        for i, co in enumerate([(0,0),(1,0),(1,1),(0,1)]):
            uv.data[i].uv = co
        _mesh_cache[key] = me
    return _mesh_cache[key]

def _cyl_mesh(verts, cone=False):
    key = ('cyl', verts, cone)
    if key not in _mesh_cache:
        import bmesh
        me = bpy.data.meshes.new('cyl')
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                              radius1=1.0, radius2=0.0 if cone else 1.0, depth=1.0)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        _mesh_cache[key] = me
    return _mesh_cache[key]

def _sphere_mesh():
    if 'sphere' not in _mesh_cache:
        import bmesh
        me = bpy.data.meshes.new('sphere')
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        _mesh_cache['sphere'] = me
    return _mesh_cache['sphere']

def box(name, loc, dims, material, rot=(0, 0, 0), bevel=0.0):
    o = bpy.data.objects.new(name, _cube_mesh(dims))
    o.location = loc; o.rotation_euler = rot
    _assign(o, material)
    if bevel > 0:
        mod = o.modifiers.new('bev', 'BEVEL'); mod.width = bevel; mod.segments = 3
        mod.limit_method = 'ANGLE'
    return link(o)

def plane(name, loc, size, material, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, _plane_mesh(size))
    o.location = loc; o.rotation_euler = rot
    _assign(o, material)
    return link(o)

def cyl(name, loc, r, h, material, rot=(0, 0, 0), verts=24, r2=None):
    cone = r2 is not None and r2 < r*0.05
    o = bpy.data.objects.new(name, _cyl_mesh(verts, cone))
    o.location = loc; o.rotation_euler = rot
    top = (r2/r) if (r2 is not None and not cone) else 1.0
    o.scale = (r, r, h)
    if r2 is not None and not cone and abs(top-1.0) > 0.01:
        # tapered: unique mesh via cone with radius2 ratio
        import bmesh
        me = bpy.data.meshes.new('taper')
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                              radius1=1.0, radius2=top, depth=1.0)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        o.data = me
    _assign(o, material)
    return link(o)

def sphere(name, loc, r, material, scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, _sphere_mesh())
    o.location = loc
    o.scale = (r*scale[0], r*scale[1], r*scale[2])
    _assign(o, material)
    return link(o)

def curve(name, points, bevel, material):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu)
    if material: cu.materials.append(material)
    return link(o)

def text3d(body, loc, size, material, extrude=0.09, rot=(math.pi/2, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = body; cu.size = size
    cu.extrude = extrude; cu.bevel_depth = 0.012; cu.bevel_resolution = 2
    cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt_' + body[:12], cu)
    o.location = loc; o.rotation_euler = rot
    if material: cu.materials.append(material)
    return link(o)

def light(name, typ, loc, energy, color, rot=(0, 0, 0), size=5, size_y=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if typ == 'AREA':
        ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size_y or size*0.5
    if typ == 'SUN':
        ld.angle = 0.008
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot
    return link(o)

def cam(loc, look, lens=32, fstop=5.6):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.clip_end = 900
    cd.dof.use_dof = True
    cd.dof.focus_distance = (Vector(loc) - Vector(look)).length
    cd.dof.aperture_fstop = fstop
    o = bpy.data.objects.new('cam', cd); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link(o); scene.camera = o; return o

def inst_box(name, loc, dims, material, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, _cube_mesh(dims))
    o.location = loc; o.rotation_euler = rot
    _assign(o, material)
    return link(o)

def inst_plane(name, loc, size, material, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, _plane_mesh(size))
    o.location = loc; o.rotation_euler = rot
    _assign(o, material)
    return link(o)

# ---------------- furniture (shared builders) ----------------
def chair(x, y, z, ry=0.0, seat_mat=None):
    seat_mat = seat_mat or M['black']
    c, s = math.cos(ry), math.sin(ry)
    def L(dx, dy): return (x + dx*c - dy*s, y + dx*s + dy*c)
    px, py = L(0, 0)
    inst_box('chair_seat', (px, py, z+0.47), (0.48, 0.46, 0.10), seat_mat, (0, 0, ry))
    bx, by = L(0, 0.24)
    inst_box('chair_back', (bx, by, z+0.74), (0.46, 0.06, 0.46), seat_mat, (-0.10, 0, ry))
    for dx, dy in ((-0.19, -0.18), (0.19, -0.18), (-0.19, 0.18), (0.19, 0.18)):
        lx, ly = L(dx, dy)
        cyl('chair_leg', (lx, ly, z+0.23), 0.028, 0.46, M['darkmetal'], verts=10)

def carrel(x, y, z):
    """Library study carrel: teal desk + partitions + chair + book + lamp."""
    inst_box('carrel_top', (x, y, z+0.76), (1.06, 0.66, 0.05), M['teal'])
    for dx in (-0.52, 0.52):
        inst_box('carrel_side', (x+dx, y, z+1.02), (0.04, 0.66, 0.56), M['teal_dark'])
    inst_box('carrel_back', (x, y+0.32, z+1.02), (1.06, 0.04, 0.56), M['teal_dark'])
    for dx in (-0.48, 0.48):
        inst_box('carrel_leg', (x+dx, y-0.26, z+0.37), (0.05, 0.05, 0.74), M['darkmetal'])
    chair(x, y-0.62, z, ry=math.pi)
    if random.random() < 0.8:
        inst_box('open_book', (x+random.uniform(-0.2, 0.2), y-0.05, z+0.81),
                 (0.34, 0.25, 0.025), M['white'], (0, 0, random.uniform(-0.4, 0.4)))
    if random.random() < 0.5:
        inst_box('desk_lamp', (x+0.4, y+0.22, z+1.06), (0.16, 0.05, 0.04), M['ceil_light_cool'])

def bench_desk(x, y, z):
    inst_box('bench_top', (x, y, z+0.76), (2.3, 0.62, 0.05), M['teal'])
    inst_box('bench_modesty', (x, y+0.26, z+0.45), (2.3, 0.04, 0.55), M['teal_dark'])
    for dx in (-1.05, 1.05):
        inst_box('bench_leg', (x+dx, y, z+0.37), (0.06, 0.52, 0.74), M['darkmetal'])
    chair(x-0.58, y-0.62, z, ry=math.pi); chair(x+0.58, y-0.62, z, ry=math.pi)
    if random.random() < 0.85:
        inst_box('notebook', (x+random.uniform(-0.8, 0.8), y, z+0.80),
                 (0.30, 0.22, 0.02), random.choice(M['books']), (0, 0, random.uniform(-0.5, 0.5)))

def bookshelf(x, y, z, w=3.4, ry=0.0):
    c, s = math.cos(ry), math.sin(ry)
    def L(dx, dy): return (x + dx*c - dy*s, y + dx*s + dy*c)
    for dx in (-w/2, w/2):
        px, py = L(dx, 0)
        inst_box('shelf_side', (px, py, z+1.15), (0.05, 0.36, 2.3), M['wood_dark'], (0, 0, ry))
    for lvl in range(5):
        sz = z + 0.12 + lvl*0.52
        px, py = L(0, 0)
        inst_box('shelf', (px, py, sz), (w, 0.36, 0.04), M['wood_dark'], (0, 0, ry))
        bx = -w/2 + 0.14
        while bx < w/2 - 0.18:
            bw = random.uniform(0.035, 0.075); bh = random.uniform(0.26, 0.40)
            if random.random() < 0.07:
                bx += random.uniform(0.08, 0.2); continue
            px, py = L(bx + bw/2, random.uniform(-0.03, 0.03))
            inst_box('book', (px, py, sz + 0.02 + bh/2), (bw, 0.24, bh),
                     random.choice(M['books']), (0, 0, ry))
            bx += bw + 0.004
    px, py = L(0, 0)
    inst_box('shelf_top', (px, py, z+2.33), (w+0.1, 0.42, 0.06), M['wood_dark'], (0, 0, ry))

def ceiling_fan(x, y, z):
    cyl('fan_rod', (x, y, z-0.22), 0.025, 0.44, M['darkmetal'], verts=10)
    cyl('fan_motor', (x, y, z-0.48), 0.14, 0.16, M['white'], verts=18)
    for i in range(3):
        a = i * 2.094 + random.uniform(0, 0.6)
        inst_box('fan_blade', (x+math.cos(a)*0.62, y+math.sin(a)*0.62, z-0.50),
                 (1.05, 0.20, 0.015), M['white'], (0.10, 0, a))

def floor_shell(f, wall_mat, light_mat, light_color, light_energy):
    """Real interior volume for one floor: slab, ceiling, back/side walls,
    light panels + area lights, fans, columns. Front (y=-6) stays glass."""
    z0 = f * 3.6
    box('floor_slab', (0, 0, z0+0.03), (21.8, 11.8, 0.06), M['marble'])
    box('ceiling', (0, 0, z0+3.42), (21.8, 11.8, 0.10), M['ceil'])
    for bx in (-7.3, 0, 7.3):
        box('beam', (bx, 0, z0+3.24), (0.34, 11.8, 0.28), M['ceil'])
    box('back_wall', (0, 5.92, z0+1.8), (21.8, 0.16, 3.6), wall_mat)
    box('side_wall_l', (-10.92, 0, z0+1.8), (0.16, 11.8, 3.6), wall_mat)
    box('side_wall_r', (10.92, 0, z0+1.8), (0.16, 11.8, 3.6), wall_mat)
    # wainscot + skirting detail on back wall
    box('wainscot', (0, 5.82, z0+0.55), (21.8, 0.05, 1.1), M['wood_dark'])
    for cx in (-7.3, 0, 7.3):
        box('column', (cx, -2.2, z0+1.8), (0.42, 0.42, 3.6), M['plaster'], bevel=0.02)
    # ceiling light panels (emissive geometry) + 2 area lights per floor
    for lx in (-8.2, -4.1, 0, 4.1, 8.2):
        for ly in (-3.4, 0.6, 4.2):
            inst_box('light_panel', (lx, ly, z0+3.36), (1.5, 0.42, 0.04), light_mat)
            inst_box('panel_frame', (lx, ly, z0+3.39), (1.58, 0.50, 0.03), M['darkmetal'])
    for lx in (-5.2, 5.2):
        light('floor_area', 'AREA', (lx, 0.4, z0+3.25), light_energy, light_color,
              rot=(0, 0, 0), size=8.5, size_y=7.0)
    for fx in (-7.3, 0, 7.3):
        ceiling_fan(fx, 0.6, z0+3.37)
    # AC wall units on back wall
    for ax in (-8.5, -2.8, 2.8, 8.5):
        box('ac_wall', (ax, 5.72, z0+2.95), (1.05, 0.24, 0.34), M['white'], bevel=0.04)
        box('ac_vent', (ax, 5.59, z0+2.86), (0.92, 0.02, 0.10), M['darkmetal'])

def library_floor():
    z0 = 7.2
    floor_shell(2, M['plaster'], M['ceil_light_cool'], (0.90, 0.96, 1.0), 420)
    # carrel rows facing front glass (visible from street)
    for row_y in (-3.9, -1.7, 0.5):
        for i in range(7):
            carrel(-7.8 + i*2.15, row_y, z0)
    # bookshelves along back + sides
    for i in range(5):
        bookshelf(-7.6 + i*3.8, 5.55, z0)
    bookshelf(-10.55, 1.5, z0, w=5.6, ry=math.pi/2)
    bookshelf(10.55, 1.5, z0, w=5.6, ry=-math.pi/2)
    # reading lounge right: sofa + table
    box('sofa_base', (8.6, -4.4, z0+0.42), (2.6, 0.95, 0.55), M['teal_dark'], bevel=0.09)
    box('sofa_back', (8.6, -3.98, z0+0.85), (2.6, 0.22, 0.75), M['teal_dark'], bevel=0.09)
    box('coffee_table', (8.6, -5.35, z0+0.36), (1.5, 0.65, 0.06), M['wood_dark'])
    # reception desk left-front
    box('rec_desk', (-8.7, -4.5, z0+0.55), (3.0, 0.8, 1.1), M['wood_dark'], bevel=0.03)
    box('rec_top', (-8.7, -4.5, z0+1.13), (3.15, 0.92, 0.06), M['marble'])
    box('rec_sign', (-8.7, -4.93, z0+0.72), (1.7, 0.03, 0.34), M['led_cool'])
    chair(-8.7, -3.8, z0, ry=0)
    inst_box('monitor', (-8.2, -4.45, z0+1.42), (0.56, 0.04, 0.36), M['black'])
    inst_plane('monitor_scr', (-8.2, -4.48, z0+1.42), (0.52, 0.32), M['screen'], (math.pi/2, 0, 0))

def classroom_floor():
    z0 = 3.6
    floor_shell(1, M['plaster_teal'], M['ceil_light'], (1.0, 0.95, 0.88), 390)
    # whiteboard on left wall + teacher desk
    plane('whiteboard', (-10.80, 0.4, z0+1.85), (5.6, 2.1), M['whiteboard'], rot=(math.pi/2, 0, math.pi/2))
    box('wb_frame', (-10.86, 0.4, z0+1.85), (0.05, 5.8, 2.3), M['darkmetal'])
    box('teacher_desk', (-9.3, 0.4, z0+0.42), (0.8, 1.9, 0.84), M['wood_dark'], bevel=0.03)
    chair(-10.1, 0.4, z0, ry=-math.pi/2)
    # bench rows facing left
    for rx in (-6.6, -3.9, -1.2, 1.5):
        for ry_ in (-3.6, -1.2, 1.2, 3.6):
            bench_desk(rx, ry_, z0)
    # computer lab right section: desks + monitors
    for ry_ in (-3.8, -1.4, 1.0, 3.4):
        inst_box('lab_desk', (7.6, ry_, z0+0.74), (4.6, 0.8, 0.05), M['white'])
        for dx in (-2.1, 2.1):
            inst_box('lab_leg', (7.6+dx, ry_, z0+0.37), (0.06, 0.7, 0.74), M['darkmetal'])
        for i in range(3):
            mx = 6.1 + i*1.5
            inst_box('monitor', (mx, ry_+0.18, z0+1.10), (0.58, 0.04, 0.38), M['black'])
            inst_plane('monitor_scr', (mx, ry_+0.15, z0+1.10), (0.54, 0.34), M['screen'], (math.pi/2, 0, 0))
            inst_box('keyboard', (mx, ry_-0.18, z0+0.78), (0.44, 0.16, 0.02), M['black'])
            chair(mx, ry_-0.75, z0, ry=math.pi)
    box('lab_divider', (4.55, 0, z0+1.1), (0.08, 10.6, 2.2), M['glass'])
    # wall posters (poster texture small)
    for py in (-3.5, 3.8):
        plane('class_poster', (10.82, py, z0+1.9), (1.1, 1.65), M['poster'], rot=(math.pi/2, 0, -math.pi/2))

def cafe_floor():
    z0 = 0.0
    floor_shell(0, M['brick'], M['ceil_light'], (1.0, 0.90, 0.76), 460)
    # round tables + chairs left/centre
    for tx, ty in ((-8.2, -3.6), (-5.2, -3.8), (-2.2, -3.6), (0.8, -3.8),
                   (-8.2, -0.6), (-5.2, -0.8), (-2.2, -0.6), (0.8, -0.8),
                   (-6.7, 2.4), (-3.7, 2.2), (-0.7, 2.4)):
        cyl('table_top', (tx, ty, z0+0.76), 0.52, 0.045, M['wood_dark'], verts=28)
        cyl('table_leg', (tx, ty, z0+0.38), 0.045, 0.74, M['darkmetal'], verts=12)
        cyl('table_base', (tx, ty, z0+0.03), 0.30, 0.04, M['darkmetal'], verts=20)
        for a in (0.4, 2.5, 4.4):
            chair(tx+math.cos(a)*0.85, ty+math.sin(a)*0.85, z0, ry=-a+math.pi/2, seat_mat=M['red_vinyl'])
        if random.random() < 0.7:
            cyl('plate', (tx+random.uniform(-0.2, 0.2), ty+random.uniform(-0.2, 0.2), z0+0.80),
                0.17, 0.02, M['white'], verts=20)
            cyl('pizza', (tx, ty, z0+0.815), 0.15, 0.018,
                mat('pizza', (0.72, 0.45, 0.16), 0.65), verts=20)
    # booth seating along back
    for bx in (-8.5, -5.0, -1.5, 2.0):
        box('booth_seat', (bx, 5.15, z0+0.45), (2.9, 0.85, 0.62), M['red_vinyl'], bevel=0.08)
        box('booth_back', (bx, 5.62, z0+0.95), (2.9, 0.24, 1.15), M['red_vinyl'], bevel=0.08)
        box('booth_table', (bx, 4.35, z0+0.76), (2.2, 0.75, 0.05), M['wood'])
    # counter right + display case + menu + oven glow
    box('counter', (8.3, -1.2, z0+0.55), (3.6, 5.6, 1.1), M['wood_dark'], bevel=0.03)
    box('counter_top', (8.3, -1.2, z0+1.13), (3.8, 5.8, 0.06), M['marble'])
    box('display_case', (6.9, -2.6, z0+1.45), (0.85, 2.2, 0.58), M['glass'])
    for i in range(3):
        cyl('cake', (6.9, -3.3+i*0.7, z0+1.30), 0.24, 0.20,
            mat('cake', random.choice([(0.85,0.75,0.6),(0.5,0.25,0.15),(0.9,0.6,0.65)]), 0.6), verts=20)
    plane('menu_board', (10.80, -1.2, z0+2.25), (4.6, 2.0), M['menu'], rot=(math.pi/2, 0, -math.pi/2))
    box('oven', (9.6, 3.6, z0+0.85), (2.0, 1.6, 1.7), M['darkmetal'], bevel=0.05)
    box('oven_mouth', (8.58, 3.6, z0+0.85), (0.05, 1.05, 0.62),
        mat('oven_glow', (1, 0.5, 0.15), 0.6, 0, emit=(1.0, 0.42, 0.10), emit_str=2.2))
    light('oven_pt', 'POINT', (8.0, 3.6, z0+1.0), 26, (1.0, 0.5, 0.2))
    # pendant lights over tables
    for tx, ty in ((-6.7, -2.2), (-3.7, -2.2), (-0.7, -2.2), (-5.2, 1.0), (-2.2, 1.0)):
        cyl('pendant_cord', (tx, ty, z0+3.05), 0.012, 0.7, M['black'], verts=8)
        cyl('pendant_shade', (tx, ty, z0+2.66), 0.30, 0.26, M['darkmetal'], verts=24, r2=0.09)
        sphere('pendant_bulb', (tx, ty, z0+2.56), 0.055, M['lamp'])
    if TIME != 'day':
        light('cafe_pt', 'POINT', (-3.7, -1.5, z0+2.4), 60, (1.0, 0.80, 0.55))

# ---------------- exterior ----------------
def tree(x, y, s=1.0):
    cyl('trunk', (x, y, 1.5*s), 0.20*s, 3.0*s, M['trunk'], verts=12, r2=0.11*s)
    tips = []
    for i in range(6):
        a = i*1.05 + random.uniform(-0.3, 0.3)
        tilt = random.uniform(0.5, 0.85)
        bx, by = x+math.cos(a)*1.15*s, y+math.sin(a)*1.15*s
        bz = (3.0+random.uniform(0.7, 1.4))*s
        curve('branch', [(x, y, 2.6*s), ((x+bx)/2, (y+by)/2, 3.1*s), (bx, by, bz)], 0.055*s, M['trunk'])
        tips.append((bx, by, bz))
    tips.append((x, y, 4.9*s))
    # leaf cards instanced around branch tips
    for (tx, ty, tz) in tips:
        for _ in range(28):
            th = random.uniform(0, 6.283); ph = random.uniform(-1.1, 1.1)
            r = random.uniform(0.25, 1.25)*s
            lx = tx + math.cos(th)*math.cos(ph)*r
            ly = ty + math.sin(th)*math.cos(ph)*r
            lz = tz + math.sin(ph)*r*0.8
            sc = random.uniform(0.75, 1.25)*s
            inst_plane('leaf', (lx, ly, lz), (1.55*sc, 1.55*sc), M['leaf'],
                       (random.uniform(0, 3.14), random.uniform(0, 3.14), random.uniform(0, 3.14)))

def shrub(x, y, s=1.0):
    for _ in range(18):
        th = random.uniform(0, 6.283); r = random.uniform(0.05, 0.42)*s
        inst_plane('shrub_leaf', (x+math.cos(th)*r, y+math.sin(th)*r,
                                  0.85*s+random.uniform(-0.22, 0.30)*s),
                   (0.62*s, 0.62*s), M['leaf'],
                   (random.uniform(0, 3.14), random.uniform(0, 3.14), random.uniform(0, 3.14)))

def car(x, y, ry, color, trail=None):
    body = mat('carpaint', color, 0.14, 0.55, coat=0.9)
    c, s = math.cos(ry), math.sin(ry)
    def L(dx, dy, dz): return (x+dx*c-dy*s, y+dx*s+dy*c, dz)
    b = box('carbody', L(0, 0, 0.55), (4.45, 1.86, 0.66), body, rot=(0, 0, ry), bevel=0.16)
    box('car_hood', L(1.55, 0, 0.86), (1.5, 1.78, 0.16), body, rot=(0, -0.05, ry), bevel=0.07)
    box('cabin', L(-0.28, 0, 1.12), (2.3, 1.68, 0.58), M['glass'], rot=(0, 0, ry), bevel=0.20)
    box('roof', L(-0.28, 0, 1.44), (2.05, 1.52, 0.07), body, rot=(0, 0, ry), bevel=0.03)
    box('grille', L(2.24, 0, 0.52), (0.05, 1.05, 0.30), M['darkmetal'], rot=(0, 0, ry))
    box('bumper_f', L(2.26, 0, 0.30), (0.10, 1.84, 0.22), M['black'], rot=(0, 0, ry), bevel=0.05)
    box('bumper_r', L(-2.26, 0, 0.32), (0.10, 1.84, 0.24), M['black'], rot=(0, 0, ry), bevel=0.05)
    for dx in (-1.5, 1.5):
        for dy in (-0.88, 0.88):
            wx, wy, wz = L(dx, dy, 0.35)
            cyl('wheel', (wx, wy, wz), 0.35, 0.25, M['black'],
                rot=(math.pi/2, 0, ry), verts=26)
            cyl('rim', L(dx, dy*1.02, 0.35), 0.20, 0.27, M['chrome'],
                rot=(math.pi/2, 0, ry), verts=18)
            for k in range(5):
                a = k*1.257
                sx, sy, sz = L(dx+math.cos(a)*0.10, dy*1.06, 0.35+math.sin(a)*0.10)
                inst_box('spoke', (sx, sy, sz), (0.05, 0.03, 0.17), M['darkmetal'], (a, 0, ry))
    for dy in (-0.62, 0.62):
        box('headlight', L(2.24, dy, 0.68), (0.06, 0.46, 0.15), M['headlamp'], rot=(0, 0, ry), bevel=0.03)
        box('taillight', L(-2.24, dy, 0.72), (0.06, 0.46, 0.13), M['taillamp'], rot=(0, 0, ry), bevel=0.03)
        mx, my, mz = L(0.78, dy*1.55, 1.12)
        box('mirror', (mx, my, mz), (0.10, 0.20, 0.13), body, rot=(0, 0, ry), bevel=0.03)
    box('plate', L(2.30, 0, 0.38), (0.03, 0.52, 0.14), M['white'], rot=(0, 0, ry))
    if trail and TIME != 'day':
        tm = mat('trail', (1, 0.9, 0.75) if trail == 'w' else (0.9, 0.15, 0.1), 0.4, 0,
                 emit=(1.0, 0.90, 0.74) if trail == 'w' else (0.95, 0.13, 0.08),
                 emit_str=0.85*G, alpha=0.16)
        for dy in (-0.62, 0.62):
            tx, ty, tz = L(-8.6, dy, 0.66)
            box('trail', (tx, ty, tz), (12.5, 0.13, 0.045), tm, rot=(0, 0, ry))

def neighbour(x, y, w, d, h, wall, ry=0.0, shops=False):
    box('neighbour', (x, y, h/2), (w, d, h), wall, rot=(0, 0, ry), bevel=0.06)
    box('n_parapet', (x, y, h+0.28), (w+0.5, d+0.5, 0.56), M['clad_dark'], rot=(0, 0, ry))
    # rooftop clutter: tanks + AC
    for _ in range(3):
        cyl('n_tank', (x+random.uniform(-w/3, w/3), y+random.uniform(-d/3, d/3), h+1.15),
            0.85, 1.3, M['black'], verts=16)
    for _ in range(4):
        box('n_ac', (x+random.uniform(-w/2+1, w/2-1), y+random.uniform(-d/2+1, d/2-1), h+0.85),
            (1.2, 0.9, 0.6), M['concrete'], bevel=0.04)
    # window grid on street face (local -y), instanced lit/dark panes + frames
    c, s = math.cos(ry), math.sin(ry)
    cols = max(2, int(w/2.6)); rows = max(2, int((h-3.4)/3.0))
    lit_p = 0.44 if TIME != 'day' else 0.05
    for r in range(rows):
        wz = 4.4 + r*3.0
        if wz > h-1.2: break
        # floor band
        bx, by = x + (d/2+0.06)*s, y - (d/2+0.06)*c
        inst_box('n_band', (bx, by, wz-1.35), (w, 0.10, 0.22), M['clad_dark'], (0, 0, ry))
        for ci in range(cols):
            wx_local = -w/2 + (ci+0.5)*(w/cols)
            wx = x + wx_local*c + (d/2+0.07)*s
            wy = y + wx_local*s - (d/2+0.07)*c
            inst_box('n_winframe', (wx, wy, wz), (1.34, 0.07, 1.74), M['darkmetal'], (0, 0, ry))
            wm = random.choice(M['win_lit']) if random.random() < lit_p else M['win_dark']
            fx = x + wx_local*c + (d/2+0.12)*s
            fy = y + wx_local*s - (d/2+0.12)*c
            inst_plane('n_window', (fx, fy, wz), (1.18, 1.58), wm, (math.pi/2, 0, ry))
            inst_box('n_mullion', (fx, fy, wz), (0.045, 0.03, 1.58), M['darkmetal'], (0, 0, ry))
            if random.random() < 0.22:
                ax = x + wx_local*c + (d/2+0.42)*s
                ay = y + wx_local*s - (d/2+0.42)*c
                inst_box('n_ac_unit', (ax, ay, wz-1.15), (0.85, 0.55, 0.62), M['concrete'], (0, 0, ry))
    # side face windows (face toward centre)
    side = 1 if x < 0 else -1
    scols = max(2, int(d/2.6))
    for r in range(rows):
        wz = 4.4 + r*3.0
        if wz > h-1.2: break
        for ci in range(scols):
            ly = -d/2 + (ci+0.5)*(d/scols)
            wx = x + side*(w/2+0.07)*c - ly*s
            wy = y + side*(w/2+0.07)*s + ly*c
            wm = random.choice(M['win_lit']) if random.random() < lit_p else M['win_dark']
            inst_plane('n_swindow', (wx, wy, wz), (1.18, 1.58), wm,
                       (math.pi/2, 0, ry + side*math.pi/2))
    if shops:
        names = list(M['shop'].keys())
        n = max(2, int(w/5.2))
        for i in range(n):
            sx_local = -w/2 + (i+0.5)*(w/n)
            sx = x + sx_local*c + (d/2+0.10)*s
            sy = y + sx_local*s - (d/2+0.10)*c
            inst_plane('shop_sign', (sx, sy, 3.35), (w/n-0.5, 0.95),
                       M['shop'][names[i % len(names)]], (math.pi/2, 0, ry))
            gx = x + sx_local*c + (d/2+0.08)*s
            gy = y + sx_local*s - (d/2+0.08)*c
            inst_plane('shop_glass', (gx, gy, 1.55), (w/n-0.7, 2.5), M['shop_glow'], (math.pi/2, 0, ry))
            inst_box('shop_frame', (gx, gy, 2.85), (w/n-0.5, 0.08, 0.14), M['darkmetal'], (0, 0, ry))

def streetlight(x, y, flip=1):
    cyl('pole', (x, y, 3.7), 0.075, 7.4, M['darkmetal'], verts=14, r2=0.055)
    curve('lamp_arm', [(x, y, 7.35), (x, y+flip*1.0, 7.62), (x, y+flip*1.95, 7.55)], 0.045, M['darkmetal'])
    box('lamphead', (x, y+flip*2.05, 7.48), (0.34, 0.92, 0.13), M['darkmetal'], bevel=0.04)
    box('lampface', (x, y+flip*2.05, 7.40), (0.28, 0.80, 0.04), M['lamp'])
    if TIME != 'day':
        light('sl_pt', 'POINT', (x, y+flip*2.05, 7.2), 90, (1, 0.78, 0.5))

def power_pole(x, y):
    cyl('ppole', (x, y, 4.6), 0.11, 9.2, M['trunk'], verts=12, r2=0.08)
    box('crossarm', (x, y, 8.85), (2.4, 0.12, 0.12), M['darkmetal'])
    box('transformer', (x+0.55, y, 7.7), (0.75, 0.75, 1.15), M['darkmetal'], bevel=0.06)
    for dx in (-1.05, 0, 1.05):
        cyl('insulator', (x+dx, y, 9.02), 0.06, 0.22, M['white'], verts=10)
    return [(x+dx, y, 9.12) for dx in (-1.05, 0, 1.05)]

def building():
    # shell sides/back (front is glass + board), cladding panels
    box('shell_back', (0, 3.2, 5.4), (22.4, 5.6, 10.8), M['clad'])
    box('shell_l', (-11.05, -2.6, 5.4), (0.5, 7.0, 10.8), M['clad'])
    box('shell_r', (11.05, -2.6, 5.4), (0.5, 7.0, 10.8), M['clad'])
    box('plinth', (0, -0.2, 0.30), (23.2, 13.2, 0.6), M['clad_dark'], bevel=0.04)
    # floor slabs with wood band + LED under-strip
    for z in (3.6, 7.2, 10.8):
        box('slab', (0, -6.18, z), (22.9, 0.72, 0.48), M['wood_dark'], bevel=0.03)
        box('slab_led', (0, -6.52, z-0.28), (22.9, 0.045, 0.055), M['led'])
    # bronze fins + glass bays with mullions, all 3 floors
    for i in range(10):
        box('fin', (-10.8+i*2.4, -6.34, 5.4), (0.17, 0.38, 10.8), M['bronze'], bevel=0.02)
    for f in range(3):
        z0 = f*3.6
        gm = M['glass_warm'] if f == 0 else M['glass']
        for i in range(9):
            x = -9.6 + i*2.4
            box('glass', (x, -6.16, z0+1.80), (2.24, 0.07, 3.12), gm)
            inst_box('mullion_v', (x, -6.21, z0+1.80), (0.055, 0.05, 3.12), M['darkmetal'])
            inst_box('mullion_h', (x, -6.21, z0+1.80), (2.24, 0.05, 0.055), M['darkmetal'])
        box('rail_top', (0, -6.24, z0+3.36), (22.0, 0.16, 0.13), M['darkmetal'])
        box('rail_bot', (0, -6.24, z0+0.24), (22.0, 0.16, 0.13), M['darkmetal'])
        # interior sill glow strip
        box('sill_led', (0, -5.95, z0+0.14), (21.6, 0.04, 0.04),
            M['led'] if f == 0 else M['led_cool'])
    # cafe entrance doors centre-left
    for dx in (-1.35, -0.45, 0.45, 1.35):
        box('door', (-4.8+dx, -6.24, 1.28), (0.82, 0.06, 2.5), M['glass_warm'])
        cyl('door_handle', (-4.8+dx+0.3, -6.32, 1.28), 0.02, 0.85, M['chrome'], verts=10)
    box('door_canopy', (-4.8, -6.75, 2.72), (4.3, 1.15, 0.09), M['darkmetal'], bevel=0.03)
    box('canopy_led', (-4.8, -7.30, 2.66), (4.3, 0.04, 0.04), M['led'])
    # fascia + main board with frame, spotlights
    box('fascia', (0, -6.36, 3.30), (22.9, 0.40, 1.0), M['black'], bevel=0.03)
    plane('fascia_tex', (0, -6.58, 3.30), (22.7, 0.96), M['sign_pep'], rot=(math.pi/2, 0, 0))
    box('board', (0, -5.30, 12.50), (23.1, 1.7, 3.3), M['black'], bevel=0.04)
    plane('board_tex', (0, -6.18, 12.50), (22.9, 3.18), M['sign_main'], rot=(math.pi/2, 0, 0))
    box('board_frame_t', (0, -6.22, 14.18), (23.1, 0.08, 0.10), M['bronze'])
    box('board_frame_b', (0, -6.22, 10.82), (23.1, 0.08, 0.10), M['bronze'])
    box('board_led', (0, -6.24, 14.26), (23.1, 0.05, 0.06), M['led'])
    for sx in (-8, -4, 0, 4, 8):
        cyl('board_spot', (sx, -6.85, 10.95), 0.09, 0.30, M['darkmetal'],
            rot=(math.radians(55), 0, 0), verts=12)
        sphere('spot_bulb', (sx, -6.98, 11.06), 0.055, M['lamp'])
    # parapet + roof plant: AC with fan grills, tank, railing
    box('parapet', (0, 0.9, 11.22), (22.9, 10.6, 0.85), M['clad_dark'], bevel=0.04)
    box('roofbox', (-5.5, 3.0, 12.1), (7.0, 4.4, 0.95), M['clad_dark'], bevel=0.05)
    cyl('tank', (7.6, 3.6, 12.55), 1.18, 1.75, M['black'], verts=26)
    cyl('tank_lid', (7.6, 3.6, 13.48), 1.24, 0.12, M['darkmetal'], verts=26)
    for i in range(4):
        ax = -8.6 + i*3.5
        box('roof_ac', (ax, 5.0, 12.02), (1.7, 1.15, 0.78), M['concrete'], bevel=0.05)
        cyl('ac_fan', (ax, 5.0, 12.44), 0.42, 0.05, M['darkmetal'], verts=24)
        for k in range(6):
            a = k*1.047
            inst_box('ac_blade', (ax+math.cos(a)*0.2, 5.0+math.sin(a)*0.2, 12.47),
                     (0.36, 0.09, 0.015), M['chrome'], (0, 0, a))
    for i in range(23):  # roof railing posts front
        cyl('roof_rail', (-10.8+i*0.98, -4.35, 11.95), 0.025, 0.75, M['chrome'], verts=8)
    box('roof_rail_top', (0, -4.35, 12.32), (22.2, 0.05, 0.05), M['chrome'])
    # GT tower with REAL 3D gold letters
    box('gt_tower', (13.35, -4.55, 6.6), (2.85, 2.45, 13.2), M['clad'], bevel=0.05)
    box('gt_face', (13.35, -5.82, 6.6), (2.45, 0.10, 12.7), M['plaster'])
    for i, ch in enumerate('GTCOMPLEX'):
        text3d(ch, (13.35, -5.92, 11.9 - i*1.32), 1.02, M['gold'], extrude=0.10)
    box('gt_cap', (13.35, -4.55, 13.42), (3.25, 2.85, 0.45), M['bronze'], bevel=0.04)
    box('gt_led_l', (12.02, -5.86, 6.6), (0.055, 0.055, 12.9), M['led'])
    box('gt_led_r', (14.68, -5.86, 6.6), (0.055, 0.055, 12.9), M['led'])
    # side wall AC units + pipes (left elevation detail)
    for f in range(3):
        for ay in (-3.5, 0.5, 4.0):
            box('side_ac', (-11.62, ay, f*3.6+2.6), (0.55, 0.95, 0.68), M['concrete'], bevel=0.04)
            cyl('side_ac_fan', (-11.92, ay, f*3.6+2.6), 0.26, 0.05, M['darkmetal'],
                rot=(0, math.pi/2, 0), verts=20)
    cyl('drain_pipe', (-11.45, -5.6, 5.4), 0.07, 10.8, M['darkmetal'], verts=12)
    cyl('drain_pipe2', (11.45, -5.6, 5.4), 0.07, 10.8, M['darkmetal'], verts=12)

def gate():
    for gx in (-17.8, -13.2):
        box('gate_pillar', (gx, -6.5, 2.05), (0.82, 0.82, 4.1), M['teal_dark'], bevel=0.05)
        box('pillar_trim', (gx, -6.5, 3.55), (0.92, 0.92, 0.14), M['gold'])
        box('gate_cap', (gx, -6.5, 4.28), (1.05, 1.05, 0.28), M['gold'], bevel=0.04)
        sphere('gate_lamp', (gx, -6.5, 4.72), 0.21, M['lamp'])
        cyl('lamp_stem', (gx, -6.5, 4.48), 0.035, 0.18, M['darkmetal'], verts=10)
    # arch sign over gate, 3D letters
    box('gate_arch', (-15.5, -6.5, 4.62), (5.6, 0.28, 0.72), M['teal_dark'], bevel=0.04)
    text3d('SPIRAL BYT', (-15.5, -6.68, 4.62), 0.52, M['gold'], extrude=0.06)
    # sliding gate bars + rails + wheels
    for i in range(15):
        cyl('gate_bar', (-17.25+i*0.30, -6.5, 1.65), 0.032, 3.1, M['darkmetal'], verts=10)
        sphere('gate_tip', (-17.25+i*0.30, -6.5, 3.28), 0.05, M['gold'])
    box('gate_rail_t', (-15.5, -6.5, 3.18), (4.3, 0.08, 0.13), M['bronze'])
    box('gate_rail_b', (-15.5, -6.5, 0.42), (4.3, 0.08, 0.13), M['bronze'])
    box('gate_rail_m', (-15.5, -6.5, 1.80), (4.3, 0.06, 0.09), M['bronze'])
    # poster board left of gate, backlit
    box('poster_frame', (-20.1, -6.3, 2.25), (2.25, 0.20, 3.75), M['darkmetal'], bevel=0.04)
    plane('poster_tex', (-20.1, -6.43, 2.25), (2.05, 3.55), M['poster'], rot=(math.pi/2, 0, 0))
    box('poster_led', (-20.1, -6.45, 4.18), (2.25, 0.05, 0.06), M['led_cool'])
    for px in (-20.9, -19.3):
        cyl('poster_leg', (px, -6.3, 0.2), 0.06, 0.4, M['darkmetal'], verts=10)
    # entry stair with railing going inside (left side)
    for i in range(10):
        box('stair', (-12.45, -4.9+i*0.60, 0.32+i*0.40), (1.75, 0.64, 0.17), M['marble'])
    curve('stair_rail', [(-13.25, -5.2, 1.15), (-13.25, -2.2, 3.15), (-13.25, 0.9, 5.15)],
          0.035, M['chrome'])
    for i in range(7):
        cyl('baluster', (-13.25, -4.9+i*0.95, 0.75+i*0.63), 0.02, 0.85, M['chrome'], verts=8)
    # boundary wall segments
    box('bound_wall_l', (-24.5, -6.5, 1.15), (6.5, 0.35, 2.3), M['brick'], bevel=0.03)
    box('bound_wall_r', (19.5, -6.5, 1.15), (9.0, 0.35, 2.3), M['brick'], bevel=0.03)
    box('bound_cap_l', (-24.5, -6.5, 2.38), (6.6, 0.45, 0.16), M['concrete'])
    box('bound_cap_r', (19.5, -6.5, 2.38), (9.1, 0.45, 0.16), M['concrete'])

def street():
    plane('ground', (0, 34, -0.06), (460, 340), M['grass'])
    box('plaza', (0, -10.7, 0.09), (104, 9.6, 0.18), M['plaza'])
    # plaza expansion joints
    for x in range(-50, 54, 4):
        inst_box('joint', (x, -10.7, 0.185), (0.05, 9.6, 0.012), M['darkmetal'])
    box('road', (0, -22.2, 0.02), (240, 13.6, 0.06), M['asphalt'])
    for x in range(-112, 116, 8):
        box('lane', (x, -22.2, 0.065), (3.4, 0.20, 0.018), M['roadmark'])
    for i in range(6):
        box('zebra', (-28.5, -27.6+i*2.1, 0.065), (4.8, 1.05, 0.018), M['roadmark'])
    box('kerb', (0, -15.35, 0.17), (104, 0.42, 0.34), M['concrete'])
    box('kerb_led', (0, -15.58, 0.32), (104, 0.04, 0.04), M['gold'])
    box('footpath_far', (0, -30.6, 0.10), (240, 3.2, 0.20), M['plaza'])
    cyl('manhole', (6, -19.5, 0.07), 0.42, 0.03, M['darkmetal'], verts=24)
    cyl('manhole2', (-18, -25.5, 0.07), 0.42, 0.03, M['darkmetal'], verts=24)
    # planters + shrubs + bollards
    for x in (-8.5, -3, 3, 8.5):
        box('planter', (x, -8.85, 0.36), (3.8, 0.98, 0.72), M['clad_dark'], bevel=0.05)
        box('planter_trim', (x, -8.85, 0.74), (3.9, 1.06, 0.06), M['bronze'])
        for j in range(5):
            shrub(x-1.45+j*0.72, -8.85, 1.0)
    for x in range(-24, 28, 4):
        cyl('bollard', (x, -14.15, 0.44), 0.09, 0.88, M['darkmetal'], verts=14)
        cyl('bollard_top', (x, -14.15, 0.90), 0.095, 0.08, M['lamp'], verts=14)
    # parked motorcycle near gate
    mx, my = -11.5, -12.6
    for dx in (-0.85, 0.85):
        cyl('moto_wheel', (mx+dx, my, 0.32), 0.32, 0.09, M['black'], rot=(math.pi/2, 0, 0), verts=22)
        cyl('moto_rim', (mx+dx, my, 0.32), 0.17, 0.10, M['chrome'], rot=(math.pi/2, 0, 0), verts=16)
    box('moto_body', (mx, my, 0.66), (1.75, 0.40, 0.48),
        mat('moto', (0.05, 0.05, 0.20), 0.2, 0.5, coat=0.8), bevel=0.10)
    box('moto_seat', (mx-0.35, my, 0.95), (0.95, 0.34, 0.13), M['black'], bevel=0.05)
    cyl('moto_fork', (mx+0.58, my, 0.72), 0.03, 0.85, M['chrome'], rot=(0, 0.42, 0), verts=10)
    cyl('moto_bar', (mx+0.42, my, 1.08), 0.025, 0.62, M['chrome'], rot=(math.pi/2, 0, 0), verts=10)
    sphere('moto_lamp', (mx+0.72, my, 0.88), 0.09, M['headlamp'], scale=(0.7, 1, 1))
    # trees, lights, cars, poles + catenary wires
    tree(-29.5, -11.5, 1.15); tree(20.5, -9.5, 1.15); tree(27, -13.2, 1.35)
    tree(-30, -13.8, 1.3); tree(33, 3, 1.4); tree(-33, 1, 1.35)
    tree(-27, 11, 1.2); tree(29, 13, 1.25); tree(38, -12.5, 1.2); tree(-39, -12, 1.15)
    streetlight(-26, -14.8, 1); streetlight(38, -14.8, 1)
    streetlight(-21, -29.6, -1); streetlight(0, -29.6, -1); streetlight(54, -29.6, -1)
    car(-13, -19.4, 0, (0.40, 0.045, 0.045), trail='r')
    car(-5, -25.2, math.pi, (0.72, 0.73, 0.76), trail='w')
    car(30, -19.2, 0, (0.05, 0.09, 0.22))
    car(-34, -25.4, math.pi, (0.84, 0.84, 0.86), trail='w')
    car(25.5, -12.9, 0, (0.10, 0.10, 0.11))   # parked at kerb
    p1 = power_pole(-36, -31.5); p2 = power_pole(-6, -31.5); p3 = power_pole(24, -31.5); p4 = power_pole(54, -31.5)
    for a, b in ((p1, p2), (p3, p4)):
        for (x1, y1, z1), (x2, y2, z2) in zip(a, b):
            curve('wire', [(x1, y1, z1), ((x1+x2)/2, y1, z1-1.15), (x2, y2, z2)], 0.018, M['black'])
    # neighbours with real window grids + shop rows across street
    neighbour(-45, 15, 18, 16, 12.5, M['nb_wall'][0])
    neighbour(46, 16, 20, 17, 15, M['nb_wall'][1])
    neighbour(-46, -47, 22, 14, 12, M['nb_wall'][2], shops=True)
    neighbour(8, -49, 30, 15, 14, M['nb_wall'][3], shops=True)
    neighbour(52, -48, 24, 15, 13, M['nb_wall'][0], shops=True)
    neighbour(-58, 22, 22, 18, 21, M['nb_wall'][1])
    neighbour(60, 26, 24, 19, 24, M['nb_wall'][2])
    neighbour(-16, 38, 26, 18, 17, M['nb_wall'][3])
    neighbour(20, 42, 28, 20, 22, M['nb_wall'][0])
    neighbour(-76, -2, 26, 20, 28, M['nb_wall'][2])
    neighbour(78, 4, 26, 20, 26, M['nb_wall'][1])
    neighbour(0, 70, 38, 22, 32, M['nb_wall'][1])
    neighbour(-64, 64, 30, 22, 26, M['nb_wall'][3])
    neighbour(66, 68, 32, 22, 34, M['nb_wall'][0])
    neighbour(-100, 42, 32, 24, 36, M['nb_wall'][0])
    neighbour(102, 46, 32, 24, 38, M['nb_wall'][2])
    for i in range(6):
        x = random.uniform(-105, 105); y = random.uniform(-56, 88)
        if abs(x) < 24 and -18 < y < 18: continue
        if -32 < y < -13: continue
        if -20 < x < 66 and -58 < y < -38: continue
        tree(x, y, random.uniform(0.95, 1.55))
    if TIME != 'day':
        light('up1', 'POINT', (-7, -8.6, 0.8), 80, (1, 0.72, 0.42))
        light('up2', 'POINT', (7, -8.6, 0.8), 80, (1, 0.72, 0.42))
        light('gate_pt', 'POINT', (-15.5, -8.6, 3.8), 65, (1, 0.78, 0.5))
        light('board_pt', 'POINT', (0, -10.5, 12.6), 150, (1, 0.82, 0.58))
        light('poster_pt', 'POINT', (-20.1, -8.4, 2.4), 40, (0.75, 0.9, 1.0))

# ---------------- world: gradient sky + procedural cloud layer ----------------
def world():
    w = bpy.data.worlds.new('world'); w.use_nodes = True; scene.world = w
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    neg = nt.nodes.new('ShaderNodeMath'); neg.operation = 'MULTIPLY'
    neg.inputs[1].default_value = -1.0
    remap = nt.nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value = -0.06
    remap.inputs['From Max'].default_value = 0.55
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (*PRE['hor'], 1)
    ramp.color_ramp.elements[1].position = 0.60
    ramp.color_ramp.elements[1].color = (*PRE['zen'], 1)
    e = ramp.color_ramp.elements.new(0.0)
    e.color = (*[c*0.5 for c in PRE['hor']], 1)
    e2 = ramp.color_ramp.elements.new(0.22)
    mid = tuple((PRE['hor'][i]*0.45 + PRE['zen'][i]*0.55) for i in range(3))
    e2.color = (*mid, 1)
    nt.links.new(tc.outputs['Normal'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], neg.inputs[0])
    nt.links.new(neg.outputs[0], remap.inputs['Value'])
    nt.links.new(remap.outputs['Result'], ramp.inputs['Fac'])
    # clouds: stretched noise on direction, masked to sky band
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.6, 1.6, 5.5)
    nt.links.new(tc.outputs['Normal'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.4; nz.inputs['Detail'].default_value = 6
    nz.inputs['Roughness'].default_value = 0.72
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    cramp = nt.nodes.new('ShaderNodeValToRGB')
    cramp.color_ramp.elements[0].position = 0.52
    cramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    cramp.color_ramp.elements[1].position = 0.78
    cramp.color_ramp.elements[1].color = (PRE['cloud_a'],)*3 + (1,)
    nt.links.new(nz.outputs['Fac'], cramp.inputs['Fac'])
    band = nt.nodes.new('ShaderNodeMapRange')
    band.inputs['From Min'].default_value = -0.02; band.inputs['From Max'].default_value = 0.30
    band.inputs['To Min'].default_value = 0.0; band.inputs['To Max'].default_value = 1.0
    nt.links.new(neg.outputs[0], band.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(cramp.outputs['Color'], mul.inputs[0])
    nt.links.new(band.outputs['Result'], mul.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs[2].default_value = (*PRE['cloud'], 1)
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(ramp.outputs['Color'], mix.inputs[1])
    nt.links.new(mix.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = PRE['sky']
    # mist settings for compositor depth
    w.mist_settings.start = 55; w.mist_settings.depth = 190
    w.mist_settings.falloff = 'QUADRATIC'

def atmosphere():
    """Principled-volume haze cube: aerial perspective like archviz films."""
    m = bpy.data.materials.new('haze'); m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(principled(nt))
    out = nt.nodes['Material Output']
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Density'].default_value = PRE['fog']
    vol.inputs['Color'].default_value = (0.72, 0.78, 0.92, 1)
    vol.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    o = box('haze_cube', (0, 6, 26), (300, 260, 54), m)
    o.is_shadow_catcher = False

def compositor():
    """Glare (controlled fog glow) + vignette, Blender 5 compositor nodes."""
    ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
    scene.compositing_node_group = ng
    scene.render.compositor_device = 'CPU'
    rl = ng.nodes.new('CompositorNodeRLayers')
    glare = ng.nodes.new('CompositorNodeGlare')
    for sock, val in (('Threshold', 0.92), ('Strength', 0.55), ('Size', 7.0),
                      ('Smoothness', 0.4), ('Saturation', 0.85)):
        try: glare.inputs[sock].default_value = val
        except Exception: pass
    try: glare.inputs['Type'].default_value = 'Fog Glow'
    except Exception: pass
    ng.links.new(rl.outputs['Image'], glare.inputs['Image'])
    ell = ng.nodes.new('CompositorNodeEllipseMask')
    try:
        ell.inputs['Size'].default_value = (0.94, 0.74)
        ell.inputs['Position'].default_value = (0.5, 0.5)
    except Exception: pass
    blur = ng.nodes.new('CompositorNodeBlur')
    try: blur.inputs['Size'].default_value = (64.0, 64.0)
    except Exception: pass
    ng.links.new(ell.outputs['Mask'], blur.inputs['Image'])
    inv = ng.nodes.new('CompositorNodeInvert')
    ng.links.new(blur.outputs['Image'], inv.inputs['Color'])
    vig = ng.nodes.new('ShaderNodeMixRGB'); vig.blend_type = 'MULTIPLY'
    vig.inputs[0].default_value = 0.40
    ng.links.new(glare.outputs['Image'], vig.inputs[1])
    ng.links.new(inv.outputs['Color'], vig.inputs[2])
    out = ng.nodes.new('NodeGroupOutput')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    ng.links.new(vig.outputs['Color'], out.inputs[0])

# ---------------- build ----------------
world()
cafe_floor(); classroom_floor(); library_floor()
building(); gate()
if INTERIOR:
    box('plaza', (0, -10.7, 0.09), (104, 9.6, 0.18), M['plaza'])
    box('road', (0, -22.2, 0.02), (240, 13.6, 0.06), M['asphalt'])
    plane('ground', (0, 34, -0.06), (460, 340), M['grass'])
else:
    street()
import os as _os
if not _os.environ.get('SPIRAL_NOVOL'): atmosphere()
compositor()

el = math.radians(PRE['sunel']); az = math.radians(PRE['sunaz'])
sun_loc = (math.sin(az)*90, -math.cos(az)*90, 90*math.tan(el)+6)
_sun = light('sun', 'SUN', sun_loc, PRE['sun'], PRE['sunc'])
_sun.rotation_euler = (Vector((0, 0, 4)) - Vector(sun_loc)).to_track_quat('-Z', 'Y').to_euler()
light('sky_fill', 'AREA', (30, -52, 30), 430*(0.4+PRE['sky']), (0.55, 0.68, 0.95),
      rot=(math.radians(62), 0, math.radians(30)), size=55, size_y=30)
light('rim', 'AREA', (-40, 30, 34), 320*(0.35+PRE['sky']), (1.0, 0.72, 0.48),
      rot=(math.radians(70), 0, math.radians(-138)), size=46, size_y=26)

CAMS = {
 'close':     ((21.5, -35.5, 8.8), (-2.4, 0, 6.6), 31, 5.6),
 'wide':      ((44, -60, 31), (-2, 3, 3.4), 29, 8.0),
 'gate':      ((-25.5, -22, 3.6), (-14.8, -4.5, 4.8), 30, 4.0),
 'portrait':  ((18.5, -37.5, 10.5), (-3.8, 0, 6.2), 27, 5.6),
 'street':    ((-31, -28, 2.7), (2, -2, 7.6), 27, 4.5),
 'library':   ((-9.8, -5.0, 9.1), (2.0, 2.8, 8.0), 24, 4.0),
 'reception': ((-4.6, -5.3, 9.0), (-9.4, 1.5, 8.1), 26, 4.0),
 'classroom': ((3.8, -5.3, 5.45), (-8.5, 1.8, 4.6), 24, 4.0),
 'computer':  ((4.9, -5.2, 5.45), (8.6, 3.2, 4.55), 26, 4.0),
 'cafe':      ((-9.8, -5.3, 1.85), (5.5, 2.8, 1.15), 24, 4.0),
}
loc, look, lens, fstop = CAMS[CAM]
cam(loc, look, lens, fstop)

scene.render.filepath = OUT + f'hero_{TIME}_{CAM}.png'
n_obj = len(bpy.data.objects)
print(f'FULL-BLENDER BUILD: {n_obj} objects, Cycles {SAMPLES} samples adaptive OIDN, '
      f'bounces 12/6/8/8, volumetrics fog={PRE["fog"]}, AgX, {RES[0]}x{RES[1]}')
bpy.ops.render.render(write_still=True)
print('RENDERED', TIME, CAM)
