# Dataset room_run1 — metadata

| Item | Value |
|---|---|
| Recorded | 2026-11-05 07:56:40 IST (phyphox START event, `time.csv`) |
| Device | Samsung Galaxy S23 Ultra (SM-S918B), Android 16, rear main camera, portrait |
| Video | `room_mapping.mp4`, 478 × 850, 29.91 fps, 1032 frames, 34.6 s, H.264 |
| Gyroscope | `Gyroscope.csv`, STMicro LSM6DSO, 421.8 Hz, rad/s, device frame |
| Accelerometer | `Accelerometer.csv`, STMicro LSM6DSO, 421.8 Hz, m/s², includes gravity |
| Linear acceleration | `Linear Acceleration.csv`, Android fused (QTI), 210.9 Hz, gravity removed |
| Clock | phyphox experiment time (s); video started together with the phyphox recording; residual offset estimated by the pipeline (+40 ms) |
| Camera calibration | `calibration/camera_calibration.npz`: 1080 × 1920 mode, 8×6 inner-corner checkerboard, 20 mm squares, 30 views, RMS 0.69 px; scaled ×0.4426 to the video |
| Markers | ArUco DICT_4X4_50, black square 160 mm, IDs 0–5 plus a second print of ID 0 (mapped as ID 6, see `dataset.json` → `id_remap`) |
| Placement | 7 markers on 4 walls at roughly chest height, about 0.6–0.9 m from the camera during viewing |
| Route | Handheld walk around the room panning wall to wall; ~7 m path, ~285° of total turning, open loop (ends on the wall adjacent to the start) |
| Conditions | dim indoor artificial light, motion blur while panning, plain low-texture walls (few VO features) |
| Ground truth | not surveyed. If tape measurements become available, add `marker_survey.csv` with `id,x_m,y_m,z_m` in a room frame |

Device axes (Android): x right, y up, z out of the screen. Camera (OpenCV): x right,
y down, z forward. Nominal rotation R_BC = diag(1, −1, −1).
