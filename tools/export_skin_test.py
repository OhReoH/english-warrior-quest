#!/usr/bin/env python3
"""测试：哪种导出配置能让网格带上 JOINTS_0/WEIGHTS_0 顶点权重。"""
import bpy
import os
import struct
import json
from mathutils import Vector

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC = os.path.join(ROOT, "models-src/hero-hero.glb")
OUT = "/tmp/skin_test.glb"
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
    for m in j.get("meshes", []):
        for prim in m.get("primitives", []):
            a = prim.get("attributes", {})
            if "JOINTS_0" in a and "WEIGHTS_0" in a:
                return True
    return False


def build_rig():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="rigify")
    bpy.ops.import_scene.gltf(filepath=SRC)
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and not o.name.startswith("WGT-")]
    obj = meshes[0]
    obj.name = "hero_hero"
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(p.z for p in pts)
    cx = sum(p.x for p in pts) / 8
    cy = sum(p.y for p in pts) / 8
    obj.location.x, obj.location.y, obj.location.z = -cx, -cy, -min_z
    bpy.context.view_layer.update()

    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.active_object
    metarig.name = "hero_hero_metarig"
    obj_h = max(p.z for p in pts) - min_z
    s = obj_h / 1.7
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

    # 确认 mesh 上确实挂了 Armature 修改器且有顶点组
    mods = [m.type for m in obj.modifiers]
    vgroups = len(obj.vertex_groups)
    print(f"mesh modifiers={mods} vertex_groups={vgroups} users={obj.users}")
    return obj, rig


# 方案 A：export_apply=False（保留 Armature 修改器，最可能正确导出 skin）
obj, rig = build_rig()
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", use_selection=True,
    export_apply=False, export_yup=True,
    export_skins=True, export_all_influences=False,
    export_animations=False,
)
print("A (apply=False): has_weights=", has_skin_weights(OUT), "size=", os.path.getsize(OUT) // 1024, "KB")
