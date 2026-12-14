"""生成英语勇士的「MOBA 英雄风格」原创角色模型（GLB）。

借鉴英雄联盟等 MOBA 的美术语言——鲜明剪影、风格化比例、分层护甲、
夸张武器、高饱和主题色、发光魔法元素——但所有造型均为原创，
不复制任何现有游戏角色的具体设计。

运行方式：
  /Applications/Blender.app/Contents/MacOS/Blender --background --python web/tools/create_hero_models.py

输出：web/public/models/hero-{id}.glb（覆盖旧的 8 个勇士模型）
约定：底部对齐 z=0，正面朝向 Blender 的 -Y（导出后为 Three.js 的 +Z）。
"""

import math
import os

import bpy

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

PI = math.pi


# --------------------------------------------------------------------------
# 场景与材质
# --------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials):
        for block in list(collection):
            collection.remove(block)


def rgb(value):
    return ((value >> 16) & 255) / 255.0, ((value >> 8) & 255) / 255.0, (value & 255) / 255.0


def mat(name, color, metallic=0.0, roughness=0.72, glow=None, glow_power=0.0):
    m = bpy.data.materials.new(name)
    c = rgb(color)
    m.diffuse_color = (c[0], c[1], c[2], 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if glow is not None:
        g = rgb(glow)
        bsdf.inputs["Emission Color"].default_value = (g[0], g[1], g[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = glow_power
    return m


def finish(obj, material, name, smooth=False):
    obj.name = name
    if material:
        obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = smooth
    return obj


# --------------------------------------------------------------------------
# 几何工具
# --------------------------------------------------------------------------

def box(name, loc, size, material, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    o.rotation_euler = rot
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name)


def ball(name, loc, radius, material, scale=(1, 1, 1), segments=16, rings=12, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.object
    o.scale = scale
    return finish(o, material, name, smooth)


def ico(name, loc, radius, material, scale=(1, 1, 1), subdivisions=1, smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=radius, location=loc)
    o = bpy.context.object
    o.scale = scale
    return finish(o, material, name, smooth)


def cone(name, loc, radius1, radius2, depth, material, rot=(0, 0, 0), vertices=10, smooth=False):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius1, radius2=radius2, depth=depth, location=loc
    )
    o = bpy.context.object
    o.rotation_euler = rot
    return finish(o, material, name, smooth)


def torus(name, loc, major, minor, material, rot=(0, 0, 0), major_segments=20, minor_segments=6):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major,
        minor_radius=minor,
        major_segments=major_segments,
        minor_segments=minor_segments,
        location=loc,
        rotation=rot,
    )
    return finish(bpy.context.object, material, name)


def panel(name, points, material, thickness=0.03):
    """用多边形面片做披风/旗帜，可选加厚。"""
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    if thickness:
        bpy.context.view_layer.objects.active = o
        mod = o.modifiers.new("solidify", "SOLIDIFY")
        mod.thickness = thickness
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name)


def gem(name, loc, size, material):
    """菱形宝石：两个对接的四棱锥。"""
    cone(name + "Top", (loc[0], loc[1], loc[2] + size * 0.5), size, 0, size, material, vertices=4)
    cone(name + "Bottom", (loc[0], loc[1], loc[2] - size * 0.5), 0, size, size, material, vertices=4)


def eyes(material_white, material_dark, y, z, spread=0.13, size=0.075, angry=False, glow=False):
    for sign in (-1, 1):
        ball("eye", (sign * spread, y, z), size, material_white, scale=(1, 0.55, 1), segments=12, rings=8)
        ball("pupil", (sign * spread, y - size * 0.45, z), size * 0.46, material_dark, segments=10, rings=6)
        if angry:
            box("brow", (sign * spread, y - size * 0.35, z + size * 1.15),
                (size * 1.5, size * 0.35, size * 0.28), material_dark,
                rot=(0, sign * 0.22, sign * -0.18))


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


# --------------------------------------------------------------------------
# 共享人体（风格化比例：宽肩、大手脚、头略大）
# --------------------------------------------------------------------------

def body(m, height=1.0, bulk=1.0, head_r=0.30, face_y=-0.29):
    """m 为材质字典，返回头部中心高度。"""
    hip = 0.78 * height
    shoulder = 1.40 * height
    neck = 1.56 * height
    head_z = 1.82 * height

    for sign in (-1, 1):
        box("boot", (sign * 0.21 * bulk, -0.05, 0.14 * height),
            (0.30 * bulk, 0.42, 0.28 * height), m["dark"], bevel=0.05)
        cone("greave", (sign * 0.20 * bulk, 0, 0.44 * height),
             0.15 * bulk, 0.12 * bulk, 0.60 * height, m["armor"], vertices=10)
        cone("thigh", (sign * 0.19 * bulk, 0, 0.72 * height),
             0.17 * bulk, 0.14 * bulk, 0.34 * height, m["cloth"], vertices=10)

    box("belt", (0, 0, hip), (0.62 * bulk, 0.40, 0.14 * height), m["trim"], bevel=0.05)
    gem("buckle", (0, -0.23, hip), 0.11 * height, m["glow"])

    cone("torso", (0, 0, 1.13 * height), 0.34 * bulk, 0.45 * bulk, 0.66 * height, m["armor"],
         vertices=8, smooth=False)
    box("chestPlate", (0, -0.24 * bulk, 1.20 * height),
        (0.62 * bulk, 0.18, 0.44 * height), m["cloth"], bevel=0.06)

    for sign in (-1, 1):
        ico("pauldron", (sign * 0.47 * bulk, 0, shoulder), 0.24 * bulk, m["trim"],
            scale=(1.1, 0.9, 0.85), subdivisions=1)
        cone("arm", (sign * 0.48 * bulk, -0.02, 1.05 * height),
             0.12 * bulk, 0.10 * bulk, 0.52 * height, m["cloth"], vertices=10)
        ball("gauntlet", (sign * 0.49 * bulk, -0.03, 0.78 * height),
             0.15 * bulk, m["armor"], scale=(1, 0.9, 1), segments=12, rings=8)

    cone("neck", (0, 0, neck), 0.12, 0.11, 0.16 * height, m["skin"], vertices=10)
    ball("head", (0, face_y + 0.29, head_z), head_r, m["skin"], scale=(0.94, 0.92, 1.02))
    return head_z


def cape(m, color, width=0.72, top=1.42, bottom=0.12, back=0.28, split=False):
    if split:
        for sign in (-1, 1):
            panel("capePanel", [
                (sign * 0.06, back, top),
                (sign * width, back, top - 0.06),
                (sign * width * 1.15, back + 0.30, bottom + 0.25),
                (sign * 0.18, back + 0.42, bottom),
            ], color, 0.03)
    else:
        panel("cape", [
            (-width * 0.55, back, top),
            (width * 0.55, back, top),
            (width, back + 0.34, bottom + 0.18),
            (-width, back + 0.34, bottom + 0.18),
        ], color, 0.03)


# --------------------------------------------------------------------------
# 8 位原创英雄
# --------------------------------------------------------------------------

def hero_wizard():
    """符文法师：高瘦、宽檐尖帽、长袍、发光法杖与漂浮符文。"""
    clear_scene()
    m = {
        "cloth": mat("robe", 0x2F5FBF),
        "armor": mat("trimArmor", 0x1E3A8A, metallic=0.25),
        "trim": mat("gold", 0xFFD166, metallic=0.55, roughness=0.35),
        "dark": mat("dark", 0x1B2440),
        "skin": mat("skin", 0xF2C9A0),
        "glow": mat("runeGlow", 0x7DE3FF, glow=0x4FD8FF, glow_power=2.2),
        "white": mat("eyeWhite", 0xF7FAFF),
    }
    head_z = body(m, height=1.04, bulk=0.86, head_r=0.285)
    # 长袍下摆
    cone("robeSkirt", (0, 0, 0.42), 0.44, 0.24, 0.75, m["cloth"], vertices=12)
    # 宽檐尖帽
    cylinder_brim = cone("brim", (0, 0, head_z + 0.24), 0.52, 0.48, 0.06, m["armor"], vertices=16)
    cone("hat", (0, 0, head_z + 0.62), 0.36, 0.02, 0.72, m["cloth"], vertices=12)
    torus("hatBand", (0, 0, head_z + 0.30), 0.36, 0.035, m["trim"], rot=(PI / 2, 0, 0))
    gem("hatGem", (0, -0.34, head_z + 0.30), 0.09, m["glow"])
    eyes(m["white"], m["dark"], -0.275, head_z + 0.03, spread=0.12, size=0.07)
    # 法杖：长杆 + 金属爪 + 发光核
    cone("staff", (0.68, -0.10, 1.10), 0.045, 0.04, 2.05, m["dark"], vertices=10)
    for i in range(4):
        a = i * PI / 2
        cone("claw", (0.68 + math.cos(a) * 0.16, -0.10 + math.sin(a) * 0.16, 2.16),
             0.045, 0.015, 0.34, m["trim"], vertices=6,
             rot=(math.sin(a) * 0.35, -math.cos(a) * 0.35, 0))
    ball("staffCore", (0.68, -0.10, 2.18), 0.15, m["glow"], segments=14, rings=10)
    # 漂浮符文球
    for i, (x, z) in enumerate(((-0.66, 1.86), (-0.52, 2.22), (-0.82, 2.08))):
        gem("rune%d" % i, (x, -0.18, z), 0.11, m["glow"])
    cape(m, m["cloth"], width=0.62, top=1.42, bottom=0.16, back=0.30, split=True)
    export("hero-wizard")


def hero_hero():
    """圣光骑士：宽肩板甲、巨剑与盾、红披风、羽饰头盔。"""
    clear_scene()
    m = {
        "cloth": mat("tabard", 0xC9383F),
        "armor": mat("steel", 0xB9C7D6, metallic=0.65, roughness=0.35),
        "trim": mat("gold", 0xFFC93C, metallic=0.6, roughness=0.3),
        "dark": mat("dark", 0x263245),
        "skin": mat("skin", 0xEFC09A),
        "glow": mat("holy", 0xFFE9A8, glow=0xFFD166, glow_power=1.8),
        "white": mat("eyeWhite", 0xF8FAFF),
    }
    head_z = body(m, height=1.02, bulk=1.12, head_r=0.30)
    # 头盔 + 面甲 + 红缨
    ball("helm", (0, 0, head_z + 0.08), 0.33, m["armor"], scale=(1.02, 1, 1.05))
    box("visor", (0, -0.31, head_z + 0.02), (0.46, 0.10, 0.16), m["dark"], bevel=0.03)
    for i in range(3):
        cone("plume", (0, 0.06 + i * 0.05, head_z + 0.42 + i * 0.06),
             0.10 - i * 0.02, 0.02, 0.42, m["cloth"], vertices=6,
             rot=(PI / 2.6, 0, 0))
    eyes(m["white"], m["glow"], -0.36, head_z + 0.05, spread=0.13, size=0.055, angry=True)
    # 肩甲尖刺
    for sign in (-1, 1):
        cone("spike", (sign * 0.56, 0, 1.52), 0.10, 0.0, 0.30, m["trim"], vertices=6,
             rot=(0, 0, sign * -0.45))
    # 巨剑
    box("greatBlade", (0.76, -0.02, 1.62), (0.14, 0.05, 1.36), m["glow"], bevel=0.02)
    box("bladeEdge", (0.76, -0.06, 1.62), (0.05, 0.03, 1.30), m["armor"])
    gem("swordRune", (0.76, -0.10, 1.64), 0.12, m["trim"])
    box("crossGuard", (0.76, -0.02, 0.94), (0.56, 0.10, 0.10), m["trim"], bevel=0.03)
    cone("grip", (0.76, -0.02, 0.74), 0.06, 0.06, 0.32, m["dark"], vertices=10)
    # 盾牌
    panel("shield", [
        (-0.62, -0.36, 1.30), (-0.34, -0.40, 1.42),
        (-0.22, -0.42, 1.05), (-0.34, -0.40, 0.70),
        (-0.62, -0.36, 0.82),
    ], m["armor"], 0.06)
    gem("shieldCrest", (-0.43, -0.45, 1.06), 0.17, m["trim"])
    cape(m, m["cloth"], width=0.78, top=1.45, bottom=0.14, back=0.30)
    export("hero-hero")


def hero_astronaut():
    """星界旅者：球形头盔、发光面罩、喷射背包、悬浮光环与能量枪。"""
    clear_scene()
    m = {
        "cloth": mat("suit", 0x6D5BD0),
        "armor": mat("shell", 0xD9DEEA, metallic=0.35, roughness=0.42),
        "trim": mat("chrome", 0xF2F5FF, metallic=0.75, roughness=0.22),
        "dark": mat("dark", 0x1D2440),
        "skin": mat("skin", 0xEFC49E),
        "glow": mat("energy", 0x7DF9FF, glow=0x4DE8FF, glow_power=2.6),
        "white": mat("eyeWhite", 0xEFF6FF),
    }
    head_z = body(m, height=1.0, bulk=1.0, head_r=0.30)
    # 球形头盔与发光面罩
    ball("helmet", (0, 0, head_z + 0.04), 0.36, m["armor"], segments=20, rings=14)
    ball("visor", (0, -0.30, head_z + 0.06), 0.26, m["glow"],
         scale=(1, 0.42, 0.78), segments=18, rings=12)
    torus("helmetRing", (0, 0, head_z + 0.04), 0.37, 0.035, m["trim"], rot=(PI / 2, 0, 0))
    # 喷射背包
    box("pack", (0, 0.36, 1.18), (0.56, 0.28, 0.72), m["armor"], bevel=0.08)
    for sign in (-1, 1):
        cone("thruster", (sign * 0.20, 0.52, 0.92), 0.13, 0.16, 0.42, m["trim"], vertices=12)
        ball("flame", (sign * 0.20, 0.52, 0.66), 0.11, m["glow"], scale=(1, 1, 1.4))
    # 悬浮光环
    torus("halo", (0, 0, head_z + 0.66), 0.52, 0.045, m["glow"], rot=(PI / 2, 0, 0))
    # 能量枪
    box("gunBody", (0.72, -0.08, 1.10), (0.20, 0.30, 0.42), m["armor"], bevel=0.05)
    cone("gunBarrel", (0.72, -0.26, 1.10), 0.07, 0.07, 0.46, m["trim"], vertices=12,
         rot=(PI / 2, 0, 0))
    ball("gunCore", (0.72, -0.08, 1.10), 0.09, m["glow"])
    box("gunGrip", (0.72, -0.08, 0.82), (0.10, 0.12, 0.28), m["dark"], bevel=0.02)
    # 胸口能量核心
    gem("chestCore", (0, -0.28, 1.24), 0.14, m["glow"])
    export("hero-astronaut")


def hero_detective():
    """暗影猎手：兜帽面罩、交叉皮带、双匕首、发光双眼。"""
    clear_scene()
    m = {
        "cloth": mat("cloak", 0x374151),
        "armor": mat("leather", 0x4B5563),
        "trim": mat("brass", 0xD9A441, metallic=0.55, roughness=0.4),
        "dark": mat("dark", 0x161B28),
        "skin": mat("skin", 0xE8B98F),
        "glow": mat("shadowEye", 0xFFE08A, glow=0xFFC857, glow_power=2.4),
        "white": mat("eyeWhite", 0xF5F7FA),
    }
    head_z = body(m, height=1.0, bulk=0.96, head_r=0.29)
    # 兜帽
    cone("hood", (0, 0.02, head_z + 0.22), 0.40, 0.20, 0.52, m["cloth"], vertices=10)
    ball("hoodRim", (0, -0.10, head_z + 0.12), 0.35, m["cloth"],
         scale=(1.05, 0.9, 0.95), segments=14, rings=10)
    ball("faceShadow", (0, -0.34, head_z + 0.02), 0.25, m["dark"],
         scale=(1, 0.45, 0.85), segments=14, rings=10)
    box("mask", (0, -0.34, head_z - 0.11), (0.38, 0.10, 0.16), m["armor"], bevel=0.04)
    eyes(m["white"], m["glow"], -0.42, head_z + 0.04, spread=0.13, size=0.07, angry=True)
    # 交叉皮带与腰包
    for sign in (-1, 1):
        panel("strap", [
            (sign * 0.18, -0.27, 1.43), (sign * 0.30, -0.28, 1.40),
            (sign * -0.22, -0.29, 0.86), (sign * -0.34, -0.28, 0.88),
        ], m["trim"], 0.02)
    box("pouch", (-0.42, -0.14, 0.86), (0.18, 0.14, 0.20), m["armor"], bevel=0.03)
    # 双匕首
    for sign in (-1, 1):
        x = sign * 0.68
        cone("dagger", (x, -0.10, 1.06), 0.09, 0.0, 0.62, m["trim"], vertices=4,
             rot=(0, 0, sign * 0.28))
        box("daggerGuard", (x, -0.10, 0.78), (0.28, 0.08, 0.07), m["dark"])
        cone("daggerGrip", (x, -0.10, 0.62), 0.045, 0.045, 0.24, m["dark"], vertices=8)
    cape(m, m["cloth"], width=0.70, top=1.47, bottom=0.14, back=0.30, split=True)
    export("hero-detective")


def hero_cat():
    """灵猫刺客：猫耳、面罩、长尾与三段爪刃，轻盈剪影。"""
    clear_scene()
    m = {
        "cloth": mat("suit", 0xE8912A),
        "armor": mat("guard", 0xF6C453, metallic=0.25),
        "trim": mat("gold", 0xFFE29A, metallic=0.5),
        "dark": mat("dark", 0x2E2419),
        "skin": mat("skin", 0xF3D2AC),
        "glow": mat("eyeGlow", 0x8DF6D0, glow=0x4FE0B0, glow_power=1.9),
        "white": mat("eyeWhite", 0xF8FFFA),
    }
    head_z = body(m, height=0.96, bulk=0.82, head_r=0.30)
    # 猫耳
    for sign in (-1, 1):
        cone("catEar", (sign * 0.22, 0, head_z + 0.38), 0.15, 0.0, 0.36, m["cloth"], vertices=5,
             rot=(0, 0, sign * 0.22))
        cone("earInner", (sign * 0.22, -0.05, head_z + 0.36), 0.08, 0.0, 0.22, m["glow"], vertices=5,
             rot=(0, 0, sign * 0.22))
    # 面罩与猫须
    ball("mask", (0, -0.29, head_z - 0.05), 0.25, m["dark"], scale=(1, 0.5, 0.55))
    for sign in (-1, 1):
        for i in range(2):
            box("whisker", (sign * 0.28, -0.36, head_z - 0.08 - i * 0.07),
                (0.22, 0.02, 0.018), m["trim"], rot=(0, 0, sign * 0.12))
    eyes(m["white"], m["glow"], -0.30, head_z + 0.06, spread=0.14, size=0.09, angry=True)
    # 长尾：分段弯曲
    for i in range(5):
        cone("tail", (0.16 + i * 0.11, 0.18 + i * 0.17, 0.80 + i * 0.13),
             0.09 - i * 0.011, 0.08 - i * 0.011, 0.30, m["cloth"], vertices=8,
             rot=(0.7, 0, PI / 2.4))
    # 爪刃
    for sign in (-1, 1):
        for i in (-1, 0, 1):
            cone("claw", (sign * 0.50 + i * 0.07, -0.22, 0.74),
                 0.035, 0.0, 0.30, m["trim"], vertices=5,
                 rot=(PI / 2, 0, sign * 0.15))
    cape(m, m["cloth"], width=0.58, top=1.38, bottom=0.24, back=0.30, split=True)
    export("hero-cat")


def hero_fox():
    """狐火术士：狐耳、三条尾巴、白色毛领、漂浮狐火与折扇。"""
    clear_scene()
    m = {
        "cloth": mat("robe", 0xE9662C),
        "armor": mat("leather", 0xB8451F),
        "trim": mat("cream", 0xFFF1DC),
        "dark": mat("dark", 0x3A221C),
        "skin": mat("skin", 0xF6D4AE),
        "glow": mat("foxFire", 0x9BF6FF, glow=0x5CE1FF, glow_power=2.5),
        "white": mat("eyeWhite", 0xFFFDF8),
    }
    head_z = body(m, height=1.0, bulk=0.9, head_r=0.29)
    # 狐耳
    for sign in (-1, 1):
        cone("foxEar", (sign * 0.24, 0, head_z + 0.36), 0.17, 0.0, 0.42, m["cloth"], vertices=5,
             rot=(0, 0, sign * 0.26))
        cone("foxEarInner", (sign * 0.24, -0.06, head_z + 0.34), 0.09, 0.0, 0.26, m["trim"], vertices=5,
             rot=(0, 0, sign * 0.26))
    # 口鼻与白色脸颊
    cone("snout", (0, -0.33, head_z - 0.08), 0.10, 0.03, 0.20, m["trim"], vertices=8,
         rot=(-PI / 2, 0, 0))
    ball("cheekL", (-0.21, -0.25, head_z - 0.06), 0.13, m["trim"], scale=(1, 0.6, 0.7))
    ball("cheekR", (0.21, -0.25, head_z - 0.06), 0.13, m["trim"], scale=(1, 0.6, 0.7))
    eyes(m["white"], m["dark"], -0.27, head_z + 0.05, spread=0.12, size=0.075, angry=True)
    # 白毛领
    torus("furCollar", (0, 0, 1.50), 0.40, 0.11, m["trim"], rot=(PI / 2, 0, 0))
    # 三条狐尾
    for i in range(3):
        x = (i - 1) * 0.30
        cone("foxTail", (x, 0.34 + abs(i - 1) * 0.08, 0.92), 0.16, 0.03, 0.95, m["cloth"],
             vertices=9, rot=(-0.9, 0, (i - 1) * 0.35))
        cone("foxTailTip", (x + (i - 1) * 0.10, 0.70, 1.30), 0.09, 0.0, 0.28, m["trim"],
             vertices=9, rot=(-0.9, 0, (i - 1) * 0.35))
    # 折扇
    for i in range(6):
        a = -0.8 + i * 0.32
        panel("fan", [
            (0.66, -0.06, 1.02),
            (0.66 + math.sin(a) * 0.52, -0.10, 1.02 + math.cos(a) * 0.52),
            (0.66 + math.sin(a + 0.28) * 0.48, -0.10, 1.02 + math.cos(a + 0.28) * 0.48),
        ], m["trim"], 0.018)
    # 漂浮狐火
    for i, (x, z) in enumerate(((0.42, 2.10), (0.92, 1.94), (0.66, 2.34))):
        ball("foxFlame", (x, -0.20, z), 0.10, m["glow"], segments=12, rings=8)
    export("hero-fox")


def hero_panda():
    """熊猫武僧：壮硕圆润体型、黑眼圈、红腰带、拳套与竹棍。"""
    clear_scene()
    m = {
        "cloth": mat("furWhite", 0xF2F4F6),
        "armor": mat("furBlack", 0x26292E),
        "trim": mat("sash", 0xD94A3F),
        "dark": mat("dark", 0x15181D),
        "skin": mat("skin", 0xF2F4F6),
        "glow": mat("focus", 0xFFD98A, glow=0xFFC857, glow_power=1.5),
        "white": mat("eyeWhite", 0xFFFFFF),
    }
    head_z = body(m, height=0.98, bulk=1.25, head_r=0.35)
    # 黑耳与黑眼圈
    for sign in (-1, 1):
        ball("pandaEar", (sign * 0.26, 0, head_z + 0.30), 0.14, m["armor"], segments=12, rings=8)
        ball("eyePatch", (sign * 0.14, -0.32, head_z + 0.04), 0.14, m["armor"],
             scale=(1, 0.42, 1.15), segments=12, rings=8)
    ball("nose", (0, -0.39, head_z - 0.06), 0.06, m["dark"], segments=10, rings=6)
    eyes(m["white"], m["dark"], -0.37, head_z + 0.05, spread=0.14, size=0.065)
    # 宽红腰带与飘带
    box("sash", (0, 0, 0.80), (0.84, 0.48, 0.18), m["trim"], bevel=0.05)
    for sign in (-1, 1):
        panel("sashTail", [
            (sign * 0.28, -0.24, 0.78), (sign * 0.40, -0.24, 0.74),
            (sign * 0.44, -0.30, 0.22), (sign * 0.30, -0.30, 0.26),
        ], m["trim"], 0.025)
    # 大拳套
    for sign in (-1, 1):
        ball("glove", (sign * 0.56, -0.06, 0.80), 0.20, m["armor"], segments=14, rings=10)
        torus("gloveRing", (sign * 0.56, -0.06, 0.80), 0.19, 0.03, m["trim"],
              rot=(0, PI / 2, 0))
    # 竹棍
    cone("staff", (-0.76, -0.06, 1.16), 0.055, 0.05, 1.92, m["trim"], vertices=10,
         rot=(0, 0, 0.12))
    for i in range(3):
        torus("bambooNode", (-0.76 + i * 0.03, -0.06, 0.62 + i * 0.55), 0.06, 0.018, m["armor"],
              rot=(0, 0, 0.12))
    gem("staffGem", (-0.83, -0.06, 2.12), 0.11, m["glow"])
    export("hero-panda")


def hero_tiger():
    """猛虎战士：虎纹、兽首肩甲、巨斧与兽皮战裙。"""
    clear_scene()
    m = {
        "cloth": mat("pelt", 0xE8892E),
        "armor": mat("bronze", 0x8C6239, metallic=0.5, roughness=0.42),
        "trim": mat("bone", 0xF3E6C8),
        "dark": mat("stripe", 0x2A2018),
        "skin": mat("skin", 0xEFC49A),
        "glow": mat("warPaint", 0xFF7B54, glow=0xFF6B3D, glow_power=1.3),
        "white": mat("eyeWhite", 0xFFF6E8),
    }
    head_z = body(m, height=1.05, bulk=1.18, head_r=0.31)
    # 虎耳与虎纹
    for sign in (-1, 1):
        cone("tigerEar", (sign * 0.24, 0, head_z + 0.34), 0.14, 0.02, 0.30, m["cloth"], vertices=6,
             rot=(0, 0, sign * 0.2))
        for i in range(2):
            box("stripe", (sign * (0.20 + i * 0.06), -0.26, head_z + 0.10 - i * 0.10),
                (0.10, 0.04, 0.05), m["dark"], rot=(0, 0, sign * 0.3))
    box("stripe", (0, -0.29, head_z + 0.18), (0.05, 0.04, 0.18), m["dark"])
    cone("snout", (0, -0.34, head_z - 0.10), 0.12, 0.05, 0.18, m["trim"], vertices=8,
         rot=(-PI / 2, 0, 0))
    eyes(m["white"], m["dark"], -0.29, head_z + 0.06, spread=0.14, size=0.08, angry=True)
    # 兽首肩甲
    for sign in (-1, 1):
        ico("beastShoulder", (sign * 0.55, 0, 1.46), 0.25, m["armor"], scale=(1.1, 0.9, 0.9))
        cone("shoulderFang", (sign * 0.62, -0.10, 1.56), 0.08, 0.0, 0.26, m["trim"], vertices=5,
             rot=(PI / 2, 0, sign * 0.3))
    # 战裙
    for i in range(6):
        a = i / 6 * 2 * PI
        panel("skirt", [
            (math.cos(a) * 0.30, math.sin(a) * 0.28, 0.82),
            (math.cos(a + 0.5) * 0.30, math.sin(a + 0.5) * 0.28, 0.82),
            (math.cos(a + 0.5) * 0.42, math.sin(a + 0.5) * 0.42, 0.34),
            (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.34),
        ], m["cloth"], 0.025)
    # 巨斧
    cone("axeHandle", (0.78, -0.06, 1.18), 0.055, 0.05, 2.04, m["armor"], vertices=10,
         rot=(0, 0, -0.08))
    panel("axeBlade", [
        (0.80, -0.08, 1.94), (0.80, -0.08, 2.36),
        (1.38, -0.08, 2.28), (1.42, -0.08, 1.96),
    ], m["trim"], 0.06)
    panel("axeBladeBack", [
        (0.80, -0.08, 1.94), (0.80, -0.08, 2.36),
        (0.46, -0.08, 2.30), (0.42, -0.08, 1.98),
    ], m["armor"], 0.06)
    gem("axeRune", (0.80, -0.14, 2.14), 0.11, m["glow"])
    cape(m, m["cloth"], width=0.66, top=1.42, bottom=0.22, back=0.30, split=True)
    export("hero-tiger")


BUILDERS = [
    ("wizard", hero_wizard),
    ("hero", hero_hero),
    ("astronaut", hero_astronaut),
    ("detective", hero_detective),
    ("cat", hero_cat),
    ("fox", hero_fox),
    ("panda", hero_panda),
    ("tiger", hero_tiger),
]


def main():
    for role_id, builder in BUILDERS:
        print("BUILD", role_id)
        builder()
    print("DONE", OUT_DIR)


if __name__ == "__main__":
    main()
