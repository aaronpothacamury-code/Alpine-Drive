# 2024 Porsche 911 Turbo S Coupé · 992.1

Open **Porsche-911-Turbo-S-992-1.blend** to edit the GT Silver model and pose the active aerodynamics. For a quick test select **911 Turbo S | 992.1 | Controls** in the Outliner. In **Object Properties → Custom Properties**, set **speed_kmh** to 120. The wing rises and the front shutters close. Set **brake_g** to 1 to see the air brake position. In the browser game, choose **Garage → 911 Turbo S → Drive** and use the rear camera to watch the wing under speed and braking.

## Build and export

Use Blender 4.3.2 with the bundled glTF and FBX exporters. The Python script includes the geometry and shader definitions. No third-party packages or reference files are required. Run in a writable directory with the following command.

```sh
blender --background --factory-startup --python-exit-code 1 --python Porsche_911_Turbo_S_992_1.py
```

This builds a new scene and writes **Porsche-911-Turbo-S-992-1.glb**, **Porsche-911-Turbo-S-992-1.fbx** and a matching JSON geometry report to the current directory. Repeating the command will replace those exports. A clean session keeps names consistent. To save the editable Blender file and use blue paint, run

```sh
blender --background --factory-startup --python-exit-code 1 --python Porsche_911_Turbo_S_992_1.py -- --out ./blue --paint blue --save-blend
```

Add `--game` after the double dash to reduce density. The game batches geometry by moving part and material, uses simpler shaders and supplies a separate interactive first-person cockpit. Use Blender for the procedural metallic paint, carbon weave, brushed metal, leather and transmission effects. The GLB and FBX exports have neutral poses and pivots. Native controls run in Blender. The game has its own real-time JavaScript controllers.

## Aero controls

All six inputs can be keyframed in Blender. Set speed, braking, performance and cooling to zero and both overrides to −1 to return to the measured pose.

| Control | Effect |
|---|---|
| speed_kmh | 0–330. Automatic wing extension at 90 km/h. Above 260 km/h the wing flattens under normal driving. |
| performance | Set to 1 to select the Sport+ wing above 45 km/h. |
| brake_g | Positive deceleration. Above 0.78 g at over 90 km/h the air brake takes priority. |
| cooling | Minimum opening from 0 to 1. The automatic flaps close between 50 and 70 km/h and reopen between 150 and 170 km/h. |
| wing_pose | −1 automatic, 0 stowed, 1 Speed, 2 Performance, 3 Air Brake. Includes telescoping supports and front lip. |
| vent_override | −1 automatic or 0–1 to position the six front shutters together. |

## Six collections

| Collection | Meshes | Components |
|---|---:|---|
| Body_Chassis | 107 | Wide rear arches, doors and seams, front luggage cover, sill panels, side intakes and underbody |
| Aero_Bumpers | 133 | Radiator mouths, shutter blades, front lip, moving wing, diffuser and oval sports exhausts |
| Lighting_Assemblies | 66 | Four-point signatures, layered matrix projectors, apron DRLs, light bar and brake lamp |
| Glass_Greenhouse | 28 | Curved glass, front and rear screens, side and quarter windows, seals and trim |
| Wheels_Brakes | 240 | Staggered Turbo S Exclusive Design wheels, centre locks, tyres and drilled PCCB discs with yellow calipers |
| Interior_Base | 178 | Bordeaux sport seats, rear seats, five dials, clock, touchscreen, paddle wheel, PDK selector and doors |

## Reference dimensions

Blender uses metres. The script defines sections in millimetres and converts them when creating geometry. The origin sits at ground level midway between the axles. X points aft, Y to the right and Z up.

| Measurement in millimetres | Target | Evaluated |
|---|---:|---:|
| Overall length | 4535 | 4535.000 |
| Body width | 1900 | 1900.000 |
| Width over mirrors | 2024 | 2024.000 |
| Height | 1303 | 1302.974 |
| Wheelbase | 2450 | 2450.000 |
| Front track | 1583 | 1583.000 |
| Rear track | 1600 | 1600.000 |
| Unladen undertray datum | 126 | 126.000 |
| Front tyre diameter | 686.5 | 686.500 |
| Rear tyre diameter | 722.4 | 722.400 |

The front tyres are 255/35 ZR20 on 9.5J wheels and the rears are 315/30 ZR21 on 12J wheels. Tyres use nominal uncompressed sections. Body width excludes the mirrors and tyre sidewall bulges. The front and rear brake disc diameters are 420 and 390 mm.

[CarExpert's 2024 dimension tables](https://www.carexpert.com.au/porsche/911/2024/dimensions) and [Stuttcars' 992.1 Turbo S photographs and specifications](https://www.stuttcars.com/porsche-911-turbo-s-992/) informed this visual reconstruction. The 993/1092 mm overhang split, fender and glass sections, spoke profiles, trim and internal details are inferred from references. Wing travel of 61, 82 and 103 mm, actuator angles, heat demand and switching thresholds are simulation choices. Exact production surfaces and factory control software would require manufacturer data.

## Verification

The source cage has 230,582 quads and 15,637 triangles, with 93.649% quads and zero n-gons. Open boundaries exist on panels receiving thickness. The cage audit found no zero-area faces, disconnected edges or edges shared by more than two faces. Blender reimported all 752 meshes from both formats and retained the dimensions shown above for length, mirror width and height. GLB contains 2,193,627 triangles. FBX contains 1,108,537 polygons. Native rig checks covered the four wing settings, automatic transitions, lip extension, high-speed rake and all six cooling flaps.
