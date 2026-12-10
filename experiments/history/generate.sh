#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
forma_bin="${SCULTA_BIN:-forma}"
src=experiments/history
out=public/assets/history
mkdir -p "$out"

cp "$src/dropper.sculta" "$out/dropper.sculta"
for mode in section exploded; do
  cat "$src/dropper.sculta" "$src/$mode.suffix.sculta" > "$out/dropper-$mode.sculta"
done
for model in dropper dropper-section dropper-exploded; do
  "$forma_bin" eval --strict --scene --json --out "$out/$model.glb" \
    --render "$out/$model.png" --size 900 --view iso "$out/$model.sculta" > "$src/$model.native.json"
done
cat "$src/dropper.sculta" "$src/measure.suffix.sculta" | "$forma_bin" eval --strict --scene --json > "$src/measure.native.json"
"$forma_bin" eval --strict --scene --json --out "$out/dropper.step" "$src/dropper.sculta" > "$src/step.native.json"
