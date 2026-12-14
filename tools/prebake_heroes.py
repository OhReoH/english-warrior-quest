#!/usr/bin/env python3
"""
预烘焙 8 个英雄模型到 .blend 文件
在 Blender 前台运行：blender --python prebake_heroes.py
生成的 .blend 文件包含完整的 rig、skin weights、animations、NLA
后台脚本只需加载 .blend 并导出 GLTF
"""
import bpy
import os
import math
from mathutils import Vector, Quaternion

ROOT = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web"
SRC_DIR = os.path.join(ROOT, "models-src")
OUT_DIR = os.path.join(ROOT, "models-baked")
HEROES = ["wizard", "hero", "astronaut", "detective", "cat", "fox", "panda", "tiger"]

FPS = 30
IDLE_FRAMES = 90
ATTACK_FRAMES = 30
HIT_FRAMES = 20


def clear_scene():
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


def ensure_rigify_enabled():
    if "rigify" not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module="rigify")


def load_model(src):
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and not o.name.startswith("WGT-")]
    return meshes


def join_meshes(meshes):
    if len(meshes) <= 1:
        return meshes[0]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    return bpy.context.active_object


def normalize_transform(obj):
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = min(p.z for p in pts)
    cx = sum(p.x for p in pts) / 8
    cy = sum(p.y for p in pts) / 8
    obj.location.x = -cx
    obj.location.y = -cy
    obj.location.z = -mn
    bpy.context.view_layer.update()

    bbox_y = max(p.y for p in pts) - min(p.y for p in pts)
    bbox_x = max(p.x for p in pts) - min(p.x for p in pts)
    if bbox_y > bbox_x * 1.2:
        obj.rotation_euler.z += 3.14159
    bpy.context.view_layer.update()


def create_metarig(pts):
    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.active_object
    metarig.name = "metarig"
    s = (max(p.z for p in pts) - min(p.z for p in pts)) / 1.7
    metarig.scale = (s, s, s)
    bpy.context.view_layer.update()
    return metarig


def create_rig(metarig2):
    metarig2.select_set(True)
    bpy.context.view_layer.objects.active = metarig2
    bpy.ops.pose.rigify_generate()
    rig = None
    for o in bpy.context.scene.objects:
        if o.type == "ARMATURE" and "metarig" not in o.name.lower():
            rig = o
            break
    rig.name = "hero_hero_rig"
    return rig


def parent_to_rig(obj, rig):
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    obj.parent = None

    # 先试 ARMATURE_AUTO（Bone Heat，质量最好）；
    # heat 求解失败时权重为 0，则回退 ARMATURE_ENVELOPE（基于骨骼包络距离，必然有解）。
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    def _weighted_count():
        return sum(1 for v in obj.data.vertices if v.groups)

    if _weighted_count() == 0:
        print("  AUTO weights empty, fallback to ENVELOPE...", flush=True)
        for vg in list(obj.vertex_groups):
            obj.vertex_groups.remove(vg)
        obj.parent = None
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        # 适度加大 envelope，保证 mesh 被覆盖
        for pb in rig.pose.bones:
            pb.bone.envelope_distance = max(pb.bone.envelope_distance, 0.4)
        bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")

    # Rename vertex groups to DEF- prefix
    rename_vertex_groups(obj)


def rename_vertex_groups(obj):
    vg_rename_map = {
        'spine.003': 'DEF-spine.003',
        'head': 'head',
        'upper_arm.R': 'DEF-upper_arm.R',
        'forearm.R': 'DEF-forearm.R',
        'hand.R': 'DEF-hand.R',
        'upper_arm.L': 'DEF-upper_arm.L',
        'forearm.L': 'DEF-forearm.L',
        'hand.L': 'DEF-hand.L',
        'thigh.L': 'DEF-thigh.L',
        'shin.L': 'DEF-shin.L',
        'foot.L': 'DEF-foot.L',
        'thigh.R': 'DEF-thigh.R',
        'shin.R': 'DEF-shin.R',
        'foot.R': 'DEF-foot.R',
        'shoulder.L': 'DEF-shoulder.L',
        'shoulder.R': 'DEF-shoulder.R',
        'pelvis.L': 'DEF-pelvis.L',
        'pelvis.R': 'DEF-pelvis.R',
    }
    for vg in obj.vertex_groups:
        if vg.name in vg_rename_map:
            new_name = vg_rename_map[vg.name]
            if new_name != vg.name:
                if new_name not in [vg2.name for vg2 in obj.vertex_groups if vg2 != vg]:
                    vg.name = new_name


def get_action_fcurves(act):
    """兼容 Blender 5.3 layered action 与旧版 legacy action。"""
    if hasattr(act, 'fcurves'):
        return act.fcurves
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                if hasattr(cb, 'fcurves'):
                    return cb.fcurves
    return None


def q_euler(x, y, z):
    """欧拉角(rad) -> 归一化四元数，用于程序化姿态。"""
    from mathutils import Euler
    return Euler((x, y, z), 'XYZ').to_quaternion()


# 每个动作的骨骼增量姿态关键帧表：{bone_key: [(t, (rx,ry,rz)), ...]}
# t 为 0..1 归一化时间；rest 姿态 = 骨骼当前 rotation_quaternion（绑定后的静止姿态）
ANIM_KEYS = {
    'idle': {
        'spine': [(0.0, (0, 0, 0)), (0.5, (0.04, 0, 0)), (1.0, (0, 0, 0))],
        'head':  [(0.0, (0, 0, 0)), (0.5, (0.02, 0.02, 0)), (1.0, (0, 0, 0))],
    },
    'attack': {
        'uarm_r': [(0.0, (0, 0, 0)), (0.4, (1.3, 0, -0.4)), (0.7, (-0.6, 0, 0.15)), (1.0, (0, 0, 0))],
        'farm_r': [(0.0, (0, 0, 0)), (0.4, (0, 1.4, 0)), (0.7, (0, -0.5, 0)), (1.0, (0, 0, 0))],
        'spine':  [(0.0, (0, 0, 0)), (0.4, (0.12, 0, 0)), (0.7, (-0.16, 0, 0)), (1.0, (0, 0, 0))],
    },
    'hit': {
        'spine': [(0.0, (0, 0, 0)), (0.5, (-0.35, 0, 0)), (1.0, (0, 0, 0))],
        'head':  [(0.0, (0, 0, 0)), (0.5, (-0.25, 0, 0)), (1.0, (0, 0, 0))],
    },
}

BONE_MAP = {
    'spine': 'DEF-spine.003',
    'head': 'head',
    'uarm_r': 'DEF-upper_arm.R',
    'farm_r': 'DEF-forearm.R',
    'hand_r': 'DEF-hand.R',
    'uarm_l': 'DEF-upper_arm.L',
    'farm_l': 'DEF-forearm.L',
    'hand_l': 'DEF-hand.L',
    'thigh_l': 'DEF-thigh.L',
    'thigh_r': 'DEF-thigh.R',
}


def anim_curve(kind, bone_key, frame, frames):
    """计算某帧的增量四元数（对关键帧做线性插值）。骨骼不参与该动作时返回单位四元数。"""
    keys = ANIM_KEYS.get(kind, {}).get(bone_key)
    if not keys:
        return Quaternion((1, 0, 0, 0))
    t = (frame - 1) / max(1, frames - 1)
    # 找到 t 所在区间
    for i in range(len(keys) - 1):
        t0, e0 = keys[i]
        t1, e1 = keys[i + 1]
        if t0 <= t <= t1:
            p = (t - t0) / max(1e-6, t1 - t0)
            # smoothstep 平滑
            p = p * p * (3 - 2 * p)
            return q_euler(*(e0[k] + (e1[k] - e0[k]) * p for k in range(3)))
    return q_euler(*keys[-1][1])


def create_actions(rig, obj_name):
    """直接用 fcurve API 写关键帧。写之前必须清掉 DEF 骨上的 COPY_TRANSFORMS
    等约束——rigify 生成的约束会把我们写的姿态覆盖回静止值，导致导出的 GLB
    全是常量曲线。"""
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")

    # 清除所有 DEF- 骨骼上的约束（这些约束是 rigify 控制结构的拷贝驱动，
    # 会把 fcurve 写入的值覆盖掉）
    cleared = 0
    for pb in rig.pose.bones:
        if pb.name.startswith("DEF-") and pb.constraints:
            for c in list(pb.constraints):
                pb.constraints.remove(c)
                cleared += 1
    print(f"  cleared {cleared} constraints on DEF bones", flush=True)

    # 记录各骨骼 rest 四元数（绑定后的静止姿态）
    rest = {}
    targets = {}
    for key, bname in BONE_MAP.items():
        pb = rig.pose.bones.get(bname)
        if pb is None:
            continue
        targets[key] = pb
        rest[key] = pb.rotation_quaternion.copy()

    actions = {
        f"{obj_name}_idle": ('idle', IDLE_FRAMES),
        f"{obj_name}_attack": ('attack', ATTACK_FRAMES),
        f"{obj_name}_hit": ('hit', HIT_FRAMES),
    }

    for act_name, (kind, frames) in actions.items():
        act = bpy.data.actions.get(act_name)
        if not act:
            act = bpy.data.actions.new(act_name)

        rig.animation_data_create()
        rig.animation_data.action = act

        fcus = get_action_fcurves(act)

        # Blender 5.3 layered action：空 action 的 fcurves 为 None，
        # 必须先 keyframe_insert 一针让 channelbag 建立，之后才能 fcus.new()
        if fcus is None:
            for pb in targets.values():
                pb.keyframe_insert(data_path="rotation_quaternion", frame=1)
            fcus = get_action_fcurves(act)
        if fcus is None:
            raise RuntimeError(f"{act_name}: 无法建立 channelbag/fcurves")

        # 清除 keyframe_insert 产生的初始关键帧（保留通道结构）
        for fcu in list(fcus):
            fcus.remove(fcu)

        # 为每个目标骨骼的每条通道写 fcurve
        for key, pb in targets.items():
            data_path = f'pose.bones["{pb.name}"]'
            rq = rest[key]
            # rotation_quaternion: rest_quat * delta_quat（WXYZ 四分量）
            for comp in range(4):
                fcu = fcus.new(data_path=f'{data_path}.rotation_quaternion', index=comp)
                for frame in range(1, frames + 1, 3):
                    delta = anim_curve(kind, key, frame, frames)
                    q = (rq @ delta).normalized()
                    # 四元数符号翻转对齐（q 与 -q 同值，避免插值走远路）
                    v = q[comp]
                    if comp == 0 and v < 0:
                        v = -v
                    fcu.keyframe_points.add(1)
                    kp = fcu.keyframe_points[-1]
                    kp.co = (frame, v)
                    kp.interpolation = 'BEZIER'
                fcu.update()
        # 动画末帧：确保所有 fcurve 在 frames 处有 key
        for key, pb in targets.items():
            data_path = f'pose.bones["{pb.name}"]'
            rq = rest[key]
            for comp in range(4):
                fcu = fcus.find(data_path=f'{data_path}.rotation_quaternion', index=comp)
                if fcu is None:
                    continue
                existing = [int(kp.co[0]) for kp in fcu.keyframe_points]
                if frames not in existing:
                    delta = anim_curve(kind, key, frames, frames)
                    q = (rq @ delta).normalized()
                    fcu.keyframe_points.add(1)
                    kp = fcu.keyframe_points[-1]
                    kp.co = (frames, q[comp])
                    kp.interpolation = 'BEZIER'
                    fcu.update()

        act.frame_start = 1
        act.frame_end = frames
        act.frame_range = (1, frames)
        if "idle" in act_name:
            act.use_cyclic = True

    bpy.ops.object.mode_set(mode="OBJECT")


def setup_nla(rig, obj_name):
    rig.animation_data_create()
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
    
    max_frame = max(IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = max_frame
    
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


def save_blend(obj, rig, blend_path):
    """保存 .blend 文件"""
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)


def process_hero(name):
    src = os.path.join(SRC_DIR, f"hero-{name}.glb")
    blend_path = os.path.join(OUT_DIR, f"hero-{name}.blend")
    dst = os.path.join(ROOT, "public/models", f"hero-{name}.glb")
    
    if not os.path.exists(src):
        print(f"SKIP {name}: source not found")
        return False

    print(f"PROCESS {name}...", flush=True)
    
    clear_scene()
    meshes = load_model(src)
    obj = join_meshes(meshes)
    obj.name = f"hero_{name}"
    normalize_transform(obj)

    # 1. 创建 metarig
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    metarig = create_metarig(pts)

    # 2. 生成 rig
    rig = create_rig(metarig)

    # 删除 metarig
    bpy.data.objects.remove(metarig, do_unlink=True)

    obj = bpy.data.objects[f"hero_{name}"]
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    obj.parent = None

    # 直接把 mesh parent 到 rig
    parent_to_rig(obj, rig)

    # 重命名 vertex group 为 DEF- 前缀
    rename_vertex_groups(obj)

    # 创建动画
    create_actions(rig, f"hero_{name}")

    # 设置 NLA
    setup_nla(rig, f"hero_{name}")

    # 保存 .blend 文件
    blend_path = os.path.join(OUT_DIR, f"hero-{name}.blend")
    save_blend(obj, rig, blend_path)
    print(f"SAVED BLEND: {blend_path}", flush=True)

    # 导出 GLTF
    obj = bpy.data.objects[f"hero_{name}"]
    rig = bpy.data.objects.get(f"hero_{name}_rig")
    if not rig:
        for o in bpy.context.scene.objects:
            if o.type == "ARMATURE" and o.name.startswith("hero_") and o.name.endswith("_rig"):
                rig = o
                break

    if rig:
        export_gltf(obj, rig, os.path.join(ROOT, "public/models", f"hero-{name}.glb"))
    
    size = os.path.getsize(dst) / 1024
    print(f"OK {name}: {size:.0f} KB", flush=True)
    return True


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "public/models"), exist_ok=True)
    ensure_rigify_enabled()
    
    for name in HEROES:
        try:
            process_hero(name)
        except Exception as e:
            print(f"ERROR {name}: {e}", flush=True)
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()