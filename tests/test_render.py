"""Self-check for the sequencing logic. Run: python tests/test_render.py"""
import datetime, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image
from cutout_recap import render
from cutout_recap.project import SPLITS


def test():
    W, H, FPS = render.W, render.H, render.FPS
    # landscape: full width, letterboxed; portrait: fills frame
    f, m = render.fit(Image.new("RGB", (2000, 1000), "red"), None)
    assert f.size == (W, H) and f.getpixel((W // 2, 5)) == (0, 0, 0) and f.getpixel((W // 2, H // 2)) == (255, 0, 0)
    f, m = render.fit(Image.new("RGB", (1500, 2000), "blue"), Image.new("L", (1500, 2000), 255))
    assert f.size == (W, H) and f.getpixel((5, 5)) == (0, 0, 255)

    # wide video: portrait photo shown whole with side bars; landscape photo fills it
    f, _ = render.fit(Image.new("RGB", (1000, 2000), "red"), None, 1920, 1080)
    assert f.size == (1920, 1080) and f.getpixel((5, 540)) == (0, 0, 0) and f.getpixel((960, 540)) == (255, 0, 0)
    f, _ = render.fit(Image.new("RGB", (4000, 3000), "red"), None, 1920, 1080)
    assert f.getpixel((5, 5)) == (255, 0, 0)
    for _, w, h in render.FORMATS.values():
        assert w % 2 == 0 and h % 2 == 0  # H.264 needs even sizes

    d = datetime.datetime(2025, 1, 1, 12, 0)
    frame = Image.new("RGB", (W, H)); mask = Image.new("L", (W, H), 255)
    shots = [(frame, mask, d), (frame, mask, d), (frame, None, d), (frame, mask, d)]  # #3 is scenery
    states = render.build_states(shots, beat=7, date_stamp=False)
    # A(14) -> B cutout -> B -> C (no cutout: scenery) -> D cutout -> D(held 1s)
    assert [n for _, n in states] == [14, 7, 7, 7, 7, FPS], [n for _, n in states]

    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "a.jpg"); exif = Image.Exif()
        exif.get_ifd(0x8769)[36867] = "2025:07:04 16:22:00"
        Image.new("RGB", (10, 10)).save(p, exif=exif)
        assert render.taken_at(p) == datetime.datetime(2025, 7, 4, 16, 22)
        q = os.path.join(tmp, "b.jpg"); Image.new("RGB", (10, 10)).save(q)
        assert render.taken_at(q, fallback=d) == d
    # splitting into videos by period
    period = lambda split, d: SPLITS[split][1](d)
    assert [period("quarter", f"2026-{m:02d}-15T12:00:00") for m in (1, 3, 4, 6, 7, 9, 10, 12)] == \
        ["2026-Q1"] * 2 + ["2026-Q2"] * 2 + ["2026-Q3"] * 2 + ["2026-Q4"] * 2
    assert period("month", "2026-09-04T19:15:52") == "2026-09" and period("year", "2026-09-04T19:15:52") == "2026"
    print("ok")


if __name__ == "__main__":
    test()
