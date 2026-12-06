"""
Build the complete True-3D AR Wedding Stage using the user's Tripo AI 3D sculpture:
1. Optimizes the 4.73M-poly Tripo GLB cleanly (~125k tris + 2048x2048 RGB & 1024x1024 Normal)
   and orients its front toward -Y (Blender) -> +Z (glTF camera).
2. Exports standalone couple GLB: output/vandan_riddhi_tripo_solo.glb
3. Builds the full animated 3D Wedding Stage around the Tripo 3D couple:
   - Oval Pedestal Base + Champagne-Gold Rim
   - 100% Pure Emerald Green Grass Lawn with blush petals (ground_pure_grass.png)
   - Frosted Glass Floral Arch Card Backdrop (card_stage_backdrop.jpg)
   - 3D Champagne-Gold Plaque (stage_gold_plaque.png: Vandan & Riddhi | 29.1.2027 | rivawedding.online)
   - 30 drifting blush rose petals + 20 orbiting gold fairy sparkles (96-frame smooth loop)
4. Exports WebAR GLB: output/vandan_riddhi_stage_particles.glb (+ v2 & 3D_AR copies)
5. Renders front, 3/4 angle, and back previews for visual inspection.
"""
import bpy
import bmesh
import math
import mathutils
import os
import random
import shutil

random.seed(42)

TRIPO_GLB = r'c:\Users\vanda\Downloads\tripo_texture_aec5932a-ef59-4604-811e-ab340575d085_meshopt.glb'
BASE_DIR  = r'D:\Website\card'
OUT_DIR   = os.path.join(BASE_DIR, 'output')
TEX_DIR   = os.path.join(OUT_DIR, 'textures')

print('=== 1. LOADING & OPTIMIZING TRIPO 3D COUPLE MODEL ===')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=TRIPO_GLB)

tripo_obj = None
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        tripo_obj = obj
        break

if tripo_obj is None:
    raise RuntimeError('No mesh found in Tripo GLB!')

tripo_obj.name = 'Tripo_Couple_3D'
print(f'Imported Tripo mesh: verts={len(tripo_obj.data.vertices)}, faces={len(tripo_obj.data.polygons)}')

# Downscale 4096x4096 images inside Blender to crisp mobile-friendly WebAR sizes
for img in bpy.data.images:
    w, h = img.size[0], img.size[1]
    if 'rgb' in img.name.lower() or 'base' in img.name.lower():
        if w > 2048:
            img.scale(2048, 2048)
            print(f'Scaled RGB texture {img.name}: {w}x{h} -> 2048x2048')
    elif 'normal' in img.name.lower():
        if w > 1024:
            img.scale(1024, 1024)
            print(f'Scaled Normal texture {img.name}: {w}x{h} -> 1024x1024')
    try:
        img.pack()
    except Exception:
        pass

# Slightly adjust Tripo material roughness/specular so skin & clothing look warm in WebAR
for mat in tripo_obj.data.materials:
    if mat and mat.use_nodes:
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            if 'Roughness' in bsdf.inputs:
                bsdf.inputs['Roughness'].default_value = 0.65
            if 'Metallic' in bsdf.inputs:
                bsdf.inputs['Metallic'].default_value = 0.0

# Decimate mesh cleanly (~125,000 tris from 4.73M -> ~2.6%) preserving UV boundaries
bpy.ops.object.select_all(action='DESELECT')
tripo_obj.select_set(True)
bpy.context.view_layer.objects.active = tripo_obj

orig_faces = len(tripo_obj.data.polygons)
target_ratio = 125000.0 / max(1, orig_faces)
print(f'Applying Decimate Collapse ratio={target_ratio:.5f} (target ~125k faces)...')
dec = tripo_obj.modifiers.new(name='Decimate_WebAR', type='DECIMATE')
dec.decimate_type = 'COLLAPSE'
dec.ratio = target_ratio
dec.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=dec.name)
print(f'Decimated mesh: verts={len(tripo_obj.data.vertices)}, faces={len(tripo_obj.data.polygons)}')

# Orient front (+X in raw Tripo export) -> -Y (front camera in glTF +Z)
# Rotate -90 deg around Z: (+X, 0, 0) -> (0, -Y, 0)
tripo_obj.rotation_euler = (0.0, 0.0, -math.pi / 2.0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# Recalculate world bounding box after rotation
bb_rot = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
xs = [v.x for v in bb_rot]; ys = [v.y for v in bb_rot]; zs = [v.z for v in bb_rot]
print(f'Oriented Tripo BBox: X[{min(xs):.3f},{max(xs):.3f}] Y[{min(ys):.3f},{max(ys):.3f}] Z[{min(zs):.3f},{max(zs):.3f}]')

# Export standalone Tripo Solo GLB (centered nicely around origin)
solo_glb = os.path.join(OUT_DIR, 'vandan_riddhi_tripo_solo.glb')
bpy.ops.export_scene.gltf(
    filepath=solo_glb,
    use_selection=True,
    export_format='GLB',
    export_apply=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_jpeg_quality=90,
    export_draco_mesh_compression_enable=False,
)
print(f'Exported Standalone Tripo GLB -> {solo_glb} ({os.path.getsize(solo_glb):,} bytes)')

# === 2. ASSEMBLE FULL 3D WEDDING STAGE AROUND TRIPO SCULPTURE ===
print('=== 2. BUILDING WEDDING STAGE ENVIRONMENT ===')

# Scale Tripo Couple slightly (1.06x) and rest bottom cleanly at pedestal lawn height
COUPLE_SCALE = 1.06
tripo_obj.scale = (COUPLE_SCALE, COUPLE_SCALE, COUPLE_SCALE)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

bb_s = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
min_z_couple = min(v.z for v in bb_s)
max_z_couple = max(v.z for v in bb_s)
min_y_couple = min(v.y for v in bb_s)
max_y_couple = max(v.y for v in bb_s)
couple_h = max_z_couple - min_z_couple

# Stage coordinate layout (centered vertically at z=0 later, first build floor at z=0)
pedestal_rx = 0.72  # 1.44m wide oval
pedestal_ry = 0.56  # 1.12m deep oval (generous room for 3D depth)
pedestal_h  = 0.036

# Place Tripo couple: bottom sits 1cm inside lawn (z = pedestal_h - 0.01) so bottom blends naturally
cx_off = -0.5 * (min(v.x for v in bb_s) + max(v.x for v in bb_s))
cy_off = -0.05 - 0.5 * (min_y_couple + max_y_couple)
cz_off = (pedestal_h - 0.008) - min_z_couple
tripo_obj.location = (cx_off, cy_off, cz_off)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

bb_final = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
couple_front_y = min(v.y for v in bb_final)
couple_back_y  = max(v.y for v in bb_final)
couple_top_z   = max(v.z for v in bb_final)
print(f'Placed Couple: Y[{couple_front_y:.3f},{couple_back_y:.3f}] Z[{pedestal_h-0.008:.3f},{couple_top_z:.3f}]')

# --- Materials (one standalone mesh per textured surface -> zero glTF sampler conflicts!) ---
def make_tex_mat(mat_name, img_path, img_name, alpha_blend=False, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    img = bpy.data.images.load(img_path)
    img.name = img_name
    img.pack()
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = img
    mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if alpha_blend:
        mat.node_tree.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        mat.blend_method = 'BLEND'
    else:
        mat.blend_method = 'OPAQUE'
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return mat

gold_mat = bpy.data.materials.new(name='Mat_ChampagneGold')
gold_mat.use_nodes = True
bsdf_g = gold_mat.node_tree.nodes.get('Principled BSDF')
bsdf_g.inputs['Base Color'].default_value = (0.88, 0.76, 0.50, 1.0)
bsdf_g.inputs['Metallic'].default_value = 0.92
bsdf_g.inputs['Roughness'].default_value = 0.22

grass_mat  = make_tex_mat('Mat_PureGrassLawn',  os.path.join(TEX_DIR, 'ground_pure_grass.png'),  'Texture_PureGrass_Lawn', alpha_blend=True, roughness=0.88)
card_mat   = make_tex_mat('Mat_CardBackdrop',   os.path.join(TEX_DIR, 'card_stage_backdrop.jpg'), 'Texture_Card_CleanArch', alpha_blend=False, roughness=0.42)
plaque_mat = make_tex_mat('Mat_GoldPlaque',     os.path.join(TEX_DIR, 'stage_gold_plaque.png'),  'Texture_Plaque_Text', alpha_blend=True, metallic=0.72, roughness=0.28)

petal_mat = bpy.data.materials.new(name='Mat_BlushPetal')
petal_mat.use_nodes = True
bsdf_p = petal_mat.node_tree.nodes.get('Principled BSDF')
bsdf_p.inputs['Base Color'].default_value = (0.95, 0.65, 0.68, 1.0)
bsdf_p.inputs['Roughness'].default_value = 0.45
bsdf_p.inputs['Alpha'].default_value = 0.92
petal_mat.blend_method = 'BLEND'

sparkle_mat = bpy.data.materials.new(name='Mat_GoldSparkle')
sparkle_mat.use_nodes = True
bsdf_s = sparkle_mat.node_tree.nodes.get('Principled BSDF')
bsdf_s.inputs['Base Color'].default_value = (1.0, 0.88, 0.40, 1.0)
bsdf_s.inputs['Emission Color'].default_value = (1.0, 0.85, 0.32, 1.0)
bsdf_s.inputs['Emission Strength'].default_value = 3.5
bsdf_s.inputs['Roughness'].default_value = 0.2

# --- Geometry 1A: Metallic Gold Pedestal Base (Separate object -> NO texture conflict) ---
segs = 48
bm_ped = bmesh.new()
vt = []; vb = []
for i in range(segs):
    a = 2 * math.pi * i / segs
    x = pedestal_rx * math.cos(a)
    y = pedestal_ry * math.sin(a)
    vt.append(bm_ped.verts.new((x, y, pedestal_h - 0.002)))
    vb.append(bm_ped.verts.new((x, y, 0.0)))
bm_ped.faces.new(vt)
bm_ped.faces.new(list(reversed(vb)))
for i in range(segs):
    ni = (i + 1) % segs
    bm_ped.faces.new([vb[i], vb[ni], vt[ni], vt[i]])
mesh_ped = bpy.data.meshes.new('Pedestal_Base_Mesh')
bm_ped.to_mesh(mesh_ped); bm_ped.free()
obj_ped = bpy.data.objects.new('Pedestal_Gold_Base', mesh_ped)
bpy.context.collection.objects.link(obj_ped)
obj_ped.data.materials.append(gold_mat)

# --- Geometry 1B: Standalone Top Pure Grass Lawn Plane ---
bm_lawn = bmesh.new()
vl = []
for i in range(segs):
    a = 2 * math.pi * i / segs
    vl.append(bm_lawn.verts.new((pedestal_rx * math.cos(a), pedestal_ry * math.sin(a), pedestal_h)))
f_lawn = bm_lawn.faces.new(vl)
uv_l = bm_lawn.loops.layers.uv.new()
for loop in f_lawn.loops:
    v = loop.vert
    loop[uv_l].uv = ((v.co.x / (pedestal_rx * 2)) + 0.5, (v.co.y / (pedestal_ry * 2)) + 0.5)
mesh_lawn = bpy.data.meshes.new('Lawn_Mesh')
bm_lawn.to_mesh(mesh_lawn); bm_lawn.free()
obj_lawn = bpy.data.objects.new('Ground_Lawn', mesh_lawn)
bpy.context.collection.objects.link(obj_lawn)
obj_lawn.data.materials.append(grass_mat)

# Champagne Gold Outer Torus Rim
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.55,
    minor_radius=0.018,
    major_segments=48,
    minor_segments=12,
    location=(0, 0, pedestal_h)
)
gold_rim = bpy.context.active_object
gold_rim.name = 'Gold_Pedestal_Rim'
gold_rim.scale = (pedestal_rx / 0.55, pedestal_ry / 0.55, 1.0)
gold_rim.data.materials.append(gold_mat)

# --- Geometry 2: Frosted Glass Floral Card Backdrop (Facing -Y = +Z in glTF, UNMIRRORED!) ---
arch_w = 1.12
arch_h = 1.58
arch_y = max(0.30, couple_back_y + 0.03)  # Guaranteed behind Tripo couple back!
arch_z0 = pedestal_h + 0.01

bm_a = bmesh.new()
# Winding BL (-X, Z0) -> BR (+X, Z0) -> TR (+X, Z1) -> TL (-X, Z1) => normal points -Y!
va_bl = bm_a.verts.new((-arch_w / 2, arch_y, arch_z0))
va_br = bm_a.verts.new(( arch_w / 2, arch_y, arch_z0))
va_tr = bm_a.verts.new(( arch_w / 2, arch_y, arch_z0 + arch_h))
va_tl = bm_a.verts.new((-arch_w / 2, arch_y, arch_z0 + arch_h))
fa = bm_a.faces.new([va_bl, va_br, va_tr, va_tl])
uv_a = bm_a.loops.layers.uv.new()
fa.loops[0][uv_a].uv = (0.0, 0.0)
fa.loops[1][uv_a].uv = (1.0, 0.0)
fa.loops[2][uv_a].uv = (1.0, 1.0)
fa.loops[3][uv_a].uv = (0.0, 1.0)
mesh_a = bpy.data.meshes.new('Card_Backdrop_Mesh')
bm_a.to_mesh(mesh_a); bm_a.free()
obj_arch = bpy.data.objects.new('Card_Backdrop', mesh_a)
bpy.context.collection.objects.link(obj_arch)
obj_arch.data.materials.append(card_mat)

bpy.ops.mesh.primitive_cube_add(
    size=1.0,
    location=(0, arch_y + 0.008, arch_z0 + arch_h / 2)
)
arch_back = bpy.context.active_object
arch_back.name = 'Arch_Gold_Backing'
arch_back.scale = (arch_w + 0.03, 0.012, arch_h + 0.03)
arch_back.data.materials.append(gold_mat)

# --- Geometry 3: Inclined 3D Gold Plaque (Front edge, Facing -Y = +Z glTF, UNMIRRORED!) ---
plaque_w = 0.50
plaque_h = 0.16
plaque_y = min(-0.44, couple_front_y - 0.05)  # In front of Tripo couple
plaque_z = pedestal_h + 0.018
plaque_tilt = math.radians(24)

bm_p = bmesh.new()
# Bottom edge at plaque_y, top edge tilted backward (+Y) and up (+Z) -> faces -Y/+Z cleanly
vp_bl = bm_p.verts.new((-plaque_w / 2, plaque_y, plaque_z))
vp_br = bm_p.verts.new(( plaque_w / 2, plaque_y, plaque_z))
vp_tr = bm_p.verts.new(( plaque_w / 2, plaque_y + plaque_h * math.sin(plaque_tilt), plaque_z + plaque_h * math.cos(plaque_tilt)))
vp_tl = bm_p.verts.new((-plaque_w / 2, plaque_y + plaque_h * math.sin(plaque_tilt), plaque_z + plaque_h * math.cos(plaque_tilt)))
fp = bm_p.faces.new([vp_bl, vp_br, vp_tr, vp_tl])
uv_p = bm_p.loops.layers.uv.new()
fp.loops[0][uv_p].uv = (0.0, 0.0)
fp.loops[1][uv_p].uv = (1.0, 0.0)
fp.loops[2][uv_p].uv = (1.0, 1.0)
fp.loops[3][uv_p].uv = (0.0, 1.0)
mesh_p = bpy.data.meshes.new('Gold_Plaque_Mesh')
bm_p.to_mesh(mesh_p); bm_p.free()
obj_plaque = bpy.data.objects.new('Front_Gold_Plaque', mesh_p)
bpy.context.collection.objects.link(obj_plaque)
obj_plaque.data.materials.append(plaque_mat)

# --- Center Stage Origin Vertically ---
z_shift = -(pedestal_h + couple_h * 0.50)
static_objs = [tripo_obj, obj_ped, obj_lawn, gold_rim, obj_arch, arch_back, obj_plaque]
for o in static_objs:
    o.location.z += z_shift
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

stage_floor_z = pedestal_h + z_shift

# --- Geometry 4: 30 Falling Blush Rose Petals + 20 Gold Fairy Sparkles (96-frame loop) ---
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end   = 96

# Create shared petal & sparkle meshes for tiny overhead
bm_pt = bmesh.new()
bmesh.ops.create_grid(bm_pt, x_segments=1, y_segments=1, size=0.028)
petal_mesh = bpy.data.meshes.new('Petal_Shared_Mesh')
bm_pt.to_mesh(petal_mesh); bm_pt.free()
petal_mesh.materials.append(petal_mat)

bm_sp = bmesh.new()
bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.016)
sparkle_mesh = bpy.data.meshes.new('Sparkle_Shared_Mesh')
bm_sp.to_mesh(sparkle_mesh); bm_sp.free()
sparkle_mesh.materials.append(sparkle_mat)

for i in range(30):
    p = bpy.data.objects.new(f'Petal_{i:02d}', petal_mesh)
    scene.collection.objects.link(p)
    p.scale = (random.uniform(0.9, 1.5), random.uniform(0.6, 1.0), 1.0)
    rx = random.uniform(-0.62, 0.62)
    ry = random.uniform(-0.42, 0.25)
    rz = stage_floor_z + random.uniform(1.05, 1.65)
    fall_z = random.uniform(0.95, 1.45)
    dx = random.uniform(-0.14, 0.14)
    dy = random.uniform(-0.10, 0.10)
    r0 = (random.uniform(0, 6.28), random.uniform(0, 6.28), random.uniform(0, 6.28))
    phase = random.randint(0, 95)
    for f in range(1, 97, 8):
        t = ((f - 1 + phase) % 96) / 96.0
        p.location = (rx + dx * math.sin(t * math.pi * 2), ry + dy * math.cos(t * math.pi * 2), rz - fall_z * t)
        p.rotation_euler = (r0[0] + t * 4.0, r0[1] + t * 2.5, r0[2] + t * 3.0)
        p.keyframe_insert(data_path='location', frame=f)
        p.keyframe_insert(data_path='rotation_euler', frame=f)

for i in range(20):
    s = bpy.data.objects.new(f'Sparkle_{i:02d}', sparkle_mesh)
    scene.collection.objects.link(s)
    rad = random.uniform(0.36, 0.68)
    ang0 = random.uniform(0, 6.28)
    z0 = stage_floor_z + random.uniform(0.25, 1.35)
    z_osc = random.uniform(0.06, 0.16)
    spd = random.choice([-1, 1])
    phase = random.randint(0, 95)
    for f in range(1, 97, 8):
        t = ((f - 1 + phase) % 96) / 96.0
        ang = ang0 + spd * t * 2 * math.pi
        s.location = (rad * math.cos(ang), rad * 0.65 * math.sin(ang), z0 + z_osc * math.sin(t * math.pi * 4))
        s.keyframe_insert(data_path='location', frame=f)

# Deselect all before export
bpy.ops.object.select_all(action='DESELECT')

# === 3. EXPORT FULL STAGE GLB ===
STAGE_GLB = os.path.join(OUT_DIR, 'vandan_riddhi_stage_particles.glb')
bpy.ops.export_scene.gltf(
    filepath=STAGE_GLB,
    export_format='GLB',
    export_animations=True,
    export_apply=False,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_jpeg_quality=90,
    export_draco_mesh_compression_enable=False,
)
glb_bytes = os.path.getsize(STAGE_GLB)
print(f'SUCCESS EXPORTED STAGE GLB -> {STAGE_GLB} ({glb_bytes:,} bytes = {glb_bytes/1048576:.2f} MB)')

for alias in ('vandan_riddhi_stage_v2.glb', 'vandan_riddhi_stage_3D_AR.glb'):
    shutil.copy2(STAGE_GLB, os.path.join(OUT_DIR, alias))
    print(f'Copied -> output/{alias}')

# Save .blend for future edits
blend_out = os.path.join(OUT_DIR, 'vandan_riddhi_stage_tripo.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

# === 4. RENDER PREVIEW IMAGES FOR VERIFICATION ===
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = 'JPEG'
scene.frame_set(12)

world = bpy.data.worlds.new('StageWorld')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.12, 0.11, 0.10, 1.0)
bg.inputs['Strength'].default_value = 0.8

for lname, loc, energy in [
    ('Key',  (1.2, -2.5, 1.6), 3.0),
    ('Fill', (-1.5, -2.0, 1.0), 1.8),
    ('Back', (0.0,  2.2, 1.4), 1.5),
]:
    ld = bpy.data.lights.new(lname, type='POINT')
    ld.energy = energy * 80
    lo = bpy.data.objects.new(lname, ld)
    scene.collection.objects.link(lo)
    lo.location = loc

cam_d = bpy.data.cameras.new('PreviewCam')
cam_d.lens = 45
cam_o = bpy.data.objects.new('PreviewCam', cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

previews = [
    ('_stage_tripo_front.jpg', (0.0, -2.6, 0.18),  (math.radians(86), 0, 0)),
    ('_stage_tripo_angle.jpg', (1.4, -2.2, 0.35),  (math.radians(80), 0, math.radians(32))),
    ('_stage_tripo_back.jpg',  (0.0,  2.5, 0.25),  (math.radians(84), 0, math.radians(180))),
]
for fname, loc, rot in previews:
    cam_o.location = loc
    cam_o.rotation_euler = rot
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered preview -> {fname}')
