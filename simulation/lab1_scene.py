import random
from math import radians

import bpy

ns = bpy.app.driver_namespace
if "lab_timer" in ns and bpy.app.timers.is_registered(ns["lab_timer"]):
    bpy.app.timers.unregister(ns["lab_timer"])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def material(name, color, glow=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (*color, 1)
            n.inputs["Emission Color"].default_value = (*color, 1)
            n.inputs["Emission Strength"].default_value = glow
    return mat


def finish(name, mat):
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def box(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = finish(name, mat)
    o.scale = size
    return o


floor = material("Floor", (0.35, 0.33, 0.3))
wall = material("Wall", (0.6, 0.65, 0.7))
wood = material("Wood", (0.35, 0.18, 0.06))
black = material("Black", (0.02, 0.02, 0.02))
screen_on = material("ScreenOn", (0.1, 0.6, 1.0), 1.5)
screen_off = material("ScreenOff", (0.03, 0.03, 0.04))
white = material("White", (0.85, 0.85, 0.85))
skin = material("Skin", (0.55, 0.3, 0.18))
shirts = [material(f"Shirt{i}", c) for i, c in enumerate(
    [(0.7, 0.05, 0.05), (0.05, 0.4, 0.1), (0.9, 0.5, 0.02), (0.3, 0.05, 0.5)])]

# Room (front wall left open for the camera), door gap in the left wall
box("Floor", (0, 0, -0.1), (12, 9, 0.2), floor)
box("WallBack", (0, 4.5, 1.25), (12, 0.15, 2.5), wall)
box("WallRight", (6, 0, 1.25), (0.15, 9, 2.5), wall)
box("WallLeft", (-6, 1, 1.25), (0.15, 7, 2.5), wall)
for x in (-3, 3):
    box("AC", (x, 4.3, 2.1), (1.6, 0.3, 0.45), white)

# 12 seats: desk, screen, chair
seats = []
for y in (2.4, 0.0, -2.4):
    for x in (-2.8, -0.6, 1.6, 3.8):
        box("Desk", (x, y, 0.75), (1.4, 0.7, 0.08), wood)
        for dx in (-0.62, 0.62):
            box("Leg", (x + dx, y, 0.36), (0.08, 0.6, 0.72), black)
        box("Stand", (x, y + 0.15, 0.9), (0.08, 0.08, 0.25), black)
        screen = box("Screen", (x, y + 0.15, 1.22), (0.75, 0.05, 0.45), screen_off)
        box("Chair", (x, y - 0.7, 0.42), (0.5, 0.5, 0.08), black)
        seats.append((x, y - 0.7, screen))


def student(i):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.8, location=(0, 0, 0))
    body = finish(f"Body{i}", shirts[i % 4])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, location=(0, 0, 0))
    head = finish(f"Head{i}", skin)
    return {"parts": [(body, 0.7), (head, 1.3)], "state": "out", "path": [], "pos": [-7.0, -3.6]}


students = [student(i) for i in range(12)]


def route(seat):
    x, y, _ = seats[seat]
    return [(-5.0, -3.6), (-5.0, y - 0.55), (x, y - 0.55), (x, y)]


def draw(s):
    for part, height in s["parts"]:
        part.location = (s["pos"][0], s["pos"][1], height - (0.2 if s["state"] == "seated" else 0))
        part.hide_viewport = s["state"] == "out"


# Board on the back wall
curve = bpy.data.curves.new("Board", "FONT")
curve.size, curve.align_x = 0.5, "CENTER"
board = bpy.data.objects.new("Board", curve)
board.location, board.rotation_euler.x = (0, 4.38, 2.75), radians(90)
bpy.context.collection.objects.link(board)

cam = bpy.data.objects.new("LabCam", bpy.data.cameras.new("LabCam"))
cam.location, cam.data.lens = (0, -14, 11), 35
cam.rotation_euler.x = radians(54)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam

ns["lab"] = {"target": 9, "auto": True}
clock = {"t": 0.0, "next": 0.0}


def tick():
    lab = ns["lab"]
    clock["t"] += 0.05
    if lab["auto"]:   # a repeating 60-second "day": class, full class, break
        t = clock["t"] % 60
        lab["target"] = 9 if t < 20 else 12 if t < 40 else 2
    inside = [i for i, s in enumerate(students) if s["state"] in ("in", "seated")]
    if clock["t"] >= clock["next"]:
        clock["next"] = clock["t"] + 0.6
        free = [i for i, s in enumerate(students) if s["state"] == "out"]
        sitting = [i for i in inside if students[i]["state"] == "seated"]
        if len(inside) < lab["target"] and free:
            i = random.choice(free)
            students[i].update(state="in", path=route(i), pos=[-7.0, -3.6])
        elif len(inside) > lab["target"] and sitting:
            i = random.choice(sitting)
            students[i].update(state="leaving", path=route(i)[::-1][1:] + [(-7.0, -3.6)])
            seats[i][2].material_slots[0].material = screen_off
    for i, s in enumerate(students):
        if s["state"] in ("in", "leaving") and s["path"]:
            tx, ty = s["path"][0]
            dx, dy = tx - s["pos"][0], ty - s["pos"][1]
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= 0.15:
                s["pos"] = [tx, ty]
                s["path"].pop(0)
                if not s["path"]:
                    if s["state"] == "in":
                        s["state"] = "seated"
                        seats[i][2].material_slots[0].material = screen_on
                    else:
                        s["state"] = "out"
            else:
                s["pos"][0] += dx / dist * 0.15
                s["pos"][1] += dy / dist * 0.15
        draw(s)
    count = sum(s["state"] == "seated" for s in students)
    curve.body = f"Students: {count} / 12"
    return 0.05


for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.overlay.show_overlays = False
            space.shading.type = "MATERIAL"

ns["lab_timer"] = tick
bpy.app.timers.register(tick)
print("Smart lab is running")
