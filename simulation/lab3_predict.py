import bpy
import numpy as np

ns = bpy.app.driver_namespace
if "lab_brain" not in ns or "Stats" not in bpy.data.objects:
    raise RuntimeError("Run lab1_scene.py then lab2_brain.py first")
for key in ("lab_brain", "lab_ml"):
    if key in ns and bpy.app.timers.is_registered(ns[key]):
        bpy.app.timers.unregister(ns[key])

DT, AHEAD = 0.2, 8.0          # predict 8 seconds ahead
lab2 = ns["lab_brain"].__globals__      # reuse paint() from step 2
clock = ns["lab_timer"].__globals__["clock"]


def timetable(t):             # same schedule as step 1
    t %= 60
    return 9 if t < 20 else 12 if t < 40 else 2


# 1) Build training data from the simulator (with sensor noise), then fit
rng = np.random.default_rng(1)
X, y = [], []
for _ in range(3000):
    temp, people = rng.uniform(21, 32), rng.integers(0, 13)
    ac, out = rng.integers(0, 3), rng.uniform(30, 46)
    future = temp
    for _ in range(int(AHEAD / DT)):
        future += DT * (0.02 * (out - future) + 0.04 * people - 0.6 * ac)
    X.append([temp, people, ac, out, 1])
    y.append(future + rng.normal(0, 0.3))
X, y = np.array(X), np.array(y)
w = np.linalg.lstsq(X[:2400], y[:2400], rcond=None)[0]
error = np.abs(X[2400:] @ w - y[2400:]).mean()
print(f"Model trained. Test error: {error:.2f} C")

s = ns["lab"]
s.update(used=0.0, base=0.0)
flows = sorted((o for o in bpy.data.objects
                if o.get("lab2") and o.type == "MESH" and o.data.materials[0].name == "Air"),
               key=lambda o: o.location.x)
state = {"next": 0.0, "forecast": s["temp"]}


def brain():
    inside = sum(o.name.startswith("Body") and not o.hide_viewport for o in bpy.data.objects)
    pcs = sum(o.name.startswith("Screen") and o.material_slots[0].material.name == "ScreenOn"
              for o in bpy.data.objects)
    s["temp"] += DT * (0.02 * (s["outside"] - s["temp"])
                       + 0.03 * inside + 0.01 * pcs - 0.6 * s["ac"])

    # 2) Every 2 s: try 0, 1, 2 units and pick the fewest that keeps temp <= 26
    if clock["t"] >= state["next"]:
        state["next"] = clock["t"] + 2
        expected = timetable(clock["t"] + AHEAD / 2) if s["auto"] else inside
        for units in (0, 1, 2):
            pred = float(np.dot([s["temp"], expected, units, s["outside"], 1], w))
            if pred <= 26:
                break
        s["ac"], state["forecast"] = units, pred

    lights = inside > 0
    power = 0.2 * pcs + 2.0 * s["ac"] + (0.6 if lights else 0)
    s["used"] += power * DT
    s["base"] += 7.0 * DT
    lab2["paint"]("Lamp", (1.0, 0.95, 0.7) if lights else (0.15, 0.15, 0.15), 2.0 if lights else 0)
    for i, f in enumerate(flows):
        f.hide_viewport = i // 3 >= s["ac"]
    bpy.data.objects["Stats"].data.body = (
        f"Temp: {s['temp']:.1f} C    Forecast: {state['forecast']:.1f} C    AC: {s['ac']}/2\n"
        f"Power: {power:.1f} kW    Saving: {100 * (1 - s['used'] / s['base']):.0f} %")
    return DT


ns["lab_ml"] = brain
bpy.app.timers.register(brain)
