"""Usage: embed_contest.py DATA_DIR SAMPLE.zip CALTECH_DIR SHARD OUT.npz   One of 4 shards; run all 4 at once.
Vectors for photos 1 and 2 of 3,000 single-animal listings, for altered copies, and for photos that show no pet."""
import io, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageOps
import common as c

D, cal, shard = Path(sys.argv[1]), Path(sys.argv[3]), int(sys.argv[4])
S = c.session(D / "dino.onnx"); z = zipfile.ZipFile(sys.argv[2])


def zoom(img, k=.8):
    w, h = img.size
    return img.crop((int(w * (1 - k) / 2), int(h * (1 - k) / 2), int(w * (1 + k) / 2), int(h * (1 + k) / 2)))


def copies(img):
    """How a dishonest listing might reuse someone else's photo."""
    b = io.BytesIO(); img.save(b, "JPEG", quality=35); yield "recompressed", c.load(b.getvalue())
    yield "cropped", zoom(img)
    yield "mirrored", ImageOps.mirror(img)
    yield "recoloured", ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(1.5)).enhance(1.25)
    yield "bordered", ImageOps.expand(img, int(min(img.size) * .08), "white")
    yield "cropped and mirrored", ImageOps.mirror(zoom(img))


names = sorted(n for n in z.namelist() if n.endswith(".jpg"))
ids = sorted({Path(n).stem.rsplit("-", 1)[0] for n in names})
order = np.random.default_rng(11).permutation(len(ids))
listed, honest = {ids[i] for i in order[:1000]}, {ids[i] for i in order[1000:2000]}
copied = {ids[i] for i in order[:150]}
out = []                                     # (kind, name, vector, colour histogram, difference hash)


def add(kind, name, img): out.append((kind, name, c.embed(S, img), c.color_hist(img), c.dhash(img)))


for n in names[shard * 2::8] + names[shard * 2 + 1::8]:
    img = c.load(z.read(n)); pid, k = Path(n).stem.rsplit("-", 1); add("photo" + k, pid, img)
    if k != "1": continue
    if pid in listed or pid in honest: add("zoom", pid, zoom(img))
    if pid in honest: add("flip", pid, ImageOps.mirror(img))
    if pid in copied:
        for what, v in copies(img):
            add("copy:" + what, pid, v); add("copyzoom:" + what, pid, zoom(v)); add("copyflip:" + what, pid, ImageOps.mirror(v))
other = sorted(p for p in cal.rglob("*.jpg") if p.parent.name not in ("dalmatian",))
other = [other[i] for i in np.random.default_rng(5).permutation(len(other))[:1600]]
for p in other[shard::4]: add("other", p.parent.name, c.load(p.read_bytes()))
k, n, e, h, d = zip(*out)
np.savez(sys.argv[5], kind=np.array(k), name=np.array(n), emb=np.array(e, np.float32), hist=np.array(h, np.float32), dhash=np.array(d))
print(shard, len(out))
