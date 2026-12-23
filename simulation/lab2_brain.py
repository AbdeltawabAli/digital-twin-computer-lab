from math import radians

import bpy

ns = bpy.app.driver_namespace
if "lab_timer" not in ns or not bpy.app.timers.is_registered(ns["lab_timer"]):
    raise RuntimeError("Run lab1_scene.py first")
if "lab_brain" in ns and bpy.app.timers.is_registered(ns["lab_brain"]):
    bpy.app.timers.unregister(ns["lab_brain"])
for o in list(bpy.data.objects):
    if o.get("lab2"):
        bpy.data.objects.remove(o, do_unlink=True)


def paint(name, color, glow=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (*color, 1)
            n.inputs["Emission Color"].default_value = (*color, 1)
            n.inputs["Emission Strength"].default_value = glow
    return mat


def box(loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(mat)
    o["lab2"] = True
    return o


lamp = paint("Lamp", (0.2, 0.2, 0.2))
air = paint("Air", (0.2, 0.6, 1.0), 1.0)
for x in (-4, 0, 4):
    box((x, 4.4, 1.3), (1.8, 0.06, 0.14), lamp)
# air streams under each AC
flows = [[box((x + dx, 3.85, 1.65), (0.08, 0.6, 0.05), air) for dx in (-0.5, 0, 0.5)]
         for x in (-3, 3)]

curve = bpy.data.curves.new("Stats", "FONT")
curve.size, curve.align_x = 0.42, "CENTER"
stats = bpy.data.objects.new("Stats", curve)
stats.location, stats.rotation_euler.x = (0, 4.38, 3.9), radians(90)
stats["lab2"] = True
bpy.context.collection.objects.link(stats)
bpy.data.objects["LabCam"].data.lens = 32

s = ns["lab"]
s.update(temp=25.0, outside=40.0, ac=0, used=0.0, base=0.0)
DT = 0.2


def brain():
    inside = sum(o.name.startswith("Body") and not o.hide_viewport for o in bpy.data.objects)
    pcs = sum(o.name.startswith("Screen") and o.material_slots[0].material.name == "ScreenOn"
              for o in bpy.data.objects)

    # 1) Physics: outside heat + people + PCs - cooling
    s["temp"] += DT * (0.02 * (s["outside"] - s["temp"])
                       + 0.03 * inside + 0.01 * pcs - 0.6 * s["ac"])

    # 2) Decisions
    t = s["temp"]
    if inside == 0:
        s["ac"] = 1 if t > 30 else 0
    elif t > 27:
        s["ac"] = 2
    elif t > 25:
        s["ac"] = max(s["ac"], 1)
    elif t < 23:
        s["ac"] = 0
    elif t < 24:
        s["ac"] = min(s["ac"], 1)
    lights = inside > 0

    # 3) Power (kW), compared with "everything always on"
    power = 0.2 * pcs + 2.0 * s["ac"] + (0.6 if lights else 0)
    s["used"] += power * DT
    s["base"] += (0.2 * 12 + 2.0 * 2 + 0.6) * DT
    saving = 100 * (1 - s["used"] / s["base"])

    # 4) Show it
    paint("Lamp", (1.0, 0.95, 0.7) if lights else (0.15, 0.15, 0.15), 2.0 if lights else 0)
    paint("Floor", (0.35, 0.33, 0.3) if lights else (0.08, 0.08, 0.1))
    paint("Wall", (0.6, 0.65, 0.7) if lights else (0.12, 0.14, 0.2))
    for unit, flow in enumerate(flows):
        for f in flow:
            f.hide_viewport = unit >= s["ac"]
    curve.body = (f"Temp: {t:.1f} C    Power: {power:.1f} kW    AC: {s['ac']}/2\n"
                  f"Lights: {'ON' if lights else 'OFF'}    Saving: {saving:.0f} %")
    return DT


ns["lab_brain"] = brain
bpy.app.timers.register(brain)
print("Lab brain is running")
