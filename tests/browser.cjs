// Usage: node tests/browser.cjs SCREENSHOT_DIR
const { chromium } = require("playwright"), fs = require("fs"), path = require("path"), http = require("http"), assert = require("assert");
const web = path.join(__dirname, "../web"), P = path.join(__dirname, "photos"), shots = process.argv[2];
const T = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".wasm": "application/wasm", ".jpg": "image/jpeg" };
const srv = http.createServer((q, r) => { const f = path.join(web, q.url === "/" ? "index.html" : decodeURI(q.url.split("?")[0])); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { "content-type": T[path.extname(f)] || "application/octet-stream" }); r.end(d); }); });
srv.listen(0, async () => {
  const url = `http://localhost:${srv.address().port}/`, b = await chromium.launch(); let code = 0;
  try {
    const p = await b.newPage({ viewport: { width: 1100, height: 900 } }), errs = [], outside = [];
    p.on("pageerror", (e) => errs.push(e.message));
    p.on("request", (r) => { if (!r.url().startsWith(url) && !/^(blob|data):/.test(r.url())) outside.push(r.url()); if (r.method() !== "GET") outside.push(r.method()); });
    await p.goto(url); await p.screenshot({ path: shots + "/1-start.png" });
    const t0 = Date.now();
    await p.setInputFiles("#photo", P + "/own600.jpg"); await p.waitForSelector("#matches li");
    console.log("first photo ms", Date.now() - t0);
    const t1 = Date.now(); await p.setInputFiles("#photo", P + "/own603.jpg"); await p.waitForFunction(() => document.querySelector("#status").textContent === "" && !document.querySelector("#result").hidden);
    console.log("next photo ms", Date.now() - t1);
    assert.equal(await p.locator("#matches li").count(), 3); await p.screenshot({ path: shots + "/2-matches.png", fullPage: true });
    const name = await p.locator("#matches h2").first().textContent();
    await p.locator("#matches button").first().click(); await p.click("#confirm"); await p.waitForSelector("#thanks[open]");
    assert.match(await p.textContent("#thanksTitle"), new RegExp(name)); await p.screenshot({ path: shots + "/3-thanks.png" }); await p.click("#close");
    await p.reload(); assert.ok(await p.evaluate(() => Object.keys(JSON.parse(localStorage["samespots-gifts"])).length === 1), "gift remembered");
    for (const [f, re] of [["truck.jpg", /couldn't see a cat or dog/], ["broken.jpg", /couldn't open/]]) { await p.setInputFiles("#photo", P + "/" + f); await p.waitForFunction((s) => new RegExp(s).test(document.querySelector("#status").textContent), re.source); assert.ok(await p.isHidden("#result")); if (f === "truck.jpg") { await p.click("#isDog"); await p.waitForSelector("#matches li"); assert.ok(await p.isHidden("#tell")); } }
    for (const n of [0, 1, 2]) { await p.locator("#samples button").nth(n).click(); await p.waitForSelector("#matches li"); await p.waitForFunction(() => document.querySelector("#status").textContent === ""); await p.waitForFunction(() => [...document.querySelectorAll("#matches img")].every((i) => i.complete)); await p.screenshot({ path: `${shots}/sample-${n + 1}.png`, fullPage: true }); }
    await p.click("text=For rescuers");
    for (const [f, re] of [["listed3.jpg", /already used/], ["mirrored3.jpg", /already used/], ["own601.jpg", /not in use/]]) { await p.setInputFiles("#listing", P + "/" + f); await p.waitForFunction((s) => new RegExp(s).test(document.querySelector("#verdict").textContent), re.source); }
    // a 24-megapixel phone photo, a second photo chosen while the first is read, Enter in the gift box, a pet's photo that fails to load
    await p.setInputFiles("#listing", P + "/big.jpg"); await p.waitForFunction(() => /already used/.test(document.querySelector("#verdict").textContent));
    await p.click("text=Find a look-alike");
    await p.evaluate(() => { const b = document.querySelectorAll("#samples button"); b[0].click(); b[1].click(); b[2].click(); });
    await p.waitForFunction(() => document.querySelector("#status").textContent === "" && !document.querySelector("#result").hidden); assert.match(await p.locator("#matches img").first().getAttribute("alt"), /dog/);
    await p.locator("#matches button").first().click(); await p.focus("input[name=kind]:checked"); await p.keyboard.press("Enter"); await p.waitForSelector("#thanks[open]"); await p.click("#close");
    await p.route("**/pets/*.jpg", (r) => r.abort()); const before = await p.evaluate(() => localStorage["samespots-gifts"]);
    await p.locator("#matches button").last().click(); await p.click("#confirm"); await p.waitForFunction(() => /couldn't load/.test(document.querySelector("#status").textContent));
    assert.equal(await p.evaluate(() => localStorage["samespots-gifts"]), before); await p.unroute("**/pets/*.jpg");
    await p.setViewportSize({ width: 667, height: 375 }); await p.click("#samples button:nth-of-type(2)"); await p.waitForFunction(() => document.querySelector("#status").textContent === "" && !document.querySelector("#result").hidden); await p.locator("#matches button").first().click(); await p.click("#confirm"); await p.waitForSelector("#thanks[open]"); await p.click("#close"); await p.setViewportSize({ width: 1100, height: 900 });
    // browser vectors against Python vectors
    const ref = JSON.parse(fs.readFileSync(P + "/ref.json")), agree = [];
    for (const [f, want] of Object.entries(ref)) {
      const b64 = fs.readFileSync(P + "/" + f).toString("base64");
      agree.push(await p.evaluate(async ([b64, want]) => {
        const ort = await import("/vendor/ort.wasm.min.mjs"), e = await import("/engine.js"); ort.env.wasm.wasmPaths = location.origin + "/vendor/"; ort.env.wasm.numThreads = 1;
        window.S ??= await ort.InferenceSession.create("/vendor/dinov2-small-q8.onnx");
        const v = await e.embed(window.S, ort, await createImageBitmap(await (await fetch("data:image/jpeg;base64," + b64)).blob())); return e.dot(v, want);
      }, [b64, want]));
    }
    console.log("browser vs python cosine: min", Math.min(...agree).toFixed(3), "mean", (agree.reduce((a, b) => a + b) / agree.length).toFixed(3));
    await p.setViewportSize({ width: 375, height: 760 }); await p.reload(); await p.setInputFiles("#photo", P + "/own605.jpg"); await p.waitForSelector("#matches li");
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "no sideways scroll"); await p.screenshot({ path: shots + "/4-phone.png" });
    assert.deepEqual(errs, []); assert.deepEqual(outside.filter((u) => !u.startsWith("data")), []);
    console.log("browser checks passed; nothing sent outside the page");
  } catch (e) { console.error(e); code = 1; }
  await b.close(); srv.close(); process.exit(code);
});
