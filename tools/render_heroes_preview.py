"""渲染 8 位英雄的高质量 4x2 预览图（带展示台与三点布光）。

运行方式：
  /Applications/Blender.app/Contents/MacOS/Blender --background --python web/tools/render_heroes_preview.py

输出：web/preview-heroes.png
"""

import glob
import os

import bpy
from mathutils import Vector

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE, "public", "models")
OUTPUT = os.path.join(BASE, "preview-heroes.png")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

files = sorted(glob.glob(os.path.join(MODEL_DIR, "hero-*.glb")))
columns = 4
spacing_x = 2.9
spacing_z = 3.3

platform_material = bpy.data.materials.new("Platform")
platform_material.diffuse_color = (0.16, 0.19, 0.26, 1)
platform_material.use_nodes = True
bsdf = platform_material.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.16, 0.19, 0.26, 1)
bsdf.inputs["Roughness"].default_value = 0.5
bsdf.inputs["Metallic"].default_value = 0.2

for index, path in enumerate(files):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [obj for obj in bpy.data.objects if obj not in before]
    col = index % columns
    row = index // columns
    offset = Vector(((col - 1.5) * spacing_x, 0, (0.5 - row) * spacing_z))
    # glTF 导入后是 Y-up，高度沿 Y；预览中把它放回 Z-up 便于排布
    for obj in imported:
        obj.rotation_euler.x += 1.5707963267948966
        obj.location += offset

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.82, depth=0.08,
                                        location=(offset.x, offset.y, offset.z - 0.04))
    platform = bpy.context.object
    platform.name = "Platform%02d" % index
    platform.data.materials.append(platform_material)


def add_light(name, location, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, type="AREA")
    light = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(light)
    light.location = location
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    light.rotation_euler = (Vector((0, 0, 1.1)) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light


add_light("Key", (-5, -7, 11), 2600, 8)
add_light("Fill", (7, -5, 6), 1300, 9, color=(0.82, 0.9, 1.0))
add_light("Rim", (0, 8, 9), 1800, 7, color=(1.0, 0.92, 0.78))
add_light("Top", (0, -2, 14), 800, 12, color=(0.9, 0.95, 1.0))

world = bpy.data.worlds.new("HeroPreviewWorld")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.11, 0.15, 0.22, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7

# 启用环境光遮蔽，让盔甲层次与面部细节更清晰
scene = bpy.context.scene
if hasattr(scene, "eevee"):
    try:
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = 2.0
        scene.eevee.gtao_factor = 1.2
    except (AttributeError, TypeError):
        pass

camera_data = bpy.data.cameras.new("HeroPreviewCamera")
camera = bpy.data.objects.new("HeroPreviewCamera", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (0, -19, 4.6)
camera.rotation_euler = (Vector((0, 0, 1.45)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 12.6
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 2400
scene.render.resolution_y = 1350
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUTPUT
scene.view_settings.view_transform = "Khronos PBR Neutral"
bpy.ops.render.render(write_still=True)
print("PREVIEW", OUTPUT)
