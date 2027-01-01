"""Usage: make_notebook.py OUT.ipynb   Writes the Kaggle notebook. Kept as a script so changes can be reviewed as text."""
import json, sys
M, C = "markdown", "code"
cells = [
(M, """# Same Spots: sponsor the rescue animal that looks like yours

**The idea.** A pet owner adds a photo of their own cat or dog. The page finds rescue animals that look like it, and the owner helps one of them from RM 15. They get a picture of the two side by side to pass on.

**What this notebook shows**, on the contest's own animals:
1. Can a small, free model find look-alikes? Compared with chance and with a simple colour match.
2. Can it recognise the *same* animal in a different photo? This has a known right answer.
3. Which animals are likely to wait longest?
4. How do we stop a few pretty animals from getting all the money?
5. Can we catch an appeal that uses someone else's photo?

At the end it writes a small data file like the one the live page uses. The page itself runs the same model in the visitor's browser, so there is no server to pay for and no photo is uploaded.

**Live page:** https://valginer0.github.io/same-spots/ · **Code:** https://github.com/valginer0/same-spots · **Video:** https://youtu.be/zmLTWkoIVLI

This notebook uses 1,500 animals to stay quick; the writeup's figures come from 3,000, so they differ a little.

*Photos and listings: PetFinder.my. Runs on the free CPU; needs Internet switched on to fetch the model.*"""),
(C, """!pip -q install onnxruntime
import glob, io, json, os, time, urllib.request, base64
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from PIL import Image, ImageOps
import onnxruntime as ort

ROOT = Path(os.environ.get("PETFINDER_DIR") or next(p for d in ("*", "*/*", "*/*/*") for p in glob.glob(f"/kaggle/input/{d}") if p.endswith("/petfinder-adoption-prediction") and os.path.isdir(p + "/train")))
N = int(os.environ.get("ANIMALS", 1500))          # animals used; more is slower but steadier
MODEL = "https://huggingface.co/Xenova/dinov2-small/resolve/main/onnx/model_quantized.onnx"   # DINOv2-small, Apache 2.0
if not Path("dino.onnx").exists(): urllib.request.urlretrieve(MODEL, "dino.onnx")
df = pd.read_csv(ROOT / "train/train.csv"); COLOURS = ["", "black", "brown", "golden", "yellow", "cream", "grey", "white"]
print(f"{len(df):,} listings, {df.RescuerID.nunique():,} rescuers, {(df.AdoptionSpeed >= 3).mean():.1%} waited 31 days or more")"""),
(M, """## From photo to numbers

DINOv2-small turns a photo into 384 numbers. Photos of similar animals get similar numbers. We use it as published, with no training of our own, in a compressed 23 MB version that a phone's browser can run."""),
(C, """one = df[(df.Quantity == 1) & (df.PhotoAmt >= 2)]
one = one[[(ROOT / f"train_images/{p}-1.jpg").exists() and (ROOT / f"train_images/{p}-2.jpg").exists() for p in one.PetID]]
pets = one.sample(min(N, len(one)), random_state=7).reset_index(drop=True); N = len(pets)
opt = ort.SessionOptions(); opt.intra_op_num_threads = 1
net = ort.InferenceSession("dino.onnx", opt, providers=["CPUExecutionProvider"])
MEAN, STD = np.array([.485, .456, .406], np.float32), np.array([.229, .224, .225], np.float32)

def load(pid, k=1): return ImageOps.exif_transpose(Image.open(ROOT / f"train_images/{pid}-{k}.jpg")).convert("RGB")
def embed(img):
    w, h = img.size; s = 256 / min(w, h); img = img.resize((max(256, round(w * s)), max(256, round(h * s))), Image.BICUBIC)
    w, h = img.size; x, y = (w - 224) // 2, (h - 224) // 2
    a = ((np.asarray(img.crop((x, y, x + 224, y + 224)), np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)
    v = net.run(None, {"pixel_values": a[None]})[0][0, 0]; return v / np.linalg.norm(v)
def colours(img):
    a = np.asarray(img.resize((64, 64)))[12:52, 12:52].reshape(-1, 3) // 64
    h = np.sqrt(np.bincount(a @ np.array([16, 4, 1]), minlength=64).astype(np.float32)); return h / np.linalg.norm(h)
def both(job): img = load(*job); return embed(img), colours(img)

t0 = time.time()
with ThreadPoolExecutor(os.cpu_count()) as pool:
    r = list(pool.map(both, [(p, k) for k in (1, 2) for p in pets.PetID]))
E, H = (np.array(x) for x in zip(*r)); E1, E2, H1, H2 = E[:N], E[N:], H[:N], H[N:]
print(f"{2 * N:,} photos in {time.time() - t0:.0f} seconds")"""),
(M, """## 1. Do the look-alikes look alike?

For each animal we take its nearest neighbour **from a different rescuer**, so that photos taken in the same home do not help. 72% of these animals are listed as mixed breed or plain domestic cats, so breed is a poor yardstick here. We check species and the main coat colour the rescuer wrote down."""),
(C, """kind, colour, who = pets.Type.to_numpy(), pets.Color1.to_numpy(), pets.RescuerID.to_numpy(str)
elsewhere = who[:, None] != who[None]
sims = {"chance": np.random.default_rng(0).random((N, N)), "colour match": H1 @ H1.T, "DINOv2-small": E1 @ E1.T}
rows = []
for name, s in sims.items():
    j = np.where(elsewhere, s, -9).argmax(1); ok = colour[j] == colour
    rows.append({"method": name, "same species": (kind[j] == kind).mean(), "same main colour": ok.mean(), "+/-": 1.96 * np.sqrt(ok.mean() * (1 - ok.mean()) / N)})
display(pd.DataFrame(rows).set_index("method").style.format("{:.1%}"))"""),
(C, """S = np.where(elsewhere, E1 @ E1.T, -9); pick = np.random.default_rng(4).choice(N, 5, replace=False)
fig, ax = plt.subplots(5, 4, figsize=(9, 11.5))
for a, i in zip(ax, pick):
    for b, j in zip(a, [i, *np.argsort(-S[i])[:3]]): b.imshow(ImageOps.fit(load(pets.PetID[j]), (224, 224))); b.axis("off")
ax[0, 0].set_title("The pet"); ax[0, 1].set_title("Look-alikes", loc="left"); fig.suptitle("Five animals chosen at random, not picked for looking good. Photos: PetFinder.my", y=.995); plt.tight_layout(); plt.show()"""),
(M, """## 2. A test with a known answer

Given photo 2 of an animal, can we find photo 1 of the *same* animal among all of them? Part of this is easy, because both photos are often taken in the same place."""),
(C, """def again(q, p): s = q @ p.T; rank = (s > np.diag(s)[:, None]).sum(1); return {"found first": (rank == 0).mean(), "in the top 3": (rank < 3).mean()}
display(pd.DataFrame({"chance": {"found first": 1 / N, "in the top 3": 3 / N}, "colour match": again(H2, H1), "DINOv2-small": again(E2, E1)}).T.style.format("{:.1%}"))"""),
(M, """## 3. Who is likely to wait?

A model of which listings wait 31 days or more, tested only on rescuers it has never seen. It is a weak signal, and we treat it as one: it only nudges the order between animals that are equally alike and equally short of sponsors."""),
(C, """from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
F = ["Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health", "Quantity", "Fee", "PhotoAmt", "VideoAmt"]
X = df[F].assign(words=df.Description.fillna("").str.len()).values.astype(float); y = (df.AdoptionSpeed >= 3).astype(int).values
p, auc, age = np.zeros(len(df)), [], []
for a, b in GroupKFold(5).split(X, y, df.RescuerID):
    p[b] = HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, l2_regularization=5, random_state=0).fit(X[a], y[a]).predict_proba(X[b])[:, 1]
    auc.append(roc_auc_score(y[b], p[b])); age.append(roc_auc_score(y[b], X[b, 1]))
wait = pd.Series(p, df.PetID).loc[pets.PetID].values; slow = (pets.AdoptionSpeed >= 3).values
print(f"AUC {np.mean(auc):.3f} (+/- {np.std(auc):.3f} between folds); age alone {np.mean(age):.3f}; 0.5 is a coin toss")
print(f"Of the fifth the model expects to wait longest, {y[p >= np.quantile(p, .8)].mean():.0%} really did; overall {y.mean():.0%}")"""),
(M, """## 4. Spreading the money

If everyone is sent to their nearest look-alike, a few animals collect most of the gifts. Our rule: among animals *almost* as alike (within 0.05 of the best on a scale where 1 is identical), offer the one with the fewest sponsors, and never one that already has all it needs.

Hiding full animals helps by itself, so it has its own row: the difference between the last two rows is what our rule adds.

**This is a simulation**, not real donors: one visitor in turn, each helping the first animal shown. A third of the rescuers supply the listed animals, and the visitors' pets come from the other rescuers."""),
(C, """def simulate(rule, sponsors, seed, SLACK=.05, NUDGE=.1, ROOM=4):
    r = np.random.default_rng(seed); g = r.permutation(np.unique(who)); m = np.isin(who, g[:len(g) // 3])
    listed = r.permutation(np.flatnonzero(m))[:400]; own = r.choice(np.flatnonzero(~m), sponsors); got = np.zeros(len(listed), int); beyond = same = 0
    for o in own:
        s = np.where(kind[listed] == kind[o], E1[listed] @ E1[o], -9)
        if rule == "always the nearest": j = s.argmax()
        else:
            left = np.where(got < ROOM, s, -9)
            if left.max() == -9: continue                  # every animal of this kind has all its sponsors
            near = np.flatnonzero(left >= left.max() - (0 if rule == "nearest with room left" else SLACK))
            j = min(near, key=lambda i: (got[i], -(s[i] + NUDGE * wait[listed[i]])))
        beyond += got[j] >= ROOM; got[j] += 1; same += colour[listed[j]] == colour[o]
    return [(got == 0).mean(), beyond / sponsors, same / got.sum()]
rows = {(n, rule): np.mean([simulate(rule, n, s) for s in range(4)], 0) for n in (400, 1000) for rule in ("always the nearest", "nearest with room left", "our rule")}
display(pd.DataFrame(rows, index=["animals with no sponsor", "gifts beyond what was needed", "same main colour"]).T.rename_axis(["gifts", "rule"]).style.format("{:.1%}"))"""),
(M, """## 5. Is this appeal using someone else's photo?

Photo theft is a known trick in fake appeals. Before a new appeal goes live, its photo is compared with every listed animal, together with its mirror image. We test with copies that were squeezed, cropped, mirrored or recoloured. The threshold is set on one half of the honest photos and the false alarms are counted on the other half. A match holds the appeal for a person to look at; it never accuses anyone.

**These copies suit the check.** Six edits it was not built for, tested separately, were caught less often: from 67% (a corner crop) to 99% (a slight turn). The writeup has the table."""),
(C, """from PIL import ImageEnhance
def crop(im): w, h = im.size; return im.crop((int(w * .1), int(h * .1), int(w * .9), int(h * .9)))
def squeeze(im): b = io.BytesIO(); im.save(b, "JPEG", quality=35); return Image.open(b).convert("RGB")
TRICKS = {"squeezed": squeeze, "cropped": crop, "mirrored": ImageOps.mirror, "recoloured": lambda im: ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(1.5)).enhance(1.25), "cropped and mirrored": lambda im: ImageOps.mirror(crop(im))}
half = N // 2; listed, honest = np.arange(half), np.arange(half, N); copied = np.arange(min(100, half))
with ThreadPoolExecutor(os.cpu_count()) as pool:
    HF = np.array(list(pool.map(lambda i: embed(ImageOps.mirror(load(pets.PetID[i]))), honest)))
    CU = np.array(list(pool.map(lambda i: embed(crop(load(pets.PetID[i]))), listed)))
    T = {k: np.array(list(pool.map(lambda i: embed(f(load(pets.PetID[i]))), copied))) for k, f in TRICKS.items()}
    TF = {k: np.array(list(pool.map(lambda i: embed(ImageOps.mirror(f(load(pets.PetID[i])))), copied))) for k, f in TRICKS.items()}
L = E1[listed]; score = lambda a, b: np.maximum.reduce([a @ L.T, b @ L.T, a @ CU.T, b @ CU.T])
top = np.where(who[honest][:, None] != who[listed][None], score(E1[honest], HF), -9).max(1); odd = np.arange(len(honest)) % 2 == 1
limit = np.quantile(top[~odd], .995)
out = {"false alarms on honest photos": (top[odd] > limit).mean(), **{k + " copies caught": (score(T[k], TF[k])[copied, copied] > limit).mean() for k in TRICKS}}
display(pd.Series(out, name=f"threshold {limit:.3f}").to_frame().style.format("{:.1%}"))"""),
(M, """## A file like the one the live page uses

The page loads one small file of numbers and the same model, and does everything else itself. The live page's file also holds invented names and needs, and a second set of numbers for the photo check: 350 animals, about 400 KB. Serving it is only serving files, which several hosts do free of charge."""),
(C, """show = pets.groupby("Type").head(60).index.values
pack = lambda V: base64.b64encode(np.clip(np.round(V * 400), -127, 127).astype(np.int8).tobytes()).decode()
animals = [{"id": n, "species": {1: "dog", 2: "cat"}[pets.Type[i]], "coat": " and ".join(COLOURS[c] for c in pets.loc[i, ["Color1", "Color2", "Color3"]] if c), "slots": 4, "taken": 0, "wait": round(float(wait[i]), 3)} for n, i in enumerate(show)]
Path("pool.json").write_text(json.dumps({"dim": 384, "animals": animals, "vectors": pack(E1[show])}))
q = np.clip(np.round(E1[show] * 400), -127, 127); q /= np.linalg.norm(q, axis=1, keepdims=True)
print(len(animals), "animals,", round(Path("pool.json").stat().st_size / 1024), "KB; lowest agreement with the full numbers after rounding:", round(float((q * E1[show]).sum(1).min()), 4))"""),
(M, """## What we do not know

- **Whether likeness makes people give.** We found research showing that one named animal moves people more than a nameless group, but none on giving to an animal that resembles your own pet. This is the first thing to test: half of visitors see look-alikes, half see a random choice.
- **How it does on owners' own photos.** The "owners' pets" here are rescue photos too.
- Colour labels are the rescuers' own and are not always what the photo shows.
- The spreading result is a simulation with simple, obedient visitors.
- The photo check compares only with animals listed on the same site, and heavier editing would get past it.

*Built with help from an AI coding assistant (Claude).*"""),
]
nb = {"cells": [{"cell_type": k, "id": f"c{i}", "metadata": {}, "source": s.splitlines(True), **({"outputs": [], "execution_count": None} if k == C else {})} for i, (k, s) in enumerate(cells)],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                   "kaggle": {"accelerator": "none", "dataSources": [{"sourceType": "competition", "sourceId": 179593}], "isGpuEnabled": False, "isInternetEnabled": True, "language": "python", "sourceType": "notebook"}}, "nbformat": 4, "nbformat_minor": 5}
open(sys.argv[1], "w").write(json.dumps(nb, indent=1))
