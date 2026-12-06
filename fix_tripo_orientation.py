"""
Fast refinement using saved vandan_riddhi_stage_tripo.blend:
1. Update stage_gold_plaque.png with deeper espresso-bronze text for razor clarity.
2. Fix Tripo_Couple_3D orientation (set rotation_mode='XYZ', rotate -90 deg Z -> faces -Y front!).
3. Re-center Couple on lawn & export standalone vandan_riddhi_tripo_solo.glb.
4. Move Card_Backdrop back to Y=+0.34 for extra 3D depth.
5. Replace square Petal_Shared_Mesh with sculpted teardrop curved rose petals.
6. Export final stage GLBs and render front & 3/4 angle previews.
"""
import bpy, bmesh, math, mathutils, os, shutil

BASE_DIR = r'D:\Website\card'
OUT_DIR  = os.path.join(BASE_DIR, 'output')
TEX_DIR  = os.path.join(OUT_DIR, 'textures')
plaque_path = os.path.join(TEX_DIR, 'stage_gold_plaque.png')

# 2. Open .blend and fix orientation + petals
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, 'vandan_riddhi_stage_tripo.blend'))

# Reload plaque image
for img in bpy.data.images:
    if 'Plaque' in img.name or 'stage_gold_plaque' in (img.filepath or ''):
        img.filepath = plaque_path
        img.reload()
        img.pack()

tripo_obj = bpy.data.objects['Tripo_Couple_3D']
bpy.ops.object.select_all(action='DESELECT')
tripo_obj.select_set(True)
bpy.context.view_layer.objects.active = tripo_obj

# CRITICAL FIX: switch from QUATERNION to XYZ so rotation_euler works, then rotate -90 deg around Z!
# Compute current center so we rotate around couple's own center
bb_cur = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
cx_cur = 0.5 * (min(v.x for v in bb_cur) + max(v.x for v in bb_cur))
cy_cur = 0.5 * (min(v.y for v in bb_cur) + max(v.y for v in bb_cur))
cz_min = min(v.z for v in bb_cur)

tripo_obj.rotation_mode = 'XYZ'
tripo_obj.rotation_euler = (0.0, 0.0, -math.pi / 2.0)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

# Re-center horizontally at (0, -0.05) and keep bottom resting right at lawn height
lawn_obj = bpy.data.objects['Ground_Lawn']
bb_lawn = [lawn_obj.matrix_world @ mathutils.Vector(c) for c in lawn_obj.bound_box]
lawn_z = bb_lawn[0].z

bb_new = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
min_x = min(v.x for v in bb_new); max_x = max(v.x for v in bb_new)
min_y = min(v.y for v in bb_new); max_y = max(v.y for v in bb_new)
min_z = min(v.z for v in bb_new); max_z = max(v.z for v in bb_new)

tripo_obj.location.x += -0.5 * (min_x + max_x)
tripo_obj.location.y += (-0.05) - 0.5 * (min_y + max_y)
tripo_obj.location.z += (lawn_z - 0.008) - min_z
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

bb_check = [tripo_obj.matrix_world @ mathutils.Vector(c) for c in tripo_obj.bound_box]
print('Fixed Couple BBox:',
      f'X[{min(v.x for v in bb_check):.3f},{max(v.x for v in bb_check):.3f}]',
      f'Y[{min(v.y for v in bb_check):.3f},{max(v.y for v in bb_check):.3f}]',
      f'Z[{min(v.z for v in bb_check):.3f},{max(v.z for v in bb_check):.3f}]')

# Export standalone oriented solo Tripo GLB (centered temporarily at origin for solo spin!)
solo_copy = tripo_obj.copy()
solo_copy.data = tripo_obj.data
bpy.context.collection.objects.link(solo_copy)
bb_solo = [solo_copy.matrix_world @ mathutils.Vector(c) for c in solo_copy.bound_box]
solo_copy.location = (0, 0, -0.5 * (min(v.z for v in bb_solo) + max(v.z for v in bb_solo)))
bpy.ops.object.select_all(action='DESELECT')
solo_copy.select_set(True)
bpy.context.view_layer.objects.active = solo_copy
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
bpy.data.objects.remove(solo_copy, do_unlink=True)
print(f'Re-exported oriented solo GLB -> {solo_glb} ({os.path.getsize(solo_glb):,} bytes)')

# Push Card_Backdrop & Arch_Gold_Backing slightly further back (+0.05) for extra breathing room
for name in ('Card_Backdrop', 'Arch_Gold_Backing'):
    o = bpy.data.objects.get(name)
    if o:
        o.location.y += 0.04

# Replace square Petal_Shared_Mesh with a soft teardrop/oval curved rose petal
petal_mesh = bpy.data.meshes.get('Petal_Shared_Mesh')
if petal_mesh:
    bm = bmesh.new()
    # 10-point rose petal outline (teardrop/heart-ish rounded tip) + subtle center ridge bend
    n_pts = 12
    ring = []
    for i in range(n_pts):
        ang = 2 * math.pi * i / n_pts
        # Tear-drop / oval petal scaling: wider near upper tip, tapered at base
        rx = 0.024 * math.sin(ang) * (1.0 + 0.25 * math.cos(ang))
        ry = 0.032 * math.cos(ang)
        rz = 0.005 * (math.sin(ang) ** 2) - 0.004 * (math.cos(ang) ** 2)
        ring.append(bm.verts.new((rx, ry, rz)))
    center_v = bm.verts.new((0, 0, 0.003))
    for i in range(n_pts):
        ni = (i + 1) % n_pts
        bm.faces.new([center_v, ring[i], ring[ni]])
    bm.to_mesh(petal_mesh)
    bm.free()

# Enhance petal material to warm blush pink
petal_mat = bpy.data.materials.get('Mat_BlushPetal')
if petal_mat and petal_mat.use_nodes:
    bsdf = petal_mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (0.96, 0.56, 0.64, 1.0)
        bsdf.inputs['Alpha'].default_value = 0.95

# Export full stage GLB
bpy.ops.object.select_all(action='DESELECT')
stage_glb = os.path.join(OUT_DIR, 'vandan_riddhi_stage_particles.glb')
bpy.ops.export_scene.gltf(
    filepath=stage_glb,
    export_format='GLB',
    export_animations=True,
    export_apply=False,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_jpeg_quality=90,
    export_draco_mesh_compression_enable=False,
)
print(f'Exported FINAL STAGE GLB -> {stage_glb} ({os.path.getsize(stage_glb):,} bytes)')
for alias in ('vandan_riddhi_stage_v2.glb', 'vandan_riddhi_stage_3D_AR.glb'):
    shutil.copy2(stage_glb, os.path.join(OUT_DIR, alias))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, 'vandan_riddhi_stage_tripo.blend'))

# Render front & 3/4 angle previews cleanly
scene = bpy.context.scene
scene.frame_set(12)
cam_o = bpy.data.objects['PreviewCam']
for fname, loc, rot in [
    ('_stage_tripo_front.jpg', (0.0, -2.55, 0.16), (math.radians(86), 0, 0)),
    ('_stage_tripo_angle.jpg', (1.35, -2.15, 0.30), (math.radians(81), 0, math.radians(32))),
]:
    cam_o.location = loc
    cam_o.rotation_euler = rot
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    bpy.ops.render.render(write_still=True)
    print('Rendered:', fname)
