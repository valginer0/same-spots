"""Usage: build_pool.py DATA_DIR WEB_DIR [IDS.json]
Makes the demo animals from contest photos (credited to PetFinder.my). Names, needs and sponsor counts are invented.
IDS.json is the hand-checked list of listings to use; without it, the script proposes 240 candidates and stops."""
import base64, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import common as c
from contest import Data

D, web = Path(sys.argv[1]), Path(sys.argv[2]); d = Data(D); wait = json.loads((D / "wait.json").read_text())
gate = json.loads((web / "gate.json").read_text()); W, b = np.array(gate["coef"]), np.array(gate["intercept"])
COLOURS = ["", "black", "brown", "golden", "yellow", "cream", "grey", "white"]


def square(pid, size=360):
    img = c.load(d.zip.read(f"{pid}-1.jpg")); w, h = img.size; s = min(w, h); x, y = (w - s) // 2, (h - s) // 2
    return img.crop((x, y, x + s, y + s)).resize((size, size))


if len(sys.argv) < 4:
    ids, E = d.of("photo1"); L = E @ W.T + b; p = np.exp(L - L.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
    seen, cand = set(), {"1": [], "2": []}
    for i in np.random.default_rng(21).permutation(len(ids)):
        r = d.rows[ids[i]]; t = r["Type"]; w, h = Image.open(io.BytesIO(d.zip.read(f"{ids[i]}-1.jpg"))).size
        if len(cand[t]) < 300 and p[i, 0 if t == "2" else 1] > .97 and min(w, h) >= 300 and r["RescuerID"] not in seen and r["Health"] == "1":
            seen.add(r["RescuerID"]); cand[t].append(ids[i])
    cand = cand["1"] + cand["2"]
    for q in range(0, len(cand), 150):                       # contact sheets to check by eye: no people, no text, one clear animal
        sheet = Image.new("RGB", (1950, 1450), "white"); g = ImageDraw.Draw(sheet)
        for n, pid in enumerate(cand[q:q + 150]):
            at = (n % 15 * 130, n // 15 * 145); sheet.paste(square(pid, 128), at); g.text((at[0] + 2, at[1] + 129), str(q + n), fill="black", font_size=14)
        sheet.save(D / f"candidates-{q // 150}.jpg", quality=88)
    (D / "candidates.json").write_text(json.dumps(cand)); print(len(cand), "candidates"); sys.exit()

NAMES = "Kopi Milo Teh Ondeh Bubur Cendol Laksa Roti Pelangi Kaya Pandan Kuih Mango Durian Lychee Rambutan Ginger Pepper Sesame Tofu Mochi Biscuit Waffle Peanut Cocoa Hazel Clove Nutmeg Basil Olive Pickle Radish Turnip Barley Oat Millet Maize Papaya Guava Longan Pomelo Salak Ciku Nangka Kelapa Gula Madu Susu Keju Bawang Halia Kunyit Serai Limau Asam Garam Lada Cili Belacan Sambal Murtabak Rojak Lontong Bintang Embun Awan Dodol Pisang Apam Seri Tapai Putu Cucur Wajik Bahulu Karipap Tosai Idli Vadai Naan Chapati Lassi Ghee Jintan Kari Pulut Sago Tapioka Keledek Jagung Kacang Ubi Labu Timun Tomato Bayam Kobis Terung Petai Kangkung Sawi Halwa Agar Santan Bihun Mee Kuey Wonton Dimsum Pau Taufu Tempe Congkak Wau Gasing Suria Hujan Orkid Comel Bunga Abu Ayu Bayu Bulan Cahaya Cempaka Dahlia Damai Delima Fajar Gemilang Intan Indah Jati Jingga Kasih Kenanga Kencana Laila Langit Lestari Manis Mawar Melati Melor Mentari Merah Mesra Murni Mutiara Nilam Nuri Ombak Pasir Permai Permata Perak Puteri Raja Rimba Rindu Ros Sayang Seroja Senja Senyum Setia Tanjung Teratai Tenang Tuah Ungu Wira Zamrud Kancil Merpati Kelip Ketam Udang Sotong Rusa Tupai Enggang Murai Belatuk Pipit Cenderawasih Helang Tapir Lotong Pandu Jaguh Lincah Gebu Bulat Kecik Kapas Salji Arang Bantal Selimut Guli Loceng Lampu Bobo Coco Momo Lulu Kiki Nana Toto Mimi Popo Dodo Didi Gigi Jojo Koko Lolo Pipi Riri Susi Titi Yoyo Zaza Bella Rocky Simba Oreo Lucky Snowy Tiger Leo Max Oscar Charlie Daisy Ruby Shadow Patches Socks Mittens Toffee Fudge Caramel Honey Maple Muffin Cookie Brownie Pretzel Bagel Noodle Dumpling Nugget Bean Sprout Pumpkin Peach Plum Cherry Apple Kiwi Berry Fig Almond Cashew Pecan Walnut Chestnut Truffle Pudding Custard Jelly Sherbet Sorbet Gelato Sunny Misty Stormy Breezy Dusty Rusty Frosty Pebble River Brook Meadow Willow Aspen Cedar Birch Hazelnut Juniper Clover Poppy Lily Iris Violet Jasmine Marigold Saffron Paprika Cumin Turmeric Cinnamon Vanilla Mocha Latte Espresso Chai Matcha Sencha Oolong Boba Taro Yam Kimchi Ramen Udon Soba Miso Wasabi Nori Panko Tempura Teriyaki Bento Satay Lemang Ketupat Rendang Pajeri Acar Ulam Budu Cincau Bandung Sirap Cokelat Donat Bebola Popia Keropok Rempeyek Kerepek Maruku Laddu Jalebi Barfi".split()
NEEDS = ["food for a month", "vaccinations", "sterilisation", "a vet check-up", "skin treatment", "dental care"]
ids = json.loads(Path(sys.argv[3]).read_text()); assert len(ids) == len(set(ids)) <= len(NAMES)
(web / "pets").mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(7); animals = []
_, E = d.of("photo1", ids)
Z = np.array([d.emb[(d.kind == "zoom") & (d.name == p)][0] if ((d.kind == "zoom") & (d.name == p)).any() else np.zeros(384) for p in ids])
if (np.abs(Z).sum(1) == 0).any():
    s = c.session(D / "dino.onnx", 4)
    for i in np.flatnonzero(np.abs(Z).sum(1) == 0):
        img = c.load(d.zip.read(f"{ids[i]}-1.jpg")); w, h = img.size; Z[i] = c.embed(s, img.crop((int(w * .1), int(h * .1), int(w * .9), int(h * .9))))
for n, (pid, name) in enumerate(zip(ids, NAMES)):
    r = d.rows[pid]; square(pid).save(web / "pets" / f"{n}.jpg", quality=80)
    coat = [COLOURS[int(r[f])] for f in ("Color1", "Color2", "Color3") if r[f] != "0"]; coat = " and ".join([", ".join(coat[:-1]), coat[-1]] if len(coat) > 1 else coat)
    animals.append({"id": n, "name": name, "species": {"1": "dog", "2": "cat"}[r["Type"]], "coat": coat, "need": NEEDS[n % 6], "slots": 4, "taken": int(rng.integers(0, 4)), "wait": wait[pid]})
pack = lambda V: base64.b64encode(np.clip(np.round(V * 400), -127, 127).astype(np.int8).tobytes()).decode()
(web / "pool.json").write_text(json.dumps({"dim": 384, "animals": animals, "vectors": pack(E), "closeups": pack(Z)}))
print("animals", len(animals), "largest value", round(float(max(abs(E).max(), abs(Z).max()) * 400)))
