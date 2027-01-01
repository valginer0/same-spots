"""Usage: make_photos.py DATA_DIR IDS.json   Test photos, the page's sample pets, and the Python vectors the browser should reproduce."""
import json, sys, zipfile
from pathlib import Path
import numpy as np, pyarrow.parquet as pq
from PIL import ImageOps
sys.path.insert(0, str(Path(__file__).parent.parent / "pipeline"))
import common as c
D = Path(sys.argv[1]); out = Path(__file__).parent / "photos"; out.mkdir(exist_ok=True); web = out.parent.parent / "web/samples"; web.mkdir(exist_ok=True)
t = pq.read_table(D / "pets.parquet"); pick = np.random.default_rng(7).permutation(len(t))
s = c.session(D / "dino.onnx", 4); ref = {}; raw = lambda n: t["image"][int(pick[n])]["bytes"].as_py()
for n in range(600, 612):
    (out / f"own{n}.jpg").write_bytes(raw(n)); ref[f"own{n}.jpg"] = c.embed(s, c.load(raw(n))).round(5).tolist()
for k, n in enumerate((601, 622, 626), 1):
    img = c.load(raw(n)); img.thumbnail((800, 800)); img.save(web / f"{k}.jpg", quality=82)
listed = c.load(zipfile.ZipFile(D / "sample.zip").read(json.loads(Path(sys.argv[2]).read_text())[3] + "-1.jpg"))
listed.save(out / "listed3.jpg", quality=60); ImageOps.mirror(listed).save(out / "mirrored3.jpg", quality=60)
ImageOps.mirror(listed).resize((5712, 5712 * listed.height // listed.width)).save(out / "big.jpg", quality=80)
(out / "truck.jpg").write_bytes(sorted((D / "cal").rglob("car_side/*.jpg"))[0].read_bytes())
(out / "broken.jpg").write_text("not a photo"); (out / "ref.json").write_text(json.dumps(ref))
