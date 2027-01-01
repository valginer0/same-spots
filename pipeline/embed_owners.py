"""Usage: embed_owners.py DATA_DIR   Vectors for 2,000 photos taken by pet owners (Oxford-IIIT Pet, CC BY-SA 4.0), to check the cat-or-dog test on them."""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pyarrow.parquet as pq
import common as c
D = Path(sys.argv[1]); S = None
def init():
    global S; S = c.session(D / "dino.onnx")
def work(raw): return c.embed(S, c.load(raw))
if __name__ == "__main__":
    t = pq.read_table(D / "pets.parquet"); pick = np.random.default_rng(7).permutation(len(t))[:2000]
    with Pool(4, init) as p: E = p.map(work, [t["image"][int(i)]["bytes"].as_py() for i in pick], 16)
    np.savez(D / "owners.npz", emb=np.array(E, np.float32), species=np.array(t["label_cat_dog"].to_pylist())[pick]); print(len(E))
