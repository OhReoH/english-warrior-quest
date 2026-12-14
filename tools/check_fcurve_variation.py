"""检查 .blend 中 fcurve 关键帧值是否真的有变化（防止静止曲线）。"""
import bpy
import os

BLEND_DIR = "/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web/models-baked"


def get_action_fcurves(act):
    if hasattr(act, 'fcurves'):
        return act.fcurves
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                if hasattr(cb, 'fcurves'):
                    return cb.fcurves
    return None


for name in ['wizard', 'hero']:
    path = os.path.join(BLEND_DIR, f"hero-{name}.blend")
    bpy.ops.wm.open_mainfile(filepath=path)
    print(f"\n=== hero-{name} ===")
    for act in bpy.data.actions:
        fcus = get_action_fcurves(act)
        if not fcus:
            continue
        varying = 0
        flat = 0
        for fcu in fcus:
            if len(fcu.keyframe_points) < 2:
                flat += 1
                continue
            vals = [kp.co[1] for kp in fcu.keyframe_points]
            if max(vals) - min(vals) > 1e-5:
                varying += 1
            else:
                flat += 1
        print(f"{act.name}: fcurves={len(fcus)} 有变化={varying} 静止={flat}")
