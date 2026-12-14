"""把 AI 生成的 50 万面/4K 贴图 GLB 压缩成网页可用的轻量模型。

用法：
  Blender --background --python optimize_ai_glb.py -- <输入.glb> <输出.glb> <目标高度> <减面比例>

处理：
  1. 等比缩放到指定高度（与其他英雄模型一致）
  2. Decimate 减面到目标比例
  3. PBR 贴图从 4K 降到 1024
  4. 导出 GLB（Y-up，可直接被 Three.js GLTFLoader 使用）
"""
import bpy
import sys
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
target_height = float(args[2]) if len(args) > 2 else 2.4
ratio = float(args[3]) if len(args) > 3 else 0.05
TEX_SIZE = 1024

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]

# 1) 整体缩放到目标高度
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

# 重新计算包围盒，把底部移到 z=0、水平居中
pts = []
for o in meshes:
    for c in o.bound_box:
        pts.append(o.matrix_world @ Vector(c))
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
offset = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
for o in meshes:
    o.location += offset
bpy.context.view_layer.update()

# 2) Decimate 减面
before = sum(len(o.data.polygons) for o in meshes)
for o in meshes:
    mod = o.modifiers.new("WebDecimate", "DECIMATE")
    mod.ratio = ratio
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
after = sum(len(o.data.polygons) for o in meshes)

# 3) 缩小贴图
for img in bpy.data.images:
    if img.size[0] <= TEX_SIZE and img.size[1] <= TEX_SIZE:
        continue
    if img.name.startswith("Viewer"):
        continue
    w, h = img.size
    nw = TEX_SIZE
    nh = max(1, round(h * TEX_SIZE / w))
    img.scale(nw, nh)
    print("TEXTURE", img.name, (w, h), "->", (nw, nh))

# 4) 导出
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.export_scene.gltf(
    filepath=dst, export_format="GLB", use_selection=True,
    export_apply=True, export_yup=True,
)
print("OPTIMIZED", dst.split("/")[-1], "faces", before, "->", after,
      "height", target_height)
