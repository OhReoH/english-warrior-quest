"""压缩 AI 生成的怪物模型（无骨骼动画，静态展示）：
减面到 4%、贴图降到 512、高度归一化到 1.8 单位，输出 monster-<id>.glb。

用法：Blender --background --python compress_ai_monsters.py
"""
import bpy
import os
from mathutils import Vector

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC_DIR = os.path.join(ROOT, "ai-models")
OUT_DIR = os.path.join(ROOT, "public/models")
MONSTERS = ["letter", "dino", "wolf", "spider", "dragon", "owl", "octopus", "unicorn"]
TEX_SIZE = 512
RATIO = 0.04
TARGET_H = 1.8
JPEG_QUALITY = 82


def needs_alpha(img):
    if img.channels < 4:
        return False
    px = img.pixels
    step = max(1, (len(px) // 4) // 400) * 4
    i = 3
    n = len(px)
    while i < n:
        if px[i] < 0.98:
            return True
        i += step
    return False


def optimize(name):
    src = os.path.join(SRC_DIR, f"ai-{name}.glb")
    dst = os.path.join(OUT_DIR, f"monster-{name}.glb")
    if not os.path.exists(src):
        print(f"SKIP {name}: no source", flush=True)
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print(f"FAIL {name}: no meshes", flush=True)
        return

    # 归一化：底部 z=0、水平居中、高度 TARGET_H
    pts = []
    for o in meshes:
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    scale = TARGET_H / (mx.z - mn.z)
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

    # 减面
    before = sum(len(o.data.polygons) for o in meshes)
    for o in meshes:
        mod = o.modifiers.new("WebDecimate", "DECIMATE")
        mod.ratio = RATIO
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    after = sum(len(o.data.polygons) for o in meshes)

    # 贴图降采样（保留 alpha）
    for img in bpy.data.images:
        if img.size[0] == 0 or img.name.startswith("Viewer"):
            continue
        if needs_alpha(img):
            continue
        if img.size[0] > TEX_SIZE or img.size[1] > TEX_SIZE:
            w, h = img.size
            s = TEX_SIZE / max(w, h)
            img.scale(int(w * s), int(h * s))

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.export_scene.gltf(
        filepath=dst,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_image_format="JPEG",
        export_jpeg_quality=JPEG_QUALITY,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
    )
    src_kb = os.path.getsize(src) // 1024
    dst_kb = os.path.getsize(dst) // 1024
    print(f"OK {name}: faces {before}->{after}, {src_kb}KB -> {dst_kb}KB", flush=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in MONSTERS:
        try:
            optimize(name)
        except Exception as e:
            print(f"ERROR {name}: {e}", flush=True)
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
