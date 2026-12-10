# SpotOn project website

Static single-page site for *SpotOn: From Visual Perception to Precise Physical Contact with a Mobile Billiards Robot — Robotics Is a Contact Game*.

**Project page:** https://ziwang1105.github.io/spoton-website/

GitHub Pages publishes the root of the `main` branch. The `.nojekyll` file keeps
the site as plain static files. Pushes to `main` deploy updates automatically.
The page allows search indexing and uses the public URL in its canonical and
social-sharing metadata.

The website assets are local: styles, scripts, fonts, images, videos, and paper downloads are in `assets/`.
The page loads no resources from other servers. The bundled camera-ready PDF combines the main paper and
appendix in `assets/paper/SpotOn.pdf`. The hero includes an arXiv button linking to
https://arxiv.org/abs/2612.09420, with no Cite button. The Citation section provides BibTeX and a link to the PDF.

## Preview locally

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Opening `index.html` directly from disk also works.

## Release maintenance

- [x] Verify the arXiv identifier, title, author order, year, category, and DOI against the public entry.
- [x] Enable the arXiv link and restore the Citation section with copy and download actions.

The Code button remains disabled until a verified public link is available. The Acknowledgments section remains omitted.
The citation metadata and `assets/paper/SpotOn.bib` use the exact arXiv title, which omits the website subtitle
“Robotics Is a Contact Game.” Keep the displayed BibTeX and the downloadable file identical when updating either.

## What is on the page

| Section | Content |
|---|---|
| Hero | Title, authors, affiliations, and actions beside a 20 s loop: two called shots among fifteen balls followed by a kick shot; navigation and aiming are sped up as marked, while strikes play in real time; three headline results share a full-width row below |
| Abstract | The paper's abstract beside its Figure 1 |
| Shot gallery | 13 representative shots on the real robot in three groups (normal shots, cue-ball control, kick shot). One shot plays at a time in three synchronized views: the third-person clip, and beside it the head camera and the wrist camera at one size. Under the stage: the caption between the two arrows, and the shots as one row of thumbnails, every group under its name (the row slides sideways on narrow screens). The shots follow one another by themselves until one is picked. |
| Method | The robot and its cue mount; the pipeline figure joined with one called shot (ball 15 into the middle pocket) followed through the five skills: the figure outlines the skill at work and moves (the agent's call travels to the skill, its result returns along the feedback bus), while under it the step shows the head camera's detections, the belief map, the shot selection, the base drive, the wrist checks, or the stroke in three synchronized views; clicking a skill in the figure opens its step; and an animated top view of one simulated stroke with and without the learned correction |
| Results | Cue-ball control (left and right English, contact height) in large synchronized clips, a kick shot around a blocking ball in three views, the 35-layout benchmark as a grid (cells open the shot in the gallery), and coarse-to-fine against head-only aiming |
| Citation | Verified arXiv citation with BibTeX copy and download actions, plus a link to the arXiv PDF |

Experimental results match the paper. The interactive walkthrough additionally
shows measurements from the recorded middle-pocket shot.

## Files

```
index.html                  the page (static; edit it directly)
assets/css/style.css        styles
assets/js/main.js           the gallery stage, the method walkthrough, synchronized clip groups, the stroke figure, the contents menu
assets/js/stroke-data.js    tip paths of one simulated stroke with and without the correction (drawn by main.js)
assets/fonts/               Page Serif: the fallback for devices without Times New Roman (a subset of Liberation Serif, WOFF2), with its license
assets/paper/SpotOn.pdf      camera-ready main paper and appendix, bundled as one PDF
assets/paper/SpotOn.bib      verified citation for arXiv:2612.09420, matching the displayed BibTeX
assets/img/                 paper figures rendered from the paper's vector PDFs (WebP), posters
assets/figure-sources.json  source-PDF hashes and dimensions of the current paper figures
assets/aiming-sources.json  original video frame range and initial-descent/final-alignment still provenance
assets/img/walk/            stills of the method walkthrough: head-camera look, belief map, two wrist checks, posters
assets/video/hero.mp4       the hero loop
assets/video/gallery/       per gallery shot: the phone clip, and the head-camera and wrist-camera clips of the same seconds (-head, -wrist)
assets/video/walk/          clips of the method walkthrough: shot selection, the base drive and its map, the wrist camera while aiming
assets/video/clips/         clips of the cue-ball-control trios and the two failure cases
```

## The pipeline figure and the walkthrough

The figure is the paper's (`assets/img/fig_pipeline.webp`). Two layers lie over it, both in the figure's own
coordinates (495 x 294 pt):

- five transparent buttons, one over each skill column: they are the tabs of the walkthrough under the figure. The
  column of the open step is outlined and tinted; while the steps follow one another, a line along its bottom fills
  with the time of the step.
- `<svg class="flow">`: it draws the dashed feedback bus again with moving dashes, and holds the dots (the agent's call
  to a skill, the result returning to the agent, the hop to the next skill). The dots wait; `main.js` starts them when
  a step opens or ends. The layer rests while off screen and is hidden under `prefers-reduced-motion`.

If the figure is replaced, both layers have to be made again from the new figure's coordinates.

Refresh the paper figures with Python, PyMuPDF, and Pillow:

```bash
python scripts/sync_paper_figures.py --paper-dir ../cvpr2027-overleaf
```

The script renders the current PDF masters to lossless WebP and updates their
HTML dimensions and content-hash URLs. It refuses an unexpected pipeline canvas
size because that would require updating the five interactive hitboxes and flow
overlays. The website title, abstract, and captions must also be reviewed when the
paper changes. Do not regenerate this page using the archived supplementary-video
website builder, whose title and content predate the current website.

## About the clips

The gallery and result clips are third-person phone videos of the real robot at real speed, without audio (H.264,
960 px high). Each is cropped to the table and the robot and trimmed to one stroke. People and screens in the
background are blurred. The head-camera (640 x 360) and wrist-camera (640 x 480) clips are the robot's own recordings
of the same seconds, with the display grading of the paper's figures. The base-drive walkthrough plays at 2x,
as marked. The aiming video shows the final local alignment corrections at real speed. Its before/after stills
compare the earlier first cue descent, before wrist-driven corrections, with the final pre-strike alignment.
These stills use the same crops as the paper's real-workflow figure.
The gallery clips come in three shapes: 3:5 (side views filmed upright), 3:2 (side views filmed in landscape), and 1:1
(top-down views). The desktop stage keeps a consistent full-width frame, with each clip contained at its original aspect ratio.
On phones, the primary view follows the selected clip’s aspect ratio, capped at 65% of the viewport height.
Head- and wrist-camera views retain their original proportions inside equal panels.
Phone clips are rendered from the original recordings. iPhone HLG/Dolby Vision footage is tone-mapped to SDR
using the embedded metadata, perceptual gamut mapping and BT.709 primaries. Existing SDR footage retains its
original color rendering. Posters are extracted from the final encoded clips so their colors match playback.
The old untone-mapped HLG rendering, artificial HLG look on SDR clips and associated haze LUT are no longer used.
Head-camera clips use fixed per-clip white balance estimated from neutral AprilTag paper samples in the original
recordings, while retaining the existing blue-cloth display mapping. Wrist-camera grading and generated belief maps
remain unchanged. Original footage and measured results are unchanged.

The gallery is a selection, not every filmed pot: the two called shots among fifteen balls, the kick shot, a stop and
a follow shot, five benchmark pots (one per pocket and camera viewpoint, the hardest layout first, with a
30° and a straight shot so that the three cut angles appear), and three cut shots filmed outside the benchmark
(`cut-corner-close`, `cut-corner-wide`, `cut-middle`: a close-up at the corner pocket, a wide view of robot and
table, and a view across the table). For these three, the cut angle, the cue travel, and the object ball's distance
from the pocket are computed from the robot's own ball map of that shot, not from a set layout. Two of them
(`cut-corner-wide`, `cut-middle`) come from an SDR edited export and therefore do not receive HDR tone mapping.

The hero uses one continuous privacy region over the background operator and monitor. The same region is
used for the corresponding gallery shots and navigation view. Other clips retain their existing person/monitor
masks. The close corner view uses tight segmentation without outward mask expansion, preserving the robot.

To add a shot to the gallery, copy one `<li>` with its `<button class="thumb">` into the group it belongs to (a
`<div class="pick-group">` in `index.html`) and raise that group's `--n` by one; point `data-src` and `data-poster`
(and the thumbnail's `src`) at the new files, `data-head` and `data-wrist` at the robot's two views, set `--ar` to the
phone clip's width / height, and fill in `data-title`, `data-detail`, and the short label. A landscape clip can carry
`--fx` (percent of its width): the part of the picture its square thumbnail shows.

Layout: navigation, the hero, and every section share a centered 1120 px content frame. The hero places title,
authors, affiliations, and actions beside the existing 16:9 video. It stacks below 960 px. The three headline results
form one aligned row below it. Split sections use a 12-column grid with a 24 px gutter. Media rows keep the same
outer edges rather than changing width with viewport height. Videos retain their aspect ratios without additional
cropping. The stroke chart aligns with the eight-column text block on desktop and fills the column below 900 px.

A top navigation bar remains available at every screen size and highlights the section being read. The page is
white throughout. Its accent color is the paper's, `#43AAA9`; small text uses `#1F7776`, and the benchmark grid uses
the tints of the paper's benchmark table. Text stays in Times New Roman, with a local fallback, matching the paper
and its figure labels. Layout variables and responsive rules are in `assets/css/style.css`.
