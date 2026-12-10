#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
forma_bin="${SCULTA_BIN:-forma}"
src=experiments/mechanical
out=public/assets/mechanical
mkdir -p "$out"

cp "$src/gearbox.sculta" "$out/gearbox.sculta"
cat "$src/gearbox.sculta" "$src/exploded.suffix.sculta" > "$out/gearbox-exploded.sculta"
for model in gearbox gearbox-exploded; do
  "$forma_bin" eval --strict --scene --json --out "$out/$model.glb" \
    --render "$out/$model.png" --size 900 --view iso "$out/$model.sculta" > "$src/$model.native.json"
done
cat "$src/gearbox.sculta" "$src/measure.suffix.sculta" | "$forma_bin" eval --strict --scene --json > "$src/measure.native.json"
"$forma_bin" eval --strict --scene --json --out "$out/gearbox.step" "$src/gearbox.sculta" > "$src/step.native.json"
"$forma_bin" eval --strict --scene --json --out "$out/gearbox.stl" "$src/gearbox.sculta" > "$src/stl.native.json"
