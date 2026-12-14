"""生成英语勇士的低多边形角色模型（GLB）。

运行方式：
  /Applications/Blender.app/Contents/MacOS/Blender --background --python web/tools/create_models.py

输出目录：web/public/models/
模型风格：低多边形、扁平着色、卡通配色、底部对齐 y=0、正面朝向 +Z。
"""

import math
import os

import bpy

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

PI = math.pi


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials):
        for block in list(collection):
            collection.remove(block)


def rgb(value):
    return ((value >> 16) & 255) / 255.0, ((value >> 8) & 255) / 255.0, (value & 255) / 255.0


def material(name, color, metallic=0.0, roughness=0.78):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def finish(obj, mat, name):
    obj.name = name
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    return obj


def cube(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    obj.rotation_euler = rot
    if bevel:
        modifier = obj.modifiers.new("bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return finish(obj, mat, name)


def ico(name, loc, radius, mat, scale=(1, 1, 1), subdivisions=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=radius, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, mat, name)


def uv(name, loc, radius, mat, scale=(1, 1, 1), segments=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, mat, name)


def cylinder(name, loc, radius, depth, mat, rot=(0, 0, 0), vertices=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.rotation_euler = rot
    return finish(obj, mat, name)


def cone(name, loc, radius, depth, mat, rot=(0, 0, 0), vertices=6):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=0, depth=depth, location=loc)
    obj = bpy.context.object
    obj.rotation_euler = rot
    return finish(obj, mat, name)


def triangle(name, points, mat):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], [(0, 1, 2)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat, name)


def eyes(white, dark, y, z, spread=0.2, size=0.09):
    for sign in (-1, 1):
        uv("eye", (sign * spread, y, z), size, white)
        uv("pupil", (sign * spread, y - size * 0.72, z), size * 0.48, dark)


def export(name):
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT_DIR, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )
    print("EXPORTED", path)


def build_hero(role_id, body_hex, accent_hex):
    clear_scene()
    body = material("body", rgb(body_hex))
    accent = material("accent", rgb(accent_hex))
    skin = material("skin", rgb(0xFFD7B0))
    dark = material("dark", rgb(0x243244))
    metal = material("metal", rgb(0xE4ECF5), metallic=0.25, roughness=0.4)
    white = material("white", (1, 1, 1))

    for sign in (-1, 1):
        cube("boot", (sign * 0.18, -0.03, 0.13), (0.24, 0.34, 0.26), dark, bevel=0.04)
        cylinder("leg", (sign * 0.18, 0, 0.46), 0.12, 0.52, body)
    cube("belt", (0, 0, 0.78), (0.56, 0.36, 0.12), accent, bevel=0.03)
    cube("torso", (0, 0, 1.12), (0.64, 0.4, 0.7), body, bevel=0.09)
    cube("cape", (0, 0.25, 1.12), (0.68, 0.07, 0.78), accent, bevel=0.03)

    for sign in (-1, 1):
        ico("shoulder", (sign * 0.39, 0, 1.38), 0.2, accent, scale=(1, 1, 0.75))
        cylinder("arm", (sign * 0.4, -0.02, 1.06), 0.09, 0.48, body)
        uv("hand", (sign * 0.4, -0.02, 0.79), 0.1, skin)

    cylinder("neck", (0, 0, 1.53), 0.11, 0.16, skin)
    ico("head", (0, -0.02, 1.72), 0.31, skin, scale=(1, 0.92, 1))
    cone("hat", (0, 0.02, 2.08), 0.34, 0.5, accent)
    uv("hatTip", (0, 0.02, 2.36), 0.07, white)
    eyes(white, dark, -0.29, 1.76, spread=0.13, size=0.075)

    cylinder("shield", (-0.48, -0.26, 1.06), 0.34, 0.09, accent, rot=(PI / 2, 0, 0), vertices=12)
    cylinder("shieldRim", (-0.48, -0.31, 1.06), 0.27, 0.04, metal, rot=(PI / 2, 0, 0), vertices=12)
    cube("blade", (0.52, -0.04, 1.32), (0.07, 0.03, 0.78), metal, rot=(0, 0, -0.18))
    cube("guard", (0.52, -0.04, 0.96), (0.28, 0.06, 0.06), accent, rot=(0, 0, -0.18))
    cylinder("grip", (0.52, -0.04, 0.84), 0.045, 0.2, dark)

    export("hero-" + role_id)


def build_monster(monster_id, color_hex, accent_hex, shape):
    clear_scene()
    main = material("main", rgb(color_hex))
    accent = material("accent", rgb(accent_hex))
    dark = material("dark", rgb(0x2A3040))
    white = material("white", (1, 1, 1))

    if shape == "blob":
        ico("body", (0, 0, 0.78), 0.68, main, scale=(1, 0.9, 0.88))
        for sign in (-1, 1):
            cube("foot", (sign * 0.32, -0.05, 0.13), (0.28, 0.36, 0.25), accent, bevel=0.05)
        for offset in (-0.28, 0, 0.28):
            cube("mark", (offset, -0.58, 1.06), (0.14, 0.08, 0.2), accent, bevel=0.02)
        eyes(white, dark, -0.6, 1.0, spread=0.24, size=0.11)

    elif shape == "dino":
        ico("body", (0, 0.1, 0.78), 0.66, main, scale=(1.2, 0.85, 0.82))
        cube("head", (0, -0.72, 1.08), (0.58, 0.55, 0.5), main, bevel=0.1)
        cube("snout", (0, -1.02, 0.98), (0.4, 0.34, 0.24), accent, bevel=0.05)
        cone("tail", (0, 0.95, 0.72), 0.26, 0.95, main, rot=(-PI / 2.4, 0, 0))
        for offset in (-0.3, 0, 0.3):
            cone("spike", (offset, 0.02, 1.45), 0.13, 0.36, accent)
        for sign in (-1, 1):
            cylinder("leg", (sign * 0.38, -0.05, 0.35), 0.15, 0.62, main)
        eyes(white, dark, -0.98, 1.18, spread=0.18, size=0.09)

    elif shape == "wolf":
        ico("body", (0, 0.12, 0.92), 0.6, main, scale=(0.9, 1.25, 1.05))
        ico("head", (0, -0.62, 1.55), 0.4, main, scale=(1, 0.9, 1))
        cone("snout", (0, -0.98, 1.45), 0.2, 0.42, accent, rot=(-PI / 2, 0, 0), vertices=8)
        for sign in (-1, 1):
            cone("ear", (sign * 0.26, -0.55, 1.92), 0.16, 0.42, main)
            cylinder("leg", (sign * 0.27, -0.1, 0.38), 0.12, 0.7, main)
        cone("tail", (0, 0.78, 1.25), 0.16, 0.62, main, rot=(-PI / 3, 0, 0))
        eyes(white, dark, -0.93, 1.62, spread=0.17, size=0.09)

    elif shape == "spider":
        ico("body", (0, 0.18, 0.82), 0.52, main, scale=(1, 1, 0.9))
        ico("head", (0, -0.42, 0.82), 0.34, main)
        for i in range(4):
            for sign in (-1, 1):
                y = -0.3 + i * 0.28
                cylinder("leg", (sign * 0.65, y, 0.55), 0.055, 0.92, dark, rot=(0, sign * 0.7, sign * PI / 3), vertices=6)
        for offset in (-0.15, 0.15):
            uv("eye", (offset, -0.72, 0.92), 0.08, accent)
        eyes(white, dark, -0.7, 0.86, spread=0.07, size=0.05)

    elif shape == "dragon":
        ico("body", (0, 0, 0.88), 0.62, main, scale=(1, 1.15, 0.9))
        cube("head", (0, -0.72, 1.3), (0.52, 0.5, 0.46), main, bevel=0.1)
        cone("snout", (0, -1.02, 1.2), 0.2, 0.4, accent, rot=(-PI / 2, 0, 0))
        for sign in (-1, 1):
            triangle("wing", [(sign * 0.25, 0.1, 1.3), (sign * 1.25, 0.25, 1.9), (sign * 0.7, 0.4, 0.85)], accent)
            cone("horn", (sign * 0.22, -0.6, 1.65), 0.1, 0.4, accent, rot=(0, 0, sign * 0.25))
            cylinder("leg", (sign * 0.35, 0, 0.34), 0.14, 0.6, main)
        cone("tail", (0, 0.95, 0.85), 0.22, 1.0, main, rot=(-PI / 2.6, 0, 0))
        eyes(white, dark, -0.96, 1.37, spread=0.17, size=0.09)

    elif shape == "owl":
        ico("body", (0, 0, 0.82), 0.62, main, scale=(1, 0.9, 1.05))
        for sign in (-1, 1):
            cone("ear", (sign * 0.32, 0, 1.45), 0.14, 0.34, main)
            cube("wing", (sign * 0.58, -0.02, 0.82), (0.16, 0.42, 0.64), accent, bevel=0.06)
            cylinder("foot", (sign * 0.22, -0.12, 0.16), 0.1, 0.24, accent)
        uv("eyeRing", (-0.2, -0.55, 1.02), 0.2, accent, scale=(1, 0.45, 1))
        uv("eyeRing", (0.2, -0.55, 1.02), 0.2, accent, scale=(1, 0.45, 1))
        cone("beak", (0, -0.67, 0.9), 0.12, 0.28, accent, rot=(PI / 2, 0, 0), vertices=4)
        eyes(white, dark, -0.68, 1.02, spread=0.2, size=0.11)

    elif shape == "octopus":
        ico("head", (0, 0, 1.16), 0.58, main, scale=(1, 0.95, 1.05))
        for i in range(6):
            angle = (i / 6) * 2 * PI
            x = math.cos(angle) * 0.42
            y = math.sin(angle) * 0.42
            cylinder("tentacle", (x, y, 0.45), 0.11, 0.82, main, rot=(math.sin(angle) * 0.42, -math.cos(angle) * 0.42, 0), vertices=6)
        eyes(white, dark, -0.55, 1.22, spread=0.22, size=0.12)

    elif shape == "unicorn":
        ico("body", (0, 0.1, 0.85), 0.6, main, scale=(1.2, 0.9, 0.85))
        ico("head", (0, -0.7, 1.28), 0.36, main, scale=(0.9, 1, 0.9))
        cone("horn", (0, -0.88, 1.75), 0.12, 0.58, accent)
        for sign in (-1, 1):
            cylinder("leg", (sign * 0.34, -0.18, 0.36), 0.11, 0.66, main)
            cone("mane", (sign * 0.16, -0.35, 1.55), 0.13, 0.42, accent)
        cone("tail", (0, 0.85, 1.05), 0.18, 0.72, accent, rot=(-PI / 3, 0, 0))
        eyes(white, dark, -0.98, 1.3, spread=0.15, size=0.08)

    export("monster-" + monster_id)


HEROES = [
    ("wizard", 0x5B8FF9, 0xFFD166),
    ("hero", 0xE05A4F, 0x4DABF7),
    ("astronaut", 0x845EF7, 0xDEE2E6),
    ("detective", 0x495057, 0xF4DB6A),
    ("cat", 0xF59E0B, 0xFFF3BF),
    ("fox", 0xF76707, 0xFFFFFF),
    ("panda", 0x343A40, 0xF8F9FA),
    ("tiger", 0xFFA94D, 0x3B2A1A),
]

MONSTERS = [
    ("letter", 0x8B7CF6, 0xF7C948, "blob"),
    ("dino", 0x56B97A, 0xF2E6C8, "dino"),
    ("wolf", 0x7F8C9B, 0xE8EEF5, "wolf"),
    ("spider", 0x4F5B6E, 0xF55F5F, "spider"),
    ("dragon", 0xE05A4F, 0xFFD166, "dragon"),
    ("owl", 0xB57A4A, 0xFFE0A3, "owl"),
    ("octopus", 0xD2679B, 0xFFD1E5, "octopus"),
    ("unicorn", 0xF4F0FF, 0xFFC857, "unicorn"),
]


def main():
    for role_id, body, accent in HEROES:
        build_hero(role_id, body, accent)
    for monster_id, color, accent, shape in MONSTERS:
        build_monster(monster_id, color, accent, shape)
    print("DONE", OUT_DIR)


if __name__ == "__main__":
    main()
