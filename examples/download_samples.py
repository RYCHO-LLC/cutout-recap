"""Download the 12 free Pexels sample photos used for the demo and give each a 'date taken' (one per month),
so the recap has a year to sort. Photos are NOT stored in this repo: Pexels' license allows free use and
editing, but not redistributing the originals. See examples/CREDITS.md.

  python examples/download_samples.py            -> examples/photos/
  cutout-recap make examples/photos -o demo.mp4 --gif demo.gif
"""
import io, os, ssl, urllib.request
import certifi
from PIL import Image

PHOTOS = [  # (Pexels id, month, day, time)
    (6383285, 1, 18, "14:05"), (5086621, 2, 14, "20:12"), (13925383, 3, 9, "10:41"), (9576737, 4, 26, "13:30"),
    (10165858, 5, 17, "19:48"), (788213, 6, 21, "07:15"), (15921584, 7, 4, "16:22"), (14632246, 8, 15, "21:03"),
    (6805151, 9, 12, "18:37"), (9890276, 10, 24, "11:55"), (23230621, 11, 8, "15:10"), (6427001, 12, 24, "17:46"),
]
YEAR = 2025
CTX = ssl.create_default_context(cafile=certifi.where())  # python.org installs on macOS lack system certs
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photos")


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, (pid, month, day, hm) in enumerate(PHOTOS, 1):
        url = f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg?auto=compress&cs=tinysrgb&w=1600"
        req = urllib.request.Request(url, headers={"User-Agent": "cutout-recap-samples"})
        img = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60, context=CTX).read())).convert("RGB")
        exif = Image.Exif()
        exif.get_ifd(0x8769)[36867] = f"{YEAR}:{month:02d}:{day:02d} {hm}:00"  # DateTimeOriginal
        path = os.path.join(OUT, f"{i:02d}-pexels-{pid}.jpg")
        img.save(path, quality=92, exif=exif)
        print("saved", os.path.relpath(path))


if __name__ == "__main__":
    main()
