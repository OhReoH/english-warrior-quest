"""验证 .blend 里 fcurve 数值 —— 直接检查 spine 攻击曲线的 x 分量。"""
import bpy

bpy.ops.wm.open_mainfile(filepath="/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web/models-baked/hero-hero.blend")
rig = None
for o in bpy.data.objects:
    if o.type == 'ARMATURE' and 'metarig' not in o.name.lower():
        rig = o


def get_fcurves(act):
    if hasattr(act, 'fcurves'):
        return act.fcurves
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                if hasattr(cb, 'fcurves'):
                    return cb.fcurves
    return None


for act_name in ['hero_hero_attack', 'hero_hero_idle', 'hero_hero_hit']:
    act = bpy.data.actions.get(act_name)
    if not act:
        continue
    fcus = get_fcurves(act)
    print(f"\n[{act_name}] fcurves={len(fcus)}")
    for fcu in fcus:
        if 'spine' in fcu.data_path and fcu.data_path.endswith('rotation_quaternion') and fcu.array_index == 1:
            keys = [(round(kp.co[0], 2), round(kp.co[1], 4)) for kp in fcu.keyframe_points]
            print(f"  spine.x: {keys}")
            break
