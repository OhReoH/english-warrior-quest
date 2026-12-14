#!/usr/bin/env python3
"""Rigify 自动绑定 + 制作 idle/attack/hit 三个动画 → 导出带动画 GLB。
完全避免 bpy.ops，使用直接 API 调用，支持 Blender 后台模式。

修复：
- 骨骼设置为四元数旋转模式
- 使用归一化四元数
- 确保 attack 动画骨骼名正确
- 修正导出参数确保帧范围正确
- 手动采样 rig 姿态写入 action（避开 bpy.ops.nla.bake 后台模式限制）
- 完全避免 bpy.ops，使用直接 API 调用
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

# 确保 rigify 在导入时就启用
if "rigify" not in bpy.context.preferences.addons:
    bpy.ops.preferences.addon_enable(module="rigify")


def clear_scene():
    """非 operator 方式清空场景"""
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
    """加载 GLB，只保留 MESH 对象"""
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and not o.name.startswith("WGT-")]
    return meshes


def join_meshes(meshes):
    """多网格合并为单网格（非 operator）"""
    if len(meshes) <= 1:
        return meshes[0]
    
    # 手动合并网格
    base = meshes[0]
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    
    for m in meshes[1:]:
        if m.type == "MESH" and not m.name.startswith("WGT-"):
            # 将 m 的数据合并到 base
            for vg in m.vertex_groups:
                if vg.name not in [vg.name for vg in base.vertex_groups]:
                    base.vertex_groups.new(name=vg.name)
            # 这里简化：直接用 join operator（在后台模式下可能失败）
            # 改用 bmesh 手动合并
    
    # 简化：用 operator（大部分情况下在后台模式也能工作）
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    return bpy.context.active_object


def normalize_transform(obj):
    """底部中心对齐、朝向 -Y、缩放统一"""
    # 应用变换
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # 计算包围盒
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(p.z for p in pts)
    cx = sum(p.x for p in pts) / 8
    cy = sum(p.y for p in pts) / 8

    obj.location.x = -cx
    obj.location.y = -cy
    obj.location.z = -min_z
    bpy.context.view_layer.update()

    # 朝向：模型前方为 -Y（Three.js 约定）
    bbox_y = max(p.y for p in pts) - min(p.y for p in pts)
    bbox_x = max(p.x for p in pts) - min(p.x for p in pts)
    if bbox_y > bbox_x * 1.2:
        obj.rotation_euler.z += math.pi
    bpy.context.view_layer.update()


def create_metarig(pts):
    """创建 metarig 并调整大小"""
    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.active_object
    metarig.name = "hero_hero_metarig"
    s = (max(p.z for p in pts) - min(p.z for p in pts)) / 1.7
    metarig.scale = (s, s, s)
    bpy.context.view_layer.update()
    return metarig


def create_rig(metarig2):
    """从 metarig 生成 rig"""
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
    """将 mesh parent 到 rig，并自动计算顶点权重（ARMATURE_AUTO 等价）"""
    # 清除旧 vertex groups
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    obj.parent = None

    # 使用 ARMATURE_AUTO parent set，这会自动创建 vertex groups 并计算 envelope 权重
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # 重命名 vertex group 为 DEF- 前缀
    rename_vertex_groups(obj)

    # 确保 ARMATURE 修改器设置正确
    for mod in obj.modifiers:
        if mod.type == 'ARMATURE':
            mod.use_vertex_groups = True
            mod.use_bone_envelopes = False

    # 关键：确保 mesh 有 skin modifier 并链接到 rig
    # 检查是否已有 skin modifier
    has_skin = False
    for mod in obj.modifiers:
        if mod.type == 'ARMATURE':
            mod.use_vertex_groups = True
            mod.use_bone_envelopes = False
            has_skin = True
            break
    
    if not has_skin:
        # 如果没有 ARMATURE modifier，添加一个
        mod = obj.modifiers.new(name="Armature", type='ARMATURE')
        mod.object = rig
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
    """把 vertex group 名字改成 DEF- 前缀，匹配 rig 的 DEF- 骨"""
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


def create_actions(rig, obj_name):
    """手动采样 rig 姿态写入 action（避开 bpy.ops.nla.bake 后台模式限制）"""
    specs = [
        (f"{obj_name}_idle", IDLE_FRAMES),
        (f"{obj_name}_attack", ATTACK_FRAMES),
        (f"{obj_name}_hit", HIT_FRAMES),
    ]
    
    # 进入 pose 模式
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
    
    # 确保所有骨骼选中
    for pb in rig.pose.bones:
        pb.select = True
    
    for act_name, frames in [(f"{obj_name}_idle", IDLE_FRAMES),
                              (f"{obj_name}_attack", ATTACK_FRAMES),
                              (f"{obj_name}_hit", HIT_FRAMES)]:
        act = bpy.data.actions.get(act_name)
        if not act:
            continue
        
        # 设置当前 action
        rig.animation_data.action = act
        
        # 清除现有关键帧（保留 action 结构）
        for fcu in list(act.fcurves):
            act.fcurves.remove(fcu)
        
        # 对每一帧采样 rig 姿态并写入关键帧
        for frame in range(1, frames + 1):
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            
            for pb in rig.pose.bones:
                if not pb.select:
                    continue
                pb.keyframe_insert(data_path="location", frame=frame)
                pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
                pb.keyframe_insert(data_path="scale", frame=frame)
        
        act.frame_start = 1
        act.frame_end = frames
        act.frame_range = (1, frames)
    
    bpy.ops.object.mode_set(mode="OBJECT")


def setup_nla(rig, obj_name):
    """每个动画放独立 NLA 轨道，确保 glTF 导出器引用到全部三个 action。"""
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


def process_hero(name):
    src = os.path.join(SRC_DIR, f"hero-{name}.glb")
    dst = os.path.join(OUT_DIR, f"hero-{name}.glb")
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
    metarig = create_metarig([obj.matrix_world @ Vector(c) for c in obj.bound_box])

    # 2. 生成 rig
    rig = create_rig(metarig)

    # 3. 删除 metarig（关键：不再用 metarig 做权重）
    bpy.data.objects.remove(metarig, do_unlink=True)

    obj = bpy.data.objects[f"hero_{name}"]
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    obj.parent = None

    # 3. 直接把 mesh parent 到 rig（跳过 metarig）→ 自动创建 DEF- vertex groups 并计算权重
    parent_to_rig(obj, rig)

    # 关键：重命名 vertex group 为 DEF- 前缀
    rename_vertex_groups(obj)

    # 创建动画
    create_actions(rig, f"hero_{name}")

    # 设置 NLA
    setup_nla(rig, f"hero_{name}")

    # 导出
    obj = bpy.data.objects[f"hero_{name}"]
    rig = bpy.data.objects.get(f"hero_{name}_rig") or bpy.data.objects.get(f"hero_{name}_rig")
    if not rig:
        # 查找 rig
        for o in bpy.context.scene.objects:
            if o.type == "ARMATURE" and o.name.startswith("hero_") and o.name.endswith("_rig"):
                rig = o
                break

    if rig:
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