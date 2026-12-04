# SpotOn project website

Static single-page site for *SpotOn: Precise Aiming and Striking with a Mobile Billiards Robot — Robotics Is a Contact Game*.

**Camera-ready release files.** The page carries `<meta name="robots" content="noindex, nofollow">` until website publication.
Website hosting remains pending; pushing this repository to GitHub does not enable hosting.

The website assets are local: styles, scripts, fonts, images, videos, and paper downloads are in `assets/`.
The page loads no resources from other servers. The Paper button opens the bundled camera-ready PDF,
which combines the main paper and appendix in `assets/paper/SpotOn.pdf`.

## Preview locally

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Opening `index.html` directly from disk also works.

## Before publishing

- [ ] Check that the PDF, visible title, HTML title and citation metadata, and both BibTeX copies use the same final title and author order.
- [ ] Check the exact acknowledgment and grant number against the final paper.
- [ ] Set `og:url` and `og:image` using the confirmed public site URL.
- [ ] At publication, remove the `noindex, nofollow` robots meta tag and enable the chosen hosting.
- [ ] Open the public page and verify the Paper and Download BibTeX links after deployment.

The arXiv and Code buttons remain disabled until verified public links are available. They do not block a paper-only release.
The citation is an `@misc` entry for 2026 with no unverified venue, arXiv identifier, or URL. Update both the inline citation
and `assets/paper/SpotOn.bib` when publication metadata becomes available.

## What is on the page

| Section | Content |
|---|---|
| Hero | Title, authors, affiliations, and a 13 s loop of two called shots among fifteen balls |
| Abstract | The paper's abstract; beside it, its Figure 1 and the three headline numbers as a short list |
| Shot gallery | 13 representative shots on the real robot in three groups (normal shots, cue-ball control, kick shot). One shot plays at a time in three synchronized views: the third-person clip, and beside it the head camera and the wrist camera at one size. Under the stage: the caption between the two arrows, and the shots as one row of thumbnails, every group under its name (the row slides sideways on narrow screens). The shots follow one another by themselves until one is picked |
| Method | The robot and its cue mount; the pipeline figure joined with one called shot (ball 15 into the middle pocket) followed through the five skills: the figure outlines the skill at work and moves (the agent's call travels to the skill, its result returns along the feedback bus), while under it the step shows the head camera's detections, the belief map, the shot selection, the base drive, the wrist checks, or the stroke in three synchronized views; clicking a skill in the figure opens its step; and an animated top view of one simulated stroke with and without the learned correction |
| Results | Cue-ball control (left and right English, contact height) in large synchronized clips, a kick shot around a blocking ball in three views, the 35-layout benchmark as a grid (cells open the shot in the gallery), coarse-to-fine against head-only aiming, and failure cases |
| Citation | The six-author BibTeX entry and a downloadable `.bib` file |
| Acknowledgments | FHL Vive Center for Enhanced Reality and DARPA TIAMAT support |

Every number on the page is taken from the paper.

## Files

```
index.html                  the page (static; edit it directly)
assets/css/style.css        styles
assets/js/main.js           the gallery stage, the method walkthrough, synchronized clip groups, the stroke figure, the contents menu
assets/js/stroke-data.js    tip paths of one simulated stroke with and without the correction (drawn by main.js)
assets/fonts/               Page Serif: the fallback for devices without Times New Roman (a subset of Liberation Serif, WOFF2), with its license
assets/paper/SpotOn.pdf      camera-ready main paper and appendix, bundled as one PDF
assets/paper/SpotOn.bib      downloadable citation, matching the inline BibTeX
assets/img/                 paper figures rendered from the paper's vector PDFs (WebP), posters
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

## About the clips

The gallery and result clips are third-person phone videos of the real robot at real speed, without audio (H.264,
960 px high). Each is cropped to the table and the robot and trimmed to one stroke. People and screens in the
background are blurred. The head-camera (640 x 360) and wrist-camera (640 x 480) clips are the robot's own recordings
of the same seconds, with the display grading of the paper's figures. Two walkthrough clips are sped up (the base
drive 2x, the aiming 6x); the page marks them.
The gallery clips come in three shapes: 3:5 (side views filmed upright), 3:2 (side views filmed in landscape), and 1:1
(top-down views). The stage has one height for all of them; a 3:2 shot spans the column, the narrower shapes sit in
its middle. The wrist-camera clip (4:3) is shown cropped to 16:9, the size of the head-camera clip.
Seven top-down clips were filmed under the ceiling light and looked hazy; their contrast is restored with a per-channel
black-point correction, with no other change.

The gallery is a selection, not every filmed pot: the two called shots among fifteen balls, the kick shot, a stop and
a follow shot, five benchmark pots (one per pocket and camera viewpoint, the hardest layout first, with a
30° and a straight shot so that the three cut angles appear), and three cut shots filmed outside the benchmark
(`cut-corner-close`, `cut-corner-wide`, `cut-middle`: a close-up at the corner pocket, a wide view of robot and
table, and a view across the table). For these three, the cut angle, the cue travel, and the object ball's distance
from the pocket are computed from the robot's own ball map of that shot, not from a set layout. Two of them
(`cut-corner-wide`, `cut-middle`) come from an edited export with a more saturated rendering than the phone originals
of the other clips; their colors are matched to the others.

To add a shot to the gallery, copy one `<li>` with its `<button class="thumb">` into the group it belongs to (a
`<div class="pick-group">` in `index.html`) and raise that group's `--n` by one; point `data-src` and `data-poster`
(and the thumbnail's `src`) at the new files, `data-head` and `data-wrist` at the robot's two views, set `--ar` to the
phone clip's width / height, and fill in `data-title`, `data-detail`, and the short label. A landscape clip can carry
`--fx` (percent of its width): the part of the picture its square thumbnail shows.

Layout: one content column (1056 px) in the middle of the page, with the contents menu in its left margin. Every block
either spans the column or is centred in it. Split blocks use a 12-column grid with a 24 px gutter (7 + 5, 6 + 6,
8 + 4, and rows of three or two equal tiles), so their inner edges fall on the same lines down the page; pictures and
clips that sit side by side always have the same size. The variables are at the top of `style.css`.

On wide screens a contents menu stays on the left and marks the section being read; narrower screens get a top bar
instead. The page is white throughout: no dark sections. Its one accent color is the paper's, `#43AAA9`; small text uses a
darker shade of the same hue (`#1F7776`), and the benchmark grid uses the tints of the paper's benchmark table.
All text is set in Times New Roman, like the paper and the labels of its figures, on one quiet scale of sizes
(`--t-1` to `--t-7` in `style.css`; text at 18 px). Sections carry plain names (Abstract, Shot gallery, Method,
Results).
