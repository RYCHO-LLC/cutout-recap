"""A recap project on disk: photos/, thumbs/, masks/ (cached cutouts) and project.json (dates, settings)."""
import datetime, json, os, shutil, threading, uuid
from PIL import Image
from . import render
from .cutout import subject_mask

# How to split photos into videos: key -> (label, period of an ISO date like "2026-05-17T...")
SPLITS = {
    "year":    ("One video per year", lambda d: d[:4]),
    "quarter": ("One video per quarter", lambda d: f"{d[:4]}-Q{(int(d[5:7]) + 2) // 3}"),
    "month":   ("One video per month", lambda d: d[:7]),
}


class Project:
    def __init__(self, root):
        self.root = os.path.abspath(os.path.expanduser(root))
        for d in ("photos", "thumbs", "masks", "out"):
            os.makedirs(os.path.join(self.root, d), exist_ok=True)
        self.meta_path = os.path.join(self.root, "project.json")
        self.lock = threading.Lock()
        self.meta = json.load(open(self.meta_path)) if os.path.exists(self.meta_path) else {"photos": []}

    def _save(self):
        tmp = self.meta_path + ".tmp"
        json.dump(self.meta, open(tmp, "w"), indent=1)
        os.replace(tmp, self.meta_path)  # atomic: never leaves a half-written project.json

    def _path(self, kind, pid, ext):
        return os.path.join(self.root, kind, pid + ext)

    def photos(self):
        """Photos in video order: by date taken."""
        return sorted(self.meta["photos"], key=lambda p: p["date"])

    def add(self, src_path, name, fallback_date=None):
        """Copy a photo in. Returns its record, or None if it isn't a readable image."""
        ext = os.path.splitext(name)[1].lower()
        if ext not in render.IMAGE_EXTS:
            return None
        try:
            img = render.load(src_path)
        except OSError:
            return None
        pid = uuid.uuid4().hex[:12]
        dst = self._path("photos", pid, ext)
        shutil.copyfile(src_path, dst)
        dt = render.taken_at(dst, fallback_date)
        img.thumbnail((480, 480)); img.save(self._path("thumbs", pid, ".jpg"), quality=85)
        rec = {"id": pid, "name": name, "file": os.path.basename(dst), "date": dt.isoformat(timespec="seconds")}
        with self.lock:
            self.meta["photos"].append(rec); self._save()
        return rec

    def remove(self, pid):
        with self.lock:
            self.meta["photos"] = [p for p in self.meta["photos"] if p["id"] != pid]; self._save()
        for kind, ext in (("thumbs", ".jpg"), ("masks", ".png"), ("masks", ".none")):
            p = self._path(kind, pid, ext)
            if os.path.exists(p):
                os.remove(p)
        for f in os.listdir(os.path.join(self.root, "photos")):
            if f.startswith(pid):
                os.remove(os.path.join(self.root, "photos", f))

    def set_date(self, pid, iso):
        dt = datetime.datetime.fromisoformat(iso)
        with self.lock:
            for p in self.meta["photos"]:
                if p["id"] == pid:
                    p["date"] = dt.isoformat(timespec="seconds")
            self._save()

    def mask(self, rec, img=None):
        """Cached subject mask (or None for scenery)."""
        png, none = self._path("masks", rec["id"], ".png"), self._path("masks", rec["id"], ".none")
        if os.path.exists(png):
            return Image.open(png).convert("L")
        if os.path.exists(none):
            return None
        img = img or render.load(os.path.join(self.root, "photos", rec["file"]))
        m = subject_mask(img)
        if m is None:
            open(none, "w").close()
        else:
            m.save(png)
        return m

    def render(self, beat=7, date_stamp=True, progress=None, gif=False, fmt="ig-post", split="year"):
        """Make one video per period (see SPLITS) in a format from render.FORMATS. progress(stage, done, total).
        Returns [(period, mp4 path)], oldest first."""
        _, fw, fh = render.FORMATS[fmt]
        period = SPLITS[split][1]
        recs = self.photos()
        if not recs:
            raise ValueError("No photos yet")
        groups = {}  # period -> shots, in date order
        for i, r in enumerate(recs):
            img = render.load(os.path.join(self.root, "photos", r["file"]))
            m = self.mask(r, img)
            frame, fmask = render.fit(img, m, fw, fh)
            groups.setdefault(period(r["date"]), []).append(
                (frame, fmask if m is not None else None, datetime.datetime.fromisoformat(r["date"])))
            if progress:
                progress("Cutting out subjects", i + 1, len(recs))
        outs = []
        for k, (key, shots) in enumerate(groups.items()):
            stage = "Rendering video" + (f" {k + 1} of {len(groups)}" if len(groups) > 1 else "")
            out = os.path.join(self.root, "out", f"recap-{fmt}-{key}.mp4")
            render.write_mp4(render.build_states(shots, beat=beat, date_stamp=date_stamp), out,
                             progress=lambda d, t, s=stage: progress and progress(s, d, t))
            if gif:
                render.write_gif(out, out[:-4] + ".gif")
            outs.append((key, out))
        return outs
