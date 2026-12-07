"""Sensitivity / ablation study on the real dataset (no ground truth):
how much do the marker map and the wall-orthogonality check move when one
modelling choice is changed?  Writes results/room_run1/sensitivity.json

    python tools/sensitivity.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vislam.dataio import load_dataset  # noqa: E402
from vislam.estimator import Options, solve  # noqa: E402
from vislam.evaluation import structural_consistency  # noqa: E402
from vislam.imu import preintegrate  # noqa: E402
from vislam.pipeline import build_session  # noqa: E402

if __name__ == "__main__":
    ds = load_dataset(ROOT / "datasets" / "room_run1")
    out = ROOT / "results" / "room_run1"
    sess, info = build_session(ds, Path("/tmp/sens"), log=lambda *a: None, annotate=False) \
        if (Path("/tmp/sens") / "plots").mkdir(parents=True, exist_ok=True) is None else None
    d0 = info["calibration"]["time_offset_s"]
    base = solve(sess, Options())
    ref = base["map"]

    def run(label, s=sess, o=Options()):
        sol = solve(s, o)
        st = structural_consistency(sol["map"])
        dm = [float(np.linalg.norm(sol["map"][i][:3, 3] - ref[i][:3, 3])) for i in ref if i in sol["map"]]
        return {"case": label, "map_change_rms_m": float(np.sqrt(np.mean(np.square(dm)))),
                "map_change_max_m": float(np.max(dm)), "orthogonality_dev_deg": st["mean_orthogonality_dev_deg"],
                "marker_height_std_m": st["marker_height_std_m"], "gyro_bias_y": float(sol["bg"][1]),
                "cost": sol["cost"]}

    rows = [run("baseline (sigma_bg 0.003, vz prior 0.12, d=%.0f ms)" % (d0 * 1000))]
    for sb in [0.001, 0.01, 0.03]:
        rows.append(run(f"gyro-bias prior sigma {sb}", o=Options(sigma_bg=sb)))
    rows.append(run("no vertical-velocity prior", o=Options(sigma_vz=None)))
    rows.append(run("no VO direction factors", o=Options(use_vo_dir=False)))
    rows.append(run("no gravity (tilt) factors", o=Options(use_tilt=False)))
    rows.append(run("marker rotation sigma 1 deg", o=Options(sigma_marker_rot_deg=1.0)))
    rows.append(run("marker rotation sigma 10 deg", o=Options(sigma_marker_rot_deg=10.0)))
    for dd in [-0.1, 0.1]:
        s2 = replace(sess, pre=preintegrate(ds.imu, sess.kf_t, d0 + dd))
        rows.append(run(f"time offset {dd*1000:+.0f} ms", s=s2))
    # marker size error: PnP translations scale linearly with the assumed side length
    for L in [0.155, 0.165]:
        s3 = replace(sess, obs=[dict(o, t=o["t"] * L / 0.16) for o in sess.obs], marker_length=L)
        rows.append(run(f"marker side {L*1000:.0f} mm (vs 160)", s=s3))
    (out / "sensitivity.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(f"{r['case']:52s} map change rms {r['map_change_rms_m']:.3f} m  max {r['map_change_max_m']:.3f}  "
              f"ortho {r['orthogonality_dev_deg']:.1f} deg  bg_y {r['gyro_bias_y']:.4f}")
