"""Build a cutout pop-in recap: photo A -> B's subject cut out over A -> photo B -> ... (hard cuts, silent)."""
import datetime, os, subprocess
import numpy as np
from PIL import Image, ImageOps
import imageio_ffmpeg
from .stamp import stamp

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:  # HEIC support is optional
    pass

FPS = 24
W, H = 1512, 2016   # default size: vertical 3:4
# Output sizes for common places to post: key -> (label, width, height)
FORMATS = {
    "ig-post":   ("Instagram post (4:5)", 1080, 1350),
    "ig-reel":   ("Instagram reel / story (9:16)", 1080, 1920),
    "yt-shorts": ("YouTube Shorts (9:16)", 1080, 1920),
    "tiktok":    ("TikTok (9:16)", 1080, 1920),
    "square":    ("Square post (1:1)", 1080, 1080),
    "youtube":   ("YouTube video (16:9)", 1920, 1080),
    "classic":   ("Classic vertical (3:4)", 1512, 2016),
}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}


def load(path):
    """Open a photo upright, in RGB."""
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def taken_at(path, fallback=None):
    """Date the photo was taken (EXIF), else `fallback`, else the file's modified time."""
    try:
        exif = Image.open(path).getexif()
        s = exif.get_ifd(0x8769).get(36867) or exif.get(306)
        if s:
            return datetime.datetime.strptime(str(s).strip()[:19], "%Y:%m:%d %H:%M:%S")
    except (OSError, ValueError):
        pass
    return fallback or datetime.datetime.fromtimestamp(os.path.getmtime(path))


def fit(img, mask, W=W, H=H):
    """Photo shaped like the frame (both tall, both wide, or a square frame): fill it, cropped around the subject.
    Otherwise (e.g. a landscape photo in a vertical video): show the whole photo on black."""
    mask = mask if mask is not None else Image.new("L", img.size)
    if W != H and (img.width > img.height) != (W > H):
        s = min(W / img.width, H / img.height)
        size = (round(img.width * s), round(img.height * s)); pos = ((W - size[0]) // 2, (H - size[1]) // 2)
        frame, fmask = Image.new("RGB", (W, H)), Image.new("L", (W, H))
        frame.paste(img.resize(size, Image.LANCZOS), pos); fmask.paste(mask.resize(size, Image.LANCZOS), pos)
        return frame, fmask
    s = max(W / img.width, H / img.height)
    size = (round(img.width * s), round(img.height * s))
    img, mask = img.resize(size, Image.LANCZOS), mask.resize(size, Image.LANCZOS)
    m = np.asarray(mask) > 128
    cx = np.nonzero(m.any(0))[0].mean() if m.any() else size[0] / 2
    cy = np.nonzero(m.any(1))[0].mean() if m.any() else size[1] / 2
    x = int(min(max(cx - W / 2, 0), size[0] - W)); y = int(min(max(cy - H / 2, 0), size[1] - H))
    box = (x, y, x + W, y + H)
    return img.crop(box), mask.crop(box)


def build_states(shots, beat=7, date_stamp=True):
    """shots: [(frame, mask_or_None, datetime)] already fitted. Returns [(image, n_frames)].
    A photo with no subject (scenery) cuts straight in; the stamp shows the background photo's date."""
    mark = (lambda im, dt: stamp(im, dt)) if date_stamp else (lambda im, dt: im)
    states = []
    for i, (im, _, dt) in enumerate(shots):
        states.append((mark(im, dt), beat * 2 if i == 0 else beat))
        if i + 1 < len(shots) and shots[i + 1][1] is not None:
            nxt, nmask, _ = shots[i + 1]
            states.append((mark(Image.composite(nxt, im, nmask), dt), beat))
    if states:
        states[-1] = (states[-1][0], FPS)  # hold the last photo for 1 second
    return states


def write_mp4(states, out_path, progress=None):
    W, H = states[0][0].size
    """Stream frames into ffmpeg (bundled via imageio-ffmpeg). Silent H.264 MP4."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "18", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k, (im, n) in enumerate(states):
        raw = im.tobytes()
        for _ in range(n):
            proc.stdin.write(raw)
        if progress:
            progress(k + 1, len(states))
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("ffmpeg failed")


def write_gif(mp4_path, gif_path, width=360, fps=12):
    """Small looping GIF preview of an MP4 (for READMEs and sharing)."""
    vf = f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", mp4_path, "-vf", vf,
                    "-loop", "0", gif_path], check=True)
