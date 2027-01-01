// Photo -> vector -> matches. Mirrors pipeline/common.py. Nothing leaves the browser.
const MEAN = [0.485, 0.456, 0.406], STD = [0.229, 0.224, 0.225];
export const SLACK = 0.05;       // how much likeness we give up to reach an animal with fewer sponsors
export const NUDGE = 0.1;        // weight of the expected wait (0 to 1) against likeness
export const CLOSE = 0.35;       // below this the best match is not called a look-alike
export const REUSE = 0.84;       // results/contest.json, reused_photos.photo_mirror_and_closeups

export function normalise(v) {
  const n = Math.hypot(...v);
  return Float32Array.from(v, (x) => x / n);
}
export const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; };

export function unpack(pool, field = "vectors") {
  const raw = Uint8Array.from(atob(pool[field]), (c) => c.charCodeAt(0));
  const q = new Int8Array(raw.buffer);
  return pool.animals.map((a, i) => normalise(q.subarray(i * pool.dim, (i + 1) * pool.dim)));
}

// Three animals: close enough to the best likeness, those with the fewest sponsors first; between equals,
// a nudge towards the animals our model expects to wait longest. Full ones are left out.
export function choose(vec, vectors, animals, count = 3, slack = SLACK, kind = null, nudge = NUDGE) {
  const open = animals.map((a, i) => ({ i, sim: dot(vec, vectors[i]), a })).filter((x) => x.a.taken < x.a.slots && (!kind || x.a.species === kind));
  if (!open.length) return [];
  open.sort((x, y) => y.sim - x.sim);
  const near = open.filter((x) => x.sim >= open[0].sim - slack);
  const score = (x) => x.sim + nudge * (x.a.wait ?? 0);
  near.sort((x, y) => x.a.taken / x.a.slots - y.a.taken / y.a.slots || score(y) - score(x));
  const rest = open.filter((x) => !near.includes(x));
  return [...near, ...rest].slice(0, count);
}

export function species(vec, gate) {
  const s = gate.coef.map((w, k) => dot(vec, w) + gate.intercept[k]);
  return gate.classes[s.indexOf(Math.max(...s))];
}

// Has this photo been used before? views: the photo, its mirror image and its middle. Listed animals are kept as whole photos and close-ups.
export function closest(views, vectors, closeups = []) {
  let best = { i: -1, sim: -1 };
  const look = (vec, list) => list.forEach((v, i) => { const sim = dot(vec, v); if (sim > best.sim) best = { i, sim }; });
  const [photo, mirror, middle] = views;
  for (const v of [photo, mirror]) if (v) { look(v, vectors); look(v, closeups); }
  if (middle) look(middle, vectors);
  return best;
}

let last = Promise.resolve();   // the model can only read one photo at a time
const oneAtATime = (job) => { const mine = last.then(job); last = mine.catch(() => {}); return mine; };

// Phones refuse very large canvases, so the photo is drawn once, straight into the small square the model reads.
export async function embed(session, ort, bitmap, view = "") {
  const k = view === "middle" ? 0.8 : 1, side = Math.min(bitmap.width, bitmap.height) * k * 224 / 256;   // "middle" is the inner 80%
  const c = document.createElement("canvas"); c.width = c.height = 224;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.imageSmoothingQuality = "high";
  g.fillStyle = "#fff"; g.fillRect(0, 0, 224, 224);
  if (view === "mirror") { g.translate(224, 0); g.scale(-1, 1); }
  g.drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, 224, 224);
  const px = g.getImageData(0, 0, 224, 224).data, x = new Float32Array(3 * 224 * 224);
  for (let i = 0; i < 224 * 224; i++) for (let k = 0; k < 3; k++) x[k * 224 * 224 + i] = (px[i * 4 + k] / 255 - MEAN[k]) / STD[k];
  const out = await oneAtATime(() => session.run({ pixel_values: new ort.Tensor("float32", x, [1, 3, 224, 224]) }));
  return normalise(out.last_hidden_state.data.subarray(0, 384));
}
