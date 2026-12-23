import bpy

ns = bpy.app.driver_namespace
if "lab_timer" not in ns or "lab_ml" not in ns:
    raise RuntimeError("Run lab1, lab2 and lab3 first")
tick, brain = ns["lab_timer"], ns["lab_ml"]
for key in ("lab_timer", "lab_brain", "lab_ml"):
    if key in ns and bpy.app.timers.is_registered(ns[key]):
        bpy.app.timers.unregister(ns[key])

FPS, SECONDS = 20, 60          # one full "day" of the lab
g1, g3 = tick.__globals__, brain.__globals__

# Reset to the start of the day
for i, s in enumerate(g1["students"]):
    s.update(state="out", path=[], pos=[-7.0, -3.6])
    g1["draw"](s)
    g1["seats"][i][2].material_slots[0].material = g1["screen_off"]
g1["clock"].update(t=0.0, next=0.0)
ns["lab"].update(temp=25.0, ac=0, used=0.0, base=0.0, auto=True)
g3["state"].update(next=0.0, forecast=25.0)

done = {"frame": 0}


def step(scene, depsgraph=None):
    while done["frame"] < scene.frame_current:
        done["frame"] += 1
        tick()                              # moves students (0.05 s)
        if done["frame"] % 4 == 0:
            brain()                         # decisions (0.2 s)


bpy.app.handlers.frame_change_post.clear()
bpy.app.handlers.frame_change_post.append(step)

scene = bpy.context.scene
scene.frame_set(0)
scene.frame_start, scene.frame_end = 1, FPS * SECONDS
r = scene.render
r.fps = FPS
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.filepath = bpy.path.abspath("//smart_lab.mp4")

window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
region = next(x for x in area.regions if x.type == "WINDOW")
space = area.spaces.active
space.region_3d.view_perspective = "CAMERA"
space.overlay.show_overlays = False
space.shading.type = "MATERIAL"
with bpy.context.temp_override(window=window, area=area, region=region):
    bpy.ops.render.opengl(animation=True, view_context=True)

bpy.app.handlers.frame_change_post.clear()
print("Video saved:", r.filepath)
