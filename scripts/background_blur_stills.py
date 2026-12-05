#!/usr/bin/env python3
"""Blur the room in website walkthrough stills without altering the foreground.

The pre-edit source revision is pinned so running this script twice never
applies blur twice. The paper's before/after aiming images are reused exactly.
No frame, crop, dimensions, color transform, or foreground pixels are changed.
"""

import hashlib
import io
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SOURCE_REVISION = "2264f78206709b83f2c56ec10bd736085b2666b9"
PAPER = ROOT.parent / "cvpr2027-overleaf"
PAPER_ASSETS = PAPER / "figures/assets/background-blur-20261204"
PREVIEW = Path("/tmp/spoton-background-stills-20261204")

# Manually reviewed polygons use the original displayed pixels. Each component
# is separate so visible room between the arms, lift, and table legs is blurred.
SPECS = [
    dict(key="head", polygons=[
        [(39,470),(53,496),(200,486),(1280,375),(1280,241),
         (1153,168),(1024,126),(1015,115),(982,110),(965,119),
         (951,109),(790,120),(775,130),(361,144),(359,157),
         (347,151),(325,148),(305,154),(302,170),(275,173),
         (111,367),(99,376)],
        [(201,480),(252,478),(253,499),(237,508),(211,503)],
        [(331,474),(407,463),(395,525),(417,593),(414,603),
         (400,607),(377,576),(357,530)],
        [(979,404),(1094,392),(1080,426),(1062,452),(1030,515),
         (1020,521),(1009,517),(1025,465)],
        [(762,420),(825,412),(815,443),(795,459),(772,450)],
        [(1234,375),(1280,364),(1280,386),(1258,388)]
    ], polylines=[
        dict(points=[(492,509),(774,426)], width=6),
        dict(points=[(523,532),(780,444)], width=7)
    ]),
    dict(key="nav", polygons=[
        [(0,416),(108,337),(131,332),(151,332),(172,337),
         (842,341),(871,341),(900,350),(940,377),(1110,597),
         (1118,605),(1120,620),(1120,720),(0,720)],
        [(598,75),(620,72),(621,68),(634,69),(637,73),(658,74),
         (660,87),(654,91),(638,91),(638,108),(662,110),
         (663,104),(676,98),(679,114),(690,116),(691,146),
         (652,148),(650,261),(656,269),(656,343),(595,343),
         (596,268),(603,259),(603,149),(565,146),(564,115),
         (587,111),(586,101),(594,89),(601,99),(609,103),
         (612,92),(599,91)],
        [(565,115),(551,113),(538,119),(531,137),(526,165),
         (518,190),(511,209),(488,199),(475,184),(461,176),
         (452,172),(450,156),(451,141),(443,136),(436,134),
         (414,135),(415,153),(428,153),(432,170),(437,186),
         (440,198),(454,207),(478,224),(502,233),(515,237),
         (524,235),(532,220),(536,198),(542,176),(548,157),
         (551,145),(565,140)],
        [(692,117),(702,115),(715,125),(723,136),(723,149),
         (718,156),(717,173),(721,181),(718,220),(722,228),
         (722,241),(717,248),(718,280),(719,293),(713,303),
         (714,321),(716,341),(689,342),(690,325),(695,306),
         (690,298),(693,284),(693,257),(691,245),(696,227),
         (697,183),(697,154),(691,149)]
    ], polylines=[
        dict(points=[(409,0),(423,137)], width=7),
        dict(points=[(589,110),(580,96),(556,92),(544,96),(541,107),(549,114)], width=5),
        dict(points=[(550,112),(534,118),(528,130),(532,141),(540,145)], width=5),
        dict(points=[(678,111),(689,101),(712,98),(726,104),(731,117),(721,127)], width=5),
        dict(points=[(714,126),(732,125),(739,135),(735,149),(722,154)], width=5),
        dict(points=[(450,202),(457,219),(479,235),(495,243),(504,238)], width=4),
        dict(points=[(451,194),(464,207),(483,213),(499,220)], width=4),
        dict(points=[(545,162),(554,183),(554,196),(549,205),(542,201)], width=4)
    ]),
    dict(key="aim_wrist", polygons=[
        [(0,229),(185,215),(194,211),(202,214),(321,207),
         (338,207),(640,184),(640,392),(0,437)],
        [(245,480),(311,245),(320,240),(328,248),(365,480)],
        [(440,405),(619,396),(603,480),(466,480)],
        [(0,433),(29,430),(41,480),(10,480)]
    ])
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def original(key):
    relative = f"assets/img/walk/{key}.webp"
    data = subprocess.check_output(["git", "show", f"{SOURCE_REVISION}:{relative}"], cwd=ROOT)
    return relative, data, np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))


def render(spec):
    relative, source_bytes, rgb = original(spec["key"])
    mask = np.zeros(rgb.shape[:2], dtype=np.uint8)
    for polygon in spec["polygons"]:
        cv2.fillPoly(mask, [np.asarray(polygon, dtype=np.int32)], 255)
    for line in spec.get("polylines", []):
        cv2.polylines(mask, [np.asarray(line["points"], dtype=np.int32)], False,
                      255, line["width"], cv2.LINE_8)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    sigma = max(4.0, min(30.0, rgb.shape[1] * .018))
    blurred = cv2.GaussianBlur(rgb, (0, 0), sigmaX=sigma, sigmaY=sigma)
    distance = cv2.distanceTransform((mask == 0).astype(np.uint8), cv2.DIST_L2, 3)
    feather = max(1.5, rgb.shape[1] * .002)
    alpha = np.minimum(1., distance / feather)[..., None]
    result = np.rint(rgb * (1. - alpha) + blurred * alpha).astype(np.uint8)
    result[mask != 0] = rgb[mask != 0]
    output = ROOT / relative
    Image.fromarray(result).save(output, "WEBP", lossless=True, method=6)
    decoded = np.asarray(Image.open(output).convert("RGB"))
    assert np.array_equal(decoded, result)
    assert np.array_equal(decoded[mask != 0], rgb[mask != 0])
    Image.fromarray(mask).save(PREVIEW / f"{spec['key']}-foreground-mask.png")
    overlay = rgb.copy()
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, contours, -1, (255, 0, 255), 2)
    Image.fromarray(overlay).save(PREVIEW / f"{spec['key']}-mask-overlay.png")
    Image.fromarray(rgb).save(PREVIEW / f"{spec['key']}-original.png")
    return dict(path=relative, source_revision=SOURCE_REVISION,
                source_sha256=sha(source_bytes), output_sha256=sha(output.read_bytes()),
                size_px=list(rgb.shape[1::-1]), foreground_max_abs_difference=0,
                gaussian_sigma_px=sigma, feather_outside_foreground_px=feather,
                mask=spec, foreground_fraction=float((mask != 0).mean()))


def copy_paper(key, paper_key):
    relative, source_bytes, original_rgb = original(key)
    source = PAPER_ASSETS / f"{paper_key}.png"
    rgb = np.asarray(Image.open(source).convert("RGB"))
    mask = np.asarray(Image.open(PAPER_ASSETS / f"{paper_key}-foreground-mask.png"))
    assert rgb.shape == original_rgb.shape
    assert np.array_equal(rgb[mask != 0], original_rgb[mask != 0])
    output = ROOT / relative
    Image.fromarray(rgb).save(output, "WEBP", lossless=True, method=6)
    Image.fromarray(original_rgb).save(PREVIEW / f"{key}-original.png")
    return dict(path=relative, source_revision=SOURCE_REVISION,
                source_sha256=sha(source_bytes), output_sha256=sha(output.read_bytes()),
                identical_paper_image=str(source), paper_image_sha256=sha(source.read_bytes()),
                size_px=list(rgb.shape[1::-1]), foreground_max_abs_difference=0)


def main():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    records = [render(spec) for spec in SPECS]
    records.extend(copy_paper(key, paper_key) for key, paper_key in [
        ("check_first", "middle_before"), ("check_last", "middle_after")
    ])
    manifest = dict(operation="Selective room background blur", generator=__file__,
                    invariants=["Original frames, crop, dimensions and colors are retained.",
                                "The robot, cue, balls and pool table remain sharp.",
                                "Protected foreground pixels are exactly unchanged.",
                                "No image synthesis, inpainting, warping or recoloring is used."],
                    records=records)
    (ROOT / "assets/background-blur-stills.json").write_text(json.dumps(manifest, indent=2) + "\n")
    sheet = Image.new("RGB", (1280, 5 * 380), "white")
    draw = ImageDraw.Draw(sheet)
    for row, record in enumerate(records):
        key = Path(record["path"]).stem
        for col, (label, path) in enumerate([
            ("Original", PREVIEW / f"{key}-original.png"),
            ("Background blurred", ROOT / record["path"])
        ]):
            im = ImageOps.contain(Image.open(path).convert("RGB"), (620, 340))
            sheet.paste(im, (col * 640 + (640 - im.width) // 2, row * 380 + 30))
            draw.text((col * 640 + 10, row * 380 + 8), f"{key}: {label}", fill="black")
    sheet.save(PREVIEW / "before-after.jpg", quality=96)
    print(json.dumps(dict(images=len(records), manifest="assets/background-blur-stills.json",
                          preview=str(PREVIEW / "before-after.jpg"))))


if __name__ == "__main__":
    main()
