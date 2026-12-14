"""校验预烘焙 .blend 文件：顶点权重、动画 fcurves、NLA 轨道。"""
import bpy
import os
import sys

BLEND_DIR = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web/models-baked"
HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]


def get_action_fcurves(act):
    if hasattr(act, 'fcurves'):
        return act.fcurves
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                if hasattr(cb, 'fcurves'):
                    return cb.fcurves
    return None


print("=== 校验预烘焙 .blend ===")
all_ok = True
for name in HEROES:
    path = os.path.join(BLEND_DIR, f"hero-{name}.blend")
    if not os.path.exists(path):
        print(f"{name:10s} MISSING")
        all_ok = False
        continue

    bpy.ops.wm.open_mainfile(filepath=path)

    # 找 mesh 和 rig
    mesh_obj = None
    rig_obj = None
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("WGT-"):
            mesh_obj = o
        elif o.type == "ARMATURE" and "metarig" not in o.name.lower():
            rig_obj = o

    # 权重
    verts = len(mesh_obj.data.vertices) if mesh_obj else 0
    weighted = sum(1 for v in mesh_obj.data.vertices if v.groups) if mesh_obj else 0
    vg_count = len(mesh_obj.vertex_groups) if mesh_obj else 0

    # 动画
    anims = []
    total_fcurves = 0
    for act in bpy.data.actions:
        fcus = get_action_fcurves(act)
        n = len(fcus) if fcus is not None else 0
        total_fcurves += n
        anims.append(f"{act.name}({n}f)")

    # NLA
    nla_tracks = len(rig_obj.animation_data.nla_tracks) if rig_obj and rig_obj.animation_data else 0

    # modifier
    mods = [m.type for m in mesh_obj.modifiers] if mesh_obj else []

    ok = weighted > 0 and total_fcurves > 0
    if not ok:
        all_ok = False
    print(f"{'OK ' if ok else 'BAD'} {name:10s} verts={verts} weighted={weighted} vg={vg_count} "
          f"anims={len(anims)} fcurves={total_fcurves} nla={nla_tracks} mods={mods}")
    if not ok:
        for a in anims[:5]:
            print(f"        {a}")

print("\n" + ("PREBAKE_VERIFY_PASS" if all_ok else "PREBAKE_VERIFY_FAIL"))
