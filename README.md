# IE415 · Visual–Inertial SLAM with ArUco Landmark Anchors (final submission)

A complete indoor mapping and localisation system: a phone records camera frames and
IMU data while a person walks through a room with ArUco markers on the walls; the
laptop builds a **gravity-aligned marker map** and the **continuous 6-DoF trajectory**
with a factor-graph visual–inertial SLAM back end, saves the map, relocalises later
runs in it, and evaluates everything quantitatively. A web application (**VI-SLAM
Studio**) covers acquisition, processing, replay, diagnostics and relocalisation.

Architecture: **phone–laptop hybrid with offline processing** (handout Architectures C + E).

---

## 1. Run it (Windows, no terminal needed)

1. Install **Python 3.10 – 3.13** from <https://www.python.org/downloads/> and tick
   **"Add python.exe to PATH"** during installation.
2. Unzip this folder anywhere (e.g. `Desktop\IE415_VISLAM_Final`).
3. Double-click **`run_app.bat`**. The first start installs the packages (2–5 min);
   then the browser opens <http://localhost:5000>.
4. In the app the dataset **room_run1** is already processed: open **Map & replay**
   and press play.

| File | What it does |
|---|---|
| `run_app.bat` | starts the web app (http://localhost:5000) |
| `run_app_https.bat` | same, over HTTPS so a phone on the same Wi-Fi can record at `https://<laptop-ip>:5000/capture` |
| `run_pipeline.bat` | re-computes **all** results from the raw data (~5 min) and runs the tests |
| `run_app.sh` | macOS / Linux equivalent (`./run_app.sh` or `./run_app.sh --https`) |

### Command line (optional)

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m vislam.pipeline --dataset datasets\room_run1          :: real data -> results\room_run1
python -m vislam.pipeline --dataset datasets\NEW --relocalize-map results\room_run1\map.json
python tools\run_benchmark.py 5                                  :: simulation, 5 experiments x 5 seeds
python tools\detector_tests.py                                   :: real-image detector tests
python tools\sensitivity.py                                      :: ablation / sensitivity study
python tests\run_tests.py                                        :: 9 regression tests
python webapp\server.py                                          :: web app
```

## 2. What is in the folder

```
vislam/            the SLAM library (all estimation code written for this project)
  geometry.py        SO(3)/SE(3) helpers, gravity-aligned frames, 4-DoF alignment
  dataio.py          dataset manifest + phyphox / browser-capture loaders
  calibration.py     intrinsics scaling, camera-IMU time offset and rotation estimation
  aruco_frontend.py  ArUco detection, IPPE-square PnP, ambiguity ratio, H.264 annotated video
  vo_frontend.py     KLT visual odometry (rotation-only + essential-matrix models)
  imu.py             IMU preintegration with bias Jacobians, dead reckoning
  estimator.py       factor-graph VI-SLAM (states, factors, sparse Levenberg-Marquardt, covariances)
  mapio.py           persistent map.json (schema v3, covariances, SHA-256 digest, atomic write)
  relocalize.py      single-frame + fixed-map relocalisation
  evaluation.py      ATE/RPE/drift, map error, reprojection, structural consistency, outage experiment
  simulation.py      synthetic room with ground truth for the 5 handout experiments
  pipeline.py        end-to-end processing (CLI)
  plots.py           figures
webapp/            VI-SLAM Studio (Flask server + HTML/JS, no external JS libraries)
datasets/
  room_run1/         real recording: video, gyroscope, accelerometer, linear acceleration, dataset.json
  detector_test_screen/  markers on a laptop screen (ID-recognition tests, visual only)
calibration/       camera_calibration.npz (8x6 checkerboard, 20 mm squares, 30 views, RMS 0.69 px)
markers/           printable ArUco DICT_4X4_50 markers 0-6
results/           all outputs (map, trajectories, metrics, figures, annotated video, benchmark)
docs/              proposal, system design, technical report, demo video, document generator
tests/             regression tests
tools/             benchmark, detector tests, sensitivity study, demo recorder
previous_phases/   the Phase 1 - 2.9 code and reports this version builds on (for traceability)
```

## 3. Main results (real data, `datasets/room_run1`)

* 1032 frames, 565 ArUco detections (median reprojection 0.24 px), IMU 422 Hz.
* **7 markers mapped in one gravity-aligned frame** (previous phases: 7 disconnected
  submaps, only M0 global). Six marker-free gaps of 1.3–3.9 s are bridged by IMU
  preintegration; marker 2σ uncertainty grows from 0.30 m (M1) to 0.66 m (M6).
* Wall-angle check (never imposed): the estimated walls are 9° from orthogonal on
  average; previous causal filter 19°, visual-only 26°.
* Marker-outage experiment: IMU prediction error 4 / 10 / 21 / 33 cm after 0.5 / 1 /
  1.5 / 2 s without markers; batch VI-SLAM keeps the mid-gap error at 4–6 cm.
* Baselines (deviation from marker-anchored reference poses): IMU-only 3.2 m RMSE,
  inertial odometry without ArUco 4.7 m, causal filter 1.1 m, visual-only 1.0 m,
  proposed 0.03 m.

Simulation with exact ground truth (5 seeds): ATE 0.11 m (E1), 0.17 m (E2, 20 s
without markers), 0.14 m (E3 closed loop, loop residual 0.31 → 0.14 m), 0.17 m (E4
repeat run relocalised in the E3 map, first fix 2.7 s), 0.21 m (E5 difficult,
46 % detection). Full tables: **Experiments** tab or `docs/03_Technical_Report.pdf`.

## 4. Recording a new dataset

**Phone in the browser**: `run_app_https.bat` → phone opens `https://<laptop-ip>:5000/capture`
→ *Enable* → *Start recording* → walk (hold still 2 s first, revisit the first marker at
the end) → *Stop & upload*. **phyphox**: record Gyroscope, Accelerometer and Linear
Acceleration while filming with the same phone, export CSV, and import the files plus
the video in **Acquire → Import files**. Then **Process**. For metric accuracy with a
different phone, calibrate its camera first (checkerboard script in
`previous_phases/phase2/calibrate_camera_intrinsics_video.py`).

## 5. Honest limitations

* No surveyed ground truth exists for the real room; real-data accuracy is shown with
  marker-derived references, withheld-marker experiments and consistency checks, and
  absolute accuracy with ground truth in simulation.
* The real run is an open loop (≈285° of turning); the last marker is a second print of
  ID 0 on the adjacent wall, so no real revisit/loop closure exists in this recording.
* Gyro bias is weakly observable from single-marker PnP; the map heading depends on the
  bias prior (quantified in the sensitivity study).
* The camera–IMU lever arm is neglected and Android's own gravity removal is trusted.
