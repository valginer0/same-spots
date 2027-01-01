"""Usage: evaluate_contest.py DATA_DIR OUT_DIR   Every number about matching, spreading the money and photo checks."""
import json, sys
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from contest import Data

D, out = Path(sys.argv[1]), Path(sys.argv[2]); d = Data(D); R = {}
ids, E1 = d.of("photo1"); _, E2 = d.of("photo2", ids); _, H1 = d.of("photo1", ids, "hist"); _, H2 = d.of("photo2", ids, "hist")
n = len(ids); kind, breed, color, who = (d.col(ids, f) for f in ("Type", "Breed1", "Color1", "RescuerID"))
cols = [{d.rows[p][f] for f in ("Color1", "Color2", "Color3")} - {"0"} for p in ids]
C = np.array([[len(a & b) / len(a | b) for b in cols] for a in cols])
pure = ~np.isin(breed, ["307", "266", "265", "264"])     # not mixed breed or domestic short/medium/long hair
other = who[:, None] != who[None]                        # a look-alike must come from someone else's listing
half = lambda ok: round(float(1.96 * np.sqrt(ok.mean() * (1 - ok.mean()) / len(ok))), 3)

# 1. Likeness on the contest's animals
R["animals"], R["dogs"], R["mixed_or_domestic"] = n, int((kind == "1").sum()), round(float((~pure).mean()), 3)
ok = kind[:, None] == kind[None]                         # colour alone, but told the species, as our page is
sims = {"random": np.random.default_rng(0).random((n, n)), "colour_histogram": H1 @ H1.T, "colour_histogram_within_species": np.where(ok, H1 @ H1.T, -9), "dinov2_small": E1 @ E1.T}; R["look_alikes"] = {}
for k, s in sims.items():
    j = np.where(other, s, -9).argmax(1); i = np.arange(n)
    R["look_alikes"][k] = {"same_species": round(float((kind[j] == kind).mean()), 3), "same_main_colour": round(float((color[j] == color).mean()), 3), "same_main_colour_ci95": half(color[j] == color),
                           "colour_overlap": round(float(C[i, j].mean()), 3), "same_breed_when_pure": round(float((breed[j] == breed)[pure].mean()), 3)}
def again(q, p):
    s = q @ p.T; rank = (s > np.diag(s)[:, None]).sum(1)
    return {"first": round(float((rank == 0).mean()), 3), "first_ci95": half(rank == 0), "in_top_3": round(float((rank < 3).mean()), 3)}
R["same_animal_other_photo"] = {"chance": {"first": round(1 / n, 4)}, "colour_histogram": again(H2, H1), "dinov2_small": again(E2, E1)}

# 2. Spreading the money. SIMULATION: 500 listed animals; owners' pets come from other rescuers; each animal has room for 4 sponsors.
wait = json.loads((D / "wait.json").read_text()); W = np.array([wait[p] for p in ids]); slow = np.array([int(d.rows[p]["AdoptionSpeed"]) >= 3 for p in ids])
def world(seed):
    r = np.random.default_rng(seed); g = r.permutation(np.unique(who)); listers = set(g[: len(g) // 3])
    m = np.array([w in listers for w in who]); pool = r.permutation(np.flatnonzero(m))[:500]; own = np.flatnonzero(~m)
    return pool, own[r.integers(0, len(own), 2000)]
def spread(rule, sponsors, seed):
    pool, own = world(seed); got = np.zeros(len(pool), int); beyond = lost = 0; sm = []; col = []; order = []
    S = E1[own[:sponsors]] @ E1[pool].T
    for o, s in zip(own, S):
        s = np.where(kind[pool] == kind[o], s, -9)
        if rule is None: j = int(s.argmax())
        else:
            slack, w = rule
            if not ((s > -9) & (got < 4)).any(): lost += 1; continue      # every animal of this kind is fully sponsored
            c = np.flatnonzero((s >= np.where(got < 4, s, -9).max() - slack) & (got < 4))
            j = int(min(c, key=lambda i: (got[i], -(s[i] + w * W[pool[i]]))))
        beyond += got[j] >= 4; got[j] += 1; sm.append(s[j]); col.append(color[pool[j]] == color[o]); order.append(j)
    f = got > 0
    return [(~f).mean(), beyond / sponsors, lost / sponsors, np.sort(got)[::-1][:50].sum() / got.sum(), np.mean(col), np.mean(sm), slow[pool][order].mean(), (~f)[slow[pool]].mean(), slow[pool].mean()]
KEYS = ("animals_with_no_sponsor", "gifts_beyond_goal", "gifts_with_nobody_left", "share_taken_by_top_10pct", "same_main_colour", "mean_similarity", "gifts_to_animals_that_waited_31_days", "slow_animals_with_no_sponsor", "listed_animals_that_waited_31_days")
R["spreading"] = {"note": "simulation, mean of 4 random splits; room for 2,000 gifts"}
rules = {"always_nearest": None, **{f"slack_{s}_wait_{w}": (s, w) for s, w in ((0, 0), (.03, .3), (.05, 0), (.05, .1), (.05, .3), (.1, 0), (.1, .3), (.15, 0))}}
for sponsors in (500, 1500):
    R["spreading"][f"{sponsors}_sponsors"] = {k: dict(zip(KEYS, np.mean([spread(v, sponsors, s) for s in range(4)], 0).round(3).tolist())) for k, v in rules.items()}

# 3. Is it a cat or a dog at all? Rescuers split between training and test. Trained on rescue photos alone it refused
# 8.9% of owners' own photos, so 500 of those are in the training half as well and the other 1,500 are the test.
X0, nm = d.emb[d.kind == "other"], d.name[d.kind == "other"]; wild = np.isin(nm, ["wild_cat", "cougar_face", "cougar_body", "Leopards"])
r = np.random.default_rng(2); tr = np.isin(who, r.permutation(np.unique(who))[: len(set(who)) // 2]); otr = r.random(len(nm)) < .5
ow = np.load(D / "owners.npz"); OE, OY = ow["emb"], ow["species"]
X = np.r_[E1[tr], OE[:500], X0[otr & ~wild]]; y = np.r_[np.where(kind[tr] == "2", 0, 1), OY[:500], np.full((otr & ~wild).sum(), 2)]
g = LogisticRegression(C=3.0, max_iter=3000).fit(X, y); pp, po = g.predict(E1[~tr]), g.predict(X0[~otr & ~wild]); t = np.where(kind[~tr] == "2", 0, 1)
R["gate"] = {"test_pets": len(pp), "test_non_pets": len(po), "test_owner_photos": len(OE) - 500, "owner_cat_dog_mixed_up": round(float((lambda q: (q != OY[500:])[q < 2].mean())(g.predict(OE[500:]))), 4), "owner_photos_wrongly_refused": round(float((g.predict(OE[500:]) == 2).mean()), 4), "pets_wrongly_refused": round(float((pp == 2).mean()), 4), "non_pets_let_in": round(float((po < 2).mean()), 4), "cat_dog_mixed_up": round(float((pp != t)[pp < 2].mean()), 4), "wild_cats_let_in": round(float((g.predict(X0[wild]) < 2).mean()), 3), "wild_cat_photos": int(wild.sum())}
(out / "gate.json").write_text(json.dumps({"classes": ["cat", "dog", "other"], "coef": g.coef_.round(5).tolist(), "intercept": g.intercept_.round(5).tolist()}))

# 4. Reused photos: 1,000 listed animals, 1,000 honest new photos, 150 photos copied in 6 ways. Threshold from half the honest photos.
zi, Z = d.of("zoom"); hi, HF = d.of("flip"); hs = set(hi); li = [i for i in zi if i not in hs]
L, LZ, HO, HZ = d.of("photo1", li)[1], d.of("zoom", li)[1], d.of("photo1", hi)[1], d.of("zoom", hi)[1]
same = d.col(hi, "RescuerID")[:, None] == d.col(li, "RescuerID")[None]      # a rescuer may reuse their own photo
kinds = [k[5:] for k in np.unique(d.kind) if k.startswith("copy:")]; ci = d.of("copy:mirrored")[0]; at = {p: i for i, p in enumerate(li)}; col_ = [at[p] for p in ci]
hw = d.col(hi, "RescuerID"); rnd = np.isin(hw, np.random.default_rng(3).permutation(np.unique(hw))[: len(set(hw)) // 2])      # split by rescuer
def report(hsim, csim):
    h = np.where(same, -9, hsim).max(1); thr = float(np.quantile(h[rnd], .995)); res = {}
    for k in kinds: res[k] = round(float((csim(k)[np.arange(len(ci)), col_] > thr).mean()), 3)
    return {"threshold": round(thr, 3), "honest_photos_flagged": round(float((h[~rnd] > thr).mean()), 4), **res}
q = lambda pre, k: d.of(f"{pre}:{k}", ci)[1]; m3 = lambda a, b, c: np.maximum(np.maximum(a, b), c)
dh = lambda k, i: d.of(k, i, "dhash")[1].astype(np.int16) * 2 - 1
R["reused_photos"] = {"honest": len(hi), "copied": len(ci),
    "difference_hash": report(dh("photo1", hi) @ dh("photo1", li).T / 64, lambda k: dh("copy:" + k, ci) @ dh("photo1", li).T / 64),
    "one_look": report(HO @ L.T, lambda k: q("copy", k) @ L.T),
    "photo_and_mirror": report(np.maximum(HO @ L.T, HF @ L.T), lambda k: np.maximum(q("copy", k) @ L.T, q("copyflip", k) @ L.T)),
    "photo_mirror_and_closeups": report(m3(np.maximum(HO @ L.T, HF @ L.T), np.maximum(HO @ LZ.T, HF @ LZ.T), HZ @ L.T), lambda k: m3(np.maximum(q("copy", k) @ L.T, q("copyflip", k) @ L.T), np.maximum(q("copy", k) @ LZ.T, q("copyflip", k) @ LZ.T), q("copyzoom", k) @ L.T))}
# Edits the check was not designed around, with listed vectors rounded as they are in the page's file.
q8 = lambda V: (lambda v: v / np.linalg.norm(v, axis=1, keepdims=True))(np.clip(np.round(V * 400), -127, 127))
ed = np.load(D / "edits.npz"); thr = R["reused_photos"]["photo_mirror_and_closeups"]["threshold"]; Lq, Zq = q8(L), q8(LZ); cc = [at[p] for p in ed["ids"]]
hall = np.where(same, -9, m3(np.maximum(HO @ Lq.T, HF @ Lq.T), np.maximum(HO @ Zq.T, HF @ Zq.T), HZ @ Lq.T))
R["reused_photos"]["unseen_edits_caught"] = {str(n): round(float((m3(np.maximum(a @ Lq.T, b @ Lq.T), np.maximum(a @ Zq.T, b @ Zq.T), z @ Lq.T)[np.arange(len(cc)), cc] > thr).mean()), 3) for n, (a, b, z) in zip(ed["names"], ed["emb"].transpose(1, 2, 0, 3))}
R["reused_photos"]["honest_test_photos"] = int((~rnd).sum()); R["reused_photos"]["honest_test_photos_flagged"] = int((hall.max(1)[~rnd] > thr).sum())
h = hall; R["reused_photos"]["most_alike_honest_pairs"] = [[hi[a], li[b], round(float(h[a, b]), 3)] for a, b in zip(*np.unravel_index(np.argsort(-h, None)[:8], h.shape))]
(out / "contest.json").write_text(json.dumps(R, indent=1)); print(json.dumps(R, indent=1))
