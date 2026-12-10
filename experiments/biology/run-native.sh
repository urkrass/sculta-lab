#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
sculta_cli="${SCULTA_CLI:-forma}"
assets=public/assets/biology
records=experiments/biology
mkdir -p "$assets"
node "$records/write-sources.mjs"
for id in dna cell vascular epithelium scaffold vascular-fusion scaffold-tortuous scaffold-foam; do
  "$sculta_cli" eval --scene --strict --json --out "$assets/$id.glb" \
    --render "$assets/$id.png" --view iso --size 800 "$assets/$id.sculta" > "$records/$id.native.json"
done
for id in scaffold scaffold-tortuous; do
  { cat "$assets/$id.sculta"; printf 'section(scaffold,0)\n'; } |
    "$sculta_cli" eval --strict --json > "$records/$id.section.json"
done
node "$records/audit-glb.mjs"
