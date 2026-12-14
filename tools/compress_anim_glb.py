#!/usr/bin/env python3
"""带骨骼动画的 GLB 压缩：Draco 几何 + JPEG 纹理 + 动画重采样。
必须在 Blender 里跑（借它的 glTF import/export + 纹理处理），
权重与动画数据从 /tmp/anim_backup 的未压缩版读取后经 Blender 重导出。

流程：import 未压缩 GLB → 纹理降采样 1024/512 → export Draco+JPEG。
Draco 压缩骨骼网格安全：它只压 POSITION/NORMAL/TEXCOORD/JOINTS/WEIGHTS 属性，
不动动画采样数据与 node 层级。
"""
import bpy
import os
import sys

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC_DIR = "/tmp/anim_backup"
OUT_DIR = os.path.join(ROOT, "public/models")
HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]
TEX_HERO = 1024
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


def repack(name):
    src = os.path.join(SRC_DIR, f"hero-{name}.glb")
    dst = os.path.join(OUT_DIR, f"hero-{name}.glb")
    if not os.path.exists(src):
        print(f"SKIP {name}: no source")
        return

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)

    # 清掉 Rigify 的 widget 对象（WGT-*，无网格数据价值）
    for o in list(bpy.data.objects):
        if o.name.startswith("WGT-"):
            bpy.data.objects.remove(o, do_unlink=True)

    # 纹理降采样（保留 alpha 的贴图不动）
    for img in bpy.data.images:
        if img.size[0] == 0 or img.name.startswith("Viewer"):
            continue
        if needs_alpha(img):
            continue
        if img.size[0] > TEX_HERO or img.size[1] > TEX_HERO:
            w, h = img.size
            s = TEX_HERO / max(w, h)
            img.scale(int(w * s), int(h * s))
            print(f"  TEX {img.name} -> {(int(w*s), int(h*s))}", flush=True)

    # 导出：Draco + JPEG + 保留动画
    bpy.ops.export_scene.gltf(
        filepath=dst,
        export_format="GLB",
        use_selection=False,
        export_apply=False,   # 保留 Armature 修改器与蒙皮
        export_yup=True,
        export_animations=True,
        export_nla_strips=False,
        export_force_sampling=True,
        export_frame_step=1,
        export_frame_range=True,
        export_morph=False,
        export_skins=True,
        export_all_influences=False,
        export_image_format="JPEG",
        export_jpeg_quality=JPEG_QUALITY,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
        export_unused_images=True,
        export_unused_textures=True,
    )
    src_kb = os.path.getsize(src) // 1024
    dst_kb = os.path.getsize(dst) // 1024
    print(f"OK {name}: {src_kb}KB -> {dst_kb}KB ({100 - dst_kb * 100 // src_kb}% down)", flush=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in HEROES:
        try:
            repack(name)
        except Exception as e:
            print(f"ERROR {name}: {e}", flush=True)
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
