"""英语勇士 MOBA 英雄模型 v3：精细版（PBR 材质 + 立体五官 + 分层护甲 + 发丝）。

在 v2 基础上大幅提升细节密度：
- 材质：金属清漆、布料绒感、皮肤次表面、宝石自发光
- 面部：下巴/颧骨/耳朵/眼窝/眼睑/睫毛/鼻梁鼻翼/上下唇，一缕缕发丝
- 身体：胸肌/腹肌/二头肌轮廓，分层胸甲/肩甲/腿甲，铆钉与宝石
- 四肢：手指、护腕、护膝、靴子多层
- 武器：血槽、雕花护手、缠绕剑柄、符文宝石

全部角色为原创，仅借鉴 MOBA 通用美术语言，不复制任何 IP 的具体设计。

运行：
  /Applications/Blender.app/Contents/MacOS/Blender --background --python web/tools/create_hero_models_v3.py
输出：web/public/models/hero-{id}.glb
"""

import math
import os

import bpy
from mathutils import Vector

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
    for coll in (bpy.data.meshes, bpy.data.materials):
        for block in list(coll):
            coll.remove(block)


def rgb(h):
    return ((h >> 16) & 255) / 255.0, ((h >> 8) & 255) / 255.0, (h & 255) / 255.0


def mat(name, color, metallic=0.0, roughness=0.7, glow=None, power=0.0,
        coat=0.0, sheen=0.0, subsurface=0.0):
    """PBR 材质。coat=清漆(金属抛光)，sheen=绒感(布料)，subsurface=次表面(皮肤)。"""
    m = bpy.data.materials.new(name)
    c = rgb(color)
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness

    def setin(key, value):
        if key in p.inputs:
            p.inputs[key].default_value = value

    setin("Coat Weight", coat)
    setin("Coat Roughness", 0.18)
    setin("Sheen Weight", sheen)
    setin("Sheen Roughness", 0.55)
    setin("Subsurface Weight", subsurface)
    if subsurface:
        setin("Subsurface Radius", (0.9, 0.45, 0.25))
    if glow is not None:
        g = rgb(glow)
        setin("Emission Color", (*g, 1))
        setin("Emission Strength", power)
    return m


def palette(primary, secondary, gold, skin, glow, dark=None):
    """一套角色共享的材质字典。

    金属度刻意压低（0.28/0.36）：无 HDR 环境贴图时高金属度会反射灰色环境，
    导致配色发灰；保留 coat 清漆维持高光，基础色得以鲜明呈现。
    """
    return {
        "cloth": mat("cloth", primary, roughness=0.86, sheen=0.3),
        "armor": mat("armor", secondary, metallic=0.28, roughness=0.34, coat=0.38),
        "trim": mat("trim", gold, metallic=0.36, roughness=0.26, coat=0.5),
        "dark": mat("dark", dark or 0x202637, roughness=0.75),
        "skin": mat("skin", skin, roughness=0.72, subsurface=0.16),
        "white": mat("eyeWhite", 0xFFFFFF, roughness=0.35),
        "glow": mat("glow", glow, glow=glow, power=2.6),
        "mouth": mat("mouth", 0x8B5550, roughness=0.8),
        "iris": mat("iris", glow, glow=glow, power=0.4),
    }


def finish(o, material, name, smooth=True):
    o.name = name
    if material:
        o.data.materials.append(material)
    for poly in o.data.polygons:
        poly.use_smooth = smooth
    return o


def ball(name, loc, r, material, scale=(1, 1, 1), seg=16, rings=12, smooth=True):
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
        mod.segments = 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name, smooth)


def cone(name, loc, r1, r2, depth, material, rot=(0, 0, 0), verts=12, smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    o = bpy.context.object
    o.rotation_euler = rot
    return finish(o, material, name, smooth)


def rod(name, a, b, radius, material, verts=10, radius2=None):
    """两点之间的圆柱/锥台，自动朝向。"""
    va, vb = Vector(a), Vector(b)
    d = vb - va
    if d.length < 1e-5:
        return None
    mid = (va + vb) * 0.5
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=radius,
        radius2=radius if radius2 is None else radius2,
        depth=d.length, location=mid,
    )
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return finish(o, material, name)


def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=24, minor_segments=6, location=loc, rotation=rot,
    )
    return finish(bpy.context.object, material, name)


def panel(name, points, material, thickness=0.04, smooth=False):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("solid", "SOLIDIFY")
    mod.thickness = thickness
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o, material, name, smooth)


def gem(name, loc, size, material):
    cone(name + "Up", (loc[0], loc[1], loc[2] + size * 0.42), size * 0.78, 0, size,
         material, verts=4, smooth=False)
    cone(name + "Down", (loc[0], loc[1], loc[2] - size * 0.42), 0, size * 0.78, size,
         material, verts=4, smooth=False)


def rivets(name, points, material, r=0.022):
    """沿给定点批量放置铆钉。"""
    for i, p in enumerate(points):
        ball("%s%d" % (name, i), p, r, material, seg=8, rings=6)


def export(name):
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT_DIR, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True,
    )
    print("EXPORTED", path)


# --------------------------------------------------------------------------
# 立体面部
# --------------------------------------------------------------------------

def detailed_face(m, z, expression="calm", iris_color=0x5AC8FA, face_y=-0.30, head_r=0.34):
    """下巴/颧骨/耳朵/眼窝/眼睑/睫毛/鼻梁鼻翼/上下唇，比 v2 更立体。"""
    skin = m["skin"]
    white = m["white"]
    dark = m["dark"]
    iris_mat = m.get("iris") or mat("iris", iris_color, glow=iris_color, power=0.4)

    # 下巴与颧骨，塑造脸型轮廓
    ball("chin", (0, face_y + 0.03, z - head_r * 0.72), head_r * 0.42, skin,
         scale=(0.82, 0.55, 0.7), seg=14, rings=10)
    for sign in (-1, 1):
        ball("cheekbone", (sign * head_r * 0.66, face_y + 0.06, z - head_r * 0.18),
             head_r * 0.30, skin, scale=(1, 0.6, 0.9), seg=14, rings=10)

    # 耳朵
    for sign in (-1, 1):
        ball("ear", (sign * head_r * 0.96, 0.01, z - 0.02), head_r * 0.26, skin,
             scale=(0.55, 0.42, 1.0), seg=12, rings=8)
        ball("earInner", (sign * head_r * 1.02, -0.06, z - 0.02), head_r * 0.14,
             mat("innerEar", 0xD99C86), scale=(0.4, 0.35, 0.9), seg=10, rings=6)

    # 眼窝 + 大眼 + 虹膜 + 瞳孔 + 高光 + 上下眼睑 + 睫毛
    for sign in (-1, 1):
        ex = sign * head_r * 0.44
        ball("socket", (ex, face_y + 0.03, z + head_r * 0.12), head_r * 0.33,
             mat("socketShade", 0xC99B85), scale=(1, 0.35, 0.7), seg=14, rings=10)
        ball("eyeWhite", (ex, face_y - 0.02, z + head_r * 0.12), head_r * 0.26, white,
             scale=(1, 0.48, 0.72), seg=18, rings=12)
        ball("iris", (ex, face_y - 0.075, z + head_r * 0.12), head_r * 0.155, iris_mat,
             scale=(1, 0.42, 1), seg=16, rings=10)
        ball("pupil", (ex, face_y - 0.10, z + head_r * 0.12), head_r * 0.085,
             mat("pupil", 0x141B28), scale=(1, 0.4, 1), seg=12, rings=8)
        for k, (gx, gz) in enumerate(((-0.045, 0.035), (0.045, -0.03))):
            ball("glint%d" % k, (ex + gx, face_y - 0.12, z + head_r * 0.12 + gz),
                 head_r * 0.045, white, seg=8, rings=6)
        # 上眼睑（眉骨下方的弧）
        ball("upperLid", (ex, face_y - 0.04, z + head_r * 0.29), head_r * 0.27, skin,
             scale=(1.05, 0.32, 0.30), seg=14, rings=8)
        # 睫毛
        for k in range(3):
            cone("lash", (ex + (k - 1) * head_r * 0.15, face_y - 0.085,
                          z + head_r * 0.25), head_r * 0.02, 0, head_r * 0.09,
                 dark, verts=5, rot=(PI / 2.6, 0, sign * 0.2))
        # 眉毛
        angle = 0.28 if expression == "angry" else (-0.18 if expression == "kind" else 0.06)
        box("brow", (ex, face_y - 0.05, z + head_r * 0.42),
            (head_r * 0.46, head_r * 0.08, head_r * 0.10), dark,
            rot=(0, sign * angle, sign * -0.14), bevel=head_r * 0.03)

    # 鼻梁 + 鼻头 + 鼻翼 + 鼻孔
    rod("noseBridge", (0, face_y + 0.02, z + head_r * 0.18),
        (0, face_y - 0.13, z - head_r * 0.06), head_r * 0.085, skin, 10)
    ball("noseTip", (0, face_y - 0.15, z - head_r * 0.10), head_r * 0.11, skin,
         scale=(1, 0.8, 0.8), seg=12, rings=8)
    for sign in (-1, 1):
        ball("nostril", (sign * head_r * 0.10, face_y - 0.20, z - head_r * 0.11),
             head_r * 0.04, mat("nostril", 0x9A6C5A), seg=8, rings=6)

    # 上下唇
    lip = m["mouth"]
    if expression == "smile":
        ball("upperLip", (0, face_y - 0.13, z - head_r * 0.34), head_r * 0.20, lip,
             scale=(1, 0.32, 0.26), seg=14, rings=8)
        ball("lowerLip", (0, face_y - 0.14, z - head_r * 0.44), head_r * 0.17, lip,
             scale=(1, 0.32, 0.28), seg=14, rings=8)
    else:
        box("mouth", (0, face_y - 0.14, z - head_r * 0.38),
            (head_r * 0.40, head_r * 0.06, head_r * 0.08), lip, bevel=head_r * 0.025)


def hair_strands(m, z, head_r, color, style="spiky", count=12, y_bias=0.0):
    """一缕缕发丝，形成有体积的发型。"""
    hair = mat("hair", color, roughness=0.78, sheen=0.25)
    if style == "spiky":
        for i in range(count):
            a = i / count * 2 * PI
            spread = head_r * (0.6 + 0.32 * math.sin(i * 2.3))
            x = math.cos(a) * spread
            y = math.sin(a) * spread * 0.8 + y_bias
            h = head_r * (0.55 + 0.45 * abs(math.sin(i * 1.7)))
            cone("hairSpike", (x, y, z + head_r * 0.72 + h * 0.4),
                 head_r * 0.14, 0.0, h, hair, verts=6,
                 rot=(math.sin(a) * 0.3, -math.cos(a) * 0.3, 0))
    elif style == "flowing":
        # 从头顶向后的发束
        for i in range(count):
            t = i / (count - 1) - 0.5
            x = t * head_r * 1.7
            for seg in range(2):
                sy = 0.06 + seg * 0.22
                sz = z + head_r * (0.75 - seg * 0.35)
                cone("hairLock", (x, sy, sz), head_r * (0.15 - seg * 0.04),
                     head_r * (0.11 - seg * 0.04), head_r * 0.55, hair, verts=7,
                     rot=(PI / 2.6, 0, -t * 0.3))
    elif style == "buzz":
        ball("hairCap", (0, y_bias, z + head_r * 0.22), head_r * 0.98, hair,
             scale=(0.98, 0.94, 0.86), seg=18, rings=12)


# --------------------------------------------------------------------------
# 身体：肌肉轮廓 + 分层护甲 + 手指
# --------------------------------------------------------------------------

def detailed_body(m, *, height=1.0, bulk=1.0, head_r=0.34, pose="neutral", cape_color=None):
    """宽肩窄腰，肌肉轮廓，分层护甲，手指。返回头部中心高度。"""
    hip = 0.92 * height
    waist = 1.09 * height
    chest = 1.38 * height
    shoulder = 1.58 * height
    neck = 1.72 * height
    head_z = 2.04 * height

    # ---- 腿：大腿/护膝/小腿/多层靴 ----
    for sign in (-1, 1):
        kx = sign * 0.25 * bulk
        fx = sign * 0.29 * bulk
        rod("thigh", (sign * 0.18 * bulk, 0, hip), (kx, -0.03, 0.58 * height),
            0.17 * bulk, m["cloth"], 12, radius2=0.14 * bulk)
        # 大腿护甲片
        panel("thighPlate", [
            (sign * 0.10 * bulk, -0.15, hip - 0.05),
            (sign * 0.32 * bulk, -0.15, hip - 0.08),
            (kx + sign * 0.14 * bulk, -0.16, 0.66 * height),
            (kx - sign * 0.10 * bulk, -0.16, 0.68 * height),
        ], m["armor"], 0.045)
        ball("knee", (kx, -0.10, 0.58 * height), 0.16 * bulk, m["trim"],
             scale=(1, 0.6, 1), seg=14, rings=10)
        rod("shin", (kx, -0.03, 0.56 * height), (fx, -0.05, 0.20 * height),
            0.135 * bulk, m["armor"], 12, radius2=0.11 * bulk)
        # 靴子：鞋底 + 鞋帮 + 靴筒 + 装饰带
        ball("sole", (fx, -0.14, 0.09 * height), 0.20 * bulk, m["dark"],
             scale=(1.05, 1.5, 0.42), seg=14, rings=10)
        ball("bootTop", (fx, -0.02, 0.20 * height), 0.17 * bulk, m["armor"],
             scale=(1, 1.05, 1.1), seg=14, rings=10)
        torus("bootBand", (fx, -0.02, 0.26 * height), 0.16 * bulk, 0.028, m["trim"],
              rot=(PI / 2, 0, 0))

    # ---- 躯干：骨盆/腹肌/胸肌/背阔肌 ----
    cone("hips", (0, 0, hip), 0.33 * bulk, 0.27 * bulk, 0.30 * height, m["cloth"], verts=16)
    ball("torso", (0, 0, chest - 0.02), 0.46 * bulk, m["cloth"],
         scale=(1.0, 0.58, 1.02), seg=20, rings=14)
    # 胸肌
    for sign in (-1, 1):
        ball("pec", (sign * 0.20 * bulk, -0.25 * bulk, chest + 0.02), 0.20 * bulk,
             m["skin"], scale=(1.0, 0.42, 0.85), seg=14, rings=10)
    # 腹肌六块
    for row in range(3):
        for sign in (-1, 1):
            ball("ab", (sign * 0.11 * bulk, -0.27 * bulk,
                        chest - 0.24 - row * 0.12), 0.085 * bulk, m["skin"],
                 scale=(1, 0.4, 0.8), seg=10, rings=8)
    # 背阔肌轮廓
    ball("back", (0, 0.16, chest), 0.40 * bulk, m["cloth"], scale=(1.05, 0.5, 1.0), seg=16, rings=12)
    cone("waist", (0, 0, waist), 0.27 * bulk, 0.30 * bulk, 0.20 * height, m["dark"], verts=16)

    # ---- 分层胸甲：主片 + 侧片 + 腹部甲 + 铆钉 ----
    panel("chestMain", [
        (-0.30 * bulk, -0.30 * bulk, chest + 0.20),
        (0.30 * bulk, -0.30 * bulk, chest + 0.20),
        (0.26 * bulk, -0.32 * bulk, chest - 0.16),
        (0, -0.34 * bulk, chest - 0.26),
        (-0.26 * bulk, -0.32 * bulk, chest - 0.16),
    ], m["armor"], 0.055)
    for sign in (-1, 1):
        panel("chestSide", [
            (sign * 0.30 * bulk, -0.28 * bulk, chest + 0.16),
            (sign * 0.46 * bulk, -0.16 * bulk, chest + 0.10),
            (sign * 0.42 * bulk, -0.18 * bulk, chest - 0.20),
            (sign * 0.24 * bulk, -0.30 * bulk, chest - 0.14),
        ], m["trim"], 0.04)
    gem("chestGem", (0, -0.37 * bulk, chest + 0.02), 0.14, m["glow"])
    rivets("chestRivet", [
        (-0.22 * bulk, -0.34 * bulk, chest + 0.14),
        (0.22 * bulk, -0.34 * bulk, chest + 0.14),
        (-0.20 * bulk, -0.35 * bulk, chest - 0.12),
        (0.20 * bulk, -0.35 * bulk, chest - 0.12),
    ], m["trim"], 0.024)
    # 腰带多层 + 垂饰
    torus("belt", (0, 0, hip + 0.10), 0.34 * bulk, 0.06, m["dark"], rot=(PI / 2, 0, 0))
    torus("beltTrim", (0, 0, hip + 0.16), 0.34 * bulk, 0.025, m["trim"], rot=(PI / 2, 0, 0))
    gem("buckle", (0, -0.34 * bulk, hip + 0.13), 0.13, m["glow"])

    # ---- 手臂：肩甲多层/二头肌/肘甲/护腕/手掌与手指 ----
    for sign in (-1, 1):
        sx = sign * 0.48 * bulk
        # 姿势分支
        if pose == "guard" and sign < 0:
            elbow = (sign * 0.66 * bulk, -0.24, 1.22 * height)
            hand = (sign * 0.44 * bulk, -0.44, 1.00 * height)
        elif pose == "cast" and sign > 0:
            elbow = (sign * 0.70 * bulk, -0.12, 1.36 * height)
            hand = (sign * 0.56 * bulk, -0.38, 1.64 * height)
        elif pose == "axe" and sign > 0:
            elbow = (sign * 0.74 * bulk, -0.20, 1.30 * height)
            hand = (sign * 0.52 * bulk, -0.46, 1.62 * height)
        else:
            elbow = (sign * 0.62 * bulk, -0.04, 1.22 * height)
            hand = (sign * 0.66 * bulk, -0.12, 0.94 * height)

        # 三角肌 + 上臂肌肉
        ball("deltoid", (sx, 0, shoulder - 0.06), 0.24 * bulk, m["skin"],
             scale=(1.05, 0.92, 1.0), seg=14, rings=10)
        rod("upperArm", (sx, 0, shoulder - 0.10), elbow, 0.14 * bulk, m["skin"], 12,
            radius2=0.115 * bulk)
        ball("bicep", (
            (sx + elbow[0]) * 0.5, (elbow[1] - 0.06) * 0.5,
            (shoulder - 0.10 + elbow[2]) * 0.5,
        ), 0.13 * bulk, m["skin"], scale=(1, 0.8, 1.25), seg=12, rings=8)
        # 肩甲多层 + 尖刺 + 铆钉
        ball("pauldron", (sx, 0.02, shoulder), 0.27 * bulk, m["armor"],
             scale=(1.12, 0.95, 0.85), seg=16, rings=12)
        panel("pauldronWing", [
            (sx - sign * 0.10, 0.02, shoulder + 0.18),
            (sx + sign * 0.30 * bulk, 0.02, shoulder + 0.12),
            (sx + sign * 0.34 * bulk, 0.04, shoulder - 0.22),
            (sx, 0.04, shoulder - 0.24),
        ], m["trim"], 0.04)
        cone("pauldronSpike", (sx + sign * 0.16 * bulk, 0, shoulder + 0.26),
             0.09, 0.0, 0.28, m["trim"], verts=7, rot=(0, 0, sign * -0.5))
        rivets("pauldronRivet", [
            (sx, -0.20, shoulder + 0.06), (sx + sign * 0.14 * bulk, -0.18, shoulder - 0.10),
        ], m["trim"], 0.022)

        # 肘甲 + 前臂 + 护腕
        ball("elbowGuard", elbow, 0.145 * bulk, m["armor"], seg=12, rings=8)
        rod("forearm", elbow, hand, 0.12 * bulk, m["cloth"], 12, radius2=0.10 * bulk)
        rod("bracer", (
            elbow[0] * 0.35 + hand[0] * 0.65,
            elbow[1] * 0.35 + hand[1] * 0.65,
            elbow[2] * 0.35 + hand[2] * 0.65,
        ), hand, 0.135 * bulk, m["armor"], 12, radius2=0.12 * bulk)
        torus("bracerRing", hand, 0.125 * bulk, 0.025, m["trim"])

        # 手掌 + 拇指 + 四指
        ball("palm", hand, 0.15 * bulk, m["skin"], scale=(1, 0.7, 1.0), seg=14, rings=10)
        for f in range(4):
            fx = hand[0] + (f - 1.5) * 0.055 * bulk
            rod("finger", (fx, hand[1] - 0.02, hand[2] - 0.06),
                (fx, hand[1] - 0.06, hand[2] - 0.18), 0.024 * bulk, m["skin"], 8)
        rod("thumb", (hand[0] + sign * 0.13 * bulk, hand[1] - 0.03, hand[2]),
            (hand[0] + sign * 0.20 * bulk, hand[1] - 0.08, hand[2] - 0.09),
            0.03 * bulk, m["skin"], 8)

    # ---- 脖子与头 ----
    rod("neck", (0, 0, neck - 0.06), (0, 0, head_z - 0.22), 0.115, m["skin"], 12)
    ball("head", (0, 0.02, head_z), head_r, m["skin"],
         scale=(0.94, 0.90, 1.04), seg=24, rings=16)
    if cape_color:
        panel("cape", [
            (-0.50 * bulk, 0.26, shoulder + 0.04),
            (0.50 * bulk, 0.26, shoulder + 0.04),
            (0.82 * bulk, 0.62, 0.30),
            (-0.82 * bulk, 0.62, 0.30),
        ], cape_color, 0.04)
        # 披风褶皱
        for i in (-1, 0, 1):
            rod("capeFold", (i * 0.28 * bulk, 0.28, shoulder - 0.04),
                (i * 0.42 * bulk, 0.64, 0.36), 0.03, cape_color, 6)
        gem("capeClasp", (0, -0.20, shoulder + 0.02), 0.12, m["trim"])
    return head_z


# --------------------------------------------------------------------------
# 8 位英雄
# --------------------------------------------------------------------------

def hero_wizard():
    """奥术法师：弯尖帽、长袍、发光法杖与环绕符文。"""
    clear_scene()
    m = palette(0x3B5BDB, 0x1E3A8A, 0xFFD43B, 0xF0C9A4, 0x38BDF8)
    z = detailed_body(m, height=1.0, bulk=0.84, head_r=0.33, pose="cast")
    cone("robeBottom", (0, 0, 0.48), 0.30, 0.52, 0.78, m["cloth"], verts=20)
    torus("robeHem", (0, 0, 0.12), 0.52, 0.05, m["trim"], rot=(PI / 2, 0, 0))
    # 帽子：宽檐 + 弯曲分段尖顶 + 帽带宝石
    ball("hatBrim", (0, 0, z + 0.22), 0.48, m["armor"], scale=(1, 1, 0.10), seg=24, rings=12)
    cone("hatBase", (0, 0, z + 0.40), 0.34, 0.28, 0.38, m["cloth"], verts=18)
    cone("hatMid", (0.06, 0, z + 0.70), 0.26, 0.14, 0.44, m["cloth"], verts=16, rot=(0, 0, -0.16))
    cone("hatTip", (0.18, 0, z + 0.98), 0.13, 0.0, 0.38, m["cloth"], verts=14, rot=(0, 0, -0.28))
    torus("hatBand", (0, 0, z + 0.30), 0.33, 0.05, m["trim"], rot=(PI / 2, 0, 0))
    gem("hatGem", (0, -0.32, z + 0.30), 0.12, m["glow"])
    detailed_face(m, z, expression="kind", iris_color=0x38BDF8)
    hair_strands(m, z, 0.33, 0x2A2438, style="flowing", count=8, y_bias=0.06)
    # 法杖：多段杆 + 金属爪 + 晶体簇 + 光环
    rod("staff", (0.55, -0.38, 0.82), (0.72, -0.30, 2.38), 0.045, m["dark"], 12)
    for i in range(5):
        a = i / 5 * 2 * PI
        cone("staffClaw", (0.72 + math.cos(a) * 0.17, -0.30 + math.sin(a) * 0.17, 2.40),
             0.035, 0.0, 0.36, m["trim"], verts=6,
             rot=(math.sin(a) * 0.4, -math.cos(a) * 0.4, 0))
    ball("staffOrb", (0.72, -0.30, 2.44), 0.16, m["glow"], seg=18, rings=12)
    torus("staffRing", (0.72, -0.30, 2.44), 0.24, 0.026, m["trim"], rot=(PI / 2, 0, 0))
    for i, (x, y, zz) in enumerate(((-0.60, -0.2, 1.95), (-0.50, -0.1, 2.34), (-0.78, -0.3, 2.18))):
        gem("rune%d" % i, (x, y, zz), 0.10 + i * 0.012, m["glow"])
    export("hero-wizard")


def hero_hero():
    """圣光骑士：羽饰头盔、分层板甲、巨剑血槽、纹章盾。"""
    clear_scene()
    m = palette(0xC92A2A, 0xC3CDD9, 0xFFC93C, 0xF0C19B, 0xFFD166, dark=0x232D3F)
    z = detailed_body(m, height=1.06, bulk=1.16, head_r=0.33, pose="guard",
                      cape_color=m["cloth"])
    # 头盔：盔体 + 面甲 + 颊甲 + 红缨
    ball("helm", (0, 0, z + 0.08), 0.35, m["armor"], scale=(1.03, 1, 1.06), seg=22, rings=14)
    box("visor", (0, -0.33, z + 0.04), (0.48, 0.10, 0.13), m["dark"], bevel=0.03)
    for sign in (-1, 1):
        cone("cheekGuard", (sign * 0.29, -0.23, z - 0.08), 0.10, 0.05, 0.30, m["armor"],
             verts=10, rot=(0, 0, sign * 0.25))
    gem("helmCrest", (0, -0.34, z + 0.28), 0.12, m["trim"])
    for i in range(4):
        cone("plume", (0, 0.04 + i * 0.04, z + 0.48 + i * 0.07),
             0.12 - i * 0.02, 0.0, 0.48, m["cloth"], verts=8, rot=(PI / 2.3, 0, 0))
    detailed_face(m, z, expression="angry", iris_color=0xF0A500)
    # 巨剑：握在右手(0.77,-0.12,1.0) → 剑竖直向上，护手贴近手
    sx, sy, sz = 0.77, -0.14, 1.02
    rod("swordGrip", (sx, sy, sz - 0.14), (sx, sy, sz + 0.16), 0.065, m["dark"], 12)
    for i in range(4):
        torus("gripWrap", (sx, sy, sz - 0.10 + i * 0.065), 0.07, 0.012, m["trim"],
              rot=(PI / 2, 0, 0))
    ball("pommel", (sx, sy, sz - 0.16), 0.09, m["trim"], seg=12, rings=8)
    box("crossGuard", (sx, sy, sz + 0.20), (0.52, 0.11, 0.11), m["trim"], bevel=0.03)
    for sign in (-1, 1):
        gem("guardGem", (sx + sign * 0.24, sy, sz + 0.20), 0.07, m["glow"])
    panel("blade", [
        (sx - 0.13, sy - 0.02, sz + 0.26), (sx - 0.13, sy - 0.02, sz + 1.66),
        (sx, sy - 0.02, sz + 1.82), (sx + 0.13, sy - 0.02, sz + 1.66),
        (sx + 0.13, sy - 0.02, sz + 0.26),
    ], m["armor"], 0.06)
    panel("bladeFuller", [
        (sx - 0.01, sy - 0.07, sz + 0.36), (sx - 0.01, sy - 0.07, sz + 1.60),
        (sx + 0.01, sy - 0.07, sz + 1.60), (sx + 0.01, sy - 0.07, sz + 0.36),
    ], m["glow"], 0.014)
    gem("bladeRune", (sx, sy - 0.08, sz + 0.72), 0.12, m["glow"])
    # 纹章盾：握在左手(-0.51,-0.44,1.06)
    cx, cy, cz = -0.55, -0.52, 1.08
    panel("shield", [
        (cx - 0.16, cy, cz + 0.30), (cx + 0.16, cy, cz + 0.40),
        (cx + 0.28, cy, cz + 0.04), (cx + 0.16, cy, cz - 0.30),
        (cx - 0.16, cy, cz - 0.20), (cx - 0.30, cy, cz + 0.04),
    ], m["armor"], 0.08)
    panel("shieldInset", [
        (cx - 0.13, cy - 0.05, cz + 0.24), (cx + 0.13, cy - 0.05, cz + 0.32),
        (cx + 0.22, cy - 0.05, cz + 0.04), (cx + 0.13, cy - 0.05, cz - 0.22),
        (cx - 0.13, cy - 0.05, cz - 0.14), (cx - 0.24, cy - 0.05, cz + 0.04),
    ], m["cloth"], 0.03)
    rivets("shieldRivet", [
        (cx - 0.16, cy - 0.08, cz + 0.24), (cx + 0.16, cy - 0.08, cz + 0.30),
        (cx + 0.24, cy - 0.08, cz + 0.04), (cx + 0.16, cy - 0.08, cz - 0.20),
        (cx - 0.16, cy - 0.08, cz - 0.12),
    ], m["trim"], 0.022)
    gem("shieldCrest", (cx, cy - 0.10, cz + 0.04), 0.20, m["trim"])
    export("hero-hero")


def hero_astronaut():
    """星界旅者：球形头盔、发光面罩、喷射背包、悬浮环与能量枪。"""
    clear_scene()
    m = palette(0x7048E8, 0xDDE3EE, 0xF8FAFF, 0xF0C9A4, 0x22D3EE, dark=0x1B2440)
    z = detailed_body(m, height=1.0, bulk=1.0, head_r=0.32, pose="neutral")
    # 头盔：壳体 + 发光面罩 + 密封圈 + 头顶天线
    ball("helmet", (0, 0, z + 0.02), 0.39, m["armor"], seg=24, rings=16)
    ball("visor", (0, -0.31, z + 0.04), 0.28, m["glow"],
         scale=(1.05, 0.40, 0.80), seg=22, rings=14)
    torus("helmetSeam", (0, 0, z + 0.02), 0.39, 0.04, m["trim"], rot=(PI / 2, 0, 0))
    torus("visorRim", (0, -0.30, z + 0.04), 0.27, 0.022, m["trim"], rot=(PI / 2, 0, 0))
    for sign in (-1, 1):
        rod("antenna", (sign * 0.24, 0, z + 0.30), (sign * 0.30, 0, z + 0.52), 0.018, m["trim"], 8)
        ball("antennaTip", (sign * 0.30, 0, z + 0.52), 0.035, m["glow"], seg=10, rings=6)
    # 背包 + 双喷口 + 火焰
    ball("pack", (0, 0.40, 1.38), 0.34, m["armor"], scale=(1.05, 0.55, 1.0), seg=18, rings=12)
    for sign in (-1, 1):
        cone("thruster", (sign * 0.22, 0.52, 1.20), 0.14, 0.18, 0.44, m["trim"],
             verts=14, rot=(PI, 0, 0))
        ball("flame", (sign * 0.22, 0.52, 0.92), 0.12, m["glow"], scale=(1, 1, 1.6), seg=14, rings=10)
    torus("halo", (0, 0, z + 0.72), 0.56, 0.05, m["glow"], rot=(PI / 2, 0, 0))
    # 能量枪：枪身 + 能量核心 + 枪管 + 握把
    rod("gunBody", (0.66, -0.12, 0.92), (0.66, -0.12, 1.44), 0.10, m["armor"], 14)
    box("gunShell", (0.66, -0.12, 1.20), (0.28, 0.32, 0.38), m["armor"], bevel=0.05)
    cone("gunBarrel", (0.66, -0.36, 1.32), 0.075, 0.075, 0.46, m["trim"],
         verts=14, rot=(PI / 2, 0, 0))
    torus("barrelRing", (0.66, -0.56, 1.32), 0.08, 0.02, m["glow"], rot=(PI / 2, 0, 0))
    ball("gunCore", (0.66, -0.12, 1.20), 0.11, m["glow"], seg=14, rings=10)
    rod("gunGrip", (0.66, -0.12, 1.00), (0.66, -0.16, 0.82), 0.055, m["dark"], 10)
    gem("chestCore", (0, -0.34, 1.36), 0.16, m["glow"])
    export("hero-astronaut")


def hero_detective():
    """暗影猎手：兜帽面罩、交叉皮带、双匕首、发光双眼。"""
    clear_scene()
    m = palette(0x36415C, 0x4B5568, 0xD4A24C, 0xECC09A, 0xFFB020, dark=0x141926)
    z = detailed_body(m, height=0.99, bulk=0.92, head_r=0.31, pose="guard")
    # 兜帽：后部体积 + 尖顶 + 帽檐 + 面部阴影
    ball("hoodBack", (0, 0.10, z + 0.16), 0.40, m["cloth"], scale=(1.05, 1, 1.05), seg=20, rings=14)
    cone("hoodTop", (0, 0.08, z + 0.44), 0.30, 0.05, 0.44, m["cloth"], verts=14)
    panel("hoodRim", [
        (-0.38, -0.18, z + 0.30), (0.38, -0.18, z + 0.30),
        (0.30, -0.38, z - 0.22), (-0.30, -0.38, z - 0.22),
    ], m["cloth"], 0.035)
    ball("faceShadow", (0, -0.34, z + 0.02), 0.27, m["dark"],
         scale=(1, 0.42, 0.92), seg=16, rings=10)
    box("mask", (0, -0.37, z - 0.14), (0.40, 0.10, 0.17), m["armor"], bevel=0.04)
    detailed_face(m, z, expression="angry", iris_color=0xF5A623, face_y=-0.34)
    # 交叉皮带 + 腰包 + 挂饰
    for sign in (-1, 1):
        panel("strap", [
            (sign * 0.14, -0.32, 1.54), (sign * 0.28, -0.33, 1.52),
            (sign * -0.20, -0.34, 0.94), (sign * -0.32, -0.33, 0.96),
        ], m["trim"], 0.028)
    box("pouch", (-0.44, -0.18, 0.90), (0.20, 0.16, 0.22), m["armor"], bevel=0.03)
    gem("pouchClasp", (-0.44, -0.27, 0.92), 0.07, m["trim"])
    # 双匕首：握在双手，刃向外上方
    for sign in (-1, 1):
        hx = -0.40 if sign < 0 else 0.61
        hy = -0.44 if sign < 0 else -0.12
        hz = 0.99 if sign < 0 else 0.93
        # 刀刃从手向外上方延伸
        ex = hx + sign * 0.10
        panel("dagger", [
            (hx, hy - 0.02, hz + 0.04), (hx + sign * 0.04, hy - 0.02, hz + 0.14),
            (ex + sign * 0.12, hy - 0.02, hz + 0.52), (ex + sign * 0.02, hy - 0.02, hz + 0.54),
        ], m["trim"], 0.045)
        panel("daggerFuller", [
            (hx + sign * 0.03, hy - 0.06, hz + 0.16),
            (ex + sign * 0.08, hy - 0.06, hz + 0.48),
            (ex + sign * 0.10, hy - 0.06, hz + 0.48),
            (hx + sign * 0.05, hy - 0.06, hz + 0.16),
        ], m["glow"], 0.012)
        box("daggerGuard", (hx + sign * 0.03, hy - 0.02, hz + 0.10),
            (0.24, 0.09, 0.07), m["dark"], rot=(0, 0, sign * 0.2))
        rod("daggerGrip", (hx, hy, hz + 0.06), (hx, hy, hz - 0.12), 0.035, m["dark"], 8)
    export("hero-detective")


def hero_cat():
    """灵猫刺客：猫耳、面罩、长尾、爪刃，轻盈剪影。"""
    clear_scene()
    m = palette(0xE8842B, 0xF5C44E, 0xFFE29A, 0xF5D6B4, 0x34D399, dark=0x2A2118)
    z = detailed_body(m, height=0.96, bulk=0.80, head_r=0.31, pose="guard")
    # 猫耳：外耳 + 内耳 + 耳毛
    for sign in (-1, 1):
        cone("catEar", (sign * 0.24, 0, z + 0.40), 0.18, 0.0, 0.44, m["cloth"],
             verts=6, rot=(0, 0, sign * 0.24))
        cone("earInner", (sign * 0.24, -0.06, z + 0.38), 0.10, 0.0, 0.30, m["glow"],
             verts=6, rot=(0, 0, sign * 0.24))
        for k in range(2):
            cone("earTuft", (sign * 0.20 + sign * k * 0.04, -0.02, z + 0.50),
                 0.025, 0.0, 0.14, m["trim"], verts=5, rot=(0, 0, sign * 0.4))
    ball("mask", (0, -0.31, z - 0.06), 0.26, m["dark"], scale=(1, 0.42, 0.55), seg=16, rings=10)
    for sign in (-1, 1):
        for i in range(2):
            rod("whisker", (sign * 0.18, -0.37, z - 0.05 - i * 0.06),
                (sign * 0.48, -0.35, z - 0.02 - i * 0.11), 0.012, m["trim"], 6)
    detailed_face(m, z, expression="angry", iris_color=0x34D399, face_y=-0.30)
    # 尾巴：分段 + 尾尖
    for i in range(5):
        cone("tail", (0.16 + i * 0.13, 0.22 + i * 0.16, 0.86 + i * 0.14),
             0.10 - i * 0.012, 0.09 - i * 0.012, 0.34, m["cloth"],
             verts=10, rot=(0.6, 0, PI / 2.6))
    ball("tailTip", (0.82, 1.02, 1.44), 0.09, m["trim"], seg=12, rings=8)
    # 爪刃：跟随 guard 姿势双手
    for sign in (-1, 1):
        hx = -0.35 if sign < 0 else 0.53
        hy = -0.44 if sign < 0 else -0.12
        hz = 0.96 if sign < 0 else 0.90
        ball("clawGuard", (hx, hy - 0.04, hz), 0.14, m["armor"], seg=12, rings=8)
        for i in (-1, 0, 1):
            cone("claw", (hx + i * 0.07, hy - 0.14, hz - 0.02),
                 0.035, 0.0, 0.32, m["trim"], verts=6, rot=(PI / 2, 0, sign * 0.15))
    export("hero-cat")


def hero_fox():
    """狐火术士：狐耳、三尾、白毛领、漂浮狐火与折扇。"""
    clear_scene()
    m = palette(0xE85D2A, 0xB54520, 0xFFF1DC, 0xF8DAB8, 0x22D3EE, dark=0x3A221C)
    z = detailed_body(m, height=1.0, bulk=0.88, head_r=0.30, pose="cast")
    # 狐耳：外耳 + 内耳 + 耳尖白毛
    for sign in (-1, 1):
        cone("foxEar", (sign * 0.26, 0, z + 0.40), 0.20, 0.0, 0.48, m["cloth"],
             verts=6, rot=(0, 0, sign * 0.28))
        cone("foxEarInner", (sign * 0.26, -0.07, z + 0.38), 0.11, 0.0, 0.32, m["trim"],
             verts=6, rot=(0, 0, sign * 0.28))
        cone("foxEarTip", (sign * 0.31, 0, z + 0.62), 0.05, 0.0, 0.14, m["trim"],
             verts=6, rot=(0, 0, sign * 0.28))
    # 口鼻 + 脸颊白毛
    cone("snout", (0, -0.35, z - 0.10), 0.12, 0.03, 0.24, m["trim"],
         verts=10, rot=(-PI / 2, 0, 0))
    for sign in (-1, 1):
        ball("cheek", (sign * 0.23, -0.25, z - 0.06), 0.15, m["trim"],
             scale=(1, 0.5, 0.7), seg=14, rings=10)
    detailed_face(m, z, expression="smile", iris_color=0x22D3EE)
    # 白毛领（多层）
    torus("furCollar", (0, 0, 1.64), 0.42, 0.14, m["trim"], rot=(PI / 2, 0, 0))
    torus("furCollar2", (0, -0.02, 1.58), 0.38, 0.10, m["cloth"], rot=(PI / 2, 0, 0))
    # 三条狐尾：分段 + 白尾尖
    for i in range(3):
        x = (i - 1) * 0.32
        cone("foxTail", (x, 0.38 + abs(i - 1) * 0.08, 0.96), 0.19, 0.05, 1.10,
             m["cloth"], verts=12, rot=(-0.85, 0, (i - 1) * 0.34))
        cone("foxTailTip", (x + (i - 1) * 0.14, 0.78, 1.36), 0.11, 0.0, 0.34,
             m["trim"], verts=12, rot=(-0.85, 0, (i - 1) * 0.34))
    # 折扇：扇骨 + 扇面 + 扇钉
    for i in range(7):
        a = -0.8 + i * 0.267
        panel("fan", [
            (0.58, -0.40, 1.60),
            (0.58 + math.sin(a) * 0.58, -0.42, 1.60 + math.cos(a) * 0.58),
            (0.58 + math.sin(a + 0.24) * 0.54, -0.42, 1.60 + math.cos(a + 0.24) * 0.54),
        ], m["trim"], 0.02)
        rod("fanRib", (0.58, -0.40, 1.60),
            (0.58 + math.sin(a) * 0.58, -0.42, 1.60 + math.cos(a) * 0.58),
            0.012, m["cloth"], 6)
    ball("fanPin", (0.58, -0.44, 1.60), 0.04, m["glow"], seg=10, rings=6)
    # 漂浮狐火
    for i, (x, y, zz) in enumerate(((0.40, -0.30, 2.42), (0.96, -0.26, 2.24), (0.72, -0.34, 2.68))):
        ball("foxFlame", (x, y, zz), 0.12, m["glow"], seg=14, rings=10)
        ball("foxFlameCore", (x, y, zz), 0.055, m["white"], seg=10, rings=6)
    export("hero-fox")


def hero_panda():
    """熊猫武僧：圆润体型、黑眼圈、红腰带、拳套与竹棍。"""
    clear_scene()
    m = palette(0xF2F4F6, 0x26292E, 0xD6443A, 0xF2F4F6, 0xFFB020, dark=0x15181D)
    z = detailed_body(m, height=0.98, bulk=1.24, head_r=0.36, pose="guard")
    # 黑耳 + 眼圈 + 鼻子
    for sign in (-1, 1):
        ball("pandaEar", (sign * 0.29, 0, z + 0.33), 0.16, m["armor"], seg=14, rings=10)
        ball("earInner", (sign * 0.29, -0.08, z + 0.33), 0.09, m["dark"], seg=10, rings=6)
        ball("eyePatch", (sign * 0.16, -0.32, z + 0.05), 0.16, m["armor"],
             scale=(1, 0.38, 1.18), seg=16, rings=10)
    ball("nose", (0, -0.42, z - 0.08), 0.07, m["dark"], seg=12, rings=8)
    detailed_face(m, z, expression="kind", iris_color=0x2B2B2B, face_y=-0.32)
    # 腰带 + 飘带 + 腰坠
    torus("sash", (0, 0, 0.96), 0.44, 0.11, m["trim"], rot=(PI / 2, 0, 0))
    for sign in (-1, 1):
        panel("sashTail", [
            (sign * 0.30, -0.30, 0.92), (sign * 0.46, -0.30, 0.88),
            (sign * 0.50, -0.36, 0.28), (sign * 0.34, -0.36, 0.32),
        ], m["trim"], 0.03)
    gem("sashGem", (0, -0.46, 0.96), 0.12, m["glow"])
    # 大拳套 + 指节：位置跟随 detailed_body 的 guard 姿势手部
    # bulk=1.24, height=0.98 → 手部 x=±0.44*1.24(左) / ±0.66*1.24, z≈0.94~1.0
    for sign in (-1, 1):
        hx = sign * (0.44 if sign < 0 else 0.66) * 1.24
        hy = -0.44 if sign < 0 else -0.12
        hz = 0.98 if sign < 0 else 0.92
        ball("glove", (hx, hy, hz), 0.20, m["armor"], seg=16, rings=12)
        torus("gloveRing", (hx, hy, hz), 0.19, 0.04, m["trim"], rot=(0, PI / 2, 0))
        for k in range(3):
            ball("knuckle", (hx + (k - 1) * 0.075, hy - 0.11, hz),
                 0.05, m["trim"], seg=10, rings=6)
    # 竹棍：竹节 + 端头宝石
    rod("staff", (-0.72, -0.44, 0.60), (-0.82, -0.38, 2.34), 0.058, m["trim"], 12)
    for i in range(4):
        torus("bambooNode", (-0.74 - i * 0.02, -0.42, 0.82 + i * 0.52), 0.064, 0.022,
              m["armor"], rot=(0, 0, -0.05))
    gem("staffGem", (-0.84, -0.38, 2.38), 0.13, m["glow"])
    export("hero-panda")


def hero_tiger():
    """猛虎战士：虎纹、兽首肩甲、巨斧与兽皮战裙。"""
    clear_scene()
    m = palette(0xE5822A, 0x9A6B3F, 0xF3E6C8, 0xF0C49A, 0xFF5722, dark=0x2A2018)
    z = detailed_body(m, height=1.04, bulk=1.16, head_r=0.32, pose="axe")
    # 虎耳 + 虎纹 + 口鼻
    for sign in (-1, 1):
        cone("tigerEar", (sign * 0.26, 0, z + 0.38), 0.16, 0.02, 0.34, m["cloth"],
             verts=7, rot=(0, 0, sign * 0.22))
        cone("earInner", (sign * 0.26, -0.06, z + 0.38), 0.08, 0.0, 0.22, m["trim"],
             verts=6, rot=(0, 0, sign * 0.22))
        for i in range(2):
            box("stripe", (sign * (0.18 + i * 0.07), -0.29, z + 0.12 - i * 0.11),
                (0.09, 0.035, 0.055), m["dark"], rot=(0, 0, sign * 0.32), bevel=0.01)
    box("foreheadStripe", (0, -0.31, z + 0.20), (0.055, 0.035, 0.18), m["dark"], bevel=0.01)
    cone("snout", (0, -0.36, z - 0.11), 0.14, 0.05, 0.20, m["trim"],
         verts=10, rot=(-PI / 2, 0, 0))
    detailed_face(m, z, expression="angry", iris_color=0xE85D2A)
    # 战裙：多片 + 边缘装饰
    for i in range(6):
        a = i / 6 * 2 * PI
        panel("skirt", [
            (math.cos(a) * 0.32, math.sin(a) * 0.30, 0.94),
            (math.cos(a + 0.5) * 0.32, math.sin(a + 0.5) * 0.30, 0.94),
            (math.cos(a + 0.5) * 0.46, math.sin(a + 0.5) * 0.46, 0.38),
            (math.cos(a) * 0.46, math.sin(a) * 0.46, 0.38),
        ], m["cloth"], 0.03)
        gem("skirtStud", (math.cos(a + 0.25) * 0.40, math.sin(a + 0.25) * 0.40, 0.62),
            0.05, m["trim"])
    # 巨斧：斧柄缠绕 + 双面斧刃 + 铆钉 + 符文
    rod("axeHandle", (0.50, -0.46, 0.90), (0.82, -0.36, 2.54), 0.06, m["armor"], 12)
    for i in range(3):
        torus("handleWrap", (0.56 + i * 0.04, -0.44, 1.10 + i * 0.14), 0.07, 0.015,
              m["dark"], rot=(0, 0, -0.12))
    panel("axeBladeFront", [
        (0.82, -0.38, 2.04), (0.82, -0.38, 2.50),
        (1.48, -0.38, 2.38), (1.54, -0.38, 2.08),
    ], m["trim"], 0.08)
    panel("axeBladeBack", [
        (0.82, -0.38, 2.04), (0.82, -0.38, 2.50),
        (0.42, -0.38, 2.42), (0.38, -0.38, 2.10),
    ], m["armor"], 0.08)
    rivets("axeRivet", [(0.90, -0.44, 2.12), (0.90, -0.44, 2.40)], m["armor"], 0.03)
    gem("axeRune", (0.82, -0.46, 2.27), 0.13, m["glow"])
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
