# SpotOn project website (draft)

Static single-page site for *SpotOn: Precise Aiming and Striking with a Mobile Billiards Robot*.

**Not published.** The repository is private, GitHub Pages is off, and the page carries
`<meta name="robots" content="noindex, nofollow">` until publication.

The repository is self-contained: `index.html` and everything it loads (styles, scripts, fonts, 46 images, and
37 videos, 23 MB in total) are in `assets/`. The page requests nothing from other servers, so publishing it only
means serving this folder.

## Preview locally

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Opening `index.html` directly from disk also works.

## Before publishing

- [ ] Paper, arXiv, and code links (the three "soon" buttons in the hero)
- [ ] Author homepages, if wanted (plain names for now)
- [ ] BibTeX: venue, year, arXiv identifier
- [ ] Remove the `noindex, nofollow` robots meta tag
- [ ] Add `og:url` and `og:image` with absolute URLs of the published site
- [ ] Enable hosting, e.g. GitHub Pages: Settings → Pages → Deploy from a branch → `main`, folder `/`
      (on a free GitHub account, Pages needs the repository to be public)

All of these are marked `TODO(before publishing)` in `index.html`.

## What is on the page

| Section | Content |
|---|---|
| Hero | Title, authors, affiliations, and a 13 s loop of two called shots among fifteen balls |
| Abstract | The paper's abstract, its Figure 1, and three headline numbers |
| Shot gallery | 28 pots on the real robot as a row of clips of one height: arrows, swipe, arrow keys, and a category filter; a clip opens in a larger viewer |
| Method | The five skills, the pipeline and hardware figures, wrist checks before and after aiming, and an animated top view of one stroke with and without the learned correction |
| Results | Cue-ball control (left and right English, contact height), the 35-layout benchmark as a grid (cells link to gallery clips), coarse-to-fine against head-only aiming, a kick shot, and failure cases |
| BibTeX | Citation with a copy button |

Every number on the page is taken from the paper.

## Files

```
index.html                  the page (static; edit it directly)
assets/css/style.css        styles
assets/js/main.js           gallery and its viewer, synchronized clip trios, the stroke figure, navigation, BibTeX copy
assets/js/stroke-data.js    tip paths of one simulated stroke with and without the correction (drawn by main.js)
assets/fonts/               Inter and Instrument Serif (Latin subsets, WOFF2) with their SIL Open Font Licenses
assets/img/                 paper figures rendered from the paper's vector PDFs (WebP), two wrist-camera checks, posters
assets/video/hero.mp4       the hero loop
assets/video/gallery/       one clip per gallery shot
assets/video/clips/         clips of the cue-ball-control trios and the two failure cases
```

## About the clips

All clips are third-person phone videos of the real robot at real speed, without audio (H.264, 960 px high). Each is
cropped to the table and the robot and trimmed to one stroke. People and screens in the background are blurred.
The gallery clips come in three shapes, so that the row has one height: 3:5 (side views filmed upright), 3:2 (side
views filmed in landscape), and 1:1 (top-down views).
Seven top-down clips were filmed under the ceiling light and looked hazy; their contrast is restored with a per-channel
black-point correction, with no other change.

To add a shot to the gallery, copy one `<figure class="shot">` in `index.html`, point `data-src`, `data-poster`, and
the link's `href` at the new files, set `--ar` to width / height, fill in the caption (the `data-title` and
`data-detail` attributes are the viewer's text), and update the counts on the filter buttons. A landscape clip can
carry `--fx` (percent of its width): the part of the picture a narrow screen keeps.

The page is white throughout: no dark sections. Its one accent color is the paper's, `#43AAA9`; small text uses a
darker shade of the same hue (`#1F7776`), and the benchmark grid uses the tints of the paper's benchmark table.
