"""Generate stylized 3D assets for 裂隙守城."""
import math
import os
import bpy
import bmesh
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models")
os.makedirs(OUT, exist_ok=True)
PAINT_CACHE = {}
MAT_CACHE = {}


def reset():
    PAINT_CACHE.clear()
    MAT_CACHE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _hash2(x, y):
    n = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return n - math.floor(n)


def paint_kind(name, metallic, roughness):
    key = name.lower()
    if any(k in key for k in ("wood", "bark", "haft", "leather", "darkwood")):
        return "wood"
    if any(k in key for k in ("stone", "rock", "bone", "path", "tile")):
        return "stone"
    if any(k in key for k in ("leaf", "grass", "bush", "moss", "needle")):
        return "leaf"
    if any(k in key for k in ("skin", "face")):
        return "skin"
    if metallic > 0.4 or any(k in key for k in ("gold", "iron", "metal", "blade", "armor")):
        return "metal"
    if any(k in key for k in ("cloth", "robe", "cape", "yellow", "red", "lacquer")):
        return "cloth"
    if roughness >= 0.4:
        return "cloth"
    return "plain"


def make_painted_image(name, color, kind, size=512):
    key = (kind, tuple(round(c, 4) for c in color), size)
    cached = PAINT_CACHE.get(key)
    if cached is not None:
        return cached
    img = bpy.data.images.new(name, width=size, height=size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    pixels = [0.0] * (size * size * 4)
    for y in range(size):
        for x in range(size):
            n = _hash2(x * 0.17, y * 0.23)
            n2 = _hash2(x * 0.05 + 3.1, y * 0.07)
            n3 = _hash2(x * 0.41 + 8.2, y * 0.37)
            shade = 1.0
            tint = [0.0, 0.0, 0.0]
            if kind == "wood":
                plank = y // 7
                shade = 0.62 + 0.42 * math.sin(x * 0.62 + plank * 2.1 + n * 2.6) + (n2 - 0.5) * 0.26
                shade += 0.12 * math.sin(x * 1.6 + y * 0.11)
                if y % 7 < 2:
                    shade *= 0.44
                if n3 > 0.82:
                    shade *= 0.56
                if x % 36 < 2:
                    shade *= 0.64
                if (x + plank * 5) % 17 < 1:
                    shade *= 0.78
            elif kind == "stone":
                cell_x, cell_y = 10, 8
                shade = 0.58 + n * 0.38 + ((x // cell_x) + (y // cell_y)) % 2 * 0.18
                if x % cell_x < 2 or y % cell_y < 2:
                    shade *= 0.36
                if n3 > 0.76:
                    shade *= 0.68
                if (x + y * 2) % 6 < 1:
                    shade *= 0.8
                if n2 > 0.84:
                    tint = [0.05, 0.035, -0.025]
                if 3 <= (x % cell_x) <= 5 and 2 <= (y % cell_y) <= 4:
                    shade = min(1.28, shade + 0.12)
            elif kind == "leaf":
                shade = 0.52 + n * 0.58
                if n2 > 0.58:
                    shade *= 0.52
                if (x + y * 3) % 7 < 2:
                    shade = min(1.4, shade + 0.28)
                if n3 > 0.84:
                    shade = min(1.42, shade + 0.18)
                if (x * 2 + y) % 11 < 1:
                    shade *= 0.66
                if (x + y * 5) % 19 < 1:
                    tint = [0.03, 0.05, -0.02]
            elif kind == "metal":
                plate_x, plate_y = 14, 11
                px, py = x % plate_x, y % plate_y
                shade = 0.46 + n * 0.22 + ((x // plate_x) + (y // plate_y)) % 2 * 0.26
                shade += 0.16 * math.sin(x * 0.4 + y * 0.13)
                shade += 0.1 * math.sin(x * 1.05 + y * 0.46)
                if py < 2 or px < 2:
                    shade *= 0.26
                if 5 <= px <= 8 and 4 <= py <= 7:
                    shade = min(1.62, shade + 0.54)
                if px > plate_x - 3:
                    shade = min(1.46, shade + 0.22)
                if n3 > 0.88:
                    shade *= 0.74
            elif kind == "cloth":
                shade = 0.5 + 0.42 * math.sin(x * 0.18) * math.sin(y * 0.16) + n * 0.22
                shade += 0.12 * math.sin(x * 0.54 + y * 0.26)
                if y % 9 < 2:
                    shade *= 0.36
                if x % 11 < 2:
                    shade *= 0.5
                if 3 <= (y % 18) <= 6:
                    shade = min(1.44, shade + 0.3)
                if n3 > 0.86:
                    shade *= 0.7
                if (x + y) % 23 < 1:
                    shade = min(1.36, shade + 0.16)
            elif kind == "skin":
                shade = 0.84 + n * 0.18
                tint = [0.08 * (n2 - 0.4), -0.04 * n, -0.05 * n2]
                if y > size * 0.62:
                    shade *= 0.9
            else:
                shade = 0.88 + n * 0.16
            shade = 0.5 + (shade - 0.5) * 1.38
            i = (y * size + x) * 4
            pixels[i] = max(0.0, min(1.0, color[0] * shade + tint[0]))
            pixels[i + 1] = max(0.0, min(1.0, color[1] * shade + tint[1]))
            pixels[i + 2] = max(0.0, min(1.0, color[2] * shade + tint[2]))
            pixels[i + 3] = 1.0
    img.pixels = pixels
    img.pack()
    PAINT_CACHE[key] = img
    return img


def mat(name, color, metallic=0.0, roughness=0.55, emission=None, emit=0.0):
    key = (
        tuple(round(c, 4) for c in color),
        round(min(metallic, 0.32), 3),
        round(max(roughness, 0.28 if metallic > 0.2 else roughness), 3),
        None if emission is None else tuple(round(c, 4) for c in emission),
        round(emit, 3),
        paint_kind(name, metallic, roughness),
    )
    cached = MAT_CACHE.get(key)
    if cached is not None:
        return cached
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    # High metalness turns black in Three.js without an environment map.
    bsdf.inputs["Metallic"].default_value = min(metallic, 0.32)
    bsdf.inputs["Roughness"].default_value = max(roughness, 0.28 if metallic > 0.2 else roughness)
    kind = paint_kind(name, metallic, roughness)
    img = make_painted_image(name + "_paint", color, kind)
    tex = m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    MAT_CACHE[key] = m
    return m


def link(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


def bevel(obj, width=0.02, segments=3):
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def cube(name, loc, scale, material, rot=(0, 0, 0), bev=0.015):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    link(obj, material)
    if bev:
        bevel(obj, bev)
    return obj


def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def cone(name, loc, r1, depth, material, rot=(0, 0, 0), verts=20, r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def sphere(name, loc, radius, material, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=20, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def ico(name, loc, radius, material, scale=(1, 1, 1), sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        location=loc, rotation=rot, major_radius=major, minor_radius=minor,
        major_segments=48, minor_segments=16,
    )
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def crescent(name, loc, material, radius=0.38, thick=0.045, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    outer, inner = [], []
    steps = 10
    for i in range(steps):
        t = i / (steps - 1)
        ang = math.radians(-78 + 156 * t)
        outer.append(bm.verts.new((math.sin(ang) * radius, 0.0, math.cos(ang) * radius)))
        inner.append(bm.verts.new((math.sin(ang) * radius * 0.52, 0.0, math.cos(ang) * radius * 0.62)))
    for i in range(steps - 1):
        bm.faces.new((outer[i], outer[i + 1], inner[i + 1], inner[i]))
    extruded = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    verts = [e for e in extruded["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts, vec=(0.0, thick, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    return link(obj, material)


def roof(name, loc, w, d, material, rise=0.28):
    cube(name, loc, (w, d, 0.04), material, bev=0.006)
    rows = 5
    cols = max(6, int(w * 8))
    for row in range(rows):
        z = loc[2] + 0.03 + row * (rise / rows)
        span = w * (1.0 - row * 0.12)
        for col in range(cols):
            x = loc[0] - span + (col + 0.5) * (span * 2 / cols)
            cube(
                name + "_tile",
                (x, loc[1], z),
                (span / cols * 0.92, d * 0.92, 0.018),
                material,
                rot=(0.08 if row % 2 == 0 else -0.04, 0, 0),
                bev=0.003,
            )
    cube(name + "_ridge", (loc[0], loc[1], loc[2] + rise + 0.02), (w * 0.18, d * 0.86, 0.04), material, bev=0.005)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cube(
            name + "_eave",
            (loc[0] + sx * w * 0.98, loc[1] + sy * d * 0.98, loc[2] + rise * 0.35),
            (0.08, 0.08, 0.04),
            material,
            rot=(sy * 0.55, -sx * 0.55, 0),
            bev=0.005,
        )
        cone(name + "_horn", (loc[0] + sx * w * 1.02, loc[1] + sy * d * 1.02, loc[2] + rise * 0.55), 0.035, 0.16, material, rot=(sy * 0.8, -sx * 0.8, 0), verts=6)


def join_all(name, smooth=True):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.view_layer.update()
    min_z = min((obj.matrix_world @ Vector(c)).z for c in obj.bound_box)
    obj.location.z -= min_z
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if smooth:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_flat()
    return obj


def export(name):
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_yup=True)
    print("exported", path)
    print("recompress with: python3 tools/compress_models.py")


def pivot_at(obj_name, loc):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        return
    bpy.context.scene.cursor.location = loc
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")


def export_rig(name):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    min_z = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
    for o in meshes:
        o.location.z -= min_z
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_smooth()
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    bpy.context.view_layer.update()
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = mw
    export(name)


def face(prefix, z, skin, brow, lip, eye_z=0.055):
    white = mat(prefix + "white", (0.99, 0.98, 0.95), roughness=0.22)
    dark = mat(prefix + "pupil", (0.04, 0.03, 0.03), roughness=0.2)
    cheek = mat(prefix + "cheek", (0.82, 0.36, 0.3), roughness=0.48)
    iris = mat(prefix + "iris", (0.18, 0.28, 0.42), roughness=0.22)
    sphere(prefix + "eye_l", (-0.078, 0.175, z + eye_z), 0.062, white, seg=14)
    sphere(prefix + "eye_r", (0.078, 0.175, z + eye_z), 0.062, white, seg=14)
    sphere(prefix + "iris_l", (-0.078, 0.214, z + eye_z), 0.034, iris, seg=10)
    sphere(prefix + "iris_r", (0.078, 0.214, z + eye_z), 0.034, iris, seg=10)
    sphere(prefix + "pup_l", (-0.078, 0.236, z + eye_z), 0.02, dark, seg=8)
    sphere(prefix + "pup_r", (0.078, 0.236, z + eye_z), 0.02, dark, seg=8)
    cube(prefix + "brow_l", (-0.08, 0.18, z + eye_z + 0.07), (0.078, 0.022, 0.02), brow, rot=(0, 0, 0.22), bev=0.002)
    cube(prefix + "brow_r", (0.08, 0.18, z + eye_z + 0.07), (0.078, 0.022, 0.02), brow, rot=(0, 0, -0.22), bev=0.002)
    sphere(prefix + "nose", (0, 0.21, z - 0.01), 0.046, skin, scale=(0.78, 1.15, 0.95), seg=10)
    cube(prefix + "mouth", (0, 0.188, z - 0.078), (0.078, 0.02, 0.018), lip, bev=0.002)
    sphere(prefix + "cheek_l", (-0.112, 0.145, z - 0.028), 0.038, cheek, scale=(0.85, 0.62, 0.72), seg=8)
    sphere(prefix + "cheek_r", (0.112, 0.145, z - 0.028), 0.038, cheek, scale=(0.85, 0.62, 0.72), seg=8)
    sphere(prefix + "ear_l", (-0.21, 0.0, z), 0.055, skin, scale=(0.45, 0.7, 1.0), seg=8)
    sphere(prefix + "ear_r", (0.21, 0.0, z), 0.055, skin, scale=(0.45, 0.7, 1.0), seg=8)


def person(cloth, accent, skin, metal, bulk=1.0, tall=1.0, face_z=1.22, brow=None, lip=None):
    s, h = bulk, tall
    brow = brow or mat("brow", (0.08, 0.05, 0.04), roughness=0.6)
    lip = lip or mat("lip", (0.45, 0.18, 0.16), roughness=0.45)
    cube("boot_l", (-0.12 * s, 0.03, 0.07 * h), (0.085 * s, 0.15 * s, 0.07), metal, bev=0.01)
    cube("boot_r", (0.12 * s, 0.03, 0.07 * h), (0.085 * s, 0.15 * s, 0.07), metal, bev=0.01)
    cyl("greave_l", (-0.12 * s, 0.01, 0.22 * h), 0.07 * s, 0.22 * h, accent, verts=12)
    cyl("greave_r", (0.12 * s, 0.01, 0.22 * h), 0.07 * s, 0.22 * h, accent, verts=12)
    cyl("leg_l", (-0.12 * s, 0, 0.38 * h), 0.078 * s, 0.28 * h, cloth, verts=12)
    cyl("leg_r", (0.12 * s, 0, 0.38 * h), 0.078 * s, 0.28 * h, cloth, verts=12)
    cube("hip", (0, 0, 0.56 * h), (0.27 * s, 0.17 * s, 0.08), accent, bev=0.012)
    cube("belt", (0, 0.01, 0.64 * h), (0.29 * s, 0.18 * s, 0.035), metal, bev=0.006)
    cube("torso", (0, 0, 0.84 * h), (0.3 * s, 0.18 * s, 0.24 * h), cloth, bev=0.02)
    cube("chest", (0, 0.03, 0.92 * h), (0.32 * s, 0.18 * s, 0.16), accent, bev=0.012)
    cube("plackart", (0, 0.15, 0.9 * h), (0.24 * s, 0.055, 0.16), metal, bev=0.006)
    cube("plackart_trim", (0, 0.18, 0.9 * h), (0.26 * s, 0.022, 0.034), accent, bev=0.003)
    cube("lame_a", (0, 0.16, 0.98 * h), (0.22 * s, 0.04, 0.035), metal, bev=0.004)
    cube("lame_b", (0, 0.155, 0.84 * h), (0.23 * s, 0.04, 0.032), metal, bev=0.004)
    cube("lame_c", (0, 0.15, 0.76 * h), (0.24 * s, 0.038, 0.028), metal, bev=0.003)
    cube("emblem", (0, 0.2, 0.92 * h), (0.07 * s, 0.02, 0.07), accent, bev=0.003)
    cube("gorget", (0, 0.08, 1.04 * h), (0.16 * s, 0.12 * s, 0.04), metal, bev=0.004)
    cube("fauld_l", (-0.14 * s, 0.1, 0.6 * h), (0.1 * s, 0.05, 0.08), metal, bev=0.004)
    cube("fauld_r", (0.14 * s, 0.1, 0.6 * h), (0.1 * s, 0.05, 0.08), metal, bev=0.004)
    cube("tasset_l", (-0.16 * s, 0.09, 0.5 * h), (0.12 * s, 0.055, 0.14), metal, bev=0.006)
    cube("tasset_r", (0.16 * s, 0.09, 0.5 * h), (0.12 * s, 0.055, 0.14), metal, bev=0.006)
    cyl("neck", (0, 0, 1.08 * h), 0.065 * s, 0.08 * h, skin, verts=10)
    sphere("head", (0, 0.02, face_z * h), 0.23 * s, skin, scale=(1.02, 1.08, 1.12))
    face("face", face_z * h, skin, brow, lip)
    cyl("arm_l", (-0.4 * s, 0, 0.82 * h), 0.07 * s, 0.4 * h, cloth, rot=(0, math.radians(18), 0), verts=12)
    cyl("arm_r", (0.4 * s, 0, 0.82 * h), 0.07 * s, 0.4 * h, cloth, rot=(0, math.radians(-18), 0), verts=12)
    sphere("hand_l", (-0.5 * s, 0.03, 0.6 * h), 0.068 * s, skin, seg=10)
    sphere("hand_r", (0.5 * s, 0.03, 0.6 * h), 0.068 * s, skin, seg=10)
    cube("shoulder_l", (-0.42 * s, 0, 1.06 * h), (0.2 * s, 0.22 * s, 0.11), accent, bev=0.01)
    cube("shoulder_r", (0.42 * s, 0, 1.06 * h), (0.2 * s, 0.22 * s, 0.11), accent, bev=0.01)
    sphere("pauldron_l", (-0.52 * s, 0, 1.14 * h), 0.23 * s, metal, scale=(1.7, 1.28, 0.92), seg=12)
    sphere("pauldron_r", (0.52 * s, 0, 1.14 * h), 0.23 * s, metal, scale=(1.7, 1.28, 0.92), seg=12)
    cube("pauldron_trim_l", (-0.52 * s, 0.02, 1.24 * h), (0.18 * s, 0.16 * s, 0.028), accent, bev=0.003)
    cube("pauldron_trim_r", (0.52 * s, 0.02, 1.24 * h), (0.18 * s, 0.16 * s, 0.028), accent, bev=0.003)
    cube("pauldron_ridge_l", (-0.52 * s, 0.08, 1.18 * h), (0.14 * s, 0.04, 0.05), metal, bev=0.003)
    cube("pauldron_ridge_r", (0.52 * s, 0.08, 1.18 * h), (0.14 * s, 0.04, 0.05), metal, bev=0.003)
    cube("bracer_l", (-0.48 * s, 0.02, 0.68 * h), (0.09 * s, 0.09 * s, 0.1), metal, bev=0.006)
    cube("bracer_r", (0.48 * s, 0.02, 0.68 * h), (0.09 * s, 0.09 * s, 0.1), metal, bev=0.006)
    cube("knee_l", (-0.12 * s, 0.06, 0.34 * h), (0.08 * s, 0.07 * s, 0.06), metal, bev=0.005)
    cube("knee_r", (0.12 * s, 0.06, 0.34 * h), (0.08 * s, 0.07 * s, 0.06), metal, bev=0.005)
    cube("greave_plate_l", (-0.12 * s, 0.06, 0.2 * h), (0.07 * s, 0.05, 0.1), metal, bev=0.004)
    cube("greave_plate_r", (0.12 * s, 0.06, 0.2 * h), (0.07 * s, 0.05, 0.1), metal, bev=0.004)
    cube("vambrace_l", (-0.46 * s, 0.04, 0.74 * h), (0.07 * s, 0.07 * s, 0.08), metal, bev=0.004)
    cube("vambrace_r", (0.46 * s, 0.04, 0.74 * h), (0.07 * s, 0.07 * s, 0.08), metal, bev=0.004)
    cube("buckle", (0, 0.16, 0.64 * h), (0.06 * s, 0.03, 0.05), metal, bev=0.003)
    for i, x in enumerate((-0.12, -0.04, 0.04, 0.12)):
        sphere("rivet_c" + str(i), (x * s, 0.2, 0.96 * h), 0.016 * s, metal, seg=10)
        sphere("rivet_p" + str(i), (x * s, 0.2, 0.84 * h), 0.014 * s, metal, seg=10)
    for side, sx in (("l", -1), ("r", 1)):
        for i in range(4):
            sphere(
                "rivet_s" + side + str(i),
                (sx * 0.52 * s, 0.1, 1.14 * h + (i - 1.5) * 0.035),
                0.015 * s,
                accent,
                seg=8,
            )
        cube("strap_" + side, (sx * 0.22 * s, 0.14, 0.78 * h), (0.035 * s, 0.025, 0.16), accent, bev=0.003)
        sphere("finger_" + side, (sx * 0.52 * s, 0.07, 0.58 * h), 0.028 * s, skin, seg=8)
    pivot_at("leg_l", (-0.12 * s, 0, 0.52 * h))
    pivot_at("leg_r", (0.12 * s, 0, 0.52 * h))
    pivot_at("greave_l", (-0.12 * s, 0.01, 0.52 * h))
    pivot_at("greave_r", (0.12 * s, 0.01, 0.52 * h))
    pivot_at("boot_l", (-0.12 * s, 0.03, 0.52 * h))
    pivot_at("boot_r", (0.12 * s, 0.03, 0.52 * h))
    pivot_at("arm_l", (-0.34 * s, 0, 1.02 * h))
    pivot_at("arm_r", (0.34 * s, 0, 1.02 * h))
    pivot_at("hand_l", (-0.34 * s, 0, 1.02 * h))
    pivot_at("hand_r", (0.34 * s, 0, 1.02 * h))


def build_repeater():
    reset()
    stone = mat("stone", (0.48, 0.42, 0.33), roughness=0.82)
    wood = mat("wood", (0.42, 0.23, 0.09), roughness=0.58)
    dark = mat("darkwood", (0.16, 0.09, 0.04), roughness=0.52)
    red = mat("lacquer", (0.78, 0.1, 0.08), roughness=0.34)
    gold = mat("gold", (0.92, 0.7, 0.18), metallic=0.7, roughness=0.28)
    tile = mat("tile", (0.62, 0.14, 0.1), roughness=0.42)
    iron = mat("iron", (0.46, 0.46, 0.48), metallic=0.28, roughness=0.36)
    cube("plinth", (0, 0, 0.08), (0.96, 0.96, 0.08), stone, bev=0.018)
    cube("base", (0, 0, 0.24), (0.76, 0.76, 0.1), stone, bev=0.014)
    cube("step", (0, 0.46, 0.1), (0.32, 0.18, 0.08), stone, bev=0.01)
    for x, y in ((-0.46, -0.46), (0.46, -0.46), (-0.46, 0.46), (0.46, 0.46)):
        cyl("pillar", (x, y, 0.92), 0.068, 1.18, wood, verts=12)
        cube("cap", (x, y, 1.54), (0.12, 0.12, 0.055), gold, bev=0.006)
        cube("bracket", (x * 0.72, y * 0.72, 1.38), (0.16, 0.16, 0.04), red, bev=0.005)
    cube("deck", (0, 0, 0.5), (0.82, 0.82, 0.05), wood, bev=0.008)
    cube("rail_f", (0, 0.48, 0.68), (0.74, 0.035, 0.1), red, bev=0.005)
    cube("rail_b", (0, -0.48, 0.68), (0.74, 0.035, 0.1), red, bev=0.005)
    cube("rail_l", (-0.48, 0, 0.68), (0.035, 0.74, 0.1), red, bev=0.005)
    cube("rail_r", (0.48, 0, 0.68), (0.035, 0.74, 0.1), red, bev=0.005)
    roof("roof", (0, 0, 1.64), 1.22, 1.04, tile, rise=0.32)
    cube("ridge_gold", (0, 0, 1.98), (0.24, 0.86, 0.055), gold, bev=0.005)
    cube("banner", (-0.74, 0.08, 1.24), (0.028, 0.28, 0.48), red, bev=0.003)
    for i, (x, y) in enumerate(((-0.3, 0.38), (0.3, 0.38), (-0.3, -0.38), (0.3, -0.38), (0, 0.38), (0, -0.38))):
        sphere("rail_rivet" + str(i), (x, y, 0.74), 0.018, gold, seg=8)
    cube("banner_gold", (-0.7, 0.08, 1.46), (0.024, 0.24, 0.03), gold, bev=0.003)
    cube("stock", (0.06, 0.04, 0.82), (0.48, 0.08, 0.055), dark, bev=0.006)
    cube("prod", (0.34, 0.04, 0.82), (0.05, 0.58, 0.035), iron, bev=0.004)
    cube("mag", (0.0, 0.04, 0.96), (0.2, 0.1, 0.09), wood, bev=0.006)
    for i in range(4):
        cyl("bolt", (0.48, 0.04, 0.74 + i * 0.028), 0.012, 0.32, iron, rot=(0, math.radians(90), 0), verts=6)
    join_all("repeater", smooth=False)
    export("tower_repeater")


def build_arcane():
    reset()
    stone = mat("stone", (0.38, 0.28, 0.52), roughness=0.62)
    dark = mat("dark", (0.12, 0.08, 0.24), roughness=0.54)
    crystal = mat("crystal", (0.62, 0.32, 0.96), metallic=0.08, roughness=0.2, emission=(0.42, 0.16, 0.92), emit=0.72)
    glow = mat("glow", (0.72, 0.48, 1.0), emission=(0.5, 0.26, 0.98), emit=0.85, roughness=0.2)
    gold = mat("gold", (0.74, 0.56, 0.2), metallic=0.66, roughness=0.32)
    wood = mat("wood", (0.28, 0.16, 0.1), roughness=0.58)
    cyl("plinth", (0, 0, 0.1), 0.86, 0.2, dark, verts=12)
    cyl("step", (0, 0, 0.24), 0.7, 0.1, stone, verts=12)
    for i in range(10):
        ang = i * math.tau / 10
        cube("plinth_block", (math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.12), (0.16, 0.1, 0.1), stone, rot=(0, 0, ang), bev=0.006)
    cyl("shaft", (0, 0, 0.98), 0.38, 1.4, stone, verts=12)
    for row in range(5):
        for col in range(8):
            ang = col * math.tau / 8 + (row % 2) * 0.2
            cube(
                "course",
                (math.cos(ang) * 0.39, math.sin(ang) * 0.39, 0.42 + row * 0.24),
                (0.12, 0.05, 0.09),
                dark if (row + col) % 2 == 0 else stone,
                rot=(0, 0, ang),
                bev=0.004,
            )
    for z in (0.5, 0.92, 1.34):
        torus("band", (0, 0, z), 0.4, 0.03, gold)
        cube("rune", (0, 0.4, z), (0.1, 0.03, 0.12), glow, bev=0.004)
        cube("rune_b", (0.4, 0, z), (0.03, 0.1, 0.1), glow, bev=0.003)
    cube("door", (0, 0.38, 0.52), (0.16, 0.04, 0.28), wood, bev=0.005)
    cube("window", (0, 0.39, 1.08), (0.14, 0.04, 0.2), glow, bev=0.005)
    cube("sill", (0, 0.4, 0.96), (0.18, 0.04, 0.03), gold, bev=0.003)
    cyl("crown", (0, 0, 1.74), 0.46, 0.12, dark, verts=12)
    for i in range(8):
        ang = i * math.tau / 8
        cube("merlon", (math.cos(ang) * 0.4, math.sin(ang) * 0.4, 1.88), (0.1, 0.08, 0.1), stone, rot=(0, 0, ang), bev=0.004)
    ico("core", (0, 0, 2.08), 0.16, glow, sub=2)
    cone("spire", (0, 0, 2.34), 0.15, 0.46, crystal, verts=6)
    for a in (0.4, 2.5, 4.6):
        cone("shard", (math.cos(a) * 0.22, math.sin(a) * 0.22, 2.12), 0.05, 0.28, crystal, rot=(0.35, 0, a), verts=5)
    torus("orbit", (0, 0, 2.02), 0.42, 0.02, gold, rot=(math.radians(68), 0.25, 0))
    torus("orbit2", (0, 0, 2.12), 0.32, 0.014, crystal, rot=(math.radians(110), -0.2, 0.4))
    join_all("arcane", smooth=False)
    export("tower_arcane")


def build_plasma():
    reset()
    metal = mat("metal", (0.42, 0.5, 0.56), metallic=0.28, roughness=0.34)
    dark = mat("dark", (0.16, 0.2, 0.24), metallic=0.22, roughness=0.38)
    cyan = mat("cyan", (0.18, 0.92, 1.0), metallic=0.12, roughness=0.18, emission=(0.2, 0.95, 1.0), emit=1.55)
    panel = mat("panel", (0.5, 0.58, 0.64), metallic=0.22, roughness=0.34)
    cyl("foot", (0, 0, 0.07), 0.82, 0.14, dark, verts=16)
    for a in (0.4, 2.5, 4.6):
        cube("leg", (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.22), (0.14, 0.14, 0.22), metal, bev=0.01)
        cube("footpad", (math.cos(a) * 0.58, math.sin(a) * 0.58, 0.06), (0.18, 0.16, 0.05), dark, bev=0.006)
        sphere("leg_bolt", (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.34), 0.03, cyan, seg=8)
    cyl("base", (0, 0, 0.4), 0.48, 0.3, metal, verts=16)
    for i in range(8):
        ang = i * math.tau / 8
        cube("panel", (math.cos(ang) * 0.46, math.sin(ang) * 0.46, 0.42), (0.12, 0.04, 0.16), panel, rot=(0, 0, ang), bev=0.004)
        sphere("bolt", (math.cos(ang) * 0.5, math.sin(ang) * 0.5, 0.5), 0.018, dark, seg=8)
    cyl("housing", (0, 0, 0.74), 0.4, 0.4, panel, verts=16)
    for i in range(6):
        cube("rib", (0, 0, 0.6 + i * 0.05), (0.42, 0.42, 0.012), dark, bev=0)
    cyl("coil", (0, 0, 1.08), 0.22, 0.26, cyan, verts=16)
    torus("ring_a", (0, 0, 1.0), 0.32, 0.028, cyan)
    torus("ring_b", (0, 0, 1.16), 0.32, 0.028, cyan)
    torus("ring_c", (0, 0, 1.08), 0.28, 0.016, metal)
    cyl("barrel", (0.7, 0, 0.78), 0.12, 1.05, metal, rot=(0, math.radians(90), 0), verts=16)
    for i in range(4):
        torus("barrel_band", (0.42 + i * 0.2, 0, 0.78), 0.13, 0.016, dark, rot=(0, math.radians(90), 0))
    cyl("sleeve", (0.46, 0, 0.78), 0.16, 0.22, dark, rot=(0, math.radians(90), 0), verts=12)
    cyl("muzzle", (1.26, 0, 0.78), 0.16, 0.18, cyan, rot=(0, math.radians(90), 0), verts=14)
    cube("fin_l", (0.22, 0.34, 0.82), (0.28, 0.04, 0.2), metal, bev=0.006)
    cube("fin_r", (0.22, -0.34, 0.82), (0.28, 0.04, 0.2), metal, bev=0.006)
    cube("sight", (0.08, 0, 1.1), (0.1, 0.08, 0.12), dark, bev=0.006)
    cube("scope", (0.18, 0, 1.16), (0.16, 0.05, 0.05), metal, bev=0.004)
    for x in (-0.48, 0.48):
        cube("vent", (x, 0, 0.62), (0.06, 0.32, 0.22), dark, bev=0.006)
        for i in range(4):
            cube("slat", (x, 0, 0.52 + i * 0.055), (0.07, 0.26, 0.014), metal, bev=0)
    cyl("antenna", (-0.24, -0.2, 1.32), 0.018, 0.5, metal, verts=8)
    sphere("tip", (-0.24, -0.2, 1.6), 0.045, cyan, seg=10)
    cube("cable", (-0.1, -0.28, 0.7), (0.04, 0.22, 0.04), dark, bev=0.003)
    join_all("plasma", smooth=False)
    export("tower_plasma")


def build_frost():
    reset()
    stone = mat("stone", (0.3, 0.38, 0.44), roughness=0.68)
    wood = mat("wood", (0.3, 0.2, 0.12), roughness=0.68)
    ice = mat("ice", (0.72, 0.94, 1.0), metallic=0.04, roughness=0.16, emission=(0.34, 0.74, 1.0), emit=0.72)
    deep = mat("deep", (0.18, 0.58, 0.92), roughness=0.2, emission=(0.14, 0.46, 0.92), emit=0.55)
    bone = mat("bone", (0.84, 0.8, 0.68), roughness=0.48)
    cyl("plinth", (0, 0, 0.1), 0.74, 0.2, stone, verts=12)
    for a in range(8):
        ang = a * math.pi / 4
        ico("pebble", (math.cos(ang) * 0.5, math.sin(ang) * 0.5, 0.16), 0.1, stone, sub=1)
        cube("cairn", (math.cos(ang) * 0.28, math.sin(ang) * 0.28, 0.28), (0.16, 0.12, 0.1), stone, rot=(0, 0, ang), bev=0.006)
    cyl("totem", (0, 0, 0.86), 0.16, 1.28, wood, verts=12)
    for i in range(5):
        torus("bark", (0, 0, 0.42 + i * 0.2), 0.165, 0.014, wood)
    torus("wrap", (0, 0, 0.78), 0.19, 0.024, ice)
    torus("wrap2", (0, 0, 1.12), 0.18, 0.02, ice)
    cube("mask", (0, 0.18, 1.12), (0.22, 0.07, 0.24), bone, bev=0.008)
    cube("mask_brow", (0, 0.22, 1.22), (0.2, 0.03, 0.04), bone, bev=0.003)
    sphere("eye_l", (-0.06, 0.25, 1.16), 0.038, ice, seg=8)
    sphere("eye_r", (0.06, 0.25, 1.16), 0.038, ice, seg=8)
    cone("main", (0, 0, 1.98), 0.26, 0.9, ice, verts=6)
    cone("shard_a", (0.36, 0.1, 1.46), 0.12, 0.6, deep, rot=(0.35, 0.2, 0.4), verts=5)
    cone("shard_b", (-0.34, -0.12, 1.4), 0.11, 0.56, ice, rot=(-0.3, 0.15, -0.5), verts=5)
    cone("shard_c", (0.04, -0.34, 1.5), 0.08, 0.4, deep, rot=(-0.45, 0, 0), verts=5)
    cone("shard_d", (-0.08, 0.32, 1.54), 0.08, 0.38, ice, rot=(0.5, 0.1, 0.2), verts=5)
    ico("rime", (0.12, 0.08, 1.7), 0.08, ice, sub=1)
    torus("frost", (0, 0, 0.44), 0.5, 0.028, ice)
    join_all("frost")
    export("tower_frost")


def build_beacon():
    reset()
    stone = mat("stone", (0.44, 0.37, 0.28), roughness=0.78)
    wood = mat("wood", (0.38, 0.2, 0.08), roughness=0.62)
    red = mat("red", (0.64, 0.1, 0.08), roughness=0.42)
    gold = mat("gold", (0.8, 0.56, 0.16), metallic=0.55, roughness=0.32)
    fire = mat("fire", (1.0, 0.48, 0.08), emission=(1.0, 0.42, 0.06), emit=4.2, roughness=0.34)
    ember = mat("ember", (1.0, 0.78, 0.24), emission=(1.0, 0.62, 0.12), emit=2.6)
    cube("plinth", (0, 0, 0.08), (0.9, 0.9, 0.08), stone, bev=0.016)
    cube("step", (0, 0.5, 0.08), (0.28, 0.16, 0.06), stone, bev=0.006)
    cyl("shaft", (0, 0, 0.82), 0.36, 1.36, stone, verts=12)
    for row in range(5):
        for col in range(8):
            ang = col * math.tau / 8 + (row % 2) * 0.18
            cube(
                "course",
                (math.cos(ang) * 0.37, math.sin(ang) * 0.37, 0.32 + row * 0.22),
                (0.12, 0.045, 0.08),
                stone,
                rot=(0, 0, ang),
                bev=0.004,
            )
    cube("door", (0, 0.36, 0.44), (0.16, 0.045, 0.26), wood, bev=0.005)
    cube("lintel", (0, 0.37, 0.6), (0.2, 0.04, 0.04), gold, bev=0.003)
    cube("window", (0, 0.36, 1.12), (0.12, 0.04, 0.16), wood, bev=0.004)
    for z in (0.52, 1.1):
        torus("band", (0, 0, z), 0.38, 0.03, red)
    cube("platform", (0, 0, 1.58), (0.78, 0.78, 0.06), wood, bev=0.008)
    cube("rail_f", (0, 0.38, 1.7), (0.7, 0.03, 0.08), red, bev=0.004)
    cube("rail_b", (0, -0.38, 1.7), (0.7, 0.03, 0.08), red, bev=0.004)
    for x, y in ((-0.34, -0.34), (0.34, -0.34), (-0.34, 0.34), (0.34, 0.34)):
        cyl("post", (x, y, 1.84), 0.04, 0.44, wood, verts=8)
        cube("post_cap", (x, y, 2.08), (0.07, 0.07, 0.03), gold, bev=0.003)
    roof("cap", (0, 0, 2.14), 0.88, 0.88, gold, rise=0.18)
    cyl("bowl", (0, 0, 1.8), 0.26, 0.14, gold, verts=16)
    cone("flame", (0, 0, 2.2), 0.2, 0.58, fire, verts=8)
    sphere("ember", (0.05, 0.02, 2.36), 0.075, ember, seg=8)
    cube("banner", (0.56, 0, 1.34), (0.028, 0.3, 0.52), red, bev=0.003)
    cube("banner_gold", (0.52, 0, 1.56), (0.024, 0.26, 0.03), gold, bev=0.003)
    join_all("beacon", smooth=False)
    export("tower_beacon")


def build_hero_guanyu():
    reset()
    cloth = mat("cloth", (0.06, 0.52, 0.28), roughness=0.44)
    gold = mat("gold", (0.9, 0.68, 0.16), metallic=0.28, roughness=0.3)
    skin = mat("skin", (0.86, 0.32, 0.22), roughness=0.44)
    hair = mat("hair", (0.05, 0.03, 0.02), roughness=0.58)
    blade = mat("blade", (0.94, 0.96, 0.98), metallic=0.28, roughness=0.24)
    person(cloth, cloth, skin, gold, bulk=1.28, tall=1.18, face_z=1.22)
    cube("chest_gold", (0, 0.16, 1.08), (0.22, 0.04, 0.1), gold, bev=0.004)
    cube("beard", (0, 0.2, 0.92), (0.11, 0.06, 0.4), hair, bev=0.006)
    cube("beard2", (0, 0.21, 0.7), (0.07, 0.045, 0.2), hair, bev=0.004)
    cube("helm", (0, 0.02, 1.56), (0.28, 0.28, 0.12), gold, bev=0.008)
    cube("helm_brim", (0, 0.04, 1.48), (0.34, 0.34, 0.038), gold, bev=0.004)
    cube("helm_crest", (0, 0.02, 1.68), (0.07, 0.26, 0.09), cloth, bev=0.004)
    cone("plume", (0, -0.04, 1.92), 0.11, 0.58, cloth, verts=8)
    cube("cape", (0, -0.26, 0.72), (0.42, 0.04, 0.62), cloth, bev=0.006)
    cube("sash", (0.02, 0.18, 0.72), (0.14, 0.05, 0.38), gold, bev=0.004)
    cyl("haft", (0.7, 0.08, 1.22), 0.058, 2.25, gold, rot=(0.06, 0, 0), verts=10)
    crescent("crescent", (0.9, 0.1, 2.2), blade, radius=0.62, thick=0.1, rot=(0.12, 0.08, 0.7))
    cube("hook", (0.7, 0.34, 2.02), (0.045, 0.16, 0.16), blade, rot=(0.35, 0, 0.15), bev=0.003)
    cone("spike", (0.7, 0.08, 2.4), 0.05, 0.26, blade, verts=6)
    export_rig("hero_guanyu")


def build_hero_jaina():
    reset()
    robe = mat("robe", (0.16, 0.42, 0.92), roughness=0.4)
    trim = mat("trim", (0.88, 0.92, 0.96), roughness=0.38)
    ice = mat("ice", (0.66, 0.9, 1.0), emission=(0.38, 0.76, 1.0), emit=1.35, roughness=0.16)
    skin = mat("skin", (0.93, 0.8, 0.7), roughness=0.44)
    hair = mat("hair", (0.92, 0.82, 0.4), roughness=0.38)
    person(robe, trim, skin, trim, bulk=1.04, tall=1.1, face_z=1.22)
    cone("skirt", (0, 0, 0.42), 0.48, 0.8, robe, verts=16, r2=0.24)
    sphere("hair", (0, -0.04, 1.4), 0.2, hair, scale=(1.1, 1.2, 0.9))
    cube("lock_l", (-0.14, 0.04, 1.2), (0.055, 0.055, 0.2), hair, bev=0.006)
    cube("lock_r", (0.14, 0.04, 1.2), (0.055, 0.055, 0.2), hair, bev=0.006)
    cube("mantle", (0, -0.02, 1.14), (0.38, 0.24, 0.09), trim, bev=0.008)
    cyl("staff", (0.64, 0.04, 1.16), 0.046, 2.05, trim, verts=10)
    ico("crystal", (0.64, 0.04, 2.28), 0.26, ice, sub=2)
    torus("halo", (0.64, 0.04, 2.28), 0.36, 0.028, ice)
    cube("mantle_wide", (0, -0.02, 1.18), (0.56, 0.34, 0.09), trim, bev=0.008)
    cube("circlet", (0, 0.04, 1.48), (0.26, 0.26, 0.04), ice, bev=0.004)
    pivot_at("staff", (0.42, 0.03, 0.68))
    export_rig("hero_jaina")


def build_hero_zhuge():
    reset()
    robe = mat("robe", (0.92, 0.78, 0.32), roughness=0.42)
    white = mat("white", (0.93, 0.91, 0.84), roughness=0.4)
    skin = mat("skin", (0.9, 0.74, 0.58), roughness=0.46)
    ink = mat("ink", (0.08, 0.07, 0.06), roughness=0.52)
    feather = mat("feather", (0.96, 0.94, 0.88), roughness=0.48)
    person(robe, white, skin, ink, bulk=1.08, tall=1.12, face_z=1.22)
    cone("skirt", (0, 0, 0.4), 0.5, 0.82, robe, verts=16, r2=0.26)
    cube("beard", (0, 0.18, 1.06), (0.065, 0.045, 0.2), ink, bev=0.005)
    cube("hat", (0, 0.02, 1.54), (0.18, 0.18, 0.11), ink, bev=0.008)
    cube("hat_top", (0, 0.02, 1.74), (0.12, 0.12, 0.11), ink, bev=0.006)
    cube("ribbon", (0, -0.14, 1.48), (0.045, 0.09, 0.18), ink, bev=0.004)
    cube("fan", (0.76, 0.08, 1.2), (0.04, 0.82, 0.64), feather, rot=(0.12, 0, 0.15), bev=0.003)
    for i in range(7):
        cube("rib", (0.76, 0.08, 0.98 + i * 0.07), (0.02, 0.76, 0.018), ink, rot=(0.12, 0, 0.15), bev=0)
    cube("hat_brim", (0, 0.02, 1.48), (0.4, 0.4, 0.034), ink, bev=0.004)
    cube("robe_trim", (0, 0.18, 0.88), (0.32, 0.034, 0.09), white, bev=0.004)
    pivot_at("fan", (0.4, 0.03, 0.7))
    export_rig("hero_zhuge")


def build_enemy_yellow():
    reset()
    cloth = mat("cloth", (0.5, 0.34, 0.14), roughness=0.6)
    yellow = mat("yellow", (0.98, 0.8, 0.12), roughness=0.42)
    skin = mat("skin", (0.82, 0.62, 0.44), roughness=0.5)
    wood = mat("wood", (0.34, 0.2, 0.08), roughness=0.62)
    iron = mat("iron", (0.42, 0.42, 0.4), metallic=0.55, roughness=0.38)
    person(cloth, yellow, skin, wood, bulk=1.06, tall=1.02, face_z=1.2)
    cyl("turban", (0, 0.02, 1.4), 0.22, 0.16, yellow, verts=14)
    cube("wrap", (0.16, 0.04, 1.36), (0.1, 0.12, 0.1), yellow, bev=0.006)
    cyl("spear", (0.6, 0, 1.14), 0.038, 2.1, wood, verts=8)
    cone("tip", (0.6, 0, 2.26), 0.1, 0.36, iron, verts=6)
    cube("banner", (0.6, 0.02, 1.84), (0.028, 0.36, 0.42), yellow, bev=0.003)
    cube("turban_tail", (-0.2, -0.04, 1.26), (0.1, 0.1, 0.26), yellow, bev=0.005)
    cube("rag", (-0.3, -0.16, 0.72), (0.12, 0.05, 0.32), cloth, bev=0.005)
    pivot_at("spear", (0.4, 0, 0.62))
    export_rig("enemy_yellow")


def build_enemy_orc():
    reset()
    skin = mat("skin", (0.24, 0.52, 0.18), roughness=0.56)
    leather = mat("leather", (0.28, 0.15, 0.07), roughness=0.66)
    iron = mat("iron", (0.44, 0.44, 0.42), metallic=0.66, roughness=0.34)
    tusk = mat("tusk", (0.92, 0.88, 0.72), roughness=0.36)
    hair = mat("hair", (0.1, 0.07, 0.04), roughness=0.68)
    person(leather, iron, skin, iron, bulk=1.38, tall=1.1, face_z=1.2)
    cone("tusk_l", (-0.09, 0.2, 1.24), 0.038, 0.22, tusk, rot=(math.radians(72), 0, 0), verts=6)
    cone("tusk_r", (0.09, 0.2, 1.24), 0.038, 0.22, tusk, rot=(math.radians(72), 0, 0), verts=6)
    cube("mohawk", (0, -0.02, 1.5), (0.07, 0.22, 0.14), hair, bev=0.006)
    cube("pauldron", (-0.54, 0, 1.2), (0.26, 0.26, 0.12), iron, bev=0.008)
    cube("pauldron_r", (0.54, 0, 1.2), (0.24, 0.24, 0.11), iron, bev=0.008)
    cyl("haft", (0.66, 0, 1.02), 0.046, 1.35, leather, verts=8)
    cube("axe_head", (0.7, 0, 1.68), (0.09, 0.78, 0.48), iron, bev=0.006)
    cube("axe_bit", (0.7, 0.42, 1.68), (0.05, 0.16, 0.38), iron, bev=0.004)
    cube("axe_back", (0.7, -0.34, 1.68), (0.055, 0.14, 0.26), iron, bev=0.004)
    pivot_at("haft", (0.42, 0, 0.7))
    pivot_at("axe_head", (0.42, 0, 0.7))
    export_rig("enemy_orc")


def build_enemy_mite():
    reset()
    shell = mat("shell", (0.1, 0.64, 0.8), metallic=0.42, roughness=0.26, emission=(0.08, 0.45, 0.7), emit=0.35)
    dark = mat("dark", (0.05, 0.15, 0.22), roughness=0.36)
    eye = mat("eye", (0.95, 0.18, 0.22), emission=(1.0, 0.12, 0.15), emit=1.6)
    glow = mat("glow", (0.4, 0.95, 1.0), emission=(0.3, 0.9, 1.0), emit=1.4)
    sphere("abdomen", (-0.14, 0, 0.32), 0.32, shell, scale=(1.45, 1.0, 0.78))
    sphere("thorax", (0.22, 0, 0.34), 0.22, dark, scale=(1.12, 0.92, 0.82))
    sphere("head", (0.46, 0, 0.36), 0.16, shell)
    sphere("eye_l", (0.56, 0.09, 0.44), 0.05, eye, seg=8)
    sphere("eye_r", (0.56, -0.09, 0.44), 0.05, eye, seg=8)
    cone("mand_l", (0.62, 0.07, 0.3), 0.03, 0.2, dark, rot=(math.radians(80), 0, 0.4), verts=6)
    cone("mand_r", (0.62, -0.07, 0.3), 0.03, 0.2, dark, rot=(math.radians(80), 0, -0.4), verts=6)
    sphere("sac", (-0.34, 0, 0.4), 0.13, glow, seg=10)
    for y in (-0.26, -0.1, 0.1, 0.26):
        cyl("leg", (0.02, y, 0.14), 0.03, 0.4, dark, rot=(0.75 if y > 0 else -0.75, 0.2, 0), verts=6)
        cone("claw", (0.02, y * 1.35, 0.02), 0.024, 0.1, dark, verts=5)
    export_rig("enemy_mite")


def build_enemy_iron():
    reset()
    metal = mat("metal", (0.54, 0.58, 0.62), metallic=0.9, roughness=0.26)
    dark = mat("dark", (0.16, 0.18, 0.22), metallic=0.78, roughness=0.34)
    core = mat("core", (0.25, 0.85, 1.0), emission=(0.15, 0.8, 1.0), emit=1.9)
    rust = mat("rust", (0.48, 0.28, 0.16), metallic=0.42, roughness=0.52)
    cyl("pelvis", (0, 0, 0.44), 0.26, 0.2, dark, verts=12)
    cyl("torso", (0, 0, 0.84), 0.32, 0.46, metal, verts=14)
    cube("plate", (0, 0.24, 0.88), (0.34, 0.06, 0.26), rust, bev=0.008)
    cube("plate_trim", (0, 0.28, 0.88), (0.36, 0.025, 0.04), metal, bev=0.003)
    sphere("core", (0, 0.26, 0.86), 0.11, core, seg=12)
    cube("head", (0, 0.02, 1.3), (0.26, 0.24, 0.22), dark, bev=0.012)
    cube("visor", (0, 0.22, 1.3), (0.2, 0.04, 0.06), core, bev=0.003)
    sphere("eye_l", (-0.06, 0.24, 1.32), 0.028, core, seg=8)
    sphere("eye_r", (0.06, 0.24, 1.32), 0.028, core, seg=8)
    cyl("arm_l", (-0.52, 0, 0.86), 0.12, 0.46, metal, verts=12)
    cyl("arm_r", (0.52, 0, 0.86), 0.12, 0.46, metal, verts=12)
    sphere("joint_l", (-0.52, 0, 1.1), 0.13, dark, seg=10)
    sphere("joint_r", (0.52, 0, 1.1), 0.13, dark, seg=10)
    cube("fist_l", (-0.52, 0.02, 0.52), (0.16, 0.16, 0.14), dark, bev=0.008)
    cube("fist_r", (0.52, 0.02, 0.52), (0.16, 0.16, 0.14), dark, bev=0.008)
    cyl("leg_l", (-0.18, 0, 0.24), 0.1, 0.3, dark, verts=10)
    cyl("leg_r", (0.18, 0, 0.24), 0.1, 0.3, dark, verts=10)
    cube("foot_l", (-0.18, 0.04, 0.06), (0.14, 0.18, 0.055), metal, bev=0.006)
    cube("foot_r", (0.18, 0.04, 0.06), (0.14, 0.18, 0.055), metal, bev=0.006)
    pivot_at("leg_l", (-0.18, 0, 0.42))
    pivot_at("leg_r", (0.18, 0, 0.42))
    pivot_at("arm_l", (-0.52, 0, 1.1))
    pivot_at("arm_r", (0.52, 0, 1.1))
    cube("shoulder_l", (-0.58, 0, 1.14), (0.22, 0.24, 0.12), metal, bev=0.008)
    cube("shoulder_r", (0.58, 0, 1.14), (0.22, 0.24, 0.12), metal, bev=0.008)
    export_rig("enemy_iron")


def build_enemy_mage():
    reset()
    robe = mat("robe", (0.36, 0.16, 0.58), roughness=0.46)
    glow = mat("glow", (0.74, 0.42, 1.0), emission=(0.6, 0.3, 1.0), emit=1.6)
    skin = mat("skin", (0.7, 0.58, 0.76), roughness=0.46)
    dark = mat("dark", (0.1, 0.07, 0.16), roughness=0.48)
    person(robe, glow, skin, dark, bulk=1.04, tall=1.06, face_z=1.2)
    cone("skirt", (0, 0, 0.4), 0.44, 0.78, robe, verts=14, r2=0.22)
    cone("hood", (0, -0.02, 1.46), 0.26, 0.42, robe, verts=12)
    cyl("staff", (0.6, 0.02, 1.12), 0.04, 1.95, dark, verts=8)
    ico("orb", (0.6, 0.02, 2.18), 0.26, glow, sub=2)
    sphere("float", (-0.38, 0.12, 1.5), 0.11, glow, seg=10)
    pivot_at("staff", (0.4, 0.02, 0.64))
    export_rig("enemy_mage")


def build_enemy_beast():
    reset()
    hide = mat("hide", (0.5, 0.26, 0.12), roughness=0.66)
    dark = mat("dark", (0.22, 0.1, 0.05), roughness=0.6)
    horn = mat("horn", (0.88, 0.8, 0.56), roughness=0.36)
    iron = mat("iron", (0.36, 0.34, 0.32), metallic=0.6, roughness=0.38)
    eye = mat("eye", (0.9, 0.2, 0.1), emission=(0.8, 0.15, 0.05), emit=0.8)
    sphere("body", (0, 0, 0.8), 0.62, hide, scale=(1.55, 1.02, 0.95))
    sphere("hump", (-0.12, 0, 1.14), 0.32, dark, scale=(1.22, 0.92, 0.72))
    sphere("head", (0.84, 0, 0.98), 0.34, dark)
    sphere("snout", (1.12, 0, 0.88), 0.16, hide, scale=(1.22, 0.82, 0.72))
    sphere("eye_l", (1.06, 0.14, 1.1), 0.06, eye, seg=8)
    sphere("eye_r", (1.06, -0.14, 1.1), 0.06, eye, seg=8)
    cone("horn_l", (0.9, 0.24, 1.32), 0.085, 0.56, horn, rot=(0.35, 0.25, 0), verts=8)
    cone("horn_r", (0.9, -0.24, 1.32), 0.085, 0.56, horn, rot=(0.35, -0.25, 0), verts=8)
    cube("plate", (0.06, 0, 1.18), (0.5, 0.52, 0.09), iron, bev=0.01)
    cube("plate_trim", (0.06, 0, 1.24), (0.42, 0.44, 0.03), horn, bev=0.004)
    cyl("tail", (-0.8, 0, 0.76), 0.055, 0.46, dark, rot=(0, math.radians(70), 0), verts=8)
    for x, y in ((-0.46, 0.36), (0.34, 0.36), (-0.46, -0.36), (0.34, -0.36)):
        cyl("leg", (x, y, 0.3), 0.12, 0.58, dark, verts=10)
        cube("hoof", (x, y, 0.05), (0.15, 0.17, 0.055), iron, bev=0.006)
    export_rig("enemy_beast")


def build_enemy_dong():
    reset()
    armor = mat("armor", (0.5, 0.1, 0.12), metallic=0.58, roughness=0.32)
    gold = mat("gold", (0.86, 0.64, 0.18), metallic=0.28, roughness=0.34)
    skin = mat("skin", (0.72, 0.48, 0.36), roughness=0.46)
    void = mat("void", (0.42, 0.12, 0.68), emission=(0.52, 0.12, 0.88), emit=1.2)
    dark = mat("dark", (0.16, 0.08, 0.1), roughness=0.48)
    person(armor, gold, skin, gold, bulk=1.58, tall=1.34, face_z=1.22)
    cube("crown", (0, 0.02, 1.84), (0.32, 0.32, 0.1), gold, bev=0.008)
    cone("spike", (0, 0.02, 2.06), 0.07, 0.28, gold, verts=6)
    ico("void", (0, 0.32, 1.18), 0.18, void, sub=2)
    cube("cape", (0, -0.26, 0.86), (0.38, 0.04, 0.56), armor, bev=0.008)
    cyl("haft", (0.84, 0, 1.24), 0.055, 1.7, dark, verts=8)
    cube("axe", (0.84, 0, 2.04), (0.09, 0.84, 0.52), dark, bev=0.006)
    cube("axe_edge", (0.84, 0.4, 2.04), (0.045, 0.14, 0.4), gold, bev=0.004)
    pivot_at("haft", (0.5, 0, 0.78))
    pivot_at("axe", (0.5, 0, 0.78))
    export_rig("enemy_dong")


def build_portal():
    reset()
    stone = mat("stone", (0.32, 0.27, 0.38), roughness=0.66)
    dark = mat("dark", (0.12, 0.1, 0.16), roughness=0.58)
    rift = mat("rift", (0.44, 0.16, 0.88), emission=(0.5, 0.18, 1.0), emit=2.3, roughness=0.18)
    cyan = mat("cyan", (0.25, 0.85, 1.0), emission=(0.15, 0.8, 1.0), emit=1.7)
    gold = mat("gold", (0.72, 0.54, 0.18), metallic=0.62, roughness=0.32)
    cube("base", (0, 0, 0.1), (1.4, 0.62, 0.1), dark, bev=0.012)
    cube("step", (0, 0.32, 0.06), (0.78, 0.24, 0.06), stone, bev=0.008)
    cyl("pillar_l", (-0.98, 0, 0.98), 0.18, 1.64, stone, verts=12)
    cyl("pillar_r", (0.98, 0, 0.98), 0.18, 1.64, stone, verts=12)
    for row in range(6):
        cube("block_l", (-0.98, 0.16, 0.32 + row * 0.24), (0.16, 0.05, 0.09), dark if row % 2 == 0 else stone, bev=0.004)
        cube("block_r", (0.98, 0.16, 0.32 + row * 0.24), (0.16, 0.05, 0.09), stone if row % 2 == 0 else dark, bev=0.004)
    for z in (0.42, 0.78, 1.14, 1.5):
        torus("band_l", (-0.98, 0, z), 0.19, 0.02, gold)
        torus("band_r", (0.98, 0, z), 0.19, 0.02, gold)
    cube("cap_l", (-0.98, 0, 1.86), (0.3, 0.3, 0.09), gold, bev=0.008)
    cube("cap_r", (0.98, 0, 1.86), (0.3, 0.3, 0.09), gold, bev=0.008)
    cone("crystal_l", (-0.98, 0, 2.08), 0.08, 0.28, rift, verts=6)
    cone("crystal_r", (0.98, 0, 2.08), 0.08, 0.28, rift, verts=6)
    torus("ring", (0, 0, 1.28), 0.9, 0.11, stone, rot=(math.radians(90), 0, 0))
    torus("inner", (0, 0, 1.28), 0.68, 0.036, cyan, rot=(math.radians(90), 0, 0))
    torus("glyph", (0, 0, 1.28), 0.78, 0.018, gold, rot=(math.radians(90), 0, 0))
    sphere("core", (0, 0, 1.28), 0.28, rift)
    for a in range(6):
        ang = a * math.tau / 6
        ico("shard", (math.cos(ang) * 0.42, 0.06, 1.28 + math.sin(ang) * 0.42), 0.07, rift, sub=2)
    for a in range(8):
        ang = a * math.pi / 4
        cube("rune", (math.cos(ang) * 0.9, 0.08, 1.28 + math.sin(ang) * 0.9), (0.06, 0.034, 0.06), cyan, bev=0.003)
    for a in range(12):
        ang = a * math.tau / 12
        cube("ring_stone", (math.cos(ang) * 0.9, 0.02, 1.28 + math.sin(ang) * 0.9), (0.1, 0.08, 0.08), dark if a % 2 == 0 else stone, rot=(0, 0, ang), bev=0.004)
    cube("lintel", (0, 0, 2.18), (1.15, 0.16, 0.1), stone, bev=0.008)
    cube("lintel_gold", (0, 0.08, 2.18), (0.7, 0.04, 0.04), gold, bev=0.003)
    join_all("portal")
    export("portal")


def build_fortress():
    reset()
    stone = mat("stone", (0.58, 0.5, 0.38), roughness=0.72)
    dark = mat("dark", (0.28, 0.22, 0.16), roughness=0.68)
    gold = mat("gold", (0.82, 0.6, 0.18), metallic=0.26, roughness=0.36)
    red = mat("red", (0.62, 0.12, 0.1), roughness=0.42)
    cyan = mat("cyan", (0.2, 0.8, 0.95), emission=(0.15, 0.75, 1.0), emit=1.1)
    tile = mat("tile", (0.28, 0.18, 0.12), roughness=0.5)
    cube("wall", (0, 0, 0.78), (1.55, 0.64, 0.78), stone, bev=0.016)
    for row in range(4):
        for col in range(8):
            cube(
                "course",
                (-1.35 + col * 0.38, 0.33, 0.28 + row * 0.28),
                (0.17, 0.04, 0.12),
                stone if (row + col) % 2 == 0 else dark,
                bev=0.006,
            )
    for x in (-1.28, -0.8, -0.32, 0.32, 0.8, 1.28):
        cube("merlon", (x, 0, 1.64), (0.18, 0.56, 0.15), stone, bev=0.008)
        cube("merlon_cap", (x, 0, 1.74), (0.2, 0.58, 0.04), gold, bev=0.004)
    cube("gate", (0, 0.58, 0.54), (0.38, 0.065, 0.52), red, bev=0.008)
    cube("gate_plank", (0, 0.62, 0.54), (0.04, 0.02, 0.48), dark, bev=0.002)
    cube("gate_band", (0, 0.63, 0.54), (0.34, 0.018, 0.04), gold, bev=0.002)
    cube("lintel", (0, 0.6, 1.1), (0.5, 0.085, 0.085), gold, bev=0.006)
    cube("window_l", (-0.7, 0.58, 0.92), (0.16, 0.04, 0.18), dark, bev=0.004)
    cube("window_r", (0.7, 0.58, 0.92), (0.16, 0.04, 0.18), dark, bev=0.004)
    cube("sill_l", (-0.7, 0.6, 0.82), (0.2, 0.04, 0.03), gold, bev=0.002)
    cube("sill_r", (0.7, 0.6, 0.82), (0.2, 0.04, 0.03), gold, bev=0.002)
    roof("roof", (0, 0, 1.92), 1.78, 0.98, tile, rise=0.24)
    cube("ridge_gold", (0, 0, 2.18), (0.22, 0.84, 0.045), gold, bev=0.005)
    cyl("tower_l", (-1.55, 0, 1.18), 0.36, 2.26, stone, verts=10)
    cyl("tower_r", (1.55, 0, 1.18), 0.36, 2.26, stone, verts=10)
    roof("cap_l", (-1.55, 0, 2.44), 0.58, 0.58, gold, rise=0.16)
    roof("cap_r", (1.55, 0, 2.44), 0.58, 0.58, gold, rise=0.16)
    sphere("core", (0, 0.34, 1.4), 0.14, cyan)
    cube("banner_l", (-0.78, 0.46, 1.26), (0.02, 0.18, 0.36), red, bev=0.003)
    cube("banner_r", (0.78, 0.46, 1.26), (0.02, 0.18, 0.36), red, bev=0.003)
    cube("step", (0, 0.8, 0.08), (0.6, 0.26, 0.08), dark, bev=0.008)
    join_all("fortress", smooth=False)
    export("fortress")


def build_tree():
    reset()
    bark = mat("bark", (0.34, 0.2, 0.1), roughness=0.82)
    leaf = mat("leaf", (0.16, 0.42, 0.14), roughness=0.7)
    leaf2 = mat("leaf2", (0.24, 0.5, 0.18), roughness=0.66)
    leaf3 = mat("leaf3", (0.12, 0.34, 0.12), roughness=0.74)
    cyl("trunk", (0, 0, 0.78), 0.12, 1.56, bark, verts=12)
    for i in range(7):
        torus("bark_ring", (0, 0, 0.26 + i * 0.18), 0.125, 0.012, bark)
    for r in range(4):
        ang = r * 1.57
        cyl("root", (math.cos(ang) * 0.18, math.sin(ang) * 0.18, 0.08), 0.038, 0.3, bark, rot=(math.sin(ang) * 1.1, math.cos(ang) * 1.1, 0), verts=6)
    tiers = ((0.78, 0.62, 9), (1.08, 0.54, 8), (1.36, 0.46, 8), (1.62, 0.36, 7), (1.86, 0.26, 6))
    mats = (leaf, leaf2, leaf3)
    for ti, (z, radius, count) in enumerate(tiers):
        ico("core" + str(ti), (0, 0, z + 0.04), radius * 0.42, mats[ti % 3], scale=(1.15, 1.15, 0.7), sub=2)
        for i in range(count):
            ang = i * math.tau / count + ti * 0.41
            cyl(
                "branch",
                (math.cos(ang) * radius * 0.34, math.sin(ang) * radius * 0.34, z - 0.02),
                0.014,
                radius * 0.78,
                bark,
                rot=(math.sin(ang) * 1.15, math.cos(ang) * 1.15, 0),
                verts=6,
            )
            ico(
                "clump",
                (math.cos(ang) * radius * 0.72, math.sin(ang) * radius * 0.72, z + 0.02),
                0.13 + (i % 3) * 0.02,
                mats[(ti + i) % 3],
                scale=(1.2, 1.05, 0.62),
                sub=2,
            )
            ico(
                "tuft",
                (math.cos(ang) * radius * 0.98, math.sin(ang) * radius * 0.98, z - 0.04),
                0.08,
                mats[(ti + i + 1) % 3],
                scale=(1.15, 0.9, 0.55),
                sub=1,
            )
            ico(
                "needle",
                (math.cos(ang + 0.18) * radius * 0.86, math.sin(ang + 0.18) * radius * 0.86, z + 0.06),
                0.055,
                mats[(ti + i + 2) % 3],
                scale=(1.25, 0.8, 0.48),
                sub=1,
            )
            cube(
                "spray",
                (math.cos(ang) * radius * 1.05, math.sin(ang) * radius * 1.05, z - 0.02),
                (0.08, 0.03, 0.012),
                mats[(ti + i) % 3],
                rot=(math.sin(ang) * 0.8, math.cos(ang) * 0.8, ang),
                bev=0.002,
            )
    ico("tip", (0, 0, 2.12), 0.12, leaf2, scale=(0.9, 0.9, 1.15), sub=2)
    join_all("tree")
    export("tree")


def build_tree_oak():
    reset()
    bark = mat("bark", (0.36, 0.22, 0.1), roughness=0.8)
    leaf = mat("leaf", (0.22, 0.5, 0.16), roughness=0.68)
    leaf2 = mat("leaf2", (0.32, 0.58, 0.18), roughness=0.64)
    cyl("trunk", (0, 0, 0.64), 0.15, 1.28, bark, verts=12)
    for i in range(5):
        torus("bark_ring", (0, 0, 0.24 + i * 0.18), 0.155, 0.014, bark)
    for r in range(4):
        ang = r * 1.57
        cyl("root", (math.cos(ang) * 0.18, math.sin(ang) * 0.18, 0.07), 0.04, 0.32, bark, rot=(math.sin(ang), math.cos(ang), 0), verts=6)
    leaf3 = mat("leaf3", (0.18, 0.42, 0.14), roughness=0.72)
    branches = (
        (0.38, 0.08, 1.12, 0.7, 0.35, 0.62),
        (-0.34, -0.1, 1.05, -0.65, -0.25, 0.58),
        (0.08, 0.36, 1.22, 0.2, 0.85, 0.55),
        (-0.1, -0.34, 1.16, -0.25, -0.8, 0.52),
        (0.22, -0.22, 1.34, 0.45, -0.4, 0.46),
        (-0.26, 0.22, 1.28, -0.4, 0.5, 0.5),
        (0.3, 0.18, 1.4, 0.55, 0.3, 0.42),
        (-0.18, -0.26, 1.38, -0.35, -0.55, 0.4),
        (0.12, 0.28, 1.48, 0.2, 0.55, 0.36),
        (-0.22, 0.08, 1.5, -0.4, 0.15, 0.34),
        (0.16, -0.3, 1.46, 0.3, -0.6, 0.34),
    )
    mats = (leaf, leaf2, leaf3)
    for i, (x, y, z, rx, ry, length) in enumerate(branches):
        cyl("branch" + str(i), (x, y, z), 0.038, length, bark, rot=(ry, rx, 0), verts=6)
        tip_x = x + math.sin(rx) * length * 0.55
        tip_y = y + math.sin(ry) * length * 0.55
        tip_z = z + math.cos(rx) * length * 0.28
        ico("clump" + str(i), (tip_x, tip_y, tip_z + 0.1), 0.13, mats[i % 3], scale=(1.25, 1.1, 0.62), sub=2)
        ico("leafbit" + str(i), (tip_x * 0.72, tip_y * 0.72, tip_z + 0.2), 0.09, mats[(i + 1) % 3], scale=(1.15, 1.0, 0.6), sub=2)
        ico("leaflite" + str(i), (tip_x * 1.08, tip_y * 0.92, tip_z + 0.02), 0.07, mats[(i + 2) % 3], scale=(1.2, 0.9, 0.52), sub=2)
        ico("hang" + str(i), (tip_x * 1.12, tip_y * 1.05, tip_z - 0.06), 0.06, leaf3, scale=(1.05, 0.85, 0.62), sub=1)
        ico("spray" + str(i), (tip_x * 0.9 + 0.06, tip_y * 0.85 - 0.04, tip_z + 0.16), 0.055, mats[i % 3], scale=(1.3, 0.8, 0.5), sub=1)
        ico("leafcard" + str(i), (tip_x * 1.18, tip_y * 1.1, tip_z + 0.08), 0.045, mats[(i + 1) % 3], scale=(1.4, 0.7, 0.42), sub=1)
        ico("leafcard2" + str(i), (tip_x * 0.62, tip_y * 0.58, tip_z + 0.26), 0.05, mats[(i + 2) % 3], scale=(1.2, 0.85, 0.46), sub=1)
        for k in range(4):
            ang = i * 0.7 + k * 1.4
            cube(
                "leaflake" + str(i) + str(k),
                (tip_x + math.cos(ang) * 0.1, tip_y + math.sin(ang) * 0.1, tip_z + 0.08 + (k % 2) * 0.05),
                (0.07, 0.035, 0.012),
                mats[(i + k) % 3],
                rot=(0.4, ang, 0.3),
                bev=0.002,
            )
    ico("crown", (0.0, 0.02, 1.66), 0.2, leaf, scale=(1.15, 1.05, 0.78), sub=2)
    ico("crown2", (0.1, -0.08, 1.58), 0.14, leaf2, scale=(1.1, 1.0, 0.7), sub=2)
    join_all("oak")
    export("tree_oak")


def build_tree_dead():
    reset()
    bark = mat("bark", (0.22, 0.16, 0.14), roughness=0.85)
    rift = mat("rift", (0.35, 0.2, 0.55), emission=(0.3, 0.12, 0.55), emit=0.45, roughness=0.48)
    cyl("trunk", (0, 0, 0.58), 0.08, 1.16, bark, verts=8)
    cyl("b1", (0.22, 0.05, 1.08), 0.035, 0.58, bark, rot=(0.2, math.radians(60), 0.2), verts=6)
    cyl("b2", (-0.18, -0.08, 0.92), 0.03, 0.48, bark, rot=(-0.3, math.radians(-50), 0), verts=6)
    cyl("b3", (0.05, 0.16, 1.28), 0.025, 0.38, bark, rot=(0.8, 0.2, 0), verts=6)
    cyl("b4", (-0.08, 0.12, 1.18), 0.02, 0.28, bark, rot=(0.6, -0.4, 0.2), verts=5)
    ico("crystal", (0.1, 0, 0.36), 0.11, rift, sub=1)
    join_all("dead")
    export("tree_dead")


def build_bush():
    reset()
    leaf = mat("leaf", (0.16, 0.4, 0.15), roughness=0.74)
    leaf2 = mat("leaf2", (0.26, 0.5, 0.18), roughness=0.68)
    ico("a", (0, 0, 0.22), 0.26, leaf, scale=(1.22, 1.02, 0.72), sub=2)
    ico("b", (0.16, 0.06, 0.2), 0.17, leaf2, sub=2)
    ico("c", (-0.12, -0.05, 0.18), 0.14, leaf, sub=2)
    ico("d", (0.04, -0.14, 0.16), 0.12, leaf2, sub=2)
    ico("e", (-0.08, 0.12, 0.2), 0.11, leaf, sub=2)
    ico("f", (0.1, 0.1, 0.26), 0.09, leaf2, sub=2)
    ico("g", (-0.16, 0.08, 0.16), 0.08, leaf, sub=1)
    ico("h", (0.14, -0.1, 0.18), 0.07, leaf2, sub=1)
    ico("i", (0.0, 0.16, 0.24), 0.06, leaf, sub=1)
    join_all("bush")
    export("bush")


def build_rock():
    reset()
    rock = mat("rock", (0.42, 0.43, 0.4), roughness=0.88)
    moss = mat("moss", (0.22, 0.38, 0.18), roughness=0.8)
    ico("rock", (0, 0, 0.2), 0.32, rock, scale=(1.28, 0.92, 0.66), sub=2)
    ico("chip", (0.22, 0.08, 0.12), 0.15, rock, scale=(1, 0.8, 0.6), sub=2)
    ico("moss", (-0.08, 0.05, 0.28), 0.13, moss, scale=(1.1, 0.8, 0.4), sub=2)
    ico("chip2", (-0.18, -0.1, 0.1), 0.1, rock, scale=(1.1, 0.7, 0.5), sub=2)
    ico("chip3", (0.08, -0.16, 0.08), 0.08, rock, scale=(0.9, 0.8, 0.45), sub=2)
    ico("moss2", (0.12, -0.04, 0.26), 0.09, moss, scale=(1.0, 0.7, 0.35), sub=1)
    ico("chip4", (-0.06, 0.16, 0.1), 0.07, rock, scale=(1.0, 0.75, 0.42), sub=1)
    join_all("rock")
    export("rock")


def build_lantern():
    reset()
    wood = mat("wood", (0.28, 0.14, 0.06), roughness=0.58)
    red = mat("red", (0.72, 0.12, 0.08), roughness=0.38, emission=(0.85, 0.16, 0.05), emit=0.85)
    gold = mat("gold", (0.76, 0.56, 0.16), metallic=0.52, roughness=0.32)
    cyl("pole", (0, 0, 0.58), 0.035, 1.16, wood, verts=8)
    cube("arm", (0.16, 0, 1.1), (0.18, 0.03, 0.03), wood, bev=0.003)
    cyl("lamp", (0.32, 0, 0.92), 0.11, 0.2, red, verts=12)
    cube("cap", (0.32, 0, 1.05), (0.13, 0.13, 0.03), gold, bev=0.003)
    cube("base", (0.32, 0, 0.8), (0.12, 0.12, 0.025), gold, bev=0.003)
    join_all("lantern")
    export("lantern")


def build_flower():
    reset()
    stem = mat("stem", (0.16, 0.38, 0.14), roughness=0.7)
    petal = mat("petal", (0.94, 0.22, 0.4), roughness=0.4)
    petal2 = mat("petal2", (0.98, 0.84, 0.18), roughness=0.4)
    heart = mat("heart", (0.95, 0.86, 0.3), roughness=0.4)
    blooms = ((-0.06, 0.02, petal), (0.07, -0.03, petal2), (0.0, 0.06, petal), (-0.02, -0.07, petal2), (0.05, 0.05, petal))
    for i, (x, y, m) in enumerate(blooms):
        cyl("stem" + str(i), (x, y, 0.1), 0.008, 0.2, stem, verts=8)
        for p in range(8):
            ang = p * math.tau / 8
            sphere("petal", (x + math.cos(ang) * 0.042, y + math.sin(ang) * 0.042, 0.24), 0.022, m, seg=8)
        sphere("heart" + str(i), (x, y, 0.225), 0.014, heart, seg=8)
        sphere("leaf" + str(i), (x + 0.03, y, 0.12), 0.02, stem, scale=(1.4, 0.5, 0.3), seg=8)
    join_all("flower")
    export("flower")


def build_pebble():
    reset()
    rock = mat("rock", (0.46, 0.44, 0.38), roughness=0.86)
    rock2 = mat("rock2", (0.38, 0.4, 0.36), roughness=0.88)
    ico("a", (0, 0, 0.05), 0.07, rock, scale=(1.2, 0.9, 0.55), sub=2)
    ico("b", (0.1, 0.04, 0.04), 0.05, rock2, scale=(1, 0.8, 0.5), sub=2)
    ico("c", (-0.08, 0.05, 0.035), 0.04, rock, scale=(1.1, 0.7, 0.45), sub=2)
    ico("d", (0.04, -0.07, 0.03), 0.03, rock2, scale=(1.1, 0.8, 0.4), sub=2)
    ico("e", (-0.03, 0.08, 0.028), 0.025, rock, scale=(1, 0.7, 0.4), sub=2)
    join_all("pebble")
    export("pebble")


def build_grass():
    reset()
    blade = mat("blade", (0.16, 0.5, 0.14), roughness=0.64)
    blade2 = mat("blade2", (0.34, 0.62, 0.16), roughness=0.6)
    blades = []
    for i in range(28):
        ang = i * 0.7
        blades.append((
            math.cos(ang) * (0.02 + (i % 5) * 0.012),
            math.sin(ang) * (0.02 + (i % 4) * 0.012),
            0.22 + (i % 6) * 0.036,
            blade if i % 2 == 0 else blade2,
        ))
    for i, (x, y, h, m) in enumerate(blades):
        cone("g" + str(i), (x, y, h * 0.5), 0.022, h, m, rot=(0.18 * ((i % 5) - 2), 0.12 * (i % 3), 0), verts=6)
    join_all("grass")
    export("grass")


def build_path():
    reset()
    stone = mat("stone", (0.68, 0.58, 0.4), roughness=0.7)
    dark = mat("dark", (0.22, 0.16, 0.1), roughness=0.84)
    edge = mat("edge", (0.5, 0.38, 0.22), roughness=0.68)
    cube("bed", (0, 0, 0.025), (0.49, 0.49, 0.025), dark, bev=0.004)
    stones = (
        (-0.24, -0.22, 0.2, 0.16, 0.12),
        (0.04, -0.24, 0.22, 0.15, -0.08),
        (0.26, -0.16, 0.16, 0.18, 0.18),
        (-0.22, 0.02, 0.18, 0.2, -0.14),
        (0.02, 0.0, 0.2, 0.18, 0.06),
        (0.26, 0.06, 0.16, 0.16, -0.1),
        (-0.2, 0.24, 0.2, 0.15, 0.1),
        (0.08, 0.24, 0.22, 0.16, -0.16),
    )
    extra = (
        (-0.08, -0.1, 0.1, 0.08, 0.2),
        (0.14, -0.08, 0.09, 0.09, -0.3),
        (-0.12, 0.12, 0.11, 0.08, 0.12),
        (0.16, 0.14, 0.08, 0.1, -0.18),
        (0.0, 0.12, 0.09, 0.07, 0.4),
        (-0.3, -0.04, 0.08, 0.09, -0.22),
        (0.3, -0.02, 0.08, 0.08, 0.16),
        (0.0, -0.32, 0.1, 0.07, 0.08),
        (-0.28, 0.16, 0.07, 0.08, 0.28),
        (0.28, 0.18, 0.07, 0.07, -0.24),
        (-0.3, -0.28, 0.08, 0.07, 0.14),
        (0.3, -0.3, 0.07, 0.08, -0.18),
        (0.12, 0.3, 0.08, 0.06, 0.22),
        (-0.14, 0.3, 0.07, 0.07, -0.12),
    )
    for i, (x, y, w, d, yaw) in enumerate(stones + extra):
        cube("cobble" + str(i), (x, y, 0.07), (w, d, 0.04), stone if i % 2 == 0 else edge, rot=(0, 0, yaw), bev=0.008)
        if i % 2 == 0:
            sphere("chip" + str(i), (x + 0.03, y - 0.02, 0.09), 0.018, dark, seg=8)
        if i % 3 == 0:
            sphere("moss" + str(i), (x - 0.02, y + 0.03, 0.085), 0.022, edge, scale=(1.3, 1.0, 0.35), seg=8)
    join_all("path", smooth=False)
    export("path_tile")


if __name__ == "__main__":
    builders = [
        build_repeater, build_arcane, build_plasma, build_frost, build_beacon,
        build_hero_guanyu, build_hero_jaina, build_hero_zhuge,
        build_enemy_yellow, build_enemy_orc, build_enemy_mite, build_enemy_iron,
        build_enemy_mage, build_enemy_beast, build_enemy_dong,
        build_portal, build_fortress, build_tree, build_tree_oak, build_tree_dead,
        build_bush, build_rock, build_lantern, build_flower, build_pebble, build_grass, build_path,
    ]
    for fn in builders:
        fn()
    print("done", len(builders))
