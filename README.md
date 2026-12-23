# Computer Lab Digital Twin

A 3D simulation of a 12-seat computer lab that forecasts room temperature and switches cooling, lighting, and workstations as students come and go. Built with Blender and Python; no physical sensors or equipment are connected.

[![Full class in Blender. The dashboard shows current and forecast temperature, active AC units, and simulated power.](demo/lab-preview.jpg)](demo/smart_lab_final.mp4)

[Watch the narrated demo (Arabic, 39 s)](demo/smart_lab_final.mp4) · [Watch the full simulation cycle (60 s)](demo/smart_lab.mp4)

## What the demo shows

- An animated class cycle: students arrive, fill the lab, and leave for a break. Screens switch as students sit down and leave.
- Occupancy-driven lighting and a choice of zero, one, or two active AC units.
- A live dashboard for student count, current and forecast temperature, AC usage, estimated power, and savings against an always-on baseline.

## How it works

```text
Class timetable → Occupancy and active PCs → Thermal model
                          ↓                       ↓
                   Lighting control       8-second forecast
                          ↓                       ↓
                   Power estimate ← AC selection (0, 1, or 2)
                          ↓
                   Blender dashboard
```

1. **Simulate a class.** Students arrive, take their seats, and leave for a break. Workstations turn on when students sit down. The room model tracks occupancy, active computers, indoor temperature, and outdoor temperature.
2. **Forecast temperature.** A linear model fitted with NumPy uses synthetic data from the thermal model to predict the indoor temperature eight simulated seconds ahead. It uses the class timetable to estimate occupancy when the automatic schedule is on.
3. **Choose cooling and lighting.** Every two simulated seconds, the controller checks zero, one, and two AC units. It selects the fewest units that keep the forecast at or below 26 °C, or runs both if none meet the target. The lights are on whenever the room is occupied.
4. **Show the result.** The Blender dashboard shows student count, current and forecast temperature, AC units in use, and modeled power. The savings figure compares cumulative simulated use against a 7 kW baseline with all 12 PCs, both AC units, and the lights always on.

## Tech stack

| Tool | Role |
| --- | --- |
| Blender and `bpy` | 3D scene, student animation, simulation timers, and on-screen dashboard |
| Python | Occupancy schedule, room-temperature model, and equipment control |
| NumPy | Least-squares fit for the temperature forecast |
| Blender viewport recorder | MP4 export for a full simulation cycle |

## Run in Blender

**Requirements:** Blender 5.2 (the version stored in the supplied scene), a desktop session with a 3D Viewport, and NumPy available to Blender's Python. In Blender's Python Console, run `import numpy` to check. The scripts use `bpy` and are intended to run inside Blender, not with a system `python` command.

1. Clone this repository or download it with **Code → Download ZIP**. Open [`simulation/smart_lab.blend`](simulation/smart_lab.blend) in Blender and switch to **Scripting**.
2. In the **Text Editor**, select each script below and click **Run Script**, in order. If a script is not in the text dropdown, open the corresponding `.py` file from `simulation/`.

   | Script | What it does |
   | --- | --- |
   | [`lab1_scene.py`](simulation/lab1_scene.py) | Rebuilds the lab and starts the repeating occupancy simulation. Run it in the supplied project or a fresh scene because it replaces existing objects. |
   | [`lab2_brain.py`](simulation/lab2_brain.py) | Adds the dashboard and starts the thermal model with a rule-based controller. |
   | [`lab3_predict.py`](simulation/lab3_predict.py) | Fits the forecast model and replaces threshold-based AC control with the forecast-based controller. |

3. Watch the live simulation from the 3D Viewport. To record a full cycle, run [`lab4_video.py`](simulation/lab4_video.py) after the first three, with a 3D Viewport visible in the same window. It stops the live timers and exports an H.264 MP4 next to the saved `.blend` file.

## Repository layout

- [`simulation/`](simulation/) contains the Blender scene and all four Python scripts.
- [`demo/`](demo/) contains the narrated edit, the full silent cycle, and a still from the simulation.

## Scope and limitations

This is a simulation prototype, not a production HVAC controller. The model learns from synthetic data, not measured building data. The temperature target, power values, and comparison baseline are assumptions; the dashboard does not report measured energy savings.
