"""检查 panda/tiger .blend 的动画 fcurves。"""
import bpy

for name in ['panda', 'tiger']:
    bpy.ops.wm.open_mainfile(filepath=f"/Users/reo.he/WorkBuddy/2026-11-25-15-10-52/web/models-baked/hero-{name}.blend")
    print(f"=== {name} ===")
    for a in sorted(bpy.data.actions, key=lambda x: x.name):
        fcus = None
        if hasattr(a, 'fcurves'):
            fcus = a.fcurves
        else:
            for layer in a.layers:
                for strip in layer.strips:
                    for cb in getattr(strip, 'channelbags', []):
                        if hasattr(cb, 'fcurves'):
                            fcus = cb.fcurves
                            break
        print(f"  {a.name}: fcurves={len(fcus) if fcus else None}")
