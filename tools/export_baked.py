#!/usr/bin/env python3
"""从预烘焙 .blend 导出 GLB（后台模式即可，权重/动画已在 .blend 里）。
用法：Blender --background --python export_baked.py
"""
import bpy
import os

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
BAKED_DIR = os.path.join(ROOT, "models-baked")
OUT_DIR = os.path.join(ROOT, "public/models")
HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]

IDLE_FRAMES = 90
ATTACK_FRAMES = 30
HIT_FRAMES = 20


def export_one(name):
    blend_path = os.path.join(BAKED_DIR, f"hero-{name}.blend")
    dst = os.path.join(OUT_DIR, f"hero-{name}.glb")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    mesh_obj = None
    rig_obj = None
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("WGT-"):
            mesh_obj = o
        elif o.type == "ARMATURE" and "metarig" not in o.name.lower():
            rig_obj = o

    if not mesh_obj or not rig_obj:
        print(f"FAIL {name}: mesh/rig not found")
        return

    # 排除 widget 对象
    for o in list(bpy.data.objects):
        if o.name.startswith("WGT-"):
            bpy.data.objects.remove(o, do_unlink=True)

    max_frame = max(IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = max_frame

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    rig_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj

    bpy.ops.export_scene.gltf(
        filepath=dst,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_current_frame=False,
        export_force_sampling=True,
        export_frame_step=1,
        export_frame_range=True,
        export_morph=False,
        export_skins=True,
        export_all_influences=True,
    )
    size = os.path.getsize(dst) // 1024
    print(f"OK {name}: {size} KB", flush=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in HEROES:
        try:
            export_one(name)
        except Exception as e:
            print(f"ERROR {name}: {e}", flush=True)
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
