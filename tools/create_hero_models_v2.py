"""英语勇士 MOBA 英雄模型 v2：有机形态 + 面部细节 + 动态姿势。

设计原则（借鉴 MOBA 通用美术语言，角色均为原创）：
- 头身比约 1:4.5，宽肩窄腰，四肢有角度而非直筒
- 有机形体：大量使用变形球、平滑锥体，而非方块
- 面部：眼睛带虹膜/瞳孔/高光，有眉毛、鼻子、嘴
- 材质：布料/金属/皮肤/发光四种质感区分
- 每个角色有独特剪影：发型、武器、披风、体型

运行：
  /Applications/Blender.app/Contents/MacOS/Blender --background --python web/tools/create_hero_models_v2.py

输出：web/public/models/hero-{id}.glb
"""

import math
import os

import bpy

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "public", "models")
os.makedirs(OUT_DIR, exist_ok=True)

PI = math.pi


# --------------------------------------------------------------------------
# 基础
# --------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for block in list(coll):
            coll.remove(block)


def rgb(h):
    return ((h >> 16) & 255) / 255.0, ((h >> 8) & 255) / 255.0, (h & 255) / 255.0


def mat(name, color, metallic=0.0, roughness=0.7, glow=None, power=0.0):
    m = bpy.data.materials.new(name)
    c = rgb(color)
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    if glow is not None:
        g = rgb(glow)
        p.inputs["Emission Color"].default_value = (*g, 1)
        p.inputs["Emission Strength"].default_value = power
    return m


def finish(o, material, name, smooth=True):
    o.name = name
    if material:
        o.data.materials.append(material)
    for poly in o.data.polygons:
        poly.use_smooth = smooth
    return o


def ball(name, loc, r, material, scale=(1, 1, 1), seg=20, rings=14, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    return finish(o, material, name, smooth)


def box(name, loc, size, material, rot=(0, 0, 0), bevel=0.0, smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    o.rotation_euler = rot
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name, smooth)


def cone(name, loc, r1, r2, depth, material, rot=(0, 0, 0), verts=16, smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    o = bpy.context.object
    o.rotation_euler = rot
    return finish(o, material, name, smooth)


def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=28, minor_segments=8,
        location=loc, rotation=rot,
    )
    return finish(bpy.context.object, material, name)


def panel(name, points, material, thickness=0.04):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("solid", "SOLIDIFY")
    mod.thickness = thickness
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name, smooth=False)


def gem(name, loc, size, material):
    cone(name + "Up", (loc[0], loc[1], loc[2] + size * 0.45), size * 0.8, 0, size, material,
         verts=4, smooth=False)
    cone(name + "Down", (loc[0], loc[1], loc[2] - size * 0.45), 0, size * 0.8, size, material,
         verts=4, smooth=False)


def rod(name, a, b, radius, material, verts=12):
    """两点之间的圆柱，自动计算位置与朝向。"""
    delta = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    length = math.sqrt(sum(d * d for d in delta))
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    cone(name, mid, radius, radius, length, material, verts=verts, rot=(0, 0, 0))
    o = bpy.context.object
    direction = delta
    o.rotation_euler = (0, 0, 0)
    # 让默认沿 Z 的圆柱指向 delta
    from mathutils import Vector
    v = Vector(direction)
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    return o


def face(m, z, skin=None, eye_color=0x2B3A55, iris=0x5AC8FA, expression="calm",
         freckles=False, face_y=-0.30):
    """风格化面部：大眼 + 虹膜 + 高光 + 眉毛 + 鼻 + 嘴。"""
    skin = skin or m["skin"]
    white = m.get("white", mat("eyeWhite", 0xFFFFFF))
    dark = m.get("dark", mat("darkEye", 0x1B2436))
    iris_mat = mat("iris", iris, glow=iris, power=0.35)
    eye_mat = mat("eyeDark", eye_color)

    for sign in (-1, 1):
        ex = sign * 0.145
        # 眼白
        ball("eyeWhite", (ex, face_y - 0.025, z + 0.04), 0.105, white,
             scale=(1, 0.45, 0.78), seg=18, rings=12)
        # 虹膜
        ball("iris", (ex, face_y - 0.072, z + 0.04), 0.062, iris_mat,
             scale=(1, 0.4, 1), seg=16, rings=10)
        # 瞳孔
        ball("pupil", (ex, face_y - 0.092, z + 0.04), 0.034, eye_mat,
             scale=(1, 0.4, 1), seg=12, rings=8)
        # 高光
        ball("glint", (ex - 0.022, face_y - 0.112, z + 0.07), 0.016, white,
             seg=10, rings=6)
        # 眉毛
        brow_angle = 0.25 if expression == "angry" else (-0.15 if expression == "kind" else 0.08)
        box("brow", (ex, face_y - 0.035, z + 0.155),
            (0.15, 0.03, 0.035), dark,
            rot=(0, sign * brow_angle, sign * -0.12), bevel=0.01)
        if freckles:
            for i in range(2):
                ball("freckle", (ex + sign * (0.10 + i * 0.035), face_y - 0.045,
                                 z - 0.04 - i * 0.03), 0.012,
                     mat("freckleMat", 0xC98B6B), seg=8, rings=6)

    # 鼻子
    cone("nose", (0, face_y - 0.055, z - 0.055), 0.045, 0.02, 0.10, skin,
         verts=10, rot=(PI / 2, 0, 0))
    # 嘴
    if expression == "smile":
        ball("mouth", (0, face_y - 0.055, z - 0.145), 0.075, m.get("mouth", dark),
             scale=(1, 0.28, 0.35), seg=14, rings=8)
    else:
        box("mouth", (0, face_y - 0.05, z - 0.15), (0.12, 0.02, 0.025),
            m.get("mouth", dark), bevel=0.008)


def body(m, *, height=1.0, bulk=1.0, head_r=0.34, leg_len=1.0, pose="neutral"):
    """风格化身体：宽肩窄腰，四肢有角度。返回头部中心高度。"""
    hip = 0.92 * height
    waist = 1.08 * height
    chest = 1.36 * height
    shoulder = 1.56 * height
    neck = 1.70 * height
    head_z = 2.02 * height

    # 腿（微屈、分开）
    for sign in (-1, 1):
        knee_x = sign * 0.24 * bulk
        foot_x = sign * 0.28 * bulk
        rod("thigh", (sign * 0.18 * bulk, 0, hip), (knee_x, -0.03, 0.55 * leg_len * height),
            0.16 * bulk, m["cloth"], 12)
        ball("knee", (knee_x, -0.03, 0.55 * leg_len * height), 0.14 * bulk, m["armor"], seg=14, rings=10)
        rod("shin", (knee_x, -0.03, 0.55 * leg_len * height), (foot_x, -0.05, 0.18 * height),
            0.13 * bulk, m["armor"], 12)
        ball("boot", (foot_x, -0.12, 0.14 * height), 0.19 * bulk, m["dark"],
             scale=(1, 1.35, 0.55), seg=16, rings=10)

    # 腰与躯干：锥形 + 变形球，塑造倒三角
    cone("hips", (0, 0, hip), 0.32 * bulk, 0.26 * bulk, 0.30 * height, m["cloth"], verts=16)
    ball("torso", (0, 0, chest), 0.48 * bulk, m["armor"],
         scale=(1.0, 0.60, 1.05), seg=20, rings=14)
    ball("chestPlate", (0, -0.18 * bulk, chest + 0.04), 0.40 * bulk, m["cloth"],
         scale=(1.0, 0.34, 0.92), seg=18, rings=12)
    cone("waist", (0, 0, waist), 0.27 * bulk, 0.31 * bulk, 0.22 * height, m["dark"], verts=16)

    # 腰带
    torus("belt", (0, 0, hip + 0.10), 0.33 * bulk, 0.055, m["trim"], rot=(PI / 2, 0, 0))
    gem("buckle", (0, -0.32 * bulk, hip + 0.10), 0.12, m["glow"])

    # 手臂：肩球 + 上臂/前臂有角度
    for sign in (-1, 1):
        sx = sign * 0.48 * bulk
        ball("shoulder", (sx, 0, shoulder), 0.25 * bulk, m["trim"],
             scale=(1.1, 0.95, 0.9), seg=18, rings=12)
        if pose == "guard" and sign < 0:
            elbow = (sign * 0.66 * bulk, -0.22, 1.20 * height)
            hand = (sign * 0.42 * bulk, -0.42, 0.98 * height)
        elif pose == "cast" and sign > 0:
            elbow = (sign * 0.70 * bulk, -0.10, 1.34 * height)
            hand = (sign * 0.55 * bulk, -0.35, 1.62 * height)
        else:
            elbow = (sign * 0.62 * bulk, -0.04, 1.22 * height)
            hand = (sign * 0.66 * bulk, -0.10, 0.92 * height)
        rod("upperArm", (sx, 0, shoulder - 0.06), elbow, 0.13 * bulk, m["cloth"], 12)
        ball("elbow", elbow, 0.13 * bulk, m["armor"], seg=14, rings=10)
        rod("forearm", elbow, hand, 0.115 * bulk, m["armor"], 12)
        ball("hand", hand, 0.145 * bulk, m["skin"], seg=14, rings=10)

    # 脖子与头
    rod("neck", (0, 0, neck - 0.06), (0, 0, head_z - 0.22), 0.11, m["skin"], 12)
    ball("head", (0, 0, head_z), head_r, m["skin"],
         scale=(0.94, 0.90, 1.04), seg=24, rings=16)
    return head_z


def cape(m, color, top=1.62, bottom=0.20, width=0.82, back=0.26, split=False):
    if split:
        for sign in (-1, 1):
            panel("capePanel", [
                (sign * 0.10, back, top),
                (sign * width, back + 0.04, top - 0.10),
                (sign * width * 1.12, back + 0.38, bottom + 0.35),
                (sign * 0.36, back + 0.48, bottom),
            ], color, 0.035)
    else:
        panel("cape", [
            (-width * 0.55, back, top),
            (width * 0.55, back, top),
            (width * 1.05, back + 0.42, bottom + 0.22),
            (-width * 1.05, back + 0.42, bottom + 0.22),
        ], color, 0.035)


def export(name):
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT_DIR, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True,
    )
    print("EXPORTED", path)


# --------------------------------------------------------------------------
# 8 位英雄
# --------------------------------------------------------------------------

def hero_wizard():
    """奥术法师：弯曲尖帽、飘动长袍、法杖与环绕符文。"""
    clear_scene()
    m = {
        "cloth": mat("robe", 0x3B5BDB, roughness=0.85),
        "armor": mat("trim", 0x1E3A8A, metallic=0.3, roughness=0.5),
        "trim": mat("gold", 0xFFD43B, metallic=0.7, roughness=0.28),
        "dark": mat("boots", 0x1B2440),
        "skin": mat("skin", 0xF0C9A4),
        "white": mat("eyeWhite", 0xFFFFFF),
        "glow": mat("arcane", 0x74E0FF, glow=0x38BDF8, power=3.2),
        "mouth": mat("mouth", 0x8C5A52),
    }
    z = body(m, height=1.0, bulk=0.84, head_r=0.33, pose="cast")
    # 长袍下摆
    cone("robeBottom", (0, 0, 0.48), 0.30, 0.52, 0.78, m["cloth"], verts=20)
    torus("robeHem", (0, 0, 0.12), 0.52, 0.045, m["trim"], rot=(PI / 2, 0, 0))
    # 弯曲尖帽
    ball("hatBrim", (0, 0, z + 0.22), 0.46, m["armor"], scale=(1, 1, 0.12), seg=24, rings=12)
    cone("hatBase", (0, 0, z + 0.42), 0.32, 0.26, 0.38, m["cloth"], verts=18)
    cone("hatMid", (0.06, 0, z + 0.72), 0.24, 0.13, 0.44, m["cloth"],
         verts=16, rot=(0, 0, -0.16))
    cone("hatTip", (0.18, 0, z + 1.00), 0.12, 0.0, 0.38, m["cloth"],
         verts=14, rot=(0, 0, -0.28))
    torus("hatBand", (0, 0, z + 0.32), 0.31, 0.045, m["trim"], rot=(PI / 2, 0, 0))
    gem("hatGem", (0, -0.30, z + 0.32), 0.11, m["glow"])
    face(m, z, expression="kind", iris=0x38BDF8)
    # 法杖（握在右手）
    rod("staff", (0.55, -0.36, 0.80), (0.72, -0.28, 2.36), 0.045, m["dark"], 12)
    for i in range(5):
        a = i / 5 * 2 * PI
        cone("staffClaw",
             (0.72 + math.cos(a) * 0.17, -0.28 + math.sin(a) * 0.17, 2.38),
             0.035, 0.0, 0.36, m["trim"], verts=6,
             rot=(math.sin(a) * 0.4, -math.cos(a) * 0.4, 0))
    ball("staffOrb", (0.72, -0.28, 2.42), 0.17, m["glow"], seg=20, rings=14)
    # 环绕符文
    for i, (x, y, zz) in enumerate(((-0.60, -0.2, 1.95), (-0.50, -0.1, 2.32), (-0.78, -0.3, 2.18))):
        gem("rune%d" % i, (x, y, zz), 0.10 + i * 0.012, m["glow"])
    cape(m, m["cloth"], top=1.62, bottom=0.22, width=0.66, split=True)
    export("hero-wizard")


def hero_hero():
    """圣光骑士：重甲、羽饰头盔、巨剑与纹章盾。"""
    clear_scene()
    m = {
        "cloth": mat("tabard", 0xC92A2A, roughness=0.8),
        "armor": mat("steel", 0xC3CDD9, metallic=0.78, roughness=0.26),
        "trim": mat("gold", 0xFFC93C, metallic=0.75, roughness=0.25),
        "dark": mat("dark", 0x232D3F),
        "skin": mat("skin", 0xF0C19B),
        "white": mat("eyeWhite", 0xFFFFFF),
        "glow": mat("holy", 0xFFE9A8, glow=0xFFD166, power=2.0),
        "mouth": mat("mouth", 0x8C5A52),
    }
    z = body(m, height=1.06, bulk=1.16, head_r=0.33, pose="guard")
    # 头盔
    ball("helm", (0, 0, z + 0.08), 0.35, m["armor"], scale=(1.03, 1, 1.06), seg=22, rings=14)
    box("visor", (0, -0.32, z + 0.02), (0.48, 0.10, 0.13), m["dark"], bevel=0.03)
    for sign in (-1, 1):
        cone("cheekGuard", (sign * 0.28, -0.22, z - 0.08), 0.10, 0.05, 0.30, m["armor"],
             verts=10, rot=(0, 0, sign * 0.25))
    # 红缨
    for i in range(4):
        cone("plume", (0, 0.04 + i * 0.04, z + 0.48 + i * 0.07),
             0.11 - i * 0.018, 0.0, 0.48, m["cloth"], verts=8,
             rot=(PI / 2.3, 0, 0))
    face(m, z, expression="angry", iris=0xF0A500)
    # 肩甲尖刺
    for sign in (-1, 1):
        cone("shoulderSpike", (sign * 0.62, 0, 1.68), 0.10, 0.0, 0.32, m["trim"],
             verts=8, rot=(0, 0, sign * -0.55))
    # 巨剑（右手抬起）
    rod("swordGrip", (0.46, -0.42, 0.90), (0.62, -0.32, 1.20), 0.065, m["dark"], 12)
    box("crossGuard", (0.62, -0.32, 1.22), (0.52, 0.12, 0.10), m["trim"], bevel=0.03)
    panel("blade", [
        (0.62, -0.34, 1.26), (0.62, -0.34, 2.62),
        (0.74, -0.34, 2.78), (0.86, -0.34, 2.60), (0.86, -0.34, 1.26),
    ], m["armor"], 0.055)
    panel("bladeFuller", [
        (0.73, -0.39, 1.36), (0.73, -0.39, 2.56),
        (0.75, -0.39, 2.56), (0.75, -0.39, 1.36),
    ], m["glow"], 0.012)
    gem("swordRune", (0.74, -0.40, 1.70), 0.12, m["glow"])
    # 盾牌（左手）
    panel("shield", [
        (-0.46, -0.46, 1.36), (-0.22, -0.50, 1.46),
        (-0.10, -0.52, 1.10), (-0.22, -0.50, 0.76),
        (-0.46, -0.46, 0.86), (-0.58, -0.45, 1.10),
    ], m["armor"], 0.07)
    torus("shieldRim", (-0.34, -0.50, 1.10), 0.36, 0.035, m["trim"], rot=(0, 0, 0))
    gem("shieldCrest", (-0.34, -0.55, 1.12), 0.19, m["trim"])
    cape(m, m["cloth"], top=1.72, bottom=0.16, width=0.92, back=0.30)
    export("hero-hero")


def hero_astronaut():
    """星界旅者：球形头盔、发光面罩、喷射背包、悬浮环与能量枪。"""
    clear_scene()
    m = {
        "cloth": mat("suit", 0x7048E8, roughness=0.65),
        "armor": mat("shell", 0xDDE3EE, metallic=0.4, roughness=0.32),
        "trim": mat("chrome", 0xF8FAFF, metallic=0.85, roughness=0.18),
        "dark": mat("dark", 0x1B2440),
        "skin": mat("skin", 0xF0C9A4),
        "white": mat("eyeWhite", 0xFFFFFF),
        "glow": mat("energy", 0x7DF9FF, glow=0x22D3EE, power=3.4),
        "mouth": mat("mouth", 0x8C5A52),
    }
    z = body(m, height=1.0, bulk=1.0, head_r=0.32, pose="neutral")
    # 球形头盔
    ball("helmet", (0, 0, z + 0.02), 0.39, m["armor"], seg=24, rings=16)
    ball("visor", (0, -0.31, z + 0.04), 0.27, m["glow"],
         scale=(1.05, 0.40, 0.80), seg=22, rings=14)
    torus("helmetSeam", (0, 0, z + 0.02), 0.39, 0.035, m["trim"], rot=(PI / 2, 0, 0))
    # 背包与喷口
    ball("pack", (0, 0.38, 1.36), 0.34, m["armor"], scale=(1.05, 0.55, 1.0), seg=18, rings=12)
    for sign in (-1, 1):
        cone("thruster", (sign * 0.22, 0.50, 1.18), 0.14, 0.18, 0.44, m["trim"],
             verts=14, rot=(PI, 0, 0))
        ball("flame", (sign * 0.22, 0.50, 0.90), 0.12, m["glow"], scale=(1, 1, 1.5))
    # 悬浮环
    torus("halo", (0, 0, z + 0.72), 0.56, 0.05, m["glow"], rot=(PI / 2, 0, 0))
    # 能量枪
    rod("gunBody", (0.66, -0.10, 0.92), (0.66, -0.10, 1.42), 0.10, m["armor"], 14)
    box("gunShell", (0.66, -0.10, 1.18), (0.26, 0.30, 0.36), m["armor"], bevel=0.05)
    cone("gunBarrel", (0.66, -0.34, 1.30), 0.075, 0.075, 0.44, m["trim"],
         verts=14, rot=(PI / 2, 0, 0))
    ball("gunCore", (0.66, -0.10, 1.18), 0.10, m["glow"])
    gem("chestCore", (0, -0.32, 1.34), 0.15, m["glow"])
    export("hero-astronaut")


def hero_detective():
    """暗影猎手：兜帽、面罩、双匕首、发光双眼。"""
    clear_scene()
    m = {
        "cloth": mat("cloak", 0x36415C, roughness=0.88),
        "armor": mat("leather", 0x4B5568, roughness=0.7),
        "trim": mat("brass", 0xD4A24C, metallic=0.6, roughness=0.35),
        "dark": mat("dark", 0x141926),
        "skin": mat("skin", 0xECC09A),
        "white": mat("eyeWhite", 0xFFF7E0),
        "glow": mat("shadowEye", 0xFFE08A, glow=0xFFB020, power=3.0),
        "mouth": mat("mouth", 0x7A4A44),
    }
    z = body(m, height=0.99, bulk=0.92, head_r=0.31, pose="guard")
    # 兜帽
    ball("hoodBack", (0, 0.08, z + 0.14), 0.40, m["cloth"], scale=(1.05, 1, 1.05), seg=20, rings=14)
    cone("hoodTop", (0, 0.06, z + 0.42), 0.30, 0.06, 0.42, m["cloth"], verts=14)
    panel("hoodRim", [
        (-0.38, -0.18, z + 0.28), (0.38, -0.18, z + 0.28),
        (0.30, -0.36, z - 0.20), (-0.30, -0.36, z - 0.20),
    ], m["cloth"], 0.03)
    ball("faceShadow", (0, -0.33, z + 0.02), 0.27, m["dark"],
         scale=(1, 0.42, 0.92), seg=16, rings=10)
    box("mask", (0, -0.36, z - 0.12), (0.40, 0.10, 0.17), m["armor"], bevel=0.04)
    face(m, z, expression="angry", iris=0xF5A623)
    # 交叉皮带
    for sign in (-1, 1):
        panel("strap", [
            (sign * 0.14, -0.30, 1.52), (sign * 0.28, -0.31, 1.50),
            (sign * -0.20, -0.32, 0.92), (sign * -0.32, -0.31, 0.94),
        ], m["trim"], 0.025)
    # 双匕首
    for sign in (-1, 1):
        hx = sign * 0.44
        panel("dagger", [
            (hx, -0.42, 0.92), (hx + sign * 0.06, -0.42, 1.06),
            (hx + sign * 0.20, -0.42, 1.50), (hx + sign * 0.10, -0.42, 1.52),
        ], m["trim"], 0.04)
        box("daggerGuard", (hx + sign * 0.06, -0.42, 0.98),
            (0.24, 0.08, 0.07), m["dark"], rot=(0, 0, sign * 0.2))
    cape(m, m["cloth"], top=1.66, bottom=0.18, width=0.80, back=0.30, split=True)
    export("hero-detective")


def hero_cat():
    """灵猫刺客：猫耳、面罩、长尾、爪刃，轻盈剪影。"""
    clear_scene()
    m = {
        "cloth": mat("suit", 0xE8842B, roughness=0.72),
        "armor": mat("guard", 0xF5C44E, metallic=0.35, roughness=0.4),
        "trim": mat("gold", 0xFFE29A, metallic=0.6, roughness=0.3),
        "dark": mat("dark", 0x2A2118),
        "skin": mat("skin", 0xF5D6B4),
        "white": mat("eyeWhite", 0xF2FFF8),
        "glow": mat("catEye", 0x8DF6D0, glow=0x34D399, power=2.8),
        "mouth": mat("mouth", 0x8C5A52),
    }
    z = body(m, height=0.96, bulk=0.80, head_r=0.31, pose="guard")
    # 猫耳
    for sign in (-1, 1):
        cone("catEar", (sign * 0.23, 0, z + 0.38), 0.17, 0.0, 0.42, m["cloth"],
             verts=6, rot=(0, 0, sign * 0.24))
        cone("earInner", (sign * 0.23, -0.05, z + 0.36), 0.09, 0.0, 0.28, m["glow"],
             verts=6, rot=(0, 0, sign * 0.24))
    # 面罩 + 胡须
    ball("mask", (0, -0.30, z - 0.06), 0.26, m["dark"], scale=(1, 0.42, 0.55), seg=16, rings=10)
    for sign in (-1, 1):
        for i in range(2):
            rod("whisker", (sign * 0.18, -0.36, z - 0.05 - i * 0.06),
                (sign * 0.46, -0.34, z - 0.02 - i * 0.11), 0.012, m["trim"], 6)
    face(m, z, expression="angry", iris=0x34D399)
    # 长尾（分段）
    for i in range(5):
        cone("tail", (0.16 + i * 0.13, 0.22 + i * 0.16, 0.86 + i * 0.14),
             0.095 - i * 0.012, 0.085 - i * 0.012, 0.34, m["cloth"],
             verts=10, rot=(0.6, 0, PI / 2.6))
    # 爪刃
    for sign in (-1, 1):
        for i in (-1, 0, 1):
            cone("claw", (sign * 0.46 + i * 0.07, -0.48, 0.90),
                 0.035, 0.0, 0.34, m["trim"], verts=6,
                 rot=(PI / 2, 0, sign * 0.15))
    cape(m, m["cloth"], top=1.54, bottom=0.26, width=0.60, split=True)
    export("hero-cat")


def hero_fox():
    """狐火术士：狐耳、三尾、白毛领、漂浮狐火与折扇。"""
    clear_scene()
    m = {
        "cloth": mat("robe", 0xE85D2A, roughness=0.8),
        "armor": mat("leather", 0xB54520, roughness=0.65),
        "trim": mat("cream", 0xFFF1DC, roughness=0.85),
        "dark": mat("dark", 0x3A221C),
        "skin": mat("skin", 0xF8DAB8),
        "white": mat("eyeWhite", 0xFFFDF8),
        "glow": mat("foxFire", 0x9BF6FF, glow=0x22D3EE, power=3.6),
        "mouth": mat("mouth", 0x8C5A52),
    }
    z = body(m, height=1.0, bulk=0.88, head_r=0.30, pose="cast")
    # 狐耳
    for sign in (-1, 1):
        cone("foxEar", (sign * 0.25, 0, z + 0.38), 0.19, 0.0, 0.46, m["cloth"],
             verts=6, rot=(0, 0, sign * 0.28))
        cone("foxEarInner", (sign * 0.25, -0.06, z + 0.36), 0.10, 0.0, 0.30, m["trim"],
             verts=6, rot=(0, 0, sign * 0.28))
    # 口鼻与脸颊
    cone("snout", (0, -0.34, z - 0.10), 0.11, 0.03, 0.22, m["trim"],
         verts=10, rot=(-PI / 2, 0, 0))
    for sign in (-1, 1):
        ball("cheek", (sign * 0.22, -0.25, z - 0.06), 0.14, m["trim"],
             scale=(1, 0.5, 0.7), seg=14, rings=10)
    face(m, z, expression="smile", iris=0x22D3EE)
    # 白毛领
    torus("furCollar", (0, 0, 1.64), 0.42, 0.13, m["trim"], rot=(PI / 2, 0, 0))
    # 三条狐尾
    for i in range(3):
        x = (i - 1) * 0.32
        cone("foxTail", (x, 0.36 + abs(i - 1) * 0.08, 0.94), 0.18, 0.04, 1.05,
             m["cloth"], verts=12, rot=(-0.85, 0, (i - 1) * 0.34))
        cone("foxTailTip", (x + (i - 1) * 0.12, 0.74, 1.32), 0.10, 0.0, 0.32,
             m["trim"], verts=12, rot=(-0.85, 0, (i - 1) * 0.34))
    # 折扇
    for i in range(7):
        a = -0.8 + i * 0.267
        panel("fan", [
            (0.58, -0.38, 1.58),
            (0.58 + math.sin(a) * 0.56, -0.40, 1.58 + math.cos(a) * 0.56),
            (0.58 + math.sin(a + 0.24) * 0.52, -0.40, 1.58 + math.cos(a + 0.24) * 0.52),
        ], m["trim"], 0.018)
    # 漂浮狐火
    for i, (x, y, zz) in enumerate(((0.40, -0.30, 2.40), (0.94, -0.26, 2.22), (0.70, -0.34, 2.66))):
        ball("foxFlame", (x, y, zz), 0.11, m["glow"], seg=14, rings=10)
    export("hero-fox")


def hero_panda():
    """熊猫武僧：圆润体型、黑眼圈、红腰带、拳套与竹棍。"""
    clear_scene()
    m = {
        "cloth": mat("furWhite", 0xF2F4F6, roughness=0.9),
        "armor": mat("furBlack", 0x26292E, roughness=0.85),
        "trim": mat("sash", 0xD6443A, roughness=0.8),
        "dark": mat("dark", 0x15181D),
        "skin": mat("skin", 0xF2F4F6),
        "white": mat("eyeWhite", 0xFFFFFF),
        "glow": mat("focus", 0xFFD98A, glow=0xFFB020, power=2.2),
        "mouth": mat("mouth", 0x2A2A2A),
    }
    z = body(m, height=0.98, bulk=1.24, head_r=0.36, pose="guard")
    # 黑耳与眼圈
    for sign in (-1, 1):
        ball("pandaEar", (sign * 0.28, 0, z + 0.32), 0.15, m["armor"], seg=14, rings=10)
        ball("eyePatch", (sign * 0.15, -0.31, z + 0.05), 0.15, m["armor"],
             scale=(1, 0.38, 1.18), seg=16, rings=10)
    ball("nose", (0, -0.40, z - 0.07), 0.065, m["dark"], seg=12, rings=8)
    face(m, z, expression="kind", iris=0x2B2B2B)
    # 腰带与飘带
    torus("sash", (0, 0, 0.96), 0.42, 0.10, m["trim"], rot=(PI / 2, 0, 0))
    for sign in (-1, 1):
        panel("sashTail", [
            (sign * 0.30, -0.28, 0.92), (sign * 0.44, -0.28, 0.88),
            (sign * 0.48, -0.34, 0.30), (sign * 0.32, -0.34, 0.34),
        ], m["trim"], 0.03)
    # 大拳套
    for sign in (-1, 1):
        ball("glove", (sign * 0.48, -0.44, 0.96), 0.20, m["armor"], seg=16, rings=12)
        torus("gloveRing", (sign * 0.48, -0.44, 0.96), 0.19, 0.035, m["trim"],
              rot=(0, PI / 2, 0))
    # 竹棍
    rod("staff", (-0.72, -0.42, 0.60), (-0.80, -0.36, 2.30), 0.055, m["trim"], 12)
    for i in range(3):
        torus("bambooNode", (-0.75 + i * 0.02, -0.40, 0.80 + i * 0.58), 0.06, 0.02, m["armor"],
              rot=(0, 0, -0.05))
    gem("staffGem", (-0.82, -0.36, 2.34), 0.12, m["glow"])
    export("hero-panda")


def hero_tiger():
    """猛虎战士：虎纹、兽首肩甲、巨斧与兽皮战裙。"""
    clear_scene()
    m = {
        "cloth": mat("pelt", 0xE5822A, roughness=0.82),
        "armor": mat("bronze", 0x9A6B3F, metallic=0.55, roughness=0.38),
        "trim": mat("bone", 0xF3E6C8, roughness=0.7),
        "dark": mat("stripe", 0x2A2018),
        "skin": mat("skin", 0xF0C49A),
        "white": mat("eyeWhite", 0xFFF6E8),
        "glow": mat("warPaint", 0xFF8354, glow=0xFF5722, power=2.2),
        "mouth": mat("mouth", 0x7A3E32),
    }
    z = body(m, height=1.04, bulk=1.16, head_r=0.32, pose="guard")
    # 虎耳与虎纹
    for sign in (-1, 1):
        cone("tigerEar", (sign * 0.25, 0, z + 0.36), 0.15, 0.02, 0.32, m["cloth"],
             verts=7, rot=(0, 0, sign * 0.22))
        for i in range(2):
            box("stripe", (sign * (0.18 + i * 0.07), -0.28, z + 0.12 - i * 0.11),
                (0.09, 0.035, 0.055), m["dark"], rot=(0, 0, sign * 0.32), bevel=0.01)
    box("foreheadStripe", (0, -0.30, z + 0.20), (0.055, 0.035, 0.18), m["dark"], bevel=0.01)
    cone("snout", (0, -0.35, z - 0.11), 0.13, 0.05, 0.20, m["trim"],
         verts=10, rot=(-PI / 2, 0, 0))
    face(m, z, expression="angry", iris=0xE85D2A)
    # 兽首肩甲
    for sign in (-1, 1):
        ball("beastShoulder", (sign * 0.58, 0, 1.64), 0.26, m["armor"],
             scale=(1.1, 0.9, 0.9), seg=18, rings=12)
        cone("shoulderFang", (sign * 0.66, -0.12, 1.74), 0.085, 0.0, 0.28, m["trim"],
             verts=7, rot=(PI / 2, 0, sign * 0.3))
    # 战裙
    for i in range(6):
        a = i / 6 * 2 * PI
        panel("skirt", [
            (math.cos(a) * 0.32, math.sin(a) * 0.30, 0.94),
            (math.cos(a + 0.5) * 0.32, math.sin(a + 0.5) * 0.30, 0.94),
            (math.cos(a + 0.5) * 0.44, math.sin(a + 0.5) * 0.44, 0.38),
            (math.cos(a) * 0.44, math.sin(a) * 0.44, 0.38),
        ], m["cloth"], 0.03)
    # 巨斧
    rod("axeHandle", (0.48, -0.44, 0.90), (0.80, -0.36, 2.52), 0.06, m["armor"], 12)
    panel("axeBladeFront", [
        (0.80, -0.38, 2.02), (0.80, -0.38, 2.48),
        (1.46, -0.38, 2.36), (1.52, -0.38, 2.06),
    ], m["trim"], 0.07)
    panel("axeBladeBack", [
        (0.80, -0.38, 2.02), (0.80, -0.38, 2.48),
        (0.42, -0.38, 2.40), (0.38, -0.38, 2.08),
    ], m["armor"], 0.07)
    gem("axeRune", (0.80, -0.44, 2.24), 0.12, m["glow"])
    cape(m, m["cloth"], top=1.66, bottom=0.22, width=0.74, back=0.30, split=True)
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
