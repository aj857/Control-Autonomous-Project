"""Record the demonstration video by driving the real web app in Chromium.

Requires: pip install playwright && playwright install chromium (or a local Chrome),
the web app running on --url, and ffmpeg (imageio-ffmpeg is enough).

    python webapp/server.py --no-browser --port 5055
    python tools/record_demo.py --url http://localhost:5055 --out docs/demo_video.mp4
"""
import argparse
import asyncio
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CAPTION_JS = """
(txt) => {
  let d = document.getElementById('__cap');
  if (!d) { d = document.createElement('div'); d.id='__cap';
    d.style.cssText='position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:9999;max-width:1100px;'+
    'background:rgba(15,17,21,.88);color:#fff;font:600 19px/1.4 Inter,Segoe UI,sans-serif;padding:12px 20px;border-radius:12px;'+
    'box-shadow:0 6px 24px rgba(0,0,0,.25);text-align:center;transition:opacity .3s';
    document.body.appendChild(d); }
  d.innerHTML = txt; d.style.opacity = txt ? 1 : 0;
}
"""
TITLE_JS = """
([t, s]) => {
  let d = document.getElementById('__title');
  if (!t) { if (d) d.remove(); return; }
  if (!d) { d = document.createElement('div'); d.id='__title';
    d.style.cssText='position:fixed;inset:0;z-index:10000;background:#0f1115;color:#fff;display:flex;flex-direction:column;'+
    'align-items:center;justify-content:center;font-family:Inter,Segoe UI,sans-serif;text-align:center';
    document.body.appendChild(d); }
  d.innerHTML = '<div style="font-size:15px;letter-spacing:.12em;color:#9aa3ae;margin-bottom:14px">IE415 · CONTROL OF AUTONOMOUS SYSTEMS</div>'+
    '<div style="font-size:44px;font-weight:700;max-width:1100px;line-height:1.15">'+t+'</div>'+
    '<div style="font-size:20px;color:#c9cfd6;margin-top:18px;max-width:1000px;line-height:1.5">'+s+'</div>';
}
"""


async def main(url, out, chrome):
    from playwright.async_api import async_playwright

    vdir = Path("/tmp/demo_rec")
    shutil.rmtree(vdir, ignore_errors=True)
    marks = {}
    async with async_playwright() as p:
        kw = {"executable_path": chrome} if chrome else {}
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"], **kw)
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(vdir),
                                  record_video_size={"width": 1440, "height": 900})
        pg = await ctx.new_page()
        t0 = time.time()
        cap = lambda s: pg.evaluate(CAPTION_JS, s)  # noqa: E731
        title = lambda t, s="": pg.evaluate(TITLE_JS, [t, s])  # noqa: E731
        W = pg.wait_for_timeout

        await pg.goto(url)
        await W(1200)
        await title("Visual–Inertial SLAM with ArUco Landmark Anchors",
                    "Phone camera + IMU → factor-graph VI-SLAM → persistent marker map, relocalisation and evaluation<br>"
                    "complete workflow demonstration of the VI-SLAM Studio application")
        await W(5000)
        await title("")
        # --- acquire
        await pg.click('[data-tab="acquire"]')
        await cap("<b>1 · Acquire.</b> Datasets come from the phone (camera + IMU on one clock), the laptop webcam, or imported phyphox files.")
        await W(5000)
        await cap("Sensor status of every dataset: camera resolution and frame rate, IMU rate and duration, calibration.")
        await pg.hover("#sensorTable")
        await W(4000)
        await pg.goto(url + "/capture")
        await pg.set_viewport_size({"width": 1440, "height": 900})
        await pg.evaluate(CAPTION_JS, "Phone capture page (opened on the phone over HTTPS): enable sensors → start → stop &amp; upload.")
        await W(5000)
        await pg.goto(url)
        await W(1200)
        # --- process
        await pg.click('[data-tab="process"]')
        await pg.select_option("#dsSelect", "room_run1_demo")
        await pg.dispatch_event("#dsSelect", "change")
        await W(800)
        await pg.uncheck("#prOut")
        await cap("<b>2 · Process.</b> One click runs the full pipeline on the raw recording (log shown live).")
        await W(2500)
        await pg.click("#prRun")
        marks["proc_start"] = time.time() - t0
        await cap("ArUco + PnP → visual odometry → camera–IMU time offset → IMU preintegration → batch VI-SLAM → baselines → map")
        for _ in range(240):
            st = await pg.text_content("#prState")
            if st in ("done", "error"):
                break
            await W(1000)
        marks["proc_end"] = time.time() - t0
        await W(2500)
        # --- replay
        await pg.click('[data-tab="replay"]')
        await pg.select_option("#dsSelect", "room_run1")
        await pg.dispatch_event("#dsSelect", "change")
        await W(2500)
        await cap("<b>3 · Map &amp; replay.</b> Annotated camera stream synchronised with the trajectory and the 7-marker map (2σ ellipses).")
        await W(3500)
        await pg.click('#speedSeg button[data-s="2"]')
        await pg.evaluate("document.getElementById('vid').currentTime = 0; document.getElementById('vid').play()")
        await W(3000)
        await cap("<span style='color:#7fb5f0'>Blue</span> = ArUco landmark factor active. "
                  "<span style='color:#f7a57a'>Orange</span> = no marker visible: the pose is carried by IMU preintegration.")
        await W(6500)
        await cap("Each newly seen marker becomes a landmark variable: T<sub>WM</sub> = T<sub>WC</sub>·T<sub>CM</sub>, then refined jointly with the whole trajectory.")
        await W(6000)
        await cap("Marker uncertainty grows along the chain of marker-free gaps — visible as larger ellipses for later markers.")
        await W(4000)
        await pg.evaluate("document.getElementById('vid').pause()")
        await pg.click("#cbBase")
        await cap("Baselines: IMU-only dead reckoning, inertial odometry without ArUco, causal filter, visual-only.")
        await W(5000)
        await pg.click('[data-v="3d"]')
        await cap("3D view of the gravity-aligned map (drag to orbit).")
        box = await pg.locator("#map").bounding_box()
        await pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        await pg.mouse.down()
        for i in range(40):
            await pg.mouse.move(box["x"] + box["width"] / 2 + i * 6, box["y"] + box["height"] / 2 + i * 1.5)
            await W(60)
        await pg.mouse.up()
        await W(1500)
        await pg.click('[data-v="top"]')
        await pg.click("#cbBase")
        # --- diagnostics
        await pg.click('[data-tab="diag"]')
        await cap("<b>4 · Diagnostics.</b> Solver, calibration, residuals, baseline comparison and the marker-outage experiment.")
        await W(4500)
        for y in [450, 900, 1500, 2300]:
            await pg.mouse.wheel(0, 450 if y < 1500 else 650)
            await W(1800)
        await cap("Withholding ArUco factors: IMU prediction error grows to ~30 cm after 2 s, batch smoothing keeps it at ~6 cm.")
        await W(3500)
        # --- relocalise
        await pg.click('[data-tab="reloc"]')
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.select_option("#rlDs", "room_run1_demo")
        await pg.select_option("#rlMap", "room_run1")
        await cap("<b>5 · Relocalise.</b> A saved map is loaded and another run is localised in it (marker poses held fixed).")
        await W(2500)
        await pg.click("#rlRun")
        marks["reloc_start"] = time.time() - t0
        for _ in range(240):
            st = await pg.text_content("#rlState")
            if st in ("done", "error"):
                break
            await W(1000)
        marks["reloc_end"] = time.time() - t0
        await W(4000)
        # --- experiments
        await pg.click('[data-tab="bench"]')
        await pg.evaluate("window.scrollTo(0,0)")
        await cap("<b>6 · Experiments.</b> The five handout experiments with exact ground truth (5 Monte-Carlo runs each) + real-image detector tests.")
        await W(4500)
        for _ in range(6):
            await pg.mouse.wheel(0, 520)
            await W(1600)
        await cap("Across all experiments the ArUco-anchored VI-SLAM has the lowest error; loop closure halves the revisit residual.")
        await W(3500)
        await pg.click('[data-tab="req"]')
        await pg.evaluate("window.scrollTo(0,0)")
        await cap("<b>7 · Requirements.</b> Every handout requirement mapped to its evidence.")
        await W(4500)
        await cap("")
        await title("Thank you", "Source code, dataset, map, results and report are included in the submission.<br>"
                    "Run: double-click <b>run_app.bat</b> → http://localhost:5000")
        await W(4000)
        await ctx.close()
        await b.close()
    webm = next(vdir.glob("*.webm"))
    (vdir / "marks.json").write_text(json.dumps(marks))
    # speed up the two waiting segments 6x, keep the rest real time
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    segs = [(0, marks["proc_start"] + 3, 1), (marks["proc_start"] + 3, marks["proc_end"] - 1, 6),
            (marks["proc_end"] - 1, marks["reloc_start"] + 3, 1), (marks["reloc_start"] + 3, marks["reloc_end"] - 1, 6),
            (marks["reloc_end"] - 1, None, 1)]
    parts = []
    for i, (a, b2, sp) in enumerate(segs):
        o = vdir / f"p{i}.mp4"
        cmd = [ff, "-y", "-ss", f"{a:.2f}"] + (["-to", f"{b2:.2f}"] if b2 else []) + ["-i", str(webm),
               "-vf", f"setpts=PTS/{sp},fps=30", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(o)]
        subprocess.run(cmd, check=True, capture_output=True)
        parts.append(o)
    lst = vdir / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)],
                   check=True, capture_output=True)
    print("written", out, marks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5055")
    ap.add_argument("--out", default=str(ROOT / "docs" / "demo_video.mp4"))
    ap.add_argument("--chrome", default=None)
    a = ap.parse_args()
    asyncio.run(main(a.url, a.out, a.chrome))
