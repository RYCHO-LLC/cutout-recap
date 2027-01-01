"""Local web app: upload photos, review them in date order, fix dates, remove/add, render and download."""
import datetime, os, tempfile, threading
from flask import Flask, jsonify, request, send_from_directory, abort
from .project import Project, SPLITS
from .cutout import backend
from .render import FORMATS

HERE = os.path.dirname(os.path.abspath(__file__))


def create_app(project_dir):
    app = Flask(__name__, static_folder=os.path.join(HERE, "static"), static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 ** 3  # 2 GB per upload batch
    proj = Project(project_dir)
    job = {"state": "idle", "stage": "", "done": 0, "total": 0, "error": None, "version": 0, "videos": []}

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/photos")
    def photos():
        return jsonify({"photos": proj.photos(), "backend": backend(), "project": proj.root,
                        "formats": [{"key": k, "label": v[0], "size": f"{v[1]}×{v[2]}"} for k, v in FORMATS.items()],
                        "splits": [{"key": k, "label": v[0]} for k, v in SPLITS.items()]})

    @app.post("/api/photos")
    def upload():
        files = request.files.getlist("files")
        mods = request.form.getlist("lastModified")  # ms since epoch, from the browser's File object
        added, skipped = [], []
        with tempfile.TemporaryDirectory() as tmp:
            for i, f in enumerate(files):
                name = os.path.basename(f.filename or "photo")
                path = os.path.join(tmp, f"upload{i}{os.path.splitext(name)[1]}")
                f.save(path)
                fallback = None
                if i < len(mods) and mods[i].isdigit():
                    fallback = datetime.datetime.fromtimestamp(int(mods[i]) / 1000)
                rec = proj.add(path, name, fallback)
                (added if rec else skipped).append(rec or name)
        return jsonify({"added": added, "skipped": skipped})

    @app.delete("/api/photos/<pid>")
    def delete(pid):
        proj.remove(pid)
        return jsonify(ok=True)

    @app.patch("/api/photos/<pid>")
    def patch(pid):
        try:
            proj.set_date(pid, request.json["date"])
        except (KeyError, TypeError, ValueError):
            abort(400, "date must be ISO format, e.g. 2026-06-12T14:16")
        return jsonify(ok=True)

    @app.get("/thumbs/<pid>")
    def thumb(pid):
        return send_from_directory(os.path.join(proj.root, "thumbs"), pid + ".jpg")

    @app.post("/api/render")
    def start_render():
        if job["state"] == "running":
            return jsonify(error="Already rendering"), 409
        opts = request.json or {}
        beat = min(max(int(opts.get("beat", 7)), 3), 24)
        fmt = opts.get("format", "ig-post")
        if fmt not in FORMATS:
            return jsonify(error=f"Unknown format {fmt}"), 400
        split = opts.get("split", "year")
        if split not in SPLITS:
            return jsonify(error=f"Unknown split {split}"), 400

        def run():
            def progress(stage, done, total):
                job.update(stage=stage, done=done, total=total)
            try:
                outs = proj.render(beat=beat, date_stamp=bool(opts.get("stamp", True)), progress=progress,
                                   fmt=fmt, split=split)
                job.update(state="done", version=job["version"] + 1,
                           videos=[{"period": k, "name": os.path.basename(o)} for k, o in outs])
            except Exception as e:  # report any failure to the page instead of dying silently
                job.update(state="error", error=str(e))

        job.update(state="running", stage="Starting", done=0, total=0, error=None)
        threading.Thread(target=run, daemon=True).start()
        return jsonify(ok=True)

    @app.get("/api/status")
    def status():
        return jsonify(job)

    @app.get("/out/<name>")
    def out(name):
        return send_from_directory(os.path.join(proj.root, "out"), name, as_attachment="download" in request.args)

    return app
