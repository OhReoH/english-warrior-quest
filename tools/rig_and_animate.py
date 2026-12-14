#!/usr/bin/env python3
"""Rigify 自动绑定 + 制作 idle/attack/hit 三个动画 → 导出带动画 GLB。

修复：
- 骨骼设置为四元数旋转模式
- 使用归一化四元数
- 确保 attack 动画骨骼名正确
- 修正导出参数确保帧范围正确
"""
import bpy
import os
import math
from mathutils import Vector, Quaternion

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC_DIR = os.path.join(ROOT, "models-src")
OUT_DIR = os.path.join(ROOT, "public/models")
HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]

FPS = 30
IDLE_FRAMES = 90
ATTACK_FRAMES = 30
HIT_FRAMES = 20

bpy.ops.preferences.addon_enable(module="rigify")


def clear_scene():
    # 非 operator 方式清空场景
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block_name in ("meshes", "armatures", "actions", "materials",
                       "images", "node_groups", "collections", "scenes"):
        coll = getattr(bpy.data, block_name, None)
        if coll is None:
            continue
        for item in list(coll):
            try:
                coll.remove(item)
            except RuntimeError:
                pass


def load_model(src):
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and not o.name.startswith("WGT-")]
    return meshes


def join_meshes(meshes):
    if len(meshes) <= 1:
        return meshes[0]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        if m.type == "MESH" and not m.name.startswith("WGT-"):
            m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    return bpy.context.active_object


def normalize_transform(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(p.z for p in pts)
    max_z = max(p.z for p in pts)
    cx = sum(p.x for p in pts) / 8
    cy = sum(p.y for p in pts) / 8

    obj.location.x = -cx
    obj.location.y = -cy
    obj.location.z = -min_z
    bpy.context.view_layer.update()

    bbox_y = max(p.y for p in pts) - min(p.y for p in pts)
    bbox_x = max(p.x for p in pts) - min(p.x for p in pts)
    if bbox_y > bbox_x * 1.2:
        obj.rotation_euler.z += math.pi
    bpy.context.view_layer.update()

    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)


def create_rigify(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.active_object
    metarig.name = f"{obj.name}_metarig"

    obj_h = max(p.z for p in [obj.matrix_world @ Vector(c) for c in obj.bound_box]) - \
            min(p.z for p in [obj.matrix_world @ Vector(c) for c in obj.bound_box])
    scale = obj_h / 1.7
    metarig.scale = (scale, scale, scale)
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

    rig = bpy.data.objects.get("rig")
    if not rig:
        for o in bpy.context.scene.objects:
            if o.type == "ARMATURE" and o != metarig:
                rig = o
                break
    if rig:
        rig.name = f"{obj.name}_rig"
    return rig, metarig


def q_from_euler(x, y, z):
    """从欧拉角创建归一化四元数"""
    return Quaternion((math.cos(x/2)*math.cos(y/2)*math.cos(z/2) + math.sin(x/2)*math.sin(y/2)*math.sin(z/2),
                      math.sin(x/2)*math.cos(y/2)*math.cos(z/2) - math.cos(x/2)*math.sin(y/2)*math.sin(z/2),
                      math.cos(x/2)*math.sin(y/2)*math.cos(z/2) + math.sin(x/2)*math.cos(y/2)*math.sin(z/2),
                      math.cos(x/2)*math.cos(y/2)*math.sin(z/2) - math.sin(x/2)*math.sin(y/2)*math.cos(z/2)))


def insert_keyframe(pbone, frame, loc=None, rot=None, scale=None):
    """插入关键帧，确保旋转模式为四元数"""
    if pbone.rotation_mode != 'QUATERNION':
        pbone.rotation_mode = 'QUATERNION'
    if loc is not None:
        pbone.location = loc
        pbone.keyframe_insert("location", frame=frame)
    if rot is not None:
        pbone.rotation_quaternion = rot
        pbone.keyframe_insert("rotation_quaternion", frame=frame)
    if scale is not None:
        pbone.scale = scale
        pbone.keyframe_insert("scale", frame=frame)


def make_action(name, frames, bone_keys, rig):
    action = bpy.data.actions.new(name)
    rig.animation_data_create()
    rig.animation_data.action = action

    for bone_name, keyframes in bone_keys.items():
        pbone = rig.pose.bones.get(bone_name)
        if not pbone:
            continue
        for frame, loc, rot, scale in keyframes:
            insert_keyframe(pbone, frame, loc, rot, scale)
    action.frame_range = (1, frames)
    # 关键：设置 action 的 frame_start/frame_end 属性供导出器读取
    action.frame_start = 1
    action.frame_end = frames
    return action


def create_animations(rig, obj_name):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")

    # Rigify 变形骨（驱动蒙皮、被 glTF 导出为 skin joints）带 DEF- 前缀，
    # 只有 head 是无前缀。动画必须打在 DEF- 骨上，否则导出后 mesh 不跟着动。
    spine = "DEF-spine.003"
    head = "head"
    upper_arm_r = "DEF-upper_arm.R"
    forearm_r = "DEF-forearm.R"
    hand_r = "DEF-hand.R"
    upper_arm_l = "DEF-upper_arm.L"
    forearm_l = "DEF-forearm.L"
    hand_l = "DEF-hand.L"
    thigh_l = "DEF-thigh.L"
    shin_l = "DEF-shin.L"
    foot_l = "DEF-foot.L"
    thigh_r = "DEF-thigh.R"
    shin_r = "DEF-shin.R"
    foot_r = "DEF-foot.R"

    # ---------- IDLE：呼吸循环 ----------
    # 身体微微上下，头部跟随
    idle_keys = {
        spine: [
            (1, None, q_from_euler(0, 0, 0), None),
            (IDLE_FRAMES//2, None, q_from_euler(0.05, 0, 0), None),
            (IDLE_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
        head: [
            (1, None, q_from_euler(0, 0, 0), None),
            (IDLE_FRAMES//2, None, q_from_euler(0.03, 0, 0), None),
            (IDLE_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
    }
    make_action(f"{obj_name}_idle", IDLE_FRAMES, idle_keys, rig)
    act = bpy.data.actions[f"{obj_name}_idle"]
    act.use_cyclic = True

    # ---------- ATTACK：右手挥砍 + 身体前倾 ----------
    attack_keys = {
        spine: [
            (1, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES//3, None, q_from_euler(0.15, 0, 0), None),
            (ATTACK_FRAMES*2//3, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
        upper_arm_r: [
            (1, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES//3, None, q_from_euler(1.2, -0.5, 0), None),
            (ATTACK_FRAMES*2//3, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
        forearm_r: [
            (1, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES//3, None, q_from_euler(0, 1.5, 0), None),
            (ATTACK_FRAMES*2//3, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
        hand_r: [
            (1, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES//3, None, q_from_euler(-0.5, 0, 0), None),
            (ATTACK_FRAMES*2//3, None, q_from_euler(0, 0, 0), None),
            (ATTACK_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
    }
    make_action(f"{obj_name}_attack", ATTACK_FRAMES, attack_keys, rig)

    # ---------- HIT：受击后仰 ----------
    hit_keys = {
        spine: [
            (1, None, q_from_euler(0, 0, 0), None),
            (HIT_FRAMES//2, None, q_from_euler(-0.3, 0, 0), None),
            (HIT_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
        head: [
            (1, None, q_from_euler(0, 0, 0), None),
            (HIT_FRAMES//2, None, q_from_euler(-0.2, 0, 0), None),
            (HIT_FRAMES, None, q_from_euler(0, 0, 0), None),
        ],
    }
    make_action(f"{obj_name}_hit", HIT_FRAMES, hit_keys, rig)

    bpy.ops.object.mode_set(mode="OBJECT")


def bake_actions_to_actions(rig, obj_name):
    """手动采样 rig 姿态写入 action：避开 bpy.ops.nla.bake 的后台模式限制。"""
    specs = [
        (f"{obj_name}_idle", IDLE_FRAMES),
        (f"{obj_name}_attack", ATTACK_FRAMES),
        (f"{obj_name}_hit", HIT_FRAMES),
    ]
    
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    
    # 确保所有骨骼选中
    for pb in rig.pose.bones:
        pb.bone.select = True
    
    for act_name, frames in [(f"{obj_name}_idle", IDLE_FRAMES),
                              (f"{obj_name}_attack", ATTACK_FRAMES),
                              (f"{obj_name}_hit", HIT_FRAMES)]:
        act = bpy.data.actions.get(act_name)
        if not act:
            continue
        
        # 设置当前 action
        rig.animation_data.action = act
        
        # 清除现有关键帧（保留 action 结构）
        for fcu in act.fcurves:
            act.fcurves.remove(fcu)
        
        # 对每一帧采样 rig 姿态并写入关键帧
        for frame in range(1, frames + 1):
            bpy.context.scene.frame_set(frame)
            # 强制更新 rig 以应用约束
            bpy.context.view_layer.update()
            
            # 为每个选中的骨骼插入关键帧
            for pb in rig.pose.bones:
                if not pb.bone.select:
                    continue
                # 插入位置、旋转、缩放关键帧
                pb.keyframe_insert(data_path="location", frame=frame)
                pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
                pb.keyframe_insert(data_path="scale", frame=frame)
        
        # 设置 action 范围
        act.frame_start = 1
        act.frame_end = frames
        act.frame_range = (1, frames)
    
    bpy.ops.object.mode_set(mode="OBJECT")


def setup_nla(rig, obj_name):
    """每个动画放独立 NLA 轨道，确保 glTF 导出器引用到全部三个 action。"""
    rig.animation_data_create()
    # 清掉旧轨道
    for track in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(track)

    specs = [
        (f"{obj_name}_idle", 1, IDLE_FRAMES),
        (f"{obj_name}_attack", 1, ATTACK_FRAMES),
        (f"{obj_name}_hit", 1, HIT_FRAMES),
    ]
    for i, (act_name, start, frames) in enumerate(specs):
        act = bpy.data.actions.get(act_name)
        if not act:
            continue
        track = rig.animation_data.nla_tracks.new()
        track.name = act_name
        strip = track.strips.new(act_name, start, act)
        strip.action_frame_start = 1
        strip.action_frame_end = frames
        strip.frame_start = start
        strip.frame_end = start + frames - 1
        strip.blend_type = "REPLACE"
        if "idle" in act_name:
            strip.repeat = 999
        if i == 0:
            rig.animation_data.action = act

    # 确保 action 的 frame_range 正确
    for act_name, _, frames in specs:
        act = bpy.data.actions.get(act_name)
        if act:
            act.frame_start = 1
            act.frame_end = frames
            act.frame_range = (1, frames)


def export_gltf(obj, rig, dst):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = obj
    
    # 设置场景帧范围覆盖所有动画
    max_frame = max(IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = max_frame
    
    # 确保所有 action 的 frame_range 正确
    for act in bpy.data.actions:
        if act.name.startswith(obj.name + "_") or act.name.startswith(f"hero_{obj.name.split('_')[1]}_"):
            if act.frame_range[1] - act.frame_range[0] < 2:
                act.frame_start = 1
                act.frame_end = max_frame
                act.frame_range = (1, max_frame)
    
    bpy.ops.export_scene.gltf(
        filepath=dst,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_current_frame=False,
        export_force_sampling=True,
        export_frame_step=1,
        export_frame_range=True,
        export_morph=False,
        export_skins=True,
        export_all_influences=False,
    )


def process_hero(name):
    src = os.path.join(SRC_DIR, f"hero-{name}.glb")
    dst = os.path.join(OUT_DIR, f"hero-{name}.glb")
    if not os.path.exists(src):
        print(f"SKIP {name}: source not found")
        return False

    print(f"PROCESS {name}...", flush=True)
    meshes = load_model(src)
    obj = join_meshes(meshes)
    obj.name = f"hero_{name}"
    normalize_transform(obj)

    rig, metarig = create_rigify(obj)
    if not rig:
        print(f"FAIL {name}: rigify generate failed")
        return False

    create_animations(rig, f"hero_{name}")
    bake_actions_to_actions(rig, f"hero_{name}")
    setup_nla(rig, f"hero_{name}")
    export_gltf(obj, rig, dst)

    size = os.path.getsize(dst) / 1024
    print(f"OK {name}: {size:.0f} KB", flush=True)
    return True


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in HEROES:
        try:
            process_hero(name)
        except Exception as e:
            print(f"ERROR {name}: {e}", flush=True)
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()