# SpotOn project website (draft)

Static single-page site for *SpotOn: Precise Aiming and Striking with a Mobile Billiards Robot*.

**Not published.** The repository is private, GitHub Pages is off, and the page carries
`<meta name="robots" content="noindex, nofollow">` until publication.

The repository is self-contained: `index.html` and everything it loads (styles, scripts, fonts, 33 images, and
43 videos, 20 MB in total) are in `assets/`. The page requests nothing from other servers, so publishing it only
means serving this folder.

## Preview locally

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Opening `index.html` directly from disk also works.

## Before publishing

- [ ] Paper, arXiv, and code links (the three "soon" buttons in the hero)
- [ ] Citation: the page has no BibTeX section yet; add one when the paper has a venue or an arXiv identifier
- [ ] Remove the `noindex, nofollow` robots meta tag
- [ ] Add `og:url` and `og:image` with absolute URLs of the published site
- [ ] Enable hosting, e.g. GitHub Pages: Settings → Pages → Deploy from a branch → `main`, folder `/`
      (on a free GitHub account, Pages needs the repository to be public)

All of these are marked `TODO(before publishing)` in `index.html`.

## What is on the page

| Section | Content |
|---|---|
| Hero | Title, authors, affiliations, and a 13 s loop of two called shots among fifteen balls |
| Abstract | The paper's abstract; beside it, its Figure 1 and the three headline numbers as a short list |
| Shot gallery | 10 representative shots on the real robot as a row of clips of one height: arrows, swipe, arrow keys, and a category filter; a clip opens in a viewer that plays it together with the robot's head-camera and wrist-camera views |
| Method | The robot and its cue mount; the pipeline figure; one called shot (ball 15 into the middle pocket) stepped through the five skills, with the head camera's detections, the belief map, the shot selection, the base drive, the wrist checks, and the stroke in three synchronized views; and an animated top view of one simulated stroke with and without the learned correction |
| Results | Cue-ball control (left and right English, contact height), a kick shot around a blocking ball, the 35-layout benchmark as a grid (cells link to gallery clips), coarse-to-fine against head-only aiming, and failure cases |

Every number on the page is taken from the paper.

## Files

```
index.html                  the page (static; edit it directly)
assets/css/style.css        styles
assets/js/main.js           gallery and its three-view viewer, the method walkthrough, synchronized clip trios, the stroke figure, navigation
assets/js/stroke-data.js    tip paths of one simulated stroke with and without the correction (drawn by main.js)
assets/fonts/               Page Serif: the fallback for devices without Times New Roman (a subset of Liberation Serif, WOFF2), with its license
assets/img/                 paper figures rendered from the paper's vector PDFs (WebP), posters
assets/img/walk/            stills of the method walkthrough: head-camera look, belief map, two wrist checks, posters
assets/video/hero.mp4       the hero loop
assets/video/gallery/       per gallery shot: the phone clip, and the head-camera and wrist-camera clips of the same seconds (-head, -wrist)
assets/video/walk/          clips of the method walkthrough: shot selection, the base drive and its map, the wrist camera while aiming
assets/video/clips/         clips of the cue-ball-control trios and the two failure cases
```

## About the clips

The gallery and result clips are third-person phone videos of the real robot at real speed, without audio (H.264,
960 px high). Each is cropped to the table and the robot and trimmed to one stroke. People and screens in the
background are blurred. The head-camera (640 x 360) and wrist-camera (640 x 480) clips are the robot's own recordings
of the same seconds, with the display grading of the paper's figures. Two walkthrough clips are sped up (the base
drive 2x, the aiming 6x); the page marks them.
The gallery clips come in three shapes, so that the row has one height: 3:5 (side views filmed upright), 3:2 (side
views filmed in landscape), and 1:1 (top-down views).
Seven top-down clips were filmed under the ceiling light and looked hazy; their contrast is restored with a per-channel
black-point correction, with no other change.

The gallery is a selection, not every filmed pot: the two called shots among fifteen balls, the kick shot, a stop and
a follow shot, and five benchmark pots (one per pocket and camera viewpoint, the hardest layout first, with a
30° and a straight shot so that the three cut angles appear).

To add a shot to the gallery, copy one `<figure class="shot">` in `index.html`, point `data-src`, `data-poster`, and
the link's `href` at the new files, `data-head` and `data-wrist` at the robot's two views, set `--ar` to width /
height, fill in the caption (the `data-title` and `data-detail` attributes are the viewer's text), and update the
counts on the filter buttons. A landscape clip can
carry `--fx` (percent of its width): the part of the picture a narrow screen keeps.

The page is white throughout: no dark sections. Its one accent color is the paper's, `#43AAA9`; small text uses a
darker shade of the same hue (`#1F7776`), and the benchmark grid uses the tints of the paper's benchmark table.
All text is set in Times New Roman, like the paper and the labels of its figures, on one quiet scale of sizes
(`--t-1` to `--t-7` in `style.css`; text at 18 px). Sections carry plain names (Abstract, Shot gallery, Method,
Results).
