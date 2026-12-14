"""把 models-src/ 的 GLB 重新打包到 public/models/：Draco 几何压缩 + JPEG 纹理。

源文件始终取自 models-src/，可重复运行而不会二次劣化。
纹理上限：英雄 1024、怪物 512；JPEG 质量 82。

必须显式指定 export_image_format="JPEG"：默认的 AUTO 会沿用源文件的 PNG，
导致 export_jpeg_quality 完全无效（1024 PNG 约 3.7 MB，JPEG 约 0.45 MB）。
glTF 的 metallicRoughnessTexture 只用 G/B 通道，JPEG 保留 RGB，不会破坏 PBR。

用法：Blender --background --python repack_glb.py
"""
import bpy
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_DIR = os.path.join(ROOT, "models-src")
OUT_DIR = os.path.join(ROOT, "public/models")
JPEG_QUALITY = 78
DRACO_LEVEL = 6

HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]
MONSTERS = ["letter", "dino", "wolf", "spider", "dragon", "owl", "octopus", "unicorn"]
HERO_TEX = 1024
MONSTER_TEX = 512


def needs_alpha(img):
    """判断纹理是否真的用到 alpha（透明像素），有则必须保留 PNG。"""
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


def repack(src, dst, tex_limit):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for item in list(block):
            if not item.users:
                block.remove(item)

    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return None, "no meshes"

    src_size = os.path.getsize(src)
    for img in bpy.data.images:
        if img.name.startswith("Viewer") or img.size[0] == 0:
            continue
        if needs_alpha(img):
            continue
        if img.size[0] > tex_limit or img.size[1] > tex_limit:
            w, h = img.size
            scale = min(tex_limit / w, tex_limit / h)
            img.scale(max(1, int(w * scale)), max(1, int(h * scale)))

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
        export_draco_mesh_compression_level=DRACO_LEVEL,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
        export_unused_images=True,
        export_unused_textures=True,
    )
    return os.path.getsize(dst), src_size


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    total_src = total_out = 0
    for role in HEROES:
        name = f"hero-{role}"
        src, dst = os.path.join(SRC_DIR, f"{name}.glb"), os.path.join(OUT_DIR, f"{name}.glb")
        if not os.path.exists(src):
            print(f"SKIP {name} (no source)")
            continue
        out, src_size = repack(src, dst, HERO_TEX)
        if out is None:
            print(f"FAIL {name}")
            continue
        total_src += src_size
        total_out += out
        print(f"OK {name:20s} {src_size/1024/1024:5.2f}MB -> {out/1024/1024:5.2f}MB", flush=True)

    for role in MONSTERS:
        name = f"monster-{role}"
        src, dst = os.path.join(SRC_DIR, f"{name}.glb"), os.path.join(OUT_DIR, f"{name}.glb")
        if not os.path.exists(src):
            print(f"SKIP {name} (no source)")
            continue
        out, src_size = repack(src, dst, MONSTER_TEX)
        if out is None:
            print(f"FAIL {name}")
            continue
        total_src += src_size
        total_out += out
        print(f"OK {name:20s} {src_size/1024/1024:5.2f}MB -> {out/1024/1024:5.2f}MB", flush=True)

    print(f"TOTAL {total_src/1024/1024:.2f}MB -> {total_out/1024/1024:.2f}MB")


if __name__ == "__main__":
    main()
