#!/usr/bin/env python3
"""Build the aiming walkthrough from the first lowered pose through the final check.

Uses original wrist-camera frames, the paper's fixed camera display transform,
and original 15-fps timing. No pose is moved or geometrically warped.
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
    paper_images = PROJECTS / "cvpr2027-overleaf/figures/assets/first-lowered-aiming-20261204"
    for name, source in [("check_first", "middle_first_address"), ("check_last", "middle_final_address")]:
        image = Image.open(paper_images / f"{source}.png").convert("RGB")
        image.save(SITE / f"assets/img/walk/{name}.webp", "WEBP", lossless=True)
    provenance = {
        "recording": str(SOURCE.relative_to(POOL) / "robot_wrist.mp4"),
        "frame_range_inclusive": [FIRST, LAST],
        "first_check": "008, first address after lowering the cue",
        "last_check": "011, final address",
        "first_frame": rows[FIRST], "last_frame": rows[LAST],
        "fps": fps, "playback_speed": 1,
        "display_transform": "The same fixed wrist-camera transform used for the paper figures",
        "stills": "The exact first-address and final-address crops used in the current paper figure",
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
    print(f"Aiming: original frames {FIRST}–{LAST}, {(LAST-FIRST+1)/fps:.2f} s, real time")


if __name__ == "__main__":
    main()
