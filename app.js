import * as ort from "./vendor/ort.wasm.min.mjs";
import { unpack, choose, species, closest, embed, REUSE, CLOSE } from "./engine.js";
const $ = (id) => document.getElementById(id);
ort.env.wasm.wasmPaths = new URL("./vendor/", import.meta.url).href;
ort.env.wasm.numThreads = 1;
const KEY = "samespots-gifts";
let ready, mine, picked, turn = 0;

function start() {
  ready ??= (async () => {
    const [pool, gate, session] = await Promise.all([
      fetch("pool.json").then((r) => r.json()), fetch("gate.json").then((r) => r.json()),
      ort.InferenceSession.create("vendor/dinov2-small-q8.onnx", { executionProviders: ["wasm"] })]);
    let gifts = {}; try { gifts = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
    pool.animals.forEach((a) => (a.taken = Math.min(a.slots, a.taken + (gifts[a.id] || 0))));
    return { animals: pool.animals, vectors: unpack(pool), closeups: unpack(pool, "closeups"), gate, session };
  })().catch((e) => { ready = undefined; throw e; });
  return ready;
}

const painted = () => new Promise((r) => { requestAnimationFrame(() => setTimeout(r)); setTimeout(r, 300); });   // a page in the background never repaints

async function read(file, say, current) {
  let bitmap;
  try { bitmap = await createImageBitmap(file); } catch { say("We couldn't open that file. Try a JPG or PNG photo."); return; }
  say("Looking closely. The first photo takes a little longer."); await painted();
  try {
    const app = await start(); if (!current()) { bitmap.close(); return; }
    const vec = await embed(app.session, ort, bitmap);
    return { app, bitmap, vec, kind: species(vec, app.gate) };
  } catch (e) { console.error(e); bitmap.close(); say("The photo reader didn't load. Check your connection and choose the photo again."); }
}

const el = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };

function show(app) {
  const list = choose(mine.vec, app.vectors, app.animals, 3, undefined, mine.kind);
  $("matches").replaceChildren(...list.map(({ a }) => {
    const li = el("li"), left = a.slots - a.taken, img = el("img"), box = el("div"), help = el("button", `Help ${a.name}`);
    img.src = `pets/${a.id}.jpg`; img.alt = `${a.name}, a ${a.coat} ${a.species}`;
    box.append(el("h2", a.name), el("p", `A ${a.coat} ${a.species} who needs ${a.need}.`), el("p", a.taken ? `${a.taken} of ${a.slots} sponsors found` : "No sponsor yet", "quiet"), help);
    li.append(img, box);
    help.onclick = () => { picked = a; $("payTitle").textContent = `Help ${a.name}`; $("payText").textContent = `Your gift goes towards ${a.need}. ${a.name} needs ${left} more sponsor${left > 1 ? "s" : ""}.`; $("pay").returnValue = ""; $("pay").showModal(); };
    return li;
  }));
  $("intro").textContent = !list.length ? `Every ${mine.kind} here has all its sponsors. Come back soon.`
    : Math.max(...list.map((x) => x.sim)) < CLOSE ? "No close look-alike today. These three are the nearest, and they still need help." : "Look-alikes who still need help.";
  $("result").hidden = false;
}

async function find(file) {
  if (!file) return;
  const my = ++turn, say = (t) => my === turn && ($("status").textContent = t);
  $("result").hidden = $("tell").hidden = true;
  const r = await read(file, say, () => my === turn);
  if (!r) return; if (my !== turn) return r.bitmap.close();
  if (r.kind === "other") { say("We couldn't see a cat or dog in that photo. Is there one?"); $("tell").hidden = false; }
  const go = async (kind) => { $("tell").hidden = true; if (r.bitmap) { r.square = square(r.bitmap); r.bitmap.close(); r.bitmap = null; } mine = { ...r, kind }; URL.revokeObjectURL($("mine").src); $("mine").src = URL.createObjectURL(file); await $("mine").decode().catch(() => {}); if (my !== turn) return; say(""); show(r.app); $("result").scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); };
  if (r.kind !== "other") return go(r.kind);
  $("isCat").onclick = () => go("cat"); $("isDog").onclick = () => go("dog");
}

async function check(file) {
  if (!file) return;
  const my = ++turn, say = (t) => my === turn && ($("verdict").textContent = t);
  const r = await read(file, say, () => my === turn); if (!r) return;
  if (r.kind === "other") { r.bitmap.close(); return say("We couldn't see a cat or dog in that photo."); }
  const views = [r.vec];
  for (const v of ["mirror", "middle"]) { if (my !== turn) return r.bitmap.close(); await painted(); views.push(await embed(r.app.session, ort, r.bitmap, v)); }
  r.bitmap.close();
  const c = closest(views, r.app.vectors, r.app.closeups);
  say(c.sim > REUSE ? `This looks like the photo already used for ${r.app.animals[c.i].name}. The appeal is held until a person has checked it.` : "This photo is not in use. The appeal can go live.");
}

function cover(g, img, x, y, s) {
  const m = Math.min(img.width, img.height);
  g.drawImage(img, (img.width - m) / 2, (img.height - m) / 2, m, m, x, y, s, s);
}

const square = (img) => { const c = document.createElement("canvas"); c.width = c.height = 490; cover(c.getContext("2d"), img, 0, 0, 490); return c; };   // all the shared picture needs

$("pay").addEventListener("close", async () => {
  if ($("pay").returnValue !== "ok") return;
  const a = picked, app = await start();
  const img = new Image(); img.src = `pets/${a.id}.jpg`;
  try { await img.decode(); } catch { $("status").textContent = `We couldn't load ${a.name}'s photo. Check your connection and try again.`; return; }
  a.taken++;
  try { const g = JSON.parse(localStorage.getItem(KEY)) || {}; g[a.id] = (g[a.id] || 0) + 1; localStorage.setItem(KEY, JSON.stringify(g)); } catch {}
  const g = $("card").getContext("2d");
  g.fillStyle = "#eef3f1"; g.fillRect(0, 0, 1080, 960);
  cover(g, mine.square, 40, 40, 490); cover(g, img, 550, 40, 490);
  g.fillStyle = "#1d2b2a"; g.font = "700 76px system-ui, sans-serif"; g.fillText("Same spots.", 40, 670);
  g.font = "44px system-ui, sans-serif"; g.fillText(`My pet is helping ${a.name}, its look-alike`, 40, 750, 1000); g.fillText("in rescue. Who does yours look like?", 40, 808);
  g.font = "28px system-ui, sans-serif"; g.fillStyle = "#5a6967"; g.fillText(`Photo of ${a.name}: PetFinder.my`, 40, 868, 560); if (!/^(localhost|127)/.test(location.hostname)) { g.textAlign = "right"; g.fillText((location.host + location.pathname).replace(/\/(index\.html)?$/, ""), 1040, 868, 480); g.textAlign = "left"; };
  g.fillStyle = "#0b5d57"; g.fillRect(40, 910, 1000, 10);
  const file = new File([await new Promise((r) => $("card").toBlob(r, "image/png"))], "same-spots.png", { type: "image/png" });
  URL.revokeObjectURL($("save").href); $("save").href = URL.createObjectURL(file);
  $("share").hidden = !navigator.canShare?.({ files: [file] });          // phones: straight to the family chat
  $("save").classList.toggle("plain", !$("share").hidden); $("save").textContent = $("share").hidden ? "Save the picture" : "Save";
  $("share").onclick = () => navigator.share({ files: [file] }).catch(() => {});
  $("thanksTitle").textContent = `${a.name} has a new sponsor`;
  $("thanks").showModal(); show(app);
});
$("close").onclick = () => $("thanks").close();
document.querySelectorAll("#samples button").forEach((b) => (b.onclick = async () => { try { find(await (await fetch(b.querySelector("img").src)).blob()); } catch { $("status").textContent = "That photo didn't load. Check your connection and try again."; } }));
document.querySelectorAll("input[name=kind]").forEach((r) => (r.onchange = () => ($("confirm").textContent = r.value === "once" ? "Help with RM 15" : "Help with RM 45")));
$("photo").onchange = (e) => { find(e.target.files[0]); e.target.value = ""; };
$("listing").onchange = (e) => { check(e.target.files[0]); e.target.value = ""; };
for (const [box, use] of [["drop", find], ["dropListing", check]]) for (const t of ["dragover", "dragleave", "drop"]) $(box).addEventListener(t, (e) => { e.preventDefault(); $(box).classList.toggle("over", t === "dragover"); if (t === "drop") use(e.dataTransfer.files[0]); });
$("notNow").onclick = () => $("pay").close("cancel");
document.querySelectorAll("nav button").forEach((b) => (b.onclick = () => {
  document.querySelectorAll("nav button").forEach((x) => x === b ? x.setAttribute("aria-current", "true") : x.removeAttribute("aria-current"));
  for (const v of ["find", "check"]) $(v).hidden = v !== b.dataset.view;
}));
