# Same Spots (for Kaggle "PetFinder.my - AI Fur Good")
An owner adds a photo of their pet; the page finds rescue animals that look like it and offers to sponsor one. Everything runs in the visitor's browser. No money moves in this demonstration.

**Live:** https://valginer0.github.io/same-spots/

- **Page:** `web/`. `python3 -m http.server -d web` shows it. The `gh-pages` branch is a copy of `web/`.
- **Results:** `results/`: `contest.json` (matching, spreading the money, photo checks), `contest_wait.json` (who waits), `funding.json` (what it might raise and cost, with sources). `results/dropped/` holds ideas that did not help.
- **Contest texts:** `contest/`: writeup, video script, and the script that makes the Kaggle notebook.
- **Rebuild:** `sh setup.sh DATA_DIR`. Needs the contest's data, which may not be passed on.
- **Tests:** `node --test tests/engine.test.mjs`; `node tests/browser.cjs SCREENSHOT_DIR` (needs Playwright); `python3 tests/webdriver.py firefox|webkit WEB_DIR PHOTOS_DIR OUT.png` (needs geckodriver or WebKitWebDriver).

Credits: rescue photos PetFinder.my. DINOv2-small Apache 2.0, onnxruntime-web MIT, Oxford-IIIT Pet photos CC BY-SA 4.0 (sample pets, and cat-or-dog training), Caltech 101 CC BY 4.0 (cat-or-dog training). Built with Claude, an AI coding assistant.

Code: MIT license, PIVARO LLC. Photos and model are not covered by it, see `NOTICE.md`.
