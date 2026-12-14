"""批量压缩 AI 模型：减面、降贴图、按类型归一化高度，覆盖 public/models/。

英雄目标高度 2.4（与现有场景一致），怪物目标高度 1.8（战斗中略小于英雄）。
用法：Blender --background --python batch_optimize_ai.py
"""
import bpy
import os
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AI_DIR = os.path.join(ROOT, "ai-models")
OUT_DIR = os.path.join(ROOT, "public/models")
HEROES = ["wizard", "astronaut", "detective", "cat", "panda", "tiger"]
MONSTERS = ["letter", "dino", "wolf", "spider", "dragon", "owl", "octopus", "unicorn"]
TEX_SIZE = 1024
RATIO = 0.04  # 混元原始约 50 万面；Meshy 已按 30000 面输出，见 resolve_ratio


def resolve_ratio(src):
    """混元原始约 50 万面需 4% 减面；Meshy preview+refine 已是 3 万面，只降贴图。"""
    return 1.0 if os.path.basename(src).startswith("meshy-") else RATIO


def optimize(src, dst, target_height, ratio=RATIO):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return False, "no meshes"

    pts = []
    for o in meshes:
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    scale = target_height / (mx.z - mn.z)
    for o in meshes:
        o.scale *= scale
        o.location *= scale
    bpy.context.view_layer.update()

    pts = []
    for o in meshes:
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    off = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in meshes:
        o.location += off
    bpy.context.view_layer.update()

    before = sum(len(o.data.polygons) for o in meshes)
    if ratio < 1.0:
        for o in meshes:
            mod = o.modifiers.new("WebDecimate", "DECIMATE")
            mod.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
    after = sum(len(o.data.polygons) for o in meshes)

    for img in bpy.data.images:
        if img.name.startswith("Viewer"):
            continue
        if img.size[0] <= TEX_SIZE and img.size[1] <= TEX_SIZE:
            continue
        w, h = img.size
        img.scale(TEX_SIZE, max(1, round(h * TEX_SIZE / w)))

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.export_scene.gltf(
        filepath=dst, export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True,
    )
    return True, f"faces {before}->{after} h={target_height}"


def pick_src(role):
    """优先 Meshy 产物（meshy-<role>.glb），回退混元产物（ai-<role>.glb）。"""
    meshy = os.path.join(AI_DIR, f"meshy-{role}.glb")
    if os.path.exists(meshy):
        return meshy
    return os.path.join(AI_DIR, f"ai-{role}.glb")


def main():
    tasks = []
    for role in HEROES:
        src = pick_src(role)
        dst = os.path.join(OUT_DIR, f"hero-{role}.glb")
        if os.path.exists(src):
            tasks.append((role, src, dst, 2.4))
    for role in MONSTERS:
        src = pick_src(role)
        dst = os.path.join(OUT_DIR, f"monster-{role}.glb")
        if os.path.exists(src):
            tasks.append((role, src, dst, 1.8))

    print(f"BATCH tasks={len(tasks)}")
    for role, src, dst, h in tasks:
        try:
            ok, info = optimize(src, dst, h, resolve_ratio(src))
            size = os.path.getsize(dst) // 1024
            print(f"OPT {role}: {'OK' if ok else 'FAIL'} src={os.path.basename(src)} "
                  f"{info} {size}KB", flush=True)
        except Exception as e:
            print(f"OPT {role}: ERROR {e}", flush=True)


if __name__ == "__main__":
    main()
