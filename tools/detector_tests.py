"""Real-image detector experiments.

1. Screen test videos (datasets/detector_test_screen): ID recognition rate,
   false-positive rejection (IDs outside the map whitelist), ID switch latency.
2. Difficult conditions on the REAL room frames: every frame of room_run1 in
   which a marker was detected is degraded synthetically (motion blur, low
   light, sensor noise, partial occlusion, oblique view via perspective warp,
   low resolution) and re-detected. Reports detection success and the change in
   PnP distance.

    python tools/detector_tests.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vislam.aruco_frontend import make_detector, solve_marker_pose  # noqa: E402
from vislam.calibration import load_intrinsics  # noqa: E402
from vislam import plots  # noqa: E402


def screen_tests(out):
    det = make_detector("DICT_4X4_50")
    res = {}
    for name in ["test1.mp4", "test_room.mp4"]:
        cap = cv2.VideoCapture(str(ROOT / "datasets" / "detector_test_screen" / name))
        fps = cap.get(cv2.CAP_PROP_FPS)
        seq, n, fp, valid_frames = [], 0, 0, 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            c, ids, _ = det(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
            ids = [] if ids is None else ids.ravel().tolist()
            good = [i for i in ids if 0 <= i <= 6]
            fp += len(ids) - len(good)
            if good:
                valid_frames += 1
            seq.append(good[0] if good else -1)
            n += 1
        # segments
        segs = []
        for i, v in enumerate(seq):
            if v < 0:
                continue
            if segs and segs[-1][0] == v and i - segs[-1][2] <= 10:
                segs[-1][2] = i
            else:
                segs.append([v, i, i])
        switches = [(b[1] - a[2]) / fps for a, b in zip(segs[:-1], segs[1:]) if a[0] != b[0]]
        res[name] = {
            "frames": n, "frames_with_valid_id": valid_frames, "recognition_rate": valid_frames / n,
            "false_positive_detections_rejected": fp, "id_sequence": [s[0] for s in segs],
            "median_id_switch_gap_s": float(np.median(switches)) if switches else None,
            "max_id_switch_gap_s": float(np.max(switches)) if switches else None,
        }
    (out / "screen_tests.json").write_text(json.dumps(res, indent=1))
    return res


def degrade(img, kind, level, rng):
    h, w = img.shape[:2]
    if kind == "motion_blur":
        k = int(level)
        ker = np.zeros((k, k))
        ker[k // 2, :] = 1.0 / k
        return cv2.filter2D(img, -1, ker)
    if kind == "low_light":
        # exposure scaled down by `level` with read noise (sigma 2 grey levels)
        g = img.astype(np.float32) * level + rng.normal(0, 2.0, img.shape)
        return np.clip(g, 0, 255).astype(np.uint8)
    if kind == "noise":
        return np.clip(img.astype(np.float32) + rng.normal(0, level, img.shape), 0, 255).astype(np.uint8)
    if kind == "low_resolution":
        s = level
        small = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    raise ValueError(kind)


def occlude(img, corners, frac, rng):
    out = img.copy()
    c = corners.reshape(4, 2)
    x0, y0 = c.min(0)
    x1, y1 = c.max(0)
    # cover a vertical strip of the marker of the given fraction from the left
    xx = int(x0 + frac * (x1 - x0))
    cv2.rectangle(out, (int(x0) - 2, int(y0) - 2), (xx, int(y1) + 2), (120, 120, 120), -1)
    return out


def oblique(img, corners, angle_deg):
    """Approximate an oblique view by a perspective warp that foreshortens the
    marker horizontally (cos(angle)) and adds keystone."""
    h, w = img.shape[:2]
    a = np.radians(angle_deg)
    s = np.cos(a)
    k = 0.25 * np.sin(a)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    cx = w / 2
    dst = np.float32([[cx - cx * s, h * k], [cx + cx * s, 0], [cx + cx * s, h], [cx - cx * s, h * (1 - k)]])
    M = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(img, M, (w, h), borderValue=(90, 90, 90))


def robustness(out, max_frames=180):
    det = make_detector("DICT_4X4_50")
    vid = ROOT / "datasets" / "room_run1" / "room_mapping.mp4"
    cap = cv2.VideoCapture(str(vid))
    w, h = int(cap.get(3)), int(cap.get(4))
    K, dist, _ = load_intrinsics(ROOT / "calibration" / "camera_calibration.npz", w, h)
    frames = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        c, ids, _ = det(g)
        if ids is not None:
            frames.append((img, c[0], int(np.ravel(ids)[0]), solve_marker_pose(c[0], K, dist, 0.16)))
    rng = np.random.default_rng(0)
    idx = np.linspace(0, len(frames) - 1, min(max_frames, len(frames))).astype(int)
    frames = [frames[i] for i in idx]
    tests = {
        "motion_blur": [5, 9, 15, 21, 31],
        "low_light": [0.5, 0.25, 0.12, 0.06, 0.03],
        "noise": [10, 20, 35, 50, 70],
        "low_resolution": [0.6, 0.45, 0.33, 0.25, 0.18],
        "occlusion": [0.05, 0.1, 0.2, 0.3, 0.45],
        "oblique": [20, 35, 50, 60, 70],
    }
    res = {}
    for kind, levels in tests.items():
        res[kind] = []
        for lv in levels:
            ok = 0
            derr = []
            for img, c, mid, sol in frames:
                if kind == "occlusion":
                    d = occlude(img, c, lv, rng)
                elif kind == "oblique":
                    d = oblique(img, c, lv)
                else:
                    d = degrade(img, kind, lv, rng)
                cc, ids, _ = det(cv2.cvtColor(d, cv2.COLOR_BGR2GRAY))
                if ids is not None and mid in ids.ravel():
                    ok += 1
                    if kind not in ("oblique",):
                        j = list(ids.ravel()).index(mid)
                        s2 = solve_marker_pose(cc[j], K, dist, 0.16)
                        if s2 and sol:
                            derr.append(abs(np.linalg.norm(s2[1]) - np.linalg.norm(sol[1])))
                elif ids is not None:
                    pass
            res[kind].append({"level": lv, "detection_rate": ok / len(frames),
                              "median_distance_change_m": float(np.median(derr)) if derr else None})
    (out / "robustness.json").write_text(json.dumps({"frames_tested": len(frames), "tests": res}, indent=1))
    # figure: small multiples, one per condition
    import matplotlib.pyplot as plt
    units = {"motion_blur": "kernel length [px]", "low_light": "exposure factor (<- darker)", "noise": "noise sigma [grey levels]",
             "low_resolution": "scale factor (<- smaller)", "occlusion": "fraction of marker covered",
             "oblique": "simulated viewing angle [deg]"}
    fig, axs = plt.subplots(2, 3, figsize=(10, 5.2), dpi=130)
    for ax, (kind, rows) in zip(axs.ravel(), res.items()):
        plots._style(ax)
        x = [r["level"] for r in rows]
        y = [100 * r["detection_rate"] for r in rows]
        ax.plot(x, y, "o-", color=plots.PAL["vislam"], lw=2, ms=5)
        ax.set_ylim(-5, 105)
        ax.set_title(kind.replace("_", " "), fontsize=9, loc="left")
        ax.set_xlabel(units[kind], fontsize=7.5)
        ax.set_ylabel("detected [%]", fontsize=7.5)
        if kind in ("low_resolution", "low_light"):
            ax.invert_xaxis()
    fig.suptitle(f"ArUco detection under degraded conditions ({len(frames)} real room frames)", fontsize=10, x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(out / "robustness.png")
    plt.close(fig)
    return res


if __name__ == "__main__":
    out = ROOT / "results" / "detector"
    out.mkdir(parents=True, exist_ok=True)
    print(json.dumps(screen_tests(out), indent=1))
    r = robustness(out)
    for k, v in r.items():
        print(k, [(x["level"], round(x["detection_rate"], 2)) for x in v])
