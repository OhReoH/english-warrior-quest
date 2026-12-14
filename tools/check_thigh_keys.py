"""检查 .blend 中 DEF-thighL 四元数 fcurve 的逐 key 值。"""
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


act = bpy.data.actions.get('hero_hero_attack')
fcus = get_fcurves(act)
print(f'attack fcurves: {len(fcus)}')
shown = 0
for fcu in fcus:
    if 'thigh' in fcu.data_path.lower():
        keys = [(round(kp.co[0], 2), round(kp.co[1], 4)) for kp in fcu.keyframe_points]
        print(f'  {fcu.data_path} idx={fcu.array_index}: {keys[:6]}')
        shown += 1
        if shown >= 6:
            break
