"""Subject masks. macOS 14+: Apple Vision (on-device, no download). Elsewhere: rembg (open-source model)."""
import io, os, platform
import numpy as np
from PIL import Image

MIN_AREA = 0.01  # masks covering less than 1% of the photo count as "no subject" (scenery)


def _vision_mask(img):
    import Vision, Quartz
    from Foundation import NSData
    buf = io.BytesIO(); img.save(buf, "PNG")
    data = NSData.dataWithBytes_length_(buf.getvalue(), len(buf.getvalue()))
    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, None)
    req = Vision.VNGenerateForegroundInstanceMaskRequest.alloc().init()
    ok, err = handler.performRequests_error_([req], None)
    if not ok or not req.results():
        return None
    obs = req.results()[0]
    pix, err = obs.generateScaledMaskForImageForInstances_fromRequestHandler_error_(obs.allInstances(), handler, None)
    if pix is None:
        return None
    ci = Quartz.CIImage.imageWithCVPixelBuffer_(pix)
    ctx = Quartz.CIContext.contextWithOptions_(None)
    png = ctx.PNGRepresentationOfImage_format_colorSpace_options_(
        ci, Quartz.kCIFormatL8, Quartz.CGColorSpaceCreateDeviceGray(), {})
    return Image.open(io.BytesIO(bytes(png))).convert("L").resize(img.size)


_rembg_session = None


def _rembg_mask(img):
    global _rembg_session
    from rembg import new_session, remove
    if _rembg_session is None:
        _rembg_session = new_session("isnet-general-use")
    soft = remove(img, session=_rembg_session, only_mask=True).convert("L").resize(img.size)
    return soft.point(lambda v: 255 if v > 64 else 0)  # crisp edges, like the sample style


def backend():
    """"vision" on macOS 14+, else "rembg". Override with CUTOUT_RECAP_BACKEND=rembg|vision."""
    forced = os.environ.get("CUTOUT_RECAP_BACKEND")
    if forced in ("vision", "rembg"):
        return forced
    if platform.system() == "Darwin":
        try:
            import Vision  # noqa: F401
            if hasattr(Vision, "VNGenerateForegroundInstanceMaskRequest"):
                return "vision"
        except ImportError:
            pass
    return "rembg"


def subject_mask(img):
    """Return an L-mode mask (white = subject) or None when the photo has no clear subject."""
    mask = _vision_mask(img) if backend() == "vision" else _rembg_mask(img)
    if mask is None or (np.asarray(mask) > 128).mean() < MIN_AREA:
        return None
    return mask
