# Alpine-Drive

[Play Alpine Drive in your browser](https://aaronpothacamury-code.github.io/Alpine-Drive/)

On iPad, open the game in Safari and rotate to landscape. Tap **Garage** to select the BMW M5 Competition, 911 Turbo S, Ferrari 12Cilindri or Boxster S. Choose **Drive**, then use the camera button to switch views. The first tap from the chase view puts you in the cockpit.

## Turbo S and 12Cilindri update

- Watch the 911 Turbo S rear wing change position under speed, Sport+ and heavy braking. Six radiator shutters and the front lip move automatically.
- Switch the 12Cilindri between Comfort, Sport and Sport+ for soft, balanced and firm adaptive damping. Its two deck flaps respond to load and speed.
- Steering angles use each car's front track and wheelbase. The 911 guardrail contact width and both cars' exhaust effects now follow the new meshes.

## Blender models

| Car | Editable model | Standalone generator | Controls and dimensions |
|---|---|---|---|
| 2024 Porsche 911 Turbo S (992.1) | [Blender](models/Porsche-911-Turbo-S-992-1.blend) | [Python](models/Porsche_911_Turbo_S_992_1.py) | [Turbo S guide](models/Turbo-S.md) |
| 2025 Ferrari 12Cilindri | [Blender](models/Ferrari-12Cilindri-2025.blend) | [Python](models/Ferrari_12Cilindri.py) | [Ferrari guide](models/Ferrari.md) |

Run either generator in Blender 4.3.2 to export GLB, FBX and a metric measurement report. Both models use six separate component collections. Published measurements set the scale. Surface contours, actuator travel and driving response are visual and gameplay approximations.

The game runs in JavaScript with Three.js and WebGL. The single-page build includes the lighter driving meshes and assets. The Blender files are separate downloads and are never needed to play.
