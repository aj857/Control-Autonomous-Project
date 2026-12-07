"""System-architecture and coordinate-frame diagrams for the documents."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

TXT, TXT2 = "#191919", "#5f6670"
C = {"sense": "#e8f1fc", "front": "#e6f7f2", "est": "#fdeee6", "out": "#f1edfc", "ui": "#f2f3f5"}
E = {"sense": "#257de0", "front": "#00b894", "est": "#f47230", "out": "#6a4ce2", "ui": "#8a919b"}


def box(ax, x, y, w, h, title, sub, kind):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=C[kind], ec=E[kind], lw=1.4))
    ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=9.5, weight="bold", color=TXT)
    ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=7.3, color=TXT2, linespacing=1.25)


def arrow(ax, a, b, label=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, lw=1.2, color="#555",
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.12, label, ha="center", fontsize=6.8, color=TXT2)


def architecture(path):
    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=170)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    # sensing
    box(ax, 0.2, 4.0, 2.1, 1.1, "Phone camera", "rear, portrait\n478x850 @ 29.9 fps", "sense")
    box(ax, 0.2, 2.6, 2.1, 1.1, "Phone IMU", "gyro + accel 422 Hz\nlinear acc 211 Hz", "sense")
    box(ax, 0.2, 1.2, 2.1, 1.1, "Recorder", "phyphox + camera, or\nweb capture page", "sense")
    # front end
    box(ax, 2.9, 4.0, 2.3, 1.1, "ArUco + PnP", "DICT_4X4_50, IPPE-square\nT_CM per detection", "front")
    box(ax, 2.9, 2.6, 2.3, 1.1, "Visual odometry", "KLT tracks, rotation /\nessential-matrix models", "front")
    box(ax, 2.9, 1.2, 2.3, 1.1, "Calibration + sync", "intrinsics, R_BC,\ntime offset (joint cost)", "front")
    box(ax, 2.9, 0.05, 2.3, 0.95, "IMU preintegration", "dR, dv, dp + bias Jacobians", "front")
    # estimator
    box(ax, 5.8, 2.1, 2.4, 2.4, "Factor-graph VI-SLAM", "states: R, p, v per keyframe,\nb_g, b_a, marker poses T_WM\n\nfactors: gyro, IMU, tilt,\nArUco landmark, VO dir.,\npriors   |   sparse LM", "est")
    box(ax, 5.8, 0.6, 2.4, 1.1, "Causal filter (init)", "propagate + reset on markers;\nnew marker: T_WM = T_WC T_CM", "est")
    # outputs
    box(ax, 8.7, 4.1, 2.1, 1.0, "Persistent map", "map.json + covariance\n+ SHA-256 digest", "out")
    box(ax, 8.7, 2.8, 2.1, 1.0, "Relocalisation", "T_WC = T_WM (T_CM)^-1\nfixed-map VI-SLAM", "out")
    box(ax, 8.7, 1.5, 2.1, 1.0, "Evaluation", "baselines, outage,\nATE/RPE, consistency", "out")
    box(ax, 8.7, 0.2, 2.1, 1.0, "VI-SLAM Studio", "web UI: acquire, process,\nreplay, diagnostics", "ui")
    arrow(ax, (2.3, 4.55), (2.9, 4.55), "frames")
    arrow(ax, (2.3, 4.3), (2.9, 3.15))
    arrow(ax, (2.3, 3.15), (2.9, 1.75))
    arrow(ax, (2.3, 3.0), (2.9, 0.6))
    arrow(ax, (1.25, 2.3), (1.25, 2.6))
    arrow(ax, (5.2, 4.55), (5.8, 4.0))
    arrow(ax, (5.2, 3.15), (5.8, 3.3))
    arrow(ax, (5.2, 1.75), (5.8, 2.4))
    arrow(ax, (5.2, 0.5), (5.8, 0.9))
    arrow(ax, (7.0, 1.7), (7.0, 2.1))
    arrow(ax, (8.2, 3.9), (8.7, 4.5))
    arrow(ax, (8.2, 3.3), (8.7, 3.3))
    arrow(ax, (8.2, 2.6), (8.7, 2.0))
    arrow(ax, (9.75, 2.8), (9.75, 2.5))
    arrow(ax, (9.75, 1.5), (9.75, 1.2))
    arrow(ax, (9.75, 4.1), (9.75, 3.8))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def frames(path):
    import numpy as np
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=170)
    ax.axis("off")
    ax.set_xlim(0, 7.5)
    ax.set_ylim(0, 4.2)

    def axes(o, vx, vy, lab, names, col):
        for v, n in zip([vx, vy], names):
            ax.annotate("", xy=(o[0] + v[0], o[1] + v[1]), xytext=o, arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6))
            ax.text(o[0] + v[0] * 1.15, o[1] + v[1] * 1.15, n, color=col, fontsize=8, ha="center", va="center")
        ax.text(o[0] - 0.15, o[1] - 0.25, lab, fontsize=9, weight="bold", color=TXT)

    axes((0.6, 0.6), (0.9, 0), (0, 0.9), "W  (world)", ["x", "z (up)"], "#191919")
    ax.text(0.6, 1.95, "origin = anchor marker centre\nz opposite to gravity", fontsize=7, color=TXT2)
    ax.add_patch(plt.Rectangle((2.6, 2.2), 0.8, 0.8, fc="white", ec=TXT, lw=1.5))
    ax.add_patch(plt.Rectangle((2.75, 2.35), 0.5, 0.5, fc=TXT))
    axes((3.0, 2.6), (0.7, 0), (0, 0.7), "M_i  (marker)", ["x", "y"], "#008a17")
    ax.text(3.75, 2.15, "z out of the marker\n(towards the viewer)", fontsize=7, color=TXT2)
    ax.add_patch(plt.Rectangle((5.3, 0.6), 0.6, 1.2, fc="#f2f3f5", ec=TXT, lw=1.3))
    axes((5.6, 1.2), (0.7, 0), (0, -0.6), "C  (camera)", ["x", "y"], "#257de0")
    ax.text(5.0, 0.25, "z = optical axis, out of the back of the phone", fontsize=7, color=TXT2)
    axes((6.6, 1.2), (0.6, 0), (0, 0.6), "B  (IMU)", ["x", "y"], "#f47230")
    ax.text(6.25, 2.05, "z out of the screen", fontsize=7, color=TXT2)
    ax.text(4.3, 3.8, "R_BC = diag(1, -1, -1)  (rear camera, portrait)", fontsize=8.5, color=TXT, ha="center")
    ax.text(4.3, 3.45, "PnP:  T_CM     camera pose:  T_WC = T_WM (T_CM)^-1     new marker:  T_WM = T_WC T_CM",
            fontsize=8, color=TXT2, ha="center")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "figures"
    out.mkdir(exist_ok=True)
    architecture(out / "architecture.png")
    frames(out / "frames.png")
