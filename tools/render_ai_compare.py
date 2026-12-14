"""渲染压缩后的 AI 模型，检查减面/贴图降采样后造型是否完好。"""
import bpy
import math
import os
import sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = [
    ("hero-hero (AI 压缩)", os.path.join(ROOT, "public/models/hero-hero.glb")),
    ("hero-fox (AI 压缩)", os.path.join(ROOT, "public/models/hero-fox.glb")),
]
OUT = os.path.join(ROOT, "preview-ai-compare.png")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

positions = [(-1.35, 0), (1.35, 0)]
for (label, path), (px, py) in zip(MODELS, positions):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    # GLB 导出时做了 Y-up 转换，导入 Blender 后需绕 X 转 -90° 还原 Z-up
    for o in added:
        o.rotation_euler.x += math.radians(90)
    bpy.context.view_layer.update()
    # 移到展位
    bb = []
    for o in added:
        for c in o.bound_box:
            bb.append(o.matrix_world @ Vector(c))
    cx = (min(p.x for p in bb) + max(p.x for p in bb)) / 2
    cz = (min(p.z for p in bb) + max(p.z for p in bb)) / 2
    for o in added:
        o.location.x += px - cx
        o.location.z += 1.2 - cz
    # 展台
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.9, depth=0.06, location=(px, py, 0))
    bpy.context.object.data.materials.append(bpy.data.materials.new("Pedestal"))
    bpy.context.object.data.materials[0].diffuse_color = (0.12, 0.15, 0.22, 1)

# 灯光
def light(name, loc, energy, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = 8
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

light("Key", (-5, -6, 8), 2600)
light("Fill", (6, -4, 5), 1400, (0.8, 0.9, 1.0))
light("Rim", (0, 7, 7), 2000, (1.0, 0.9, 0.75))
world = bpy.data.worlds.new("W")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.11, 0.14, 0.2, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7

# 相机：正面略俯视
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam.location = (0, -12, 2.6)
cam.rotation_euler = (Vector((0, 0, 1.25)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.type = "ORTHO"
cam_data.ortho_scale = 7.2

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1200
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
