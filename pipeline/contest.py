"""Loads the vectors and listings used by the other scripts."""
import csv, io, zipfile
from pathlib import Path
import numpy as np


class Data:
    def __init__(self, D):
        D = Path(D); zf = zipfile.ZipFile(D / "sample.zip")
        self.rows = {r["PetID"]: r for r in csv.DictReader(io.StringIO(zf.read("train.csv").decode()))}
        ps = [np.load(D / f"v{i}.npz") for i in range(4)]
        self.kind, self.name, self.emb, self.hist, self.dhash = (np.concatenate([p[k] for p in ps]) for k in ("kind", "name", "emb", "hist", "dhash"))
        self.zip = zf

    def of(self, kind, ids=None, what="emb"):
        """Rows of one kind, in the order of ids."""
        at = {n: i for i, n in zip(np.flatnonzero(self.kind == kind), self.name[self.kind == kind])}
        ids = sorted(at) if ids is None else ids
        return list(ids), getattr(self, what)[[at[i] for i in ids]]

    def col(self, ids, field): return np.array([self.rows[i][field] for i in ids])
