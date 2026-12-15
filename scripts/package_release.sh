#!/usr/bin/env bash
# Mengemas hasil `cargo leptos build --release` menjadi arsip rilis mandiri
# yang dapat dijalankan tanpa Rust maupun cargo-leptos.
#
# Pemakaian: bash scripts/package_release.sh [versi]
set -euo pipefail

cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:$PATH"

VERSION="${1:-v1.4.0}"
ARCH="$(uname -m)"
OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
NAME="gdss-siem-${VERSION}-${OS}-${ARCH}"
STABLE_NAME="gdss-siem-${OS}-${ARCH}"
STAGE="dist/${NAME}"

if [ ! -x target/release/gdss-siem ] || [ ! -d target/site/pkg ]; then
  echo "→ Membangun target release..."
  cargo leptos build --release
fi

mkdir -p dist
rm -rf "$STAGE" \
  "dist/${NAME}.tar.gz" "dist/${NAME}.tar.gz.sha256" \
  "dist/${STABLE_NAME}.tar.gz" "dist/${STABLE_NAME}.tar.gz.sha256"
mkdir -p "$STAGE/scripts" "$STAGE/data" "$STAGE/docs"

cp target/release/gdss-siem "$STAGE/gdss-siem"
strip "$STAGE/gdss-siem" 2>/dev/null || true
chmod +x "$STAGE/gdss-siem"

cp -r target/site "$STAGE/site"
cp data/gdss_seed.json "$STAGE/data/gdss_seed.json"
cp firebase.json .firebaserc firestore.rules README.md LICENSE run.sh setup.sh "$STAGE/"
cp run.sh "$STAGE/start.sh"
chmod +x "$STAGE/run.sh" "$STAGE/setup.sh" "$STAGE/start.sh"
cp scripts/seed_emulator.py "$STAGE/scripts/"

for df in \
  docs/Laporan-Lengkap-GDSS-SIEM.pdf \
  docs/Laporan-Lengkap-GDSS-SIEM.docx \
  docs/Perhitungan-GDSS-SIEM.xlsx \
  docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx \
  docs/Presentasi-GDSS-SIEM-AI.pptx \
  docs/Presentasi-GDSS-SIEM-AI.pdf \
  docs/RANCANGAN.md \
  docs/LAPORAN-DAN-TANYA-JAWAB.md \
  docs/AUDIT-DAN-ANALISA-E2E.md; do
  if [ -f "$df" ]; then
    cp "$df" "$STAGE/docs/"
  fi
done
if [ -d docs/visio-preview ]; then
  cp -r docs/visio-preview "$STAGE/docs/visio-preview"
fi

(
  cd dist
  tar -czf "${NAME}.tar.gz" "${NAME}"
  cp "${NAME}.tar.gz" "${STABLE_NAME}.tar.gz"
  HASH="$(sha256sum "${NAME}.tar.gz" | awk '{print $1}')"
  echo "${HASH}  ${NAME}.tar.gz" > "${NAME}.tar.gz.sha256"
  echo "${HASH}  ${STABLE_NAME}.tar.gz" > "${STABLE_NAME}.tar.gz.sha256"
)

echo "✓ Paket rilis dibuat: dist/${NAME}.tar.gz (+ alias stabil dist/${STABLE_NAME}.tar.gz)"
cat "dist/${NAME}.tar.gz.sha256"
