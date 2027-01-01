"""cutout-recap: make a cutout pop-in photo recap video.

  cutout-recap                          open the web app (project in ~/CutoutRecap)
  cutout-recap --project ~/Recap2027    open the web app on another project folder
  cutout-recap make PHOTOS_DIR -o recap.mp4 [--split year|quarter|month] [--format ig-post] [--gif recap.gif] [--no-stamp] [--beat 7]
  cutout-recap formats                  list output formats
"""
import argparse, os, sys, tempfile, webbrowser


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cutout-recap", description="Cutout pop-in photo recap video maker")
    sub = ap.add_subparsers(dest="cmd")
    ap.add_argument("--project", default="~/CutoutRecap", help="project folder for the web app")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    mk = sub.add_parser("make", help="make a video from a folder of photos, no web app")
    mk.add_argument("photos_dir")
    mk.add_argument("-o", "--out", default="recap.mp4")
    mk.add_argument("--gif", help="also write a GIF preview here")
    mk.add_argument("--no-stamp", action="store_true", help="leave out the date stamp")
    mk.add_argument("--format", default="ig-post", help="output format (see: cutout-recap formats)")
    mk.add_argument("--split", default="year", choices=["year", "quarter", "month"],
                    help="one video per year (default), quarter or month; with several, the period is added to each file name")
    mk.add_argument("--beat", type=int, default=7, help="frames per step at 24 fps (default 7, about 0.3 s)")
    sub.add_parser("formats", help="list output formats")
    a = ap.parse_args(argv)

    if a.cmd == "formats":
        from .render import FORMATS
        for k, (label, w, h) in FORMATS.items():
            print(f"{k:10s} {w}x{h:<5d} {label}")
        return

    if a.cmd == "make":
        import shutil
        from .project import Project
        from . import render
        from .render import FORMATS
        if a.format not in FORMATS:
            sys.exit(f"unknown format {a.format!r}; choose from: {', '.join(FORMATS)}")
        wrote = []
        with tempfile.TemporaryDirectory() as tmp:
            proj = Project(tmp)
            for f in sorted(os.listdir(a.photos_dir)):
                p = os.path.join(a.photos_dir, f)
                if os.path.isfile(p) and not proj.add(p, f) and not f.startswith("."):
                    print("skipped (not a photo):", f, file=sys.stderr)
            print(f"{len(proj.photos())} photos, oldest first, {FORMATS[a.format][0]}")
            outs = proj.render(beat=a.beat, date_stamp=not a.no_stamp, fmt=a.format, split=a.split,
                               progress=lambda s, d, t: print(f"\r{s}: {d}/{t}   ", end="", flush=True))
            print()
            def named(path, period):  # recap.mp4 -> recap-2026-Q1.mp4 when there are several videos
                stem, ext = os.path.splitext(path)
                return path if len(outs) == 1 else f"{stem}-{period}{ext}"
            for period, out in outs:
                shutil.copyfile(out, named(a.out, period)); wrote.append(named(a.out, period))
                if a.gif:
                    render.write_gif(named(a.out, period), named(a.gif, period)); wrote.append(named(a.gif, period))
        print("wrote", *wrote)
        return

    from .app import create_app
    url = f"http://127.0.0.1:{a.port}"
    print(f"cutout-recap running at {url}  (project: {os.path.expanduser(a.project)})  Ctrl+C to stop")
    if not a.no_browser:
        webbrowser.open(url)
    create_app(a.project).run(host="127.0.0.1", port=a.port)  # local only, never exposed to the network


if __name__ == "__main__":
    main()
