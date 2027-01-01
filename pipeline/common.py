"""Shared photo -> vector code. The browser (web/engine.js) must do the same steps."""
import io
import numpy as np
from PIL import Image, ImageOps

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def load(raw):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")


def prepare(img):
    w, h = img.size
    s = 256 / min(w, h)
    img = img.resize((max(256, round(w * s)), max(256, round(h * s))), Image.BICUBIC)
    w, h = img.size
    x, y = (w - 224) // 2, (h - 224) // 2
    a = np.asarray(img.crop((x, y, x + 224, y + 224)), np.float32) / 255
    return ((a - MEAN) / STD).transpose(2, 0, 1)


def session(path, threads=1):
    import onnxruntime as ort
    o = ort.SessionOptions()
    o.intra_op_num_threads = threads
    return ort.InferenceSession(str(path), o, providers=["CPUExecutionProvider"])


def embed(sess, img):
    v = sess.run(None, {"pixel_values": prepare(img)[None]})[0][0, 0]
    return v / np.linalg.norm(v)


def color_hist(img):
    """Baseline: 4x4x4 colour histogram of the centre of the photo."""
    a = np.asarray(img.resize((64, 64)))[12:52, 12:52].reshape(-1, 3) // 64
    h = np.bincount(a @ np.array([16, 4, 1]), minlength=64).astype(np.float32)
    h = np.sqrt(h)
    return h / np.linalg.norm(h)


def dhash(img):
    a = np.asarray(img.convert("L").resize((9, 8), Image.BILINEAR), np.int16)
    return (a[:, 1:] > a[:, :-1]).ravel()


def bins(px):
    """Coat colour of the chosen pixels: brightness in 5 steps for greys, hue in 6 x brightness in 3 for the rest."""
    mx, mn = px.max(1), px.min(1); d = mx - mn + 1e-6
    r, g, b = px.T
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4))
    grey = d / (mx + 1e-6) < .18
    k = np.where(grey, np.minimum(mx // 51, 4), 5 + np.minimum(h, 5.99).astype(int) * 3 + np.minimum(mx // 86, 2)).astype(int)
    v = np.sqrt(np.bincount(k, minlength=23).astype(np.float32))
    return v / np.linalg.norm(v)
