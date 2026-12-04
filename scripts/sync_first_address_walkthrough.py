#!/usr/bin/env python3
"""Build the aiming walkthrough and its initial-descent/final-alignment comparison.

The video shows the final local alignment corrections at original 15-fps timing.
The stills compare the earlier first cue descent with the final address check.
Both use the paper's fixed display transform. No pose is moved or warped.
"""

import csv
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


SITE = Path(__file__).resolve().parents[1]
PROJECTS = SITE.parent
POOL = PROJECTS / "PoolBot"
SOURCE = POOL / "outputs/1107_R1_experiment_result/paper_videos/demo15_called_shots/shot1_2100_ball15_into_S"
GRADE = POOL / "outputs/supp_video_20261117/scripts/grade.py"
FFMPEG = POOL / ".venv-deploy/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"
FIRST, LAST = 532, 717


def main():
    specification = importlib.util.spec_from_file_location("camera_grade", GRADE)
    grade = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(grade)
    rows = list(csv.DictReader((SOURCE / "robot_wrist.csv").open()))
    capture = cv2.VideoCapture(str(SOURCE / "robot_wrist.mp4"))
    fps = capture.get(cv2.CAP_PROP_FPS)
    assert abs(fps - 15) < 0.1, fps
    capture.set(cv2.CAP_PROP_POS_FRAMES, FIRST)
    destination = SITE / "assets/video/walk/aim_wrist.mp4"
    encoder = subprocess.Popen([
        str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "640x480", "-r", str(fps),
        "-i", "-", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
        "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination),
    ], stdin=subprocess.PIPE)
    for frame_number in range(FIRST, LAST + 1):
        ok, frame = capture.read()
        assert ok, frame_number
        frame = grade.wrist(frame)
        encoder.stdin.write(np.ascontiguousarray(frame).tobytes())
        if frame_number == FIRST:
            Image.fromarray(frame[..., ::-1]).save(SITE / "assets/img/walk/aim_wrist.webp", "WEBP", lossless=True)
    encoder.stdin.close()
    assert encoder.wait() == 0
    capture.release()
    paper_images = PROJECTS / "cvpr2027-overleaf/figures/assets/initial-descent-aiming-20261204"
    for name, source in [("check_first", "middle_before"), ("check_last", "middle_after")]:
        image = Image.open(paper_images / f"{source}.png").convert("RGB")
        image.save(SITE / f"assets/img/walk/{name}.webp", "WEBP", lossless=True)
    provenance = {
        "recording": str(SOURCE.relative_to(POOL) / "robot_wrist.mp4"),
        "frame_range_inclusive": [FIRST, LAST],
        "video_scope": "Final local alignment corrections, after earlier wrist corrections",
        "first_check": "008, first address check after earlier hover-stage wrist corrections",
        "last_check": "011, final address",
        "first_frame": rows[FIRST], "last_frame": rows[LAST],
        "fps": fps, "playback_speed": 1,
        "display_transform": "The same fixed wrist-camera transform used for the paper figures",
        "stills": "The exact initial-descent and final-address crops used in the current paper figure",
        "still_provenance": json.loads((paper_images / "provenance.json").read_text()),
        "video_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
    }
    (SITE / "assets/aiming-sources.json").write_text(json.dumps(provenance, indent=2) + "\n")
    html_path = SITE / "index.html"
    html = html_path.read_text()
    for relative in [
        "assets/img/walk/aim_wrist.webp", "assets/img/walk/check_first.webp",
        "assets/img/walk/check_last.webp", "assets/video/walk/aim_wrist.mp4",
    ]:
        version = hashlib.sha256((SITE / relative).read_bytes()).hexdigest()[:12]
        html = re.sub(re.escape(relative) + r"(?:\?v=[a-f0-9]+)?", relative + "?v=" + version, html)
    html_path.write_text(html)
    print(f"Final alignment video: original frames {FIRST}–{LAST}, {(LAST-FIRST+1)/fps:.2f} s, real time")
    print("Stills: first cue descent before wrist corrections versus final pre-strike address")


if __name__ == "__main__":
    main()
