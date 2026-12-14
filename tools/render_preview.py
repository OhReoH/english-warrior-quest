"""把生成的 GLB 模型排成一张预览图，用于人工检查造型。"""

import glob
import math
import os

import bpy
from mathutils import Vector

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE, "public", "models")
OUTPUT = os.path.join(BASE, "preview-models.png")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

files = sorted(glob.glob(os.path.join(MODEL_DIR, "*.glb")))
columns = 4
spacing_x = 2.4
spacing_z = 2.8

for index, path in enumerate(files):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [obj for obj in bpy.data.objects if obj not in before]
    col = index % columns
    row = index // columns
    offset = Vector(((col - 1.5) * spacing_x, 0, (1.5 - row) * spacing_z))
    for obj in imported:
        obj.location += offset

world = bpy.data.worlds.new("PreviewWorld")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.92, 0.95, 1.0, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

light_data = bpy.data.lights.new("KeyLight", type="AREA")
light = bpy.data.objects.new("KeyLight", light_data)
bpy.context.collection.objects.link(light)
light.location = (-4, -6, 10)
light_data.energy = 1400
light_data.shape = "DISK"
light_data.size = 10
direction = Vector((0, 0, 0)) - light.location
light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

camera_data = bpy.data.cameras.new("PreviewCamera")
camera = bpy.data.objects.new("PreviewCamera", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (0, -18, 0)
camera.rotation_euler = (Vector((0, 0, 0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 20
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUTPUT
scene.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print("PREVIEW", OUTPUT)
