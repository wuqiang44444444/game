"""Generate stylized 3D assets for 裂隙守城."""
import math
import os
import bpy
import bmesh
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models")
os.makedirs(OUT, exist_ok=True)


def reset():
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


def make_painted_image(name, color, kind, size=192):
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
                plank = y // 18
                shade = 0.78 + 0.28 * math.sin(x * 0.28 + plank * 1.7 + n * 2.2) + (n2 - 0.5) * 0.16
                if y % 18 < 2:
                    shade *= 0.62
                if n3 > 0.93:
                    shade *= 0.7
            elif kind == "stone":
                cell_x, cell_y = 22, 16
                shade = 0.74 + n * 0.28 + ((x // cell_x) + (y // cell_y)) % 2 * 0.1
                if x % cell_x < 2 or y % cell_y < 2:
                    shade *= 0.52
                if n3 > 0.88:
                    shade *= 0.78
            elif kind == "leaf":
                shade = 0.7 + n * 0.42
                if n2 > 0.72:
                    shade *= 0.68
                if (x + y * 3) % 17 < 2:
                    shade = min(1.25, shade + 0.18)
            elif kind == "metal":
                shade = 0.78 + n * 0.22
                if y % 16 < 2 or x % 20 < 2:
                    shade *= 0.58
                if 3 <= (x % 20) <= 5 and 3 <= (y % 16) <= 5:
                    shade = min(1.28, shade + 0.28)
                if x % 20 > 16:
                    shade = min(1.22, shade + 0.16)
            elif kind == "cloth":
                shade = 0.76 + 0.22 * math.sin(x * 0.22) * math.sin(y * 0.18) + n * 0.12
                if y % 24 < 3:
                    shade *= 0.62
                if x % 28 < 2:
                    shade *= 0.78
            elif kind == "skin":
                shade = 0.9 + n * 0.12
                tint = [0.04 * (n2 - 0.5), -0.02 * n, -0.03 * n2]
            else:
                shade = 0.88 + n * 0.16
            i = (y * size + x) * 4
            pixels[i] = max(0.0, min(1.0, color[0] * shade + tint[0]))
            pixels[i + 1] = max(0.0, min(1.0, color[1] * shade + tint[1]))
            pixels[i + 2] = max(0.0, min(1.0, color[2] * shade + tint[2]))
            pixels[i + 3] = 1.0
    img.pixels = pixels
    img.pack()
    return img


def mat(name, color, metallic=0.0, roughness=0.55, emission=None, emit=0.0):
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
    return m


def link(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


def bevel(obj, width=0.02, segments=2):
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


def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=18):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def cone(name, loc, r1, depth, material, rot=(0, 0, 0), verts=12, r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def sphere(name, loc, radius, material, scale=(1, 1, 1), seg=18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=12, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def ico(name, loc, radius, material, scale=(1, 1, 1), sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        location=loc, rotation=rot, major_radius=major, minor_radius=minor,
        major_segments=28, minor_segments=12,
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
    cube(name, loc, (w, d, 0.045), material, bev=0.008)
    cube(name + "_mid", (loc[0], loc[1], loc[2] + rise * 0.45), (w * 0.72, d * 0.62, 0.04), material, bev=0.006)
    cube(name + "_ridge", (loc[0], loc[1], loc[2] + rise), (w * 0.16, d * 0.78, 0.045), material, bev=0.006)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cube(
            name + "_eave",
            (loc[0] + sx * w * 0.96, loc[1] + sy * d * 0.96, loc[2] + rise * 0.42),
            (0.07, 0.07, 0.035),
            material,
            rot=(sy * 0.55, -sx * 0.55, 0),
            bev=0.006,
        )
        cyl(name + "_tile", (loc[0] + sx * w * 0.42, loc[1], loc[2] + 0.03), 0.035, d * 1.7, material, rot=(math.radians(90), 0, 0), verts=8)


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


def face(prefix, z, skin, brow, lip, eye_z=0.02):
    white = mat(prefix + "white", (0.96, 0.95, 0.92), roughness=0.28)
    dark = mat(prefix + "pupil", (0.04, 0.03, 0.03), roughness=0.25)
    sphere(prefix + "eye_l", (-0.052, 0.128, z + eye_z), 0.03, white, seg=12)
    sphere(prefix + "eye_r", (0.052, 0.128, z + eye_z), 0.03, white, seg=12)
    sphere(prefix + "pup_l", (-0.052, 0.152, z + eye_z), 0.015, dark, seg=8)
    sphere(prefix + "pup_r", (0.052, 0.152, z + eye_z), 0.015, dark, seg=8)
    cube(prefix + "brow_l", (-0.055, 0.13, z + eye_z + 0.038), (0.04, 0.012, 0.01), brow, rot=(0, 0, 0.15), bev=0.002)
    cube(prefix + "brow_r", (0.055, 0.13, z + eye_z + 0.038), (0.04, 0.012, 0.01), brow, rot=(0, 0, -0.15), bev=0.002)
    sphere(prefix + "nose", (0, 0.145, z - 0.01), 0.028, skin, scale=(0.7, 1.0, 0.85), seg=10)
    cube(prefix + "mouth", (0, 0.132, z - 0.055), (0.045, 0.012, 0.01), lip, bev=0.002)
    sphere(prefix + "ear_l", (-0.145, 0.0, z), 0.035, skin, scale=(0.45, 0.7, 1.0), seg=8)
    sphere(prefix + "ear_r", (0.145, 0.0, z), 0.035, skin, scale=(0.45, 0.7, 1.0), seg=8)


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
    cube("torso", (0, 0, 0.84 * h), (0.27 * s, 0.16 * s, 0.24 * h), cloth, bev=0.02)
    cube("chest", (0, 0.03, 0.92 * h), (0.25 * s, 0.15 * s, 0.13), accent, bev=0.012)
    cube("plackart", (0, 0.12, 0.9 * h), (0.16 * s, 0.04, 0.12), metal, bev=0.006)
    cyl("neck", (0, 0, 1.08 * h), 0.055 * s, 0.08 * h, skin, verts=10)
    sphere("head", (0, 0, face_z * h), 0.148 * s, skin, scale=(0.95, 1.02, 1.08))
    face("face", face_z * h, skin, brow, lip)
    cyl("arm_l", (-0.34 * s, 0, 0.82 * h), 0.058 * s, 0.38 * h, cloth, rot=(0, math.radians(18), 0), verts=12)
    cyl("arm_r", (0.34 * s, 0, 0.82 * h), 0.058 * s, 0.38 * h, cloth, rot=(0, math.radians(-18), 0), verts=12)
    sphere("hand_l", (-0.42 * s, 0.03, 0.6 * h), 0.052 * s, skin, seg=10)
    sphere("hand_r", (0.42 * s, 0.03, 0.6 * h), 0.052 * s, skin, seg=10)
    cube("shoulder_l", (-0.34 * s, 0, 1.05 * h), (0.16 * s, 0.18 * s, 0.09), accent, bev=0.01)
    cube("shoulder_r", (0.34 * s, 0, 1.05 * h), (0.16 * s, 0.18 * s, 0.09), accent, bev=0.01)
    sphere("pauldron_l", (-0.4 * s, 0, 1.1 * h), 0.16 * s, metal, scale=(1.45, 1.15, 0.82), seg=12)
    sphere("pauldron_r", (0.4 * s, 0, 1.1 * h), 0.16 * s, metal, scale=(1.45, 1.15, 0.82), seg=12)
    cube("bracer_l", (-0.4 * s, 0.02, 0.68 * h), (0.07 * s, 0.07 * s, 0.08), metal, bev=0.006)
    cube("bracer_r", (0.4 * s, 0.02, 0.68 * h), (0.07 * s, 0.07 * s, 0.08), metal, bev=0.006)
    pivot_at("leg_l", (-0.12 * s, 0, 0.52 * h))
    pivot_at("leg_r", (0.12 * s, 0, 0.52 * h))
    pivot_at("greave_l", (-0.12 * s, 0.01, 0.52 * h))
    pivot_at("greave_r", (0.12 * s, 0.01, 0.52 * h))
    pivot_at("boot_l", (-0.12 * s, 0.03, 0.52 * h))
    pivot_at("boot_r", (0.12 * s, 0.03, 0.52 * h))
    pivot_at("arm_l", (-0.3 * s, 0, 1.02 * h))
    pivot_at("arm_r", (0.3 * s, 0, 1.02 * h))
    pivot_at("hand_l", (-0.3 * s, 0, 1.02 * h))
    pivot_at("hand_r", (0.3 * s, 0, 1.02 * h))


def build_repeater():
    reset()
    stone = mat("stone", (0.48, 0.42, 0.33), roughness=0.82)
    wood = mat("wood", (0.42, 0.23, 0.09), roughness=0.58)
    dark = mat("darkwood", (0.16, 0.09, 0.04), roughness=0.52)
    red = mat("lacquer", (0.62, 0.08, 0.07), roughness=0.36)
    gold = mat("gold", (0.8, 0.6, 0.16), metallic=0.7, roughness=0.3)
    tile = mat("tile", (0.42, 0.16, 0.12), roughness=0.48)
    iron = mat("iron", (0.46, 0.46, 0.48), metallic=0.28, roughness=0.36)
    cube("plinth", (0, 0, 0.08), (0.86, 0.86, 0.08), stone, bev=0.018)
    cube("base", (0, 0, 0.24), (0.68, 0.68, 0.1), stone, bev=0.014)
    cube("step", (0, 0.42, 0.1), (0.28, 0.16, 0.08), stone, bev=0.01)
    for x, y in ((-0.42, -0.42), (0.42, -0.42), (-0.42, 0.42), (0.42, 0.42)):
        cyl("pillar", (x, y, 0.88), 0.058, 1.12, wood, verts=12)
        cube("cap", (x, y, 1.46), (0.1, 0.1, 0.05), gold, bev=0.006)
        cube("bracket", (x * 0.72, y * 0.72, 1.32), (0.14, 0.14, 0.035), red, bev=0.005)
    cube("deck", (0, 0, 0.5), (0.74, 0.74, 0.045), wood, bev=0.008)
    cube("rail_f", (0, 0.44, 0.66), (0.66, 0.03, 0.09), red, bev=0.005)
    cube("rail_b", (0, -0.44, 0.66), (0.66, 0.03, 0.09), red, bev=0.005)
    cube("rail_l", (-0.44, 0, 0.66), (0.03, 0.66, 0.09), red, bev=0.005)
    cube("rail_r", (0.44, 0, 0.66), (0.03, 0.66, 0.09), red, bev=0.005)
    roof("roof", (0, 0, 1.56), 1.02, 0.86, tile, rise=0.24)
    cube("ridge_gold", (0, 0, 1.82), (0.18, 0.7, 0.04), gold, bev=0.005)
    cube("banner", (-0.62, 0.08, 1.18), (0.018, 0.18, 0.32), red, bev=0.003)
    cube("stock", (0.06, 0.04, 0.8), (0.42, 0.07, 0.05), dark, bev=0.006)
    cube("prod", (0.3, 0.04, 0.8), (0.045, 0.5, 0.03), iron, bev=0.004)
    cube("mag", (0.0, 0.04, 0.92), (0.18, 0.09, 0.08), wood, bev=0.006)
    for i in range(4):
        cyl("bolt", (0.48, 0.04, 0.74 + i * 0.028), 0.012, 0.32, iron, rot=(0, math.radians(90), 0), verts=6)
    join_all("repeater", smooth=False)
    export("tower_repeater")


def build_arcane():
    reset()
    stone = mat("stone", (0.3, 0.24, 0.4), roughness=0.68)
    dark = mat("dark", (0.12, 0.09, 0.2), roughness=0.58)
    crystal = mat("crystal", (0.48, 0.24, 0.92), metallic=0.1, roughness=0.16, emission=(0.4, 0.16, 0.95), emit=1.15)
    glow = mat("glow", (0.78, 0.58, 1.0), emission=(0.62, 0.36, 1.0), emit=1.7, roughness=0.18)
    gold = mat("gold", (0.74, 0.56, 0.2), metallic=0.66, roughness=0.32)
    cyl("plinth", (0, 0, 0.1), 0.74, 0.2, dark, verts=10)
    cyl("step", (0, 0, 0.24), 0.58, 0.1, stone, verts=10)
    cyl("shaft", (0, 0, 0.92), 0.32, 1.28, stone, verts=12)
    for z in (0.48, 0.88, 1.28):
        torus("band", (0, 0, z), 0.34, 0.032, gold)
        cube("rune", (0, 0.33, z), (0.08, 0.03, 0.1), glow, bev=0.004)
    cube("window", (0, 0.32, 0.95), (0.12, 0.04, 0.2), glow, bev=0.005)
    cone("spire", (0, 0, 1.92), 0.26, 0.72, crystal, verts=6)
    ico("core", (0, 0, 1.58), 0.17, glow, sub=2)
    for a in (0.0, 2.1, 4.2):
        cone("shard", (math.cos(a) * 0.3, math.sin(a) * 0.3, 1.74), 0.075, 0.46, crystal, rot=(0.42, 0, a), verts=5)
    torus("orbit", (0, 0, 1.48), 0.54, 0.022, gold, rot=(math.radians(68), 0.25, 0))
    torus("orbit2", (0, 0, 1.62), 0.42, 0.016, crystal, rot=(math.radians(110), -0.2, 0.4))
    join_all("arcane")
    export("tower_arcane")


def build_plasma():
    reset()
    metal = mat("metal", (0.42, 0.5, 0.56), metallic=0.28, roughness=0.34)
    dark = mat("dark", (0.16, 0.2, 0.24), metallic=0.22, roughness=0.38)
    cyan = mat("cyan", (0.15, 0.82, 0.96), metallic=0.12, roughness=0.22, emission=(0.18, 0.86, 1.0), emit=1.15)
    panel = mat("panel", (0.5, 0.58, 0.64), metallic=0.22, roughness=0.34)
    cyl("foot", (0, 0, 0.07), 0.7, 0.14, dark, verts=12)
    for a in (0.4, 2.5, 4.6):
        cube("leg", (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.22), (0.1, 0.1, 0.18), metal, bev=0.01)
    cyl("base", (0, 0, 0.38), 0.4, 0.28, metal, verts=16)
    cyl("housing", (0, 0, 0.7), 0.34, 0.36, panel, verts=16)
    cyl("coil", (0, 0, 1.02), 0.2, 0.24, cyan, verts=16)
    torus("ring_a", (0, 0, 0.94), 0.28, 0.028, cyan)
    torus("ring_b", (0, 0, 1.1), 0.28, 0.028, cyan)
    cyl("barrel", (0.62, 0, 0.74), 0.1, 0.92, metal, rot=(0, math.radians(90), 0), verts=14)
    cyl("sleeve", (0.42, 0, 0.74), 0.14, 0.2, dark, rot=(0, math.radians(90), 0), verts=12)
    cyl("muzzle", (1.12, 0, 0.74), 0.14, 0.16, cyan, rot=(0, math.radians(90), 0), verts=14)
    cube("fin_l", (0.2, 0.28, 0.78), (0.22, 0.04, 0.16), metal, bev=0.006)
    cube("fin_r", (0.2, -0.28, 0.78), (0.22, 0.04, 0.16), metal, bev=0.006)
    cube("sight", (0.08, 0, 1.02), (0.08, 0.08, 0.1), dark, bev=0.006)
    for x in (-0.4, 0.4):
        cube("vent", (x, 0, 0.58), (0.05, 0.26, 0.18), dark, bev=0.006)
        for i in range(3):
            cube("slat", (x, 0, 0.5 + i * 0.06), (0.06, 0.22, 0.015), metal, bev=0)
    cyl("antenna", (-0.22, -0.18, 1.22), 0.018, 0.42, metal, verts=8)
    sphere("tip", (-0.22, -0.18, 1.46), 0.04, cyan, seg=10)
    join_all("plasma")
    export("tower_plasma")


def build_frost():
    reset()
    stone = mat("stone", (0.3, 0.38, 0.44), roughness=0.68)
    wood = mat("wood", (0.3, 0.2, 0.12), roughness=0.68)
    ice = mat("ice", (0.72, 0.94, 1.0), metallic=0.04, roughness=0.16, emission=(0.42, 0.82, 1.0), emit=0.95)
    deep = mat("deep", (0.28, 0.62, 0.92), roughness=0.2, emission=(0.18, 0.5, 0.95), emit=0.7)
    bone = mat("bone", (0.84, 0.8, 0.68), roughness=0.48)
    cyl("plinth", (0, 0, 0.1), 0.62, 0.2, stone, verts=12)
    for a in range(6):
        ang = a * math.pi / 3
        ico("pebble", (math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.16), 0.08, stone, sub=1)
    cyl("totem", (0, 0, 0.72), 0.15, 1.05, wood, verts=12)
    torus("wrap", (0, 0, 0.7), 0.17, 0.025, ice)
    cube("mask", (0, 0.16, 0.98), (0.18, 0.06, 0.2), bone, bev=0.008)
    sphere("eye_l", (-0.05, 0.22, 1.02), 0.032, ice, seg=8)
    sphere("eye_r", (0.05, 0.22, 1.02), 0.032, ice, seg=8)
    cone("main", (0, 0, 1.86), 0.34, 1.28, ice, verts=6)
    cone("shard_a", (0.38, 0.1, 1.28), 0.16, 0.82, deep, rot=(0.35, 0.2, 0.4), verts=5)
    cone("shard_b", (-0.36, -0.14, 1.18), 0.15, 0.74, ice, rot=(-0.3, 0.15, -0.5), verts=5)
    cone("shard_c", (0.06, -0.38, 1.36), 0.13, 0.62, deep, rot=(-0.45, 0, 0), verts=5)
    cone("shard_d", (-0.1, 0.36, 1.42), 0.12, 0.56, ice, rot=(0.5, 0.1, 0.2), verts=5)
    torus("frost", (0, 0, 0.42), 0.42, 0.028, ice)
    join_all("frost")
    export("tower_frost")


def build_beacon():
    reset()
    stone = mat("stone", (0.44, 0.37, 0.28), roughness=0.78)
    wood = mat("wood", (0.38, 0.2, 0.08), roughness=0.62)
    red = mat("red", (0.64, 0.1, 0.08), roughness=0.42)
    gold = mat("gold", (0.8, 0.56, 0.16), metallic=0.55, roughness=0.32)
    fire = mat("fire", (1.0, 0.42, 0.08), emission=(1.0, 0.38, 0.05), emit=3.4, roughness=0.38)
    ember = mat("ember", (1.0, 0.72, 0.22), emission=(1.0, 0.55, 0.1), emit=2.1)
    cube("plinth", (0, 0, 0.08), (0.78, 0.78, 0.08), stone, bev=0.016)
    cyl("shaft", (0, 0, 0.78), 0.32, 1.28, stone, verts=12)
    cube("door", (0, 0.3, 0.42), (0.14, 0.04, 0.24), wood, bev=0.005)
    for z in (0.5, 1.05):
        torus("band", (0, 0, z), 0.33, 0.03, red)
    cube("platform", (0, 0, 1.5), (0.68, 0.68, 0.055), wood, bev=0.008)
    for x, y in ((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)):
        cyl("post", (x, y, 1.74), 0.035, 0.4, wood, verts=8)
    roof("cap", (0, 0, 2.02), 0.78, 0.78, gold, rise=0.16)
    cyl("bowl", (0, 0, 1.7), 0.22, 0.12, gold, verts=16)
    cone("flame", (0, 0, 2.02), 0.15, 0.42, fire, verts=8)
    sphere("ember", (0.05, 0.02, 2.16), 0.06, ember, seg=8)
    cube("banner", (0.46, 0, 1.28), (0.018, 0.2, 0.36), red, bev=0.003)
    join_all("beacon", smooth=False)
    export("tower_beacon")


def build_hero_guanyu():
    reset()
    cloth = mat("cloth", (0.08, 0.4, 0.24), roughness=0.48)
    gold = mat("gold", (0.86, 0.66, 0.18), metallic=0.28, roughness=0.34)
    skin = mat("skin", (0.78, 0.3, 0.22), roughness=0.46)
    hair = mat("hair", (0.06, 0.04, 0.03), roughness=0.62)
    blade = mat("blade", (0.86, 0.88, 0.9), metallic=0.28, roughness=0.3)
    person(cloth, gold, skin, gold, bulk=1.22, tall=1.16, face_z=1.2)
    cube("beard", (0, 0.16, 0.9), (0.09, 0.055, 0.36), hair, bev=0.006)
    cube("beard2", (0, 0.17, 0.7), (0.055, 0.04, 0.18), hair, bev=0.004)
    cube("helm", (0, 0, 1.46), (0.2, 0.2, 0.09), gold, bev=0.008)
    cube("helm_brim", (0, 0.02, 1.4), (0.24, 0.24, 0.03), gold, bev=0.004)
    cone("plume", (0, -0.04, 1.72), 0.07, 0.42, cloth, verts=8)
    cube("cape", (0, -0.3, 0.78), (0.46, 0.05, 0.7), cloth, bev=0.008)
    cube("sash", (0.02, 0.15, 0.7), (0.09, 0.035, 0.3), gold, bev=0.004)
    cyl("haft", (0.56, 0.08, 1.12), 0.038, 1.85, gold, rot=(0.06, 0, 0), verts=10)
    crescent("crescent", (0.7, 0.1, 1.92), blade, radius=0.34, thick=0.055, rot=(0.12, 0.08, 0.7))
    cube("hook", (0.56, 0.26, 1.78), (0.035, 0.12, 0.12), blade, rot=(0.35, 0, 0.15), bev=0.003)
    cone("spike", (0.56, 0.08, 2.08), 0.035, 0.18, blade, verts=6)
    export_rig("hero_guanyu")


def build_hero_jaina():
    reset()
    robe = mat("robe", (0.2, 0.4, 0.8), roughness=0.44)
    trim = mat("trim", (0.88, 0.92, 0.96), roughness=0.38)
    ice = mat("ice", (0.66, 0.9, 1.0), emission=(0.38, 0.76, 1.0), emit=1.35, roughness=0.16)
    skin = mat("skin", (0.93, 0.8, 0.7), roughness=0.44)
    hair = mat("hair", (0.92, 0.82, 0.4), roughness=0.38)
    person(robe, trim, skin, trim, bulk=0.98, tall=1.08, face_z=1.2)
    cone("skirt", (0, 0, 0.42), 0.42, 0.76, robe, verts=16, r2=0.22)
    sphere("hair", (0, -0.04, 1.36), 0.17, hair, scale=(1.08, 1.18, 0.88))
    cube("lock_l", (-0.12, 0.02, 1.18), (0.05, 0.05, 0.18), hair, bev=0.006)
    cube("lock_r", (0.12, 0.02, 1.18), (0.05, 0.05, 0.18), hair, bev=0.006)
    cube("mantle", (0, -0.02, 1.12), (0.34, 0.22, 0.08), trim, bev=0.008)
    cyl("staff", (0.52, 0.04, 1.05), 0.034, 1.72, trim, verts=10)
    ico("crystal", (0.52, 0.04, 1.98), 0.18, ice, sub=2)
    torus("halo", (0.52, 0.04, 1.98), 0.24, 0.02, ice)
    cube("mantle_wide", (0, -0.02, 1.14), (0.42, 0.26, 0.07), trim, bev=0.008)
    pivot_at("staff", (0.42, 0.03, 0.68))
    export_rig("hero_jaina")


def build_hero_zhuge():
    reset()
    robe = mat("robe", (0.84, 0.74, 0.4), roughness=0.46)
    white = mat("white", (0.93, 0.91, 0.84), roughness=0.4)
    skin = mat("skin", (0.9, 0.74, 0.58), roughness=0.46)
    ink = mat("ink", (0.08, 0.07, 0.06), roughness=0.52)
    feather = mat("feather", (0.96, 0.94, 0.88), roughness=0.48)
    person(robe, white, skin, ink, bulk=1.02, tall=1.1, face_z=1.2)
    cone("skirt", (0, 0, 0.4), 0.44, 0.78, robe, verts=16, r2=0.24)
    cube("beard", (0, 0.14, 1.04), (0.055, 0.04, 0.18), ink, bev=0.005)
    cube("hat", (0, 0, 1.48), (0.16, 0.16, 0.1), ink, bev=0.008)
    cube("hat_top", (0, 0, 1.66), (0.1, 0.1, 0.1), ink, bev=0.006)
    cube("ribbon", (0, -0.12, 1.42), (0.04, 0.08, 0.16), ink, bev=0.004)
    cube("fan", (0.62, 0.08, 1.12), (0.03, 0.58, 0.46), feather, rot=(0.12, 0, 0.15), bev=0.003)
    for i in range(7):
        cube("rib", (0.62, 0.08, 0.94 + i * 0.055), (0.016, 0.54, 0.014), ink, rot=(0.12, 0, 0.15), bev=0)
    cube("hat_brim", (0, 0, 1.4), (0.28, 0.28, 0.025), ink, bev=0.004)
    pivot_at("fan", (0.4, 0.03, 0.7))
    export_rig("hero_zhuge")


def build_enemy_yellow():
    reset()
    cloth = mat("cloth", (0.5, 0.34, 0.14), roughness=0.6)
    yellow = mat("yellow", (0.92, 0.74, 0.16), roughness=0.46)
    skin = mat("skin", (0.82, 0.62, 0.44), roughness=0.5)
    wood = mat("wood", (0.34, 0.2, 0.08), roughness=0.62)
    iron = mat("iron", (0.42, 0.42, 0.4), metallic=0.55, roughness=0.38)
    person(cloth, yellow, skin, wood, bulk=0.98, tall=0.98, face_z=1.18)
    cyl("turban", (0, 0, 1.34), 0.175, 0.13, yellow, verts=14)
    cube("wrap", (0.13, 0.02, 1.3), (0.08, 0.1, 0.08), yellow, bev=0.006)
    cyl("spear", (0.5, 0, 1.05), 0.028, 1.7, wood, verts=8)
    cone("tip", (0.5, 0, 1.96), 0.07, 0.26, iron, verts=6)
    cube("banner", (0.5, 0.02, 1.62), (0.02, 0.22, 0.28), yellow, bev=0.003)
    cube("rag", (-0.26, -0.14, 0.7), (0.1, 0.045, 0.28), cloth, bev=0.005)
    pivot_at("spear", (0.4, 0, 0.62))
    export_rig("enemy_yellow")


def build_enemy_orc():
    reset()
    skin = mat("skin", (0.24, 0.52, 0.18), roughness=0.56)
    leather = mat("leather", (0.28, 0.15, 0.07), roughness=0.66)
    iron = mat("iron", (0.44, 0.44, 0.42), metallic=0.66, roughness=0.34)
    tusk = mat("tusk", (0.92, 0.88, 0.72), roughness=0.36)
    hair = mat("hair", (0.1, 0.07, 0.04), roughness=0.68)
    person(leather, iron, skin, iron, bulk=1.3, tall=1.08, face_z=1.18)
    cone("tusk_l", (-0.07, 0.15, 1.22), 0.03, 0.16, tusk, rot=(math.radians(72), 0, 0), verts=6)
    cone("tusk_r", (0.07, 0.15, 1.22), 0.03, 0.16, tusk, rot=(math.radians(72), 0, 0), verts=6)
    cube("mohawk", (0, -0.02, 1.44), (0.055, 0.18, 0.12), hair, bev=0.006)
    cube("pauldron", (-0.46, 0, 1.16), (0.22, 0.22, 0.11), iron, bev=0.008)
    cube("pauldron_r", (0.46, 0, 1.16), (0.2, 0.2, 0.1), iron, bev=0.008)
    cyl("haft", (0.58, 0, 0.98), 0.04, 1.2, leather, verts=8)
    cube("axe_head", (0.58, 0, 1.54), (0.07, 0.56, 0.34), iron, bev=0.006)
    cube("axe_bit", (0.58, 0.3, 1.54), (0.04, 0.12, 0.28), iron, bev=0.004)
    pivot_at("haft", (0.42, 0, 0.7))
    pivot_at("axe_head", (0.42, 0, 0.7))
    export_rig("enemy_orc")


def build_enemy_mite():
    reset()
    shell = mat("shell", (0.1, 0.64, 0.8), metallic=0.42, roughness=0.26, emission=(0.08, 0.45, 0.7), emit=0.35)
    dark = mat("dark", (0.05, 0.15, 0.22), roughness=0.36)
    eye = mat("eye", (0.95, 0.18, 0.22), emission=(1.0, 0.12, 0.15), emit=1.6)
    glow = mat("glow", (0.4, 0.95, 1.0), emission=(0.3, 0.9, 1.0), emit=1.4)
    sphere("abdomen", (-0.12, 0, 0.28), 0.26, shell, scale=(1.4, 0.95, 0.75))
    sphere("thorax", (0.18, 0, 0.3), 0.18, dark, scale=(1.1, 0.9, 0.8))
    sphere("head", (0.38, 0, 0.32), 0.13, shell)
    sphere("eye_l", (0.46, 0.07, 0.38), 0.035, eye, seg=8)
    sphere("eye_r", (0.46, -0.07, 0.38), 0.035, eye, seg=8)
    cone("mand_l", (0.52, 0.06, 0.26), 0.025, 0.16, dark, rot=(math.radians(80), 0, 0.4), verts=6)
    cone("mand_r", (0.52, -0.06, 0.26), 0.025, 0.16, dark, rot=(math.radians(80), 0, -0.4), verts=6)
    sphere("sac", (-0.28, 0, 0.34), 0.1, glow, seg=10)
    for y in (-0.22, -0.08, 0.08, 0.22):
        cyl("leg", (0.02, y, 0.12), 0.025, 0.34, dark, rot=(0.75 if y > 0 else -0.75, 0.2, 0), verts=6)
        cone("claw", (0.02, y * 1.35, 0.02), 0.02, 0.08, dark, verts=5)
    export_rig("enemy_mite")


def build_enemy_iron():
    reset()
    metal = mat("metal", (0.54, 0.58, 0.62), metallic=0.9, roughness=0.26)
    dark = mat("dark", (0.16, 0.18, 0.22), metallic=0.78, roughness=0.34)
    core = mat("core", (0.25, 0.85, 1.0), emission=(0.15, 0.8, 1.0), emit=1.9)
    rust = mat("rust", (0.48, 0.28, 0.16), metallic=0.42, roughness=0.52)
    cyl("pelvis", (0, 0, 0.42), 0.22, 0.18, dark, verts=12)
    cyl("torso", (0, 0, 0.8), 0.28, 0.42, metal, verts=14)
    cube("plate", (0, 0.2, 0.84), (0.28, 0.05, 0.22), rust, bev=0.008)
    sphere("core", (0, 0.22, 0.82), 0.09, core, seg=12)
    cube("head", (0, 0, 1.24), (0.22, 0.2, 0.18), dark, bev=0.012)
    cube("visor", (0, 0.18, 1.24), (0.16, 0.035, 0.05), core, bev=0.003)
    cyl("arm_l", (-0.46, 0, 0.82), 0.1, 0.42, metal, verts=12)
    cyl("arm_r", (0.46, 0, 0.82), 0.1, 0.42, metal, verts=12)
    sphere("joint_l", (-0.46, 0, 1.04), 0.11, dark, seg=10)
    sphere("joint_r", (0.46, 0, 1.04), 0.11, dark, seg=10)
    cube("fist_l", (-0.46, 0.02, 0.5), (0.14, 0.14, 0.12), dark, bev=0.008)
    cube("fist_r", (0.46, 0.02, 0.5), (0.14, 0.14, 0.12), dark, bev=0.008)
    cyl("leg_l", (-0.16, 0, 0.22), 0.09, 0.28, dark, verts=10)
    cyl("leg_r", (0.16, 0, 0.22), 0.09, 0.28, dark, verts=10)
    cube("foot_l", (-0.16, 0.04, 0.06), (0.12, 0.16, 0.05), metal, bev=0.006)
    cube("foot_r", (0.16, 0.04, 0.06), (0.12, 0.16, 0.05), metal, bev=0.006)
    pivot_at("leg_l", (-0.16, 0, 0.4))
    pivot_at("leg_r", (0.16, 0, 0.4))
    pivot_at("arm_l", (-0.46, 0, 1.04))
    pivot_at("arm_r", (0.46, 0, 1.04))
    cube("shoulder_l", (-0.5, 0, 1.08), (0.18, 0.2, 0.1), metal, bev=0.008)
    cube("shoulder_r", (0.5, 0, 1.08), (0.18, 0.2, 0.1), metal, bev=0.008)
    export_rig("enemy_iron")


def build_enemy_mage():
    reset()
    robe = mat("robe", (0.36, 0.16, 0.58), roughness=0.46)
    glow = mat("glow", (0.74, 0.42, 1.0), emission=(0.6, 0.3, 1.0), emit=1.6)
    skin = mat("skin", (0.7, 0.58, 0.76), roughness=0.46)
    dark = mat("dark", (0.1, 0.07, 0.16), roughness=0.48)
    person(robe, glow, skin, dark, bulk=0.96, tall=1.02, face_z=1.18)
    cone("skirt", (0, 0, 0.4), 0.38, 0.74, robe, verts=14, r2=0.2)
    cone("hood", (0, -0.02, 1.4), 0.22, 0.36, robe, verts=12)
    cyl("staff", (0.5, 0.02, 1.02), 0.03, 1.62, dark, verts=8)
    ico("orb", (0.5, 0.02, 1.9), 0.18, glow, sub=2)
    sphere("float", (-0.32, 0.1, 1.42), 0.09, glow, seg=10)
    pivot_at("staff", (0.4, 0.02, 0.64))
    export_rig("enemy_mage")


def build_enemy_beast():
    reset()
    hide = mat("hide", (0.5, 0.26, 0.12), roughness=0.66)
    dark = mat("dark", (0.22, 0.1, 0.05), roughness=0.6)
    horn = mat("horn", (0.88, 0.8, 0.56), roughness=0.36)
    iron = mat("iron", (0.36, 0.34, 0.32), metallic=0.6, roughness=0.38)
    eye = mat("eye", (0.9, 0.2, 0.1), emission=(0.8, 0.15, 0.05), emit=0.8)
    sphere("body", (0, 0, 0.74), 0.54, hide, scale=(1.5, 0.98, 0.92))
    sphere("hump", (-0.1, 0, 1.05), 0.28, dark, scale=(1.2, 0.9, 0.7))
    sphere("head", (0.74, 0, 0.9), 0.3, dark)
    sphere("snout", (0.98, 0, 0.82), 0.14, hide, scale=(1.2, 0.8, 0.7))
    sphere("eye_l", (0.94, 0.12, 1.0), 0.045, eye, seg=8)
    sphere("eye_r", (0.94, -0.12, 1.0), 0.045, eye, seg=8)
    cone("horn_l", (0.8, 0.2, 1.2), 0.07, 0.46, horn, rot=(0.35, 0.25, 0), verts=8)
    cone("horn_r", (0.8, -0.2, 1.2), 0.07, 0.46, horn, rot=(0.35, -0.25, 0), verts=8)
    cube("plate", (0.05, 0, 1.08), (0.42, 0.44, 0.08), iron, bev=0.01)
    cyl("tail", (-0.7, 0, 0.7), 0.05, 0.4, dark, rot=(0, math.radians(70), 0), verts=8)
    for x, y in ((-0.4, 0.32), (0.3, 0.32), (-0.4, -0.32), (0.3, -0.32)):
        cyl("leg", (x, y, 0.28), 0.1, 0.54, dark, verts=10)
        cube("hoof", (x, y, 0.05), (0.13, 0.15, 0.05), iron, bev=0.006)
    export_rig("enemy_beast")


def build_enemy_dong():
    reset()
    armor = mat("armor", (0.5, 0.1, 0.12), metallic=0.58, roughness=0.32)
    gold = mat("gold", (0.86, 0.64, 0.18), metallic=0.28, roughness=0.34)
    skin = mat("skin", (0.72, 0.48, 0.36), roughness=0.46)
    void = mat("void", (0.42, 0.12, 0.68), emission=(0.52, 0.12, 0.88), emit=1.2)
    dark = mat("dark", (0.16, 0.08, 0.1), roughness=0.48)
    person(armor, gold, skin, gold, bulk=1.5, tall=1.3, face_z=1.2)
    cube("crown", (0, 0, 1.74), (0.28, 0.28, 0.09), gold, bev=0.008)
    cone("spike", (0, 0, 1.94), 0.06, 0.24, gold, verts=6)
    ico("void", (0, 0.28, 1.14), 0.15, void, sub=2)
    cube("cape", (0, -0.4, 0.95), (0.62, 0.055, 0.84), armor, bev=0.01)
    cyl("haft", (0.68, 0, 1.12), 0.042, 1.35, dark, verts=8)
    cube("axe", (0.68, 0, 1.78), (0.07, 0.58, 0.38), dark, bev=0.006)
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
    cube("base", (0, 0, 0.1), (1.25, 0.55, 0.1), dark, bev=0.012)
    cube("step", (0, 0.28, 0.06), (0.7, 0.22, 0.06), stone, bev=0.008)
    cyl("pillar_l", (-0.88, 0, 0.9), 0.16, 1.5, stone, verts=10)
    cyl("pillar_r", (0.88, 0, 0.9), 0.16, 1.5, stone, verts=10)
    cube("cap_l", (-0.88, 0, 1.7), (0.26, 0.26, 0.08), gold, bev=0.008)
    cube("cap_r", (0.88, 0, 1.7), (0.26, 0.26, 0.08), gold, bev=0.008)
    torus("ring", (0, 0, 1.18), 0.8, 0.1, stone, rot=(math.radians(90), 0, 0))
    torus("inner", (0, 0, 1.18), 0.6, 0.032, cyan, rot=(math.radians(90), 0, 0))
    sphere("core", (0, 0, 1.18), 0.28, rift)
    for a in range(8):
        ang = a * math.pi / 4
        cube("rune", (math.cos(ang) * 0.8, 0.08, 1.18 + math.sin(ang) * 0.8), (0.055, 0.03, 0.055), cyan, bev=0.003)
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
    cube("wall", (0, 0, 0.72), (1.4, 0.58, 0.72), stone, bev=0.016)
    for x in (-1.15, -0.72, -0.28, 0.28, 0.72, 1.15):
        cube("merlon", (x, 0, 1.52), (0.16, 0.52, 0.14), stone, bev=0.008)
    cube("gate", (0, 0.52, 0.5), (0.34, 0.06, 0.48), red, bev=0.008)
    cube("lintel", (0, 0.54, 1.02), (0.46, 0.08, 0.08), gold, bev=0.006)
    roof("roof", (0, 0, 1.78), 1.62, 0.9, tile, rise=0.22)
    cube("ridge_gold", (0, 0, 2.02), (0.2, 0.78, 0.04), gold, bev=0.005)
    cyl("tower_l", (-1.4, 0, 1.1), 0.32, 2.1, stone, verts=10)
    cyl("tower_r", (1.4, 0, 1.1), 0.32, 2.1, stone, verts=10)
    roof("cap_l", (-1.4, 0, 2.28), 0.52, 0.52, gold, rise=0.14)
    roof("cap_r", (1.4, 0, 2.28), 0.52, 0.52, gold, rise=0.14)
    sphere("core", (0, 0.3, 1.3), 0.12, cyan)
    cube("banner_l", (-0.7, 0.42, 1.18), (0.018, 0.16, 0.32), red, bev=0.003)
    cube("banner_r", (0.7, 0.42, 1.18), (0.018, 0.16, 0.32), red, bev=0.003)
    cube("step", (0, 0.72, 0.08), (0.55, 0.24, 0.08), dark, bev=0.008)
    join_all("fortress", smooth=False)
    export("fortress")


def build_tree():
    reset()
    bark = mat("bark", (0.34, 0.2, 0.1), roughness=0.82)
    leaf = mat("leaf", (0.18, 0.46, 0.16), roughness=0.7)
    leaf2 = mat("leaf2", (0.26, 0.54, 0.2), roughness=0.66)
    cyl("trunk", (0, 0, 0.7), 0.1, 1.4, bark, verts=8)
    tiers = ((0.78, 0.62, 8), (1.12, 0.5, 7), (1.44, 0.38, 6), (1.72, 0.26, 5))
    for ti, (z, radius, count) in enumerate(tiers):
        cone("fan" + str(ti), (0, 0, z), radius, 0.22, leaf if ti % 2 == 0 else leaf2, verts=8, r2=radius * 0.18)
        for i in range(count):
            ang = i * math.tau / count + ti * 0.4
            cyl(
                "branch",
                (math.cos(ang) * radius * 0.42, math.sin(ang) * radius * 0.42, z - 0.04),
                0.02,
                radius * 0.85,
                bark,
                rot=(math.sin(ang) * 1.15, math.cos(ang) * 1.15, 0),
                verts=5,
            )
            cone(
                "needle",
                (math.cos(ang) * radius * 0.78, math.sin(ang) * radius * 0.78, z + 0.02),
                0.09,
                0.34,
                leaf2 if i % 2 == 0 else leaf,
                rot=(math.sin(ang) * 1.2, -math.cos(ang) * 1.2, 0),
                verts=5,
            )
    cone("tip", (0, 0, 2.02), 0.1, 0.36, leaf2, verts=6)
    join_all("tree")
    export("tree")


def build_tree_oak():
    reset()
    bark = mat("bark", (0.36, 0.22, 0.1), roughness=0.8)
    leaf = mat("leaf", (0.22, 0.5, 0.16), roughness=0.68)
    leaf2 = mat("leaf2", (0.32, 0.58, 0.18), roughness=0.64)
    cyl("trunk", (0, 0, 0.62), 0.13, 1.24, bark, verts=10)
    branches = (
        (0.38, 0.08, 1.12, 0.7, 0.35, 0.62),
        (-0.34, -0.1, 1.05, -0.65, -0.25, 0.58),
        (0.08, 0.36, 1.22, 0.2, 0.85, 0.55),
        (-0.1, -0.34, 1.16, -0.25, -0.8, 0.52),
        (0.22, -0.22, 1.34, 0.45, -0.4, 0.46),
    )
    for i, (x, y, z, rx, ry, length) in enumerate(branches):
        cyl("branch" + str(i), (x, y, z), 0.04, length, bark, rot=(ry, rx, 0), verts=6)
        tip_x = x + math.sin(rx) * length * 0.55
        tip_y = y + math.sin(ry) * length * 0.55
        tip_z = z + math.cos(rx) * length * 0.28
        ico("clump" + str(i), (tip_x, tip_y, tip_z + 0.12), 0.2, leaf if i % 2 == 0 else leaf2, scale=(1.15, 1.0, 0.72), sub=1)
        ico("leafbit" + str(i), (tip_x * 0.7, tip_y * 0.7, tip_z + 0.22), 0.13, leaf2 if i % 2 == 0 else leaf, scale=(1.05, 0.9, 0.7), sub=1)
    ico("crown", (0.0, 0.02, 1.62), 0.18, leaf, scale=(1.1, 1.0, 0.75), sub=1)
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
    ico("a", (0, 0, 0.22), 0.26, leaf, scale=(1.22, 1.02, 0.72), sub=1)
    ico("b", (0.16, 0.06, 0.2), 0.17, leaf2, sub=1)
    ico("c", (-0.12, -0.05, 0.18), 0.14, leaf, sub=1)
    join_all("bush")
    export("bush")


def build_rock():
    reset()
    rock = mat("rock", (0.42, 0.43, 0.4), roughness=0.88)
    moss = mat("moss", (0.22, 0.38, 0.18), roughness=0.8)
    ico("rock", (0, 0, 0.2), 0.32, rock, scale=(1.28, 0.92, 0.66), sub=1)
    ico("chip", (0.22, 0.08, 0.12), 0.15, rock, scale=(1, 0.8, 0.6), sub=1)
    ico("moss", (-0.08, 0.05, 0.28), 0.13, moss, scale=(1.1, 0.8, 0.4), sub=1)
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
    petal = mat("petal", (0.86, 0.28, 0.42), roughness=0.45)
    petal2 = mat("petal2", (0.92, 0.78, 0.22), roughness=0.45)
    heart = mat("heart", (0.95, 0.86, 0.3), roughness=0.4)
    for i, (x, y, m) in enumerate(((-0.06, 0.02, petal), (0.07, -0.03, petal2), (0.0, 0.06, petal))):
        cyl("stem" + str(i), (x, y, 0.1), 0.01, 0.2, stem, verts=5)
        for p in range(5):
            ang = p * math.tau / 5
            sphere("petal", (x + math.cos(ang) * 0.035, y + math.sin(ang) * 0.035, 0.22), 0.022, m, seg=6)
        sphere("heart" + str(i), (x, y, 0.225), 0.016, heart, seg=6)
    join_all("flower")
    export("flower")


def build_pebble():
    reset()
    rock = mat("rock", (0.46, 0.44, 0.38), roughness=0.86)
    rock2 = mat("rock2", (0.38, 0.4, 0.36), roughness=0.88)
    ico("a", (0, 0, 0.05), 0.07, rock, scale=(1.2, 0.9, 0.55), sub=1)
    ico("b", (0.1, 0.04, 0.04), 0.05, rock2, scale=(1, 0.8, 0.5), sub=1)
    ico("c", (-0.08, 0.05, 0.035), 0.04, rock, scale=(1.1, 0.7, 0.45), sub=1)
    join_all("pebble")
    export("pebble")


def build_grass():
    reset()
    blade = mat("blade", (0.2, 0.46, 0.16), roughness=0.7)
    blade2 = mat("blade2", (0.28, 0.52, 0.18), roughness=0.66)
    for i, (x, y, h, m) in enumerate((
        (0.0, 0.0, 0.22, blade),
        (0.06, 0.04, 0.18, blade2),
        (-0.05, 0.03, 0.16, blade),
        (0.03, -0.05, 0.2, blade2),
        (-0.04, -0.04, 0.14, blade),
    )):
        cone("g" + str(i), (x, y, h * 0.5), 0.025, h, m, rot=(0.15 * (i - 2), 0.1 * i, 0), verts=5)
    join_all("grass")
    export("grass")


def build_path():
    reset()
    stone = mat("stone", (0.52, 0.44, 0.32), roughness=0.76)
    dark = mat("dark", (0.34, 0.27, 0.18), roughness=0.8)
    edge = mat("edge", (0.46, 0.36, 0.22), roughness=0.7)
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
    for i, (x, y, w, d, yaw) in enumerate(stones):
        cube("cobble" + str(i), (x, y, 0.07), (w, d, 0.04), stone if i % 2 == 0 else edge, rot=(0, 0, yaw), bev=0.01)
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
