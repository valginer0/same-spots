#!/bin/sh
# Usage: sh setup.sh DATA_DIR   Rebuilds everything left out of the repository. Finished steps are skipped.
# First put sample.zip in DATA_DIR: train.csv plus photos 1 and 2 of 3,000 single-animal listings, named PetID-1.jpg and PetID-2.jpg,
# from the contest's data. It may not be passed on, so it is not here. About 700 MB of downloads and 12 minutes on 4 cores.
set -e; D=$(cd "$1" && pwd); cd "$(dirname "$0")"; H=https://huggingface.co; [ -s "$D/sample.zip" ] || { echo "sample.zip is missing in $D"; exit 1; }
[ -d "$D/venv" ] || { python3 -m venv "$D/venv"; "$D/venv/bin/pip" -q install -r requirements.txt; }
get() { [ -s "$D/$1" ] || curl -fsSL -o "$D/$1" "$2"; }
get pets.parquet $H/datasets/timm/oxford-iiit-pet/resolve/main/data/test-00000-of-00001.parquet
get caltech.zip $H/datasets/HuggingFaceM4/Caltech-101/resolve/main/caltech-101.zip
get dino.onnx $H/Xenova/dinov2-small/resolve/main/onnx/model_quantized.onnx
get ort.tgz https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.31.1.tgz
mkdir -p web/vendor "$D/ort" "$D/cal"; tar xzf "$D/ort.tgz" -C "$D/ort"
[ -d "$D/cal/101_ObjectCategories" ] || { unzip -qo "$D/caltech.zip" -d "$D/cal"; tar xzf "$D/cal/caltech-101/101_ObjectCategories.tar.gz" -C "$D/cal"; }
cp "$D"/ort/package/dist/ort.wasm.min.mjs "$D"/ort/package/dist/ort-wasm-simd-threaded.mjs "$D"/ort/package/dist/ort-wasm-simd-threaded.wasm web/vendor/
cp "$D/dino.onnx" web/vendor/dinov2-small-q8.onnx
P="$D/venv/bin/python"
[ -s "$D/v3.npz" ] || { for s in 0 1 2 3; do $P pipeline/embed_contest.py "$D" "$D/sample.zip" "$D/cal" $s "$D/v$s.npz" & done; wait; for s in 0 1 2 3; do [ -s "$D/v$s.npz" ] || exit 1; done; }
[ -s "$D/owners.npz" ] || $P pipeline/embed_owners.py "$D"
[ -s "$D/edits.npz" ] || $P pipeline/embed_edits.py "$D"
$P pipeline/wait_model.py "$D" results/contest_wait.json; $P pipeline/evaluate_contest.py "$D" results; cp results/gate.json web/
python3 pipeline/funding.py results/funding.json; $P pipeline/build_pool.py "$D" web pipeline/demo_animals.json; $P tests/make_photos.py "$D" pipeline/demo_animals.json
