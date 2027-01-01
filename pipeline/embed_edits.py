"""Usage: embed_edits.py DATA_DIR   Vectors for edits the photo check was NOT designed around, on the same 150 listed photos."""
import sys, zipfile
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import common as c
D = Path(sys.argv[1]); S = Z = None


def part(img, k, fx, fy):
    w, h = img.size; a, b = int(w * k), int(h * k); x, y = int((w - a) * fx), int((h - b) * fy)
    return img.crop((x, y, x + a, y + b))
def banner(img):
    img = img.copy(); w, h = img.size; g = ImageDraw.Draw(img); g.rectangle((0, int(h * .72), w, int(h * .9)), fill="#d11")
    g.text((w * .06, h * .75), "PLEASE HELP HIM", fill="white", font=ImageFont.load_default(max(12, int(w * .095)))); return img
def screenshot(img):
    w, h = img.size; H = int(w * 1.9); p = Image.new("RGB", (w, max(H, int(h * 1.35))), "#f4f4f4"); y = int(p.height * .16); p.paste(img, (0, y)); g = ImageDraw.Draw(p)
    g.rectangle((0, 0, w, int(y * .6)), fill="#224")
    for i in range(3): g.rectangle((w * .05, y + h + p.height * (.03 + .035 * i), w * (.9 - .2 * i), y + h + p.height * (.045 + .035 * i)), fill="#999")
    return p
def turn(img, deg): return img.rotate(deg, Image.BICUBIC, fillcolor="white")
EDITS = {"corner crop, 70% kept": lambda i: part(i, .7, 0, 0), "tight crop, 60% kept": lambda i: part(i, .6, .5, .5), "off-centre crop, mirrored": lambda i: ImageOps.mirror(part(i, .75, 1, .3)),
         "turned 8 degrees": lambda i: turn(i, 8), "text banner": banner, "phone screenshot": screenshot}
def zoom(img, k=.8): w, h = img.size; return img.crop((int(w * (1 - k) / 2), int(h * (1 - k) / 2), int(w * (1 + k) / 2), int(h * (1 + k) / 2)))
def init():
    global S, Z; S = c.session(D / "dino.onnx"); Z = zipfile.ZipFile(D / "sample.zip")
def work(pid):
    img = c.load(Z.read(pid + "-1.jpg")); return [[c.embed(S, v) for v in (e, ImageOps.mirror(e), zoom(e))] for e in (f(img) for f in EDITS.values())]


if __name__ == "__main__":
    names = zipfile.ZipFile(D / "sample.zip").namelist(); ids = sorted({Path(n).stem.rsplit("-", 1)[0] for n in names if n.endswith(".jpg")})
    pick = [ids[i] for i in np.random.default_rng(11).permutation(len(ids))[:150]]      # the same 150 as embed_contest.py
    with Pool(4, init) as p: E = np.array(p.map(work, pick, 4), np.float32)
    np.savez(D / "edits.npz", names=np.array(list(EDITS)), ids=np.array(pick), emb=E); print(E.shape)
