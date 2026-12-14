#!/usr/bin/env python3
"""验证：重新 auto-weight 到生成后的 DEF 骨架，skin 权重是否导出。"""
import bpy
import os
import struct
import json
from mathutils import Vector

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC = os.path.join(ROOT, "models-src/hero-hero.glb")
OUT = "/tmp/skin_test2.glb"
bpy.ops.preferences.addon_enable(module="rigify")


def has_skin_weights(path):
    d = open(path, "rb").read()
    pos = 12
    js = b""
    while pos < len(d):
        clen, ct = struct.unpack("<I4s", d[pos:pos + 8])
        pos += 8
        data = d[pos:pos + clen]
        pos += clen
        if ct[:3] == b"JSO":
            js = data
    j = json.loads(js)
    found = False
    for m in j.get("meshes", []):
        for prim in m.get("primitives", []):
            a = prim.get("attributes", {})
            if "JOINTS_0" in a and "WEIGHTS_0" in a:
                found = True
    skins = len(j.get("skins", []))
    joints = len(j.get("skins", [{}])[0].get("joints", [])) if skins else 0
    return found, skins, joints


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("WGT-")]
obj = meshes[0]
obj.name = "hero_hero"
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
obj.location.x = -sum(p.x for p in pts) / 8
obj.location.y = -sum(p.y for p in pts) / 8
obj.location.z = -min(p.z for p in pts)
bpy.context.view_layer.update()

bpy.ops.object.armature_human_metarig_add()
metarig = bpy.context.active_object
metarig.name = "hero_hero_metarig"
s = (max(p.z for p in pts) - min(p.z for p in pts)) / 1.7
metarig.scale = (s, s, s)
bpy.context.view_layer.update()

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
metarig.select_set(True)
bpy.context.view_layer.objects.active = metarig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
bpy.ops.object.select_all(action="DESELECT")
metarig.select_set(True)
bpy.context.view_layer.objects.active = metarig
bpy.ops.pose.rigify_generate()
rig = None
for o in bpy.context.scene.objects:
    if o.type == "ARMATURE" and o != metarig:
        rig = o
        break
rig.name = "hero_hero_rig"

# 关键：清掉 metarig 阶段的旧顶点组，重新 auto-weight 到生成的 DEF 骨架
for vg in list(obj.vertex_groups):
    obj.vertex_groups.remove(vg)
# 断开与 metarig 的父级
obj.parent = None

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")

print(f"AFTER reweight: vertex_groups={len(obj.vertex_groups)} modifiers={[m.type for m in obj.modifiers]}")
vg_sample = [vg.name for vg in obj.vertex_groups[:8]]
print("vertex group names sample:", vg_sample)

# 导出
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", use_selection=True,
    export_apply=False, export_yup=True,
    export_skins=True, export_all_influences=False, export_animations=False,
)
ok, skins, joints = has_skin_weights(OUT)
print(f"EXPORT2: has_weights={ok} skins={skins} joints={joints} size={os.path.getsize(OUT)//1024}KB")
