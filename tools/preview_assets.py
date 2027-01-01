import math
import os
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "assets", "models")
OUT = "/tmp/asset-preview.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1800
scene.render.resolution_y = 1100
scene.render.filepath = OUT

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.12, 0.14, 0.18, 1)
bg.inputs[1].default_value = 1.0

bpy.ops.object.light_add(type="SUN", location=(6, -8, 10))
sun = bpy.context.object
sun.data.energy = 5
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(25))
bpy.ops.object.light_add(type="AREA", location=(-4, -3, 6))
fill = bpy.context.object
fill.data.energy = 200
fill.data.size = 8

files = sorted(f for f in os.listdir(MODELS) if f.endswith(".glb"))
for i, name in enumerate(files):
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name))
    imported = list(bpy.context.selected_objects)
    col = i % 5
    row = i // 5
    for obj in imported:
        obj.location.x += col * 3.4
        obj.location.y += -row * 3.6

bpy.ops.object.camera_add(location=(6.8, -14.5, 9.5))
cam = bpy.context.object
cam.rotation_euler = (math.radians(58), 0, math.radians(0))
scene.camera = cam
cam.data.lens = 28

bpy.ops.render.render(write_still=True)
print("wrote", OUT)
