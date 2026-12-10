#!/usr/bin/env bash
set -euo pipefail
engine=$(realpath "${1:?pass the Sculta native CLI}")
input=$(realpath "${2:?pass the native results directory}")
mkdir -p "${3:?pass the output directory}"
output=$(realpath "$3")
for case in bores_240 intersecting_bores_240 curved_sweep_100 dense_irregular; do
    "$engine" eval --strict --scene --view iso --size 640 \
        --render "$output/$case.png" --out "$output/$case.glb" "$input/$case/input.sculta" \
        > "$output/$case.render.log" 2>&1
done
