# cutout-recap

Turn a year of photos into a short **cutout pop-in recap video**, on your own computer.

<p align="center"><img src="docs/demo.gif" width="300" alt="Demo: twelve sample photos, one per month, each person popping in as a cutout before their photo appears"></p>

Each photo's subject (people, pets, food) is cut out and pops in on top of the previous photo, then its own
background snaps in behind it. Photos play in the order they were taken, with a small orange date stamp in the
corner. The result is a silent MP4 sized for where you'll post it: add music in your favorite editor or app.

*Demo made from free [Pexels](https://www.pexels.com) photos; see [credits](examples/CREDITS.md).*

## What it does

- **Sorts by date taken.** Reads each photo's date from its metadata (EXIF), so a whole year lines up on its own.
- **Cuts out the subject automatically.** Photos with no clear subject (a sunset, a skyline) appear whole.
- **Lets you review before rendering.** See every photo in order, remove any, add more later, or fix a date to
  move a photo. Projects are saved, so you can come back and add to them all year.
- **Handles any photo shape.** Portrait photos fill the frame; landscape photos show in full with black bars.
- **Stays private.** Everything runs locally. Your photos are never uploaded anywhere.

- **One video, or one per quarter or month.** Pick **Videos** before rendering: one per year (default), one per
  quarter (Jan–Mar, Apr–Jun, …) or one per month. Shorter videos help with posts that have a length limit: at the
  default speed, a quarter of about 60–75 photos comes to roughly 35–45 seconds.

- **Sizes for where you post.** Pick the format before rendering:

| Format | Size | Shape |
|---|---|---|
| Instagram post (default) | 1080×1350 | 4:5 |
| Instagram reel / story | 1080×1920 | 9:16 |
| YouTube Shorts | 1080×1920 | 9:16 |
| TikTok | 1080×1920 | 9:16 |
| Square post | 1080×1080 | 1:1 |
| YouTube video | 1920×1080 | 16:9 |
| Classic vertical | 1512×2016 | 3:4 |

Photos shaped like the video fill the frame, cropped around the subject. Photos the other way round (a landscape
photo in a vertical video, or the reverse) are shown whole with black bars. Output is a 24 fps H.264 MP4 with no
audio, and each step lasts about 0.3 s.

<p align="center"><img src="docs/app.jpg" width="720" alt="The review screen: photos in date order with month labels, editable dates and remove buttons"></p>

## Install

You need **Python 3.9 or newer**. Video encoding uses a bundled copy of FFmpeg, so nothing else to install.

```bash
git clone https://github.com/RYCHO-LLC/cutout-recap.git
cd cutout-recap
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install .
```

| Computer | How subjects are cut out |
|---|---|
| Mac with macOS 14 (Sonoma) or later | Apple's built-in on-device subject detection. Fast, nothing extra to download. |
| Windows, Linux, older Macs | [rembg](https://github.com/danielgatis/rembg), an open-source model. Downloads a model of about 180 MB the first time. On an older Mac, install with `pip install ".[rembg]"`. |

## Use it

### The app

```bash
cutout-recap
```

Your browser opens the app (at `http://127.0.0.1:8765`, reachable only from your computer).

1. Drag in your photos, or press **Add photos**. JPG, PNG and HEIC all work.
2. Review them in date order. Press **×** to leave one out, or change a date to move a photo.
3. Choose **Videos** (per year, quarter or month) and a **Format**, press **Make video**, watch each one, and
   download it.

Photos and settings are kept in `~/CutoutRecap`. For a new year, start a fresh project folder:

```bash
cutout-recap --project ~/Recaps/2027
```

### Command line

```bash
cutout-recap make ~/Pictures/2026 -o recap-2026.mp4 --format ig-reel --gif recap-2026.gif
```

Split a year into quarters or months with `--split`; the period is added to each file name:

```bash
cutout-recap make ~/Pictures/2026 -o recap.mp4 --split quarter   # recap-2026-Q1.mp4 … recap-2026-Q4.mp4
cutout-recap make ~/Pictures/2026 -o recap.mp4 --split month     # recap-2026-01.mp4 … recap-2026-12.mp4
```

Options: `--split` is `year` (default), `quarter` or `month`, `--format` picks the size (`cutout-recap formats` lists them; default `ig-post`), `--no-stamp` leaves out the date stamp, and `--beat 10` slows it down (frames per step at 24 fps; default 7).

### Try the demo photos

```bash
python examples/download_samples.py
cutout-recap make examples/photos -o demo.mp4 --gif demo.gif
```

## Tips

- **Export originals.** Photos sent through messaging apps or screenshots often lose their date. From Apple Photos,
  use *File → Export → Export Unmodified Original*. The app falls back to the file's modified date, and you can
  correct any date on the review screen.
- **Cutouts use the whole subject.** If a photo has several people, all of them pop in together.

## About the style, and legal notes

**This is an independent open-source project.** It is not affiliated with, endorsed by, sponsored by, or derived
from any app, company, or creator. The "cutout pop-in" recap is a general editing technique: cutting a subject
out of one photo and layering it over another, with hard cuts and a date stamp like an old digital camera. No
one owns a technique, and this project doesn't copy anyone's software, templates, artwork, fonts, or branding.
All code here was written for this project; the date stamp is drawn from simple shapes, not a copied font.

- **Trademarks.** Apple and macOS are trademarks of Apple Inc. Pexels is a trademark of its owner. Other names
  are used only to describe compatibility or give credit, and don't imply any endorsement.
- **Your photos, your responsibility.** Only use photos you have the right to use. Before posting a video
  publicly, make sure the people in it are comfortable being shared.
- **Sample photos.** The demo uses free photos under the [Pexels License](https://www.pexels.com/license/),
  which allows free use and editing. The originals are not redistributed here; see
  [examples/CREDITS.md](examples/CREDITS.md).
- **Third-party software.** cutout-recap installs and uses open-source packages under their own licenses,
  including Flask, Pillow, pillow-heif, NumPy, imageio-ffmpeg (which downloads an FFmpeg binary), PyObjC on Macs,
  and rembg with its model on other systems. None of them are bundled in this repository.
- **No warranty.** Provided "as is" under the [MIT License](LICENSE).

## How it works

1. Each photo is turned upright and its date taken is read from EXIF.
2. A subject mask is made: Apple Vision's foreground instance mask on macOS 14+, or rembg elsewhere.
   Masks covering under 1% of the photo count as "no subject".
3. Each photo is fitted to the chosen format. Photos are sorted by date and grouped by year, quarter or month,
   one video per group. For each one, the video shows the photo, then the next photo's subject
   pasted over it, then the next photo. The date stamp always matches the background photo.
4. Frames are streamed into FFmpeg and encoded as H.264.

Run the self-check with `python tests/test_render.py`.

## License

[MIT](LICENSE) © 2027 RYCHO-LLC
