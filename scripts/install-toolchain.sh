#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
install_dir="${SCULTA_TOOLCHAIN_DIR:-$(dirname "$root")/sculta-toolchain}"
upstream="${SCULTA_SOURCE_DIR:-$(dirname "$root")/sculta-upstream}"
native_commit=48d3a9879a6b3662c47b7647edee0e91d1ef3d6c
npm_commit=c2d1aa94b5be42c4445678d0114efd30eaaed51a
native_sha=e6d845b1abe43d9f451cdbc8d310b336783b13895e4e7dd2a5cb284b6d88067b
archive_sha=28716daf052b2cbb61773b75af420fb7f5ccf04e3617fb230baa583d2966fcd4
wasm_sha=ecc2059dc9b40a2a5a0be4de0147a12227dbd45405714ecfccac6bb23f4513d3
build_mcp=false

verify_sha256() {
  local checker=(sha256sum)
  if ! command -v sha256sum >/dev/null 2>&1; then
    checker=(shasum -a 256)
  fi
  printf '%s  %s\n' "$1" "$2" | "${checker[@]}" -c -
}

if [[ "${1:-}" == "--with-native-mcp" && $# == 1 ]]; then
  build_mcp=true
elif [[ $# != 0 ]]; then
  printf 'Usage: %s [--with-native-mcp]\n' "$0" >&2
  exit 2
fi

mkdir -p "$install_dir"
if [[ ! -d "$upstream/.git" ]]; then
  git clone --no-checkout --filter=blob:none https://github.com/wrong-nebula/sculta.git "$upstream"
  git -C "$upstream" checkout --detach "$native_commit"
fi
if [[ "$(git -C "$upstream" rev-parse HEAD)" != "$native_commit" ]]; then
  printf 'Source checkout must be at %s. Use SCULTA_SOURCE_DIR to choose an isolated checkout.\n' "$native_commit" >&2
  exit 1
fi
git -C "$upstream" cat-file -e "$npm_commit^{commit}"

cp "$root"/research/interface/npm/package{,-lock}.json "$install_dir/"
npm ci --prefix "$install_dir" --ignore-scripts --no-audit --no-fund
verify_sha256 "$wasm_sha" "$install_dir/node_modules/sculta-3d/wasm/sculta.wasm"

if [[ "$(uname -s):$(uname -m)" == "Linux:x86_64" ]]; then
  archive="$install_dir/forma-linux-x86_64-musl.tar.gz"
  if [[ ! -f "$archive" ]]; then
    curl --fail --location --retry 2 --max-time 60 --silent --show-error \
      --output "$archive.part" \
      https://github.com/wrong-nebula/sculta/releases/download/v0.4.6/forma-linux-x86_64-musl.tar.gz
    mv "$archive.part" "$archive"
  fi
  verify_sha256 "$archive_sha" "$archive"
  tar -xzf "$archive" -C "$install_dir" forma
  verify_sha256 "$native_sha" "$install_dir/forma"
else
  cargo build --manifest-path "$upstream/Cargo.toml" --target-dir "$upstream/target" --release --locked -p forma-cli
  install -m 755 "$upstream/target/release/forma" "$install_dir/forma"
fi

if "$build_mcp"; then
  cargo build --manifest-path "$upstream/Cargo.toml" --target-dir "$upstream/target" --release --locked -p forma-mcp
  install -m 755 "$upstream/target/release/forma-mcp" "$install_dir/forma-mcp"
fi

"$install_dir/forma" version
"$install_dir/node_modules/.bin/sculta" version
printf 'Native source: %s\nnpm provenance gitHead: %s\n' "$native_commit" "$npm_commit"
printf 'SCULTA_BIN=%q\n' "$install_dir/forma"
