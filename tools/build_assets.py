"""Generate stylized 3D assets for 裂隙守城 and export GLB files."""
import math
import os
import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models")
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, metallic=0.0, roughness=0.55, emission=None, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def link(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
    return obj


def cube(name, loc, scale, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return link(obj, material)


def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def cone(name, loc, r1, depth, material, rot=(0, 0, 0), verts=12):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=0.0, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def sphere(name, loc, radius, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def ico(name, loc, radius, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(obj, material)


def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=major, minor_radius=minor, major_segments=20, minor_segments=8)
    obj = bpy.context.object
    obj.name = name
    return link(obj, material)


def join_all(name):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = (0, 0, 0)
    # Drop so the lowest point sits on z=0.
    bpy.context.view_layer.update()
    min_z = min((obj.matrix_world @ Vector(c)).z for c in obj.bound_box)
    obj.location.z -= min_z
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def export(name):
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
    )
    print("exported", path)


def build_repeater():
    reset()
    stone = mat("stone", (0.38, 0.34, 0.28), roughness=0.8)
    wood = mat("wood", (0.42, 0.24, 0.1), roughness=0.7)
    gold = mat("gold", (0.78, 0.58, 0.18), metallic=0.7, roughness=0.35)
    dark = mat("dark", (0.12, 0.1, 0.08), roughness=0.6)
    cube("base", (0, 0, 0.18), (0.72, 0.72, 0.18), stone)
    cube("deck", (0, 0, 0.48), (0.58, 0.58, 0.12), wood)
    for x, y in ((-0.42, -0.42), (0.42, -0.42), (-0.42, 0.42), (0.42, 0.42)):
        cube("post", (x, y, 0.95), (0.07, 0.07, 0.5), wood)
    cube("roof", (0, 0, 1.52), (0.78, 0.62, 0.08), gold, rot=(0.18, 0, 0))
    cube("ridge", (0, 0, 1.68), (0.18, 0.7, 0.08), gold)
    cube("bow", (0.15, 0, 0.78), (0.42, 0.08, 0.06), dark)
    cube("limb", (0.15, 0, 0.78), (0.06, 0.38, 0.05), dark)
    join_all("repeater")
    export("tower_repeater")


def build_arcane():
    reset()
    stone = mat("stone", (0.22, 0.18, 0.32), roughness=0.7)
    crystal = mat("crystal", (0.42, 0.22, 0.85), metallic=0.15, roughness=0.22, emission=(0.4, 0.2, 0.9), emit=0.8)
    glow = mat("glow", (0.7, 0.5, 1.0), emission=(0.55, 0.35, 1.0), emit=1.4, roughness=0.25)
    gold = mat("gold", (0.75, 0.58, 0.22), metallic=0.65, roughness=0.35)
    cyl("base", (0, 0, 0.16), 0.62, 0.32, stone, verts=8)
    cyl("shaft", (0, 0, 0.7), 0.28, 0.8, stone, verts=8)
    cone("crystal", (0, 0, 1.55), 0.32, 1.15, crystal, verts=6)
    ico("core", (0, 0, 1.35), 0.16, glow)
    torus("ring", (0, 0, 1.15), 0.48, 0.04, gold, rot=(math.radians(90), 0, 0))
    join_all("arcane")
    export("tower_arcane")


def build_plasma():
    reset()
    metal = mat("metal", (0.18, 0.24, 0.3), metallic=0.85, roughness=0.28)
    dark = mat("dark", (0.08, 0.1, 0.14), metallic=0.7, roughness=0.35)
    cyan = mat("cyan", (0.2, 0.85, 1.0), metallic=0.2, roughness=0.2, emission=(0.25, 0.9, 1.0), emit=3.5)
    cube("base", (0, 0, 0.16), (0.7, 0.7, 0.16), dark)
    cyl("body", (0, 0, 0.55), 0.38, 0.55, metal, verts=12)
    cube("barrel", (0.55, 0, 0.62), (0.5, 0.12, 0.12), metal)
    cyl("muzzle", (1.05, 0, 0.62), 0.1, 0.18, cyan, rot=(0, math.radians(90), 0), verts=12)
    sphere("cell", (0, 0, 0.95), 0.18, cyan)
    for a in (0, 2.1, 4.2):
        cube("fin", (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.55), (0.08, 0.18, 0.28), dark)
    join_all("plasma")
    export("tower_plasma")


def build_frost():
    reset()
    stone = mat("stone", (0.2, 0.32, 0.4), roughness=0.65)
    ice = mat("ice", (0.55, 0.85, 1.0), metallic=0.05, roughness=0.12, emission=(0.4, 0.8, 1.0), emit=1.6)
    deep = mat("deep", (0.25, 0.55, 0.85), roughness=0.2, emission=(0.2, 0.5, 0.9), emit=0.8)
    cyl("base", (0, 0, 0.12), 0.55, 0.24, stone, verts=10)
    cone("main", (0, 0, 1.05), 0.28, 1.5, ice, verts=6)
    cone("side_a", (0.28, 0.1, 0.7), 0.16, 0.9, deep, rot=(0.3, 0.2, 0), verts=5)
    cone("side_b", (-0.24, -0.16, 0.62), 0.14, 0.75, ice, rot=(-0.25, 0.15, 0), verts=5)
    join_all("frost")
    export("tower_frost")


def build_beacon():
    reset()
    wood = mat("wood", (0.4, 0.2, 0.08), roughness=0.72)
    stone = mat("stone", (0.35, 0.3, 0.24), roughness=0.8)
    fire = mat("fire", (1.0, 0.45, 0.1), emission=(1.0, 0.4, 0.05), emit=5.0, roughness=0.4)
    gold = mat("gold", (0.8, 0.55, 0.15), metallic=0.5, roughness=0.4)
    cube("base", (0, 0, 0.14), (0.62, 0.62, 0.14), stone)
    for x, y in ((-0.28, -0.28), (0.28, -0.28), (-0.28, 0.28), (0.28, 0.28)):
        cube("leg", (x, y, 0.85), (0.07, 0.07, 0.7), wood)
    cube("platform", (0, 0, 1.55), (0.55, 0.55, 0.08), wood)
    cyl("bowl", (0, 0, 1.72), 0.28, 0.16, gold, verts=12)
    cone("flame", (0, 0, 2.05), 0.18, 0.5, fire, verts=8)
    join_all("beacon")
    export("tower_beacon")


def humanoid(prefix, cloth, accent, skin, metal, weapon="none", bulk=1.0, tall=1.0):
    s = bulk
    h = tall
    cyl(prefix + "leg_l", (-0.12 * s, 0, 0.28 * h), 0.08 * s, 0.5 * h, cloth, verts=8)
    cyl(prefix + "leg_r", (0.12 * s, 0, 0.28 * h), 0.08 * s, 0.5 * h, cloth, verts=8)
    cube(prefix + "torso", (0, 0, 0.78 * h), (0.28 * s, 0.18 * s, 0.28 * h), cloth)
    cube(prefix + "belt", (0, 0, 0.58 * h), (0.3 * s, 0.2 * s, 0.05), accent)
    sphere(prefix + "head", (0, 0, 1.18 * h), 0.16 * s, skin)
    cyl(prefix + "arm_l", (-0.34 * s, 0, 0.78 * h), 0.06 * s, 0.42 * h, cloth, rot=(0, math.radians(12), 0), verts=8)
    cyl(prefix + "arm_r", (0.34 * s, 0, 0.78 * h), 0.06 * s, 0.42 * h, cloth, rot=(0, math.radians(-12), 0), verts=8)
    if weapon == "glaive":
        cyl("haft", (0.42, 0.05, 0.95), 0.03, 1.5, metal, rot=(0.15, 0, 0), verts=8)
        cube("blade", (0.5, 0.08, 1.7), (0.04, 0.28, 0.08), accent, rot=(0, 0, 0.4))
    elif weapon == "staff":
        cyl("staff", (0.38, 0.02, 0.9), 0.03, 1.45, metal, verts=8)
        ico("orb", (0.38, 0.02, 1.68), 0.12, accent)
    elif weapon == "fan":
        cube("fan", (0.4, 0.05, 0.95), (0.03, 0.28, 0.22), accent, rot=(0.2, 0, 0.3))
    elif weapon == "spear":
        cyl("spear", (0.36, 0, 0.9), 0.025, 1.35, metal, verts=8)
        cone("tip", (0.36, 0, 1.62), 0.05, 0.18, accent, verts=6)
    elif weapon == "axe":
        cyl("haft", (0.4, 0, 0.75), 0.035, 0.9, metal, verts=8)
        cube("axe", (0.4, 0, 1.2), (0.05, 0.22, 0.16), accent)


def build_hero_guanyu():
    reset()
    cloth = mat("cloth", (0.12, 0.45, 0.28), roughness=0.55)
    gold = mat("gold", (0.82, 0.62, 0.18), metallic=0.7, roughness=0.32)
    skin = mat("skin", (0.86, 0.68, 0.52), roughness=0.55)
    hair = mat("hair", (0.08, 0.07, 0.06), roughness=0.7)
    humanoid("gy", cloth, gold, skin, gold, weapon="glaive", bulk=1.15, tall=1.12)
    cube("pauldron_l", (-0.32, 0, 1.02), (0.14, 0.16, 0.08), gold)
    cube("pauldron_r", (0.32, 0, 1.02), (0.14, 0.16, 0.08), gold)
    cube("beard", (0, 0.12, 0.98), (0.08, 0.06, 0.22), hair)
    cube("helm", (0, 0, 1.36), (0.18, 0.18, 0.08), gold)
    join_all("guanyu")
    export("hero_guanyu")


def build_hero_jaina():
    reset()
    robe = mat("robe", (0.25, 0.48, 0.78), roughness=0.5)
    ice = mat("ice", (0.7, 0.9, 1.0), emission=(0.45, 0.8, 1.0), emit=2.2, roughness=0.2)
    skin = mat("skin", (0.9, 0.76, 0.66), roughness=0.5)
    hair = mat("hair", (0.85, 0.78, 0.45), roughness=0.45)
    humanoid("ja", robe, ice, skin, ice, weapon="staff", bulk=0.95, tall=1.05)
    cone("skirt", (0, 0, 0.42), 0.38, 0.7, robe, verts=10)
    sphere("hair", (0, -0.04, 1.28), 0.17, hair, scale=(1, 1.1, 0.8))
    join_all("jaina")
    export("hero_jaina")


def build_hero_zhuge():
    reset()
    robe = mat("robe", (0.78, 0.68, 0.38), roughness=0.5)
    white = mat("white", (0.9, 0.88, 0.8), roughness=0.45)
    skin = mat("skin", (0.88, 0.72, 0.58), roughness=0.5)
    ink = mat("ink", (0.12, 0.1, 0.08), roughness=0.6)
    humanoid("zg", robe, white, skin, ink, weapon="fan", bulk=1.0, tall=1.08)
    cone("skirt", (0, 0, 0.4), 0.4, 0.72, robe, verts=10)
    cube("hat", (0, 0, 1.42), (0.16, 0.16, 0.12), ink)
    cube("hat_top", (0, 0, 1.58), (0.1, 0.1, 0.08), ink)
    join_all("zhuge")
    export("hero_zhuge")


def build_enemy_yellow():
    reset()
    cloth = mat("cloth", (0.55, 0.38, 0.16), roughness=0.65)
    yellow = mat("yellow", (0.86, 0.7, 0.18), roughness=0.5)
    skin = mat("skin", (0.8, 0.62, 0.45), roughness=0.55)
    wood = mat("wood", (0.35, 0.22, 0.1), roughness=0.7)
    humanoid("yl", cloth, yellow, skin, wood, weapon="spear", bulk=0.95, tall=0.95)
    cyl("turban", (0, 0, 1.28), 0.18, 0.12, yellow, verts=10)
    join_all("yellow")
    export("enemy_yellow")


def build_enemy_orc():
    reset()
    skin = mat("skin", (0.28, 0.52, 0.22), roughness=0.6)
    leather = mat("leather", (0.28, 0.16, 0.08), roughness=0.7)
    iron = mat("iron", (0.45, 0.45, 0.42), metallic=0.6, roughness=0.4)
    tusk = mat("tusk", (0.9, 0.86, 0.7), roughness=0.4)
    humanoid("or", leather, iron, skin, iron, weapon="axe", bulk=1.25, tall=1.05)
    cone("tusk_l", (-0.08, 0.14, 1.18), 0.03, 0.12, tusk, rot=(math.radians(70), 0, 0), verts=6)
    cone("tusk_r", (0.08, 0.14, 1.18), 0.03, 0.12, tusk, rot=(math.radians(70), 0, 0), verts=6)
    join_all("orc")
    export("enemy_orc")


def build_enemy_mite():
    reset()
    shell = mat("shell", (0.15, 0.7, 0.85), metallic=0.35, roughness=0.3, emission=(0.1, 0.6, 0.8), emit=0.6)
    dark = mat("dark", (0.08, 0.2, 0.28), roughness=0.4)
    eye = mat("eye", (0.9, 0.2, 0.3), emission=(1.0, 0.15, 0.2), emit=2.0)
    sphere("body", (0, 0, 0.28), 0.28, shell, scale=(1.3, 0.9, 0.7))
    sphere("head", (0.28, 0, 0.3), 0.16, dark)
    sphere("eye_l", (0.38, 0.07, 0.36), 0.04, eye)
    sphere("eye_r", (0.38, -0.07, 0.36), 0.04, eye)
    for i, y in enumerate((-0.22, -0.08, 0.08, 0.22)):
        cyl("leg_l", (-0.05, y, 0.12), 0.03, 0.28, dark, rot=(0.6, 0, 0.4 if y < 0 else -0.4), verts=6)
    join_all("mite")
    export("enemy_mite")


def build_enemy_iron():
    reset()
    metal = mat("metal", (0.55, 0.58, 0.62), metallic=0.85, roughness=0.32)
    dark = mat("dark", (0.2, 0.22, 0.25), metallic=0.7, roughness=0.4)
    core = mat("core", (0.3, 0.85, 1.0), emission=(0.2, 0.8, 1.0), emit=2.5)
    cube("torso", (0, 0, 0.7), (0.38, 0.28, 0.38), metal)
    cube("head", (0, 0, 1.2), (0.24, 0.22, 0.2), dark)
    cube("visor", (0, 0.2, 1.2), (0.16, 0.04, 0.06), core)
    cube("arm_l", (-0.48, 0, 0.7), (0.12, 0.12, 0.4), metal)
    cube("arm_r", (0.48, 0, 0.7), (0.12, 0.12, 0.4), metal)
    cube("leg_l", (-0.16, 0, 0.28), (0.12, 0.14, 0.28), dark)
    cube("leg_r", (0.16, 0, 0.28), (0.12, 0.14, 0.28), dark)
    join_all("iron")
    export("enemy_iron")


def build_enemy_mage():
    reset()
    robe = mat("robe", (0.38, 0.22, 0.62), roughness=0.5)
    glow = mat("glow", (0.7, 0.45, 1.0), emission=(0.65, 0.35, 1.0), emit=2.8)
    skin = mat("skin", (0.7, 0.62, 0.75), roughness=0.5)
    humanoid("mg", robe, glow, skin, glow, weapon="staff", bulk=0.95, tall=1.0)
    cone("hood", (0, 0, 1.32), 0.22, 0.32, robe, verts=8)
    join_all("mage")
    export("enemy_mage")


def build_enemy_beast():
    reset()
    hide = mat("hide", (0.55, 0.28, 0.12), roughness=0.7)
    dark = mat("dark", (0.25, 0.12, 0.06), roughness=0.65)
    horn = mat("horn", (0.85, 0.78, 0.55), roughness=0.4)
    sphere("body", (0, 0, 0.7), 0.55, hide, scale=(1.4, 0.9, 0.9))
    sphere("head", (0.7, 0, 0.85), 0.32, dark)
    cone("horn_l", (0.85, 0.18, 1.15), 0.07, 0.4, horn, rot=(0.4, 0.3, 0), verts=6)
    cone("horn_r", (0.85, -0.18, 1.15), 0.07, 0.4, horn, rot=(0.4, -0.3, 0), verts=6)
    for x, y in ((-0.35, 0.28), (0.25, 0.28), (-0.35, -0.28), (0.25, -0.28)):
        cyl("leg", (x, y, 0.28), 0.1, 0.5, dark, verts=8)
    join_all("beast")
    export("enemy_beast")


def build_enemy_dong():
    reset()
    armor = mat("armor", (0.45, 0.12, 0.14), metallic=0.55, roughness=0.38)
    gold = mat("gold", (0.8, 0.6, 0.18), metallic=0.7, roughness=0.3)
    skin = mat("skin", (0.72, 0.52, 0.4), roughness=0.5)
    void = mat("void", (0.35, 0.1, 0.55), emission=(0.55, 0.15, 0.85), emit=2.0)
    humanoid("dg", armor, gold, skin, gold, weapon="axe", bulk=1.45, tall=1.25)
    cube("cape", (0, -0.28, 0.85), (0.4, 0.06, 0.55), armor)
    cube("crown", (0, 0, 1.62), (0.22, 0.22, 0.1), gold)
    ico("void", (0, 0.22, 1.05), 0.12, void)
    join_all("dong")
    export("enemy_dong")


def build_portal():
    reset()
    stone = mat("stone", (0.28, 0.24, 0.34), roughness=0.7)
    rift = mat("rift", (0.45, 0.2, 0.9), emission=(0.5, 0.25, 1.0), emit=3.5, roughness=0.2)
    cyan = mat("cyan", (0.3, 0.9, 1.0), emission=(0.2, 0.85, 1.0), emit=2.5)
    torus("ring", (0, 0, 1.15), 0.85, 0.12, stone, rot=(math.radians(90), 0, 0))
    torus("inner", (0, 0, 1.15), 0.62, 0.05, cyan, rot=(math.radians(90), 0, 0))
    sphere("core", (0, 0, 1.15), 0.28, rift)
    cube("base", (0, 0, 0.12), (0.9, 0.45, 0.12), stone)
    cube("pillar_l", (-0.85, 0, 0.7), (0.16, 0.16, 0.7), stone)
    cube("pillar_r", (0.85, 0, 0.7), (0.16, 0.16, 0.7), stone)
    join_all("portal")
    export("portal")


def build_fortress():
    reset()
    stone = mat("stone", (0.42, 0.36, 0.28), roughness=0.75)
    gold = mat("gold", (0.78, 0.58, 0.18), metallic=0.55, roughness=0.35)
    red = mat("red", (0.55, 0.12, 0.1), roughness=0.55)
    cyan = mat("cyan", (0.25, 0.85, 1.0), emission=(0.2, 0.8, 1.0), emit=2.2)
    cube("wall", (0, 0, 0.85), (1.15, 0.55, 0.85), stone)
    cube("gate", (0, 0.52, 0.5), (0.32, 0.08, 0.5), red)
    cube("roof", (0, 0, 1.85), (1.35, 0.75, 0.12), gold)
    cube("ridge", (0, 0, 2.05), (0.2, 0.85, 0.12), gold)
    cube("tower_l", (-1.15, 0, 1.15), (0.32, 0.32, 1.15), stone)
    cube("tower_r", (1.15, 0, 1.15), (0.32, 0.32, 1.15), stone)
    cone("cap_l", (-1.15, 0, 2.45), 0.38, 0.4, gold, verts=4)
    cone("cap_r", (1.15, 0, 2.45), 0.38, 0.4, gold, verts=4)
    sphere("core", (0, 0.35, 1.35), 0.14, cyan)
    join_all("fortress")
    export("fortress")


def build_tree():
    reset()
    bark = mat("bark", (0.28, 0.16, 0.08), roughness=0.8)
    leaf = mat("leaf", (0.16, 0.42, 0.22), roughness=0.7)
    leaf2 = mat("leaf2", (0.22, 0.52, 0.28), roughness=0.65)
    cyl("trunk", (0, 0, 0.45), 0.1, 0.9, bark, verts=8)
    cone("crown_a", (0, 0, 1.15), 0.55, 0.8, leaf, verts=8)
    cone("crown_b", (0, 0, 1.55), 0.38, 0.6, leaf2, verts=8)
    join_all("tree")
    export("tree")


def build_rock():
    reset()
    rock = mat("rock", (0.38, 0.4, 0.42), roughness=0.85)
    ico("rock", (0, 0, 0.22), 0.32, rock, scale=(1.2, 0.9, 0.7))
    join_all("rock")
    export("rock")


def build_path():
    reset()
    stone = mat("stone", (0.45, 0.36, 0.24), roughness=0.78)
    edge = mat("edge", (0.62, 0.5, 0.28), roughness=0.6)
    cube("slab", (0, 0, 0.06), (0.48, 0.48, 0.06), stone)
    cube("rim", (0, 0, 0.1), (0.5, 0.08, 0.03), edge)
    join_all("path")
    export("path_tile")


if __name__ == "__main__":
    builders = [
        build_repeater, build_arcane, build_plasma, build_frost, build_beacon,
        build_hero_guanyu, build_hero_jaina, build_hero_zhuge,
        build_enemy_yellow, build_enemy_orc, build_enemy_mite, build_enemy_iron,
        build_enemy_mage, build_enemy_beast, build_enemy_dong,
        build_portal, build_fortress, build_tree, build_rock, build_path,
    ]
    for fn in builders:
        fn()
    print("done", len(builders))
