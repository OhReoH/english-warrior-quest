"""检查 AI 生成 GLB 的面数、贴图、包围盒与朝向，辅助决定是否接入网页。"""
import bpy
import sys
from mathutils import Vector

MODEL = sys.argv[sys.argv.index("--") + 1]

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=MODEL)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
tris = sum(len(o.data.polygons) for o in meshes)
verts = sum(len(o.data.vertices) for o in meshes)
images = [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0] > 0]
mats = [m.name for m in bpy.data.materials]

# 世界坐标包围盒
pts = []
for o in meshes:
    for c in o.bound_box:
        pts.append(o.matrix_world @ Vector(c))
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))

print("=== INSPECT", MODEL.split("/")[-1], "===")
print("meshes:", len(meshes), "verts:", verts, "faces:", tris)
print("bbox min:", tuple(round(v, 3) for v in mn))
print("bbox max:", tuple(round(v, 3) for v in mx))
print("dimensions:", tuple(round(v, 3) for v in (mx - mn)))
print("materials:", len(mats))
print("images:", images)
