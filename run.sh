#!/usr/bin/env bash
# Runner satu perintah untuk GDSS SIEM (Auto-Sync Firebase Emulator / Mirror Lokal Terpadu + Server Web).
#
# Pemakaian:
#   ./run.sh               # jalankan aplikasi siap demo (auto-seed bila pertama kali)
#   ./run.sh --contoh      # muat 3/3 penilaian contoh (siap CISO klik Voting Borda)
#   ./run.sh --konsensus   # muat 3/3 penilaian + hasil konsensus selesai (Wazuh terpilih)
#   ./run.sh --reset       # kosongkan penilaian ke 0/3 (demo input dari nol)
#   ./run.sh --offline     # jalankan instan tanpa Java / Firebase CLI (Mirror Lokal Terpadu)
#   ./run.sh --eval        # cetak tabel audit perhitungan ROC + SAW + Borda di terminal
#   ./run.sh --release     # jalankan biner release yang teroptimasi
set -euo pipefail

cd "$(dirname "$0")"
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"
export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:--Xms16m -Xmx160m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:CICompilerCount=1 -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=32m -XX:MaxMetaspaceSize=96m -Xss512k}"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; MAGENTA='\033[0;35m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { printf "${GREEN}✓${NC} %s\n" "$1"; }
info() { printf "${YELLOW}→${NC} %s\n" "$1"; }
warn() { printf "${MAGENTA}!${NC} %s\n" "$1"; }
fail() { printf "${RED}✗${NC} %s\n" "$1"; exit 1; }

SCENARIO_ENV=""
APP_ARGS=()
OFFLINE_MODE=0
EVAL_MODE=0
RELEASE_MODE=0

for arg in "$@"; do
  case "$arg" in
    --reset)       SCENARIO_ENV="kosong";      APP_ARGS+=("--reset") ;;
    --contoh)      SCENARIO_ENV="siap_voting"; APP_ARGS+=("--contoh") ;;
    --konsensus)   SCENARIO_ENV="konsensus";   APP_ARGS+=("--konsensus") ;;
    --offline|--no-emulator) OFFLINE_MODE=1;   APP_ARGS+=("--offline") ;;
    --eval|--audit) EVAL_MODE=1 ;;
    --release)     RELEASE_MODE=1 ;;
    -h|--help)
      sed -n '2,11p' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *) fail "Argumen tidak dikenal: $arg (gunakan --help)" ;;
  esac
done

HAS_ROOT_BIN=0
HAS_TARGET_BIN=0
[ -x "./gdss-siem" ] && [ -d "./site/pkg" ] && HAS_ROOT_BIN=1
[ -x "./target/release/gdss-siem" ] && [ -d "./target/site/pkg" ] && HAS_TARGET_BIN=1
if [ "$HAS_ROOT_BIN" -eq 1 ] || [ "$HAS_TARGET_BIN" -eq 1 ]; then
  RELEASE_MODE=1
fi

if [ "$EVAL_MODE" -eq 1 ]; then
  if [ "$HAS_ROOT_BIN" -eq 1 ]; then exec ./gdss-siem --eval; fi
  if [ "$HAS_TARGET_BIN" -eq 1 ]; then exec ./target/release/gdss-siem --eval; fi
  exec cargo run --features ssr -- --eval
fi

if [ "$RELEASE_MODE" -eq 0 ] && ! command -v cargo-leptos &>/dev/null; then
  info "cargo-leptos belum tersedia, menjalankan setup.sh..."
  bash ./setup.sh
fi

export FIREBASE_PROJECT_ID="${FIREBASE_PROJECT_ID:-demo-gdss-siem}"
export FIREBASE_API_KEY="${FIREBASE_API_KEY:-demo-key}"
export LEPTOS_SITE_ADDR="${LEPTOS_SITE_ADDR:-127.0.0.1:3000}"
if [ -n "$SCENARIO_ENV" ]; then
  export GDSS_INIT_SCENARIO="$SCENARIO_ENV"
fi

EMU_PID=""
EMU_ACTIVE=0
cleanup() {
  if [ -n "$EMU_PID" ] && kill -0 "$EMU_PID" 2>/dev/null; then
    echo ""
    info "Menghentikan Firebase Emulator (PID $EMU_PID)..."
    kill "$EMU_PID" 2>/dev/null || true
    wait "$EMU_PID" 2>/dev/null || true
  fi
}
trap cleanup INT TERM EXIT

port_siap() {
  if command -v python3 &>/dev/null; then
    python3 - "$1" "$2" <<'PY'
import socket, sys
s = socket.socket()
s.settimeout(0.5)
try:
    s.connect((sys.argv[1], int(sys.argv[2])))
    sys.exit(0)
except OSError:
    sys.exit(1)
PY
  else
    (echo >/dev/tcp/"$1"/"$2") >/dev/null 2>&1
  fi
}

if [ "$OFFLINE_MODE" -eq 0 ]; then
  if command -v firebase &>/dev/null && command -v java &>/dev/null; then
    export FIREBASE_AUTH_EMULATOR_HOST="${FIREBASE_AUTH_EMULATOR_HOST:-127.0.0.1:9099}"
    export FIRESTORE_EMULATOR_HOST="${FIRESTORE_EMULATOR_HOST:-127.0.0.1:8088}"

    if port_siap 127.0.0.1 8088 && port_siap 127.0.0.1 9099; then
      ok "Firebase Emulator sudah aktif di 127.0.0.1:8088 & 127.0.0.1:9099"
      EMU_ACTIVE=1
    else
      info "Menyalakan Firebase Emulator (Auth :9099, Firestore :8088, UI :4000)..."
      firebase emulators:start --project "$FIREBASE_PROJECT_ID" > .firebase-emulator.log 2>&1 &
      EMU_PID=$!
      for _ in $(seq 1 90); do
        if ! kill -0 "$EMU_PID" 2>/dev/null; then
          break
        fi
        if port_siap 127.0.0.1 8088 && port_siap 127.0.0.1 9099; then
          EMU_ACTIVE=1
          break
        fi
        sleep 1
      done
      if [ "$EMU_ACTIVE" -eq 1 ]; then
        ok "Firebase Emulator siap (sinkronisasi data ditangani otomatis oleh server Rust)"
      else
        warn "Firebase Emulator tidak dapat dinyalakan — beralih otomatis ke Firestore Mirror Lokal Terpadu!"
        OFFLINE_MODE=1
      fi
    fi
  else
    warn "Java atau Firebase CLI belum tersedia — menjalankan otomatis dalam mode Firestore Mirror Lokal Terpadu!"
    OFFLINE_MODE=1
  fi
fi

if [ "$OFFLINE_MODE" -eq 1 ]; then
  export GDSS_OFFLINE=1
  unset FIREBASE_AUTH_EMULATOR_HOST FIRESTORE_EMULATOR_HOST || true
  ok "Mode Firestore Mirror Lokal Terpadu aktif"
fi

echo ""
printf "${CYAN}============================================================${NC}\n"
printf "  Aplikasi Web GDSS : ${GREEN}http://%s${NC}\n" "$LEPTOS_SITE_ADDR"
if [ "$EMU_ACTIVE" -eq 1 ]; then
  printf "  Firebase UI Live  : ${GREEN}http://127.0.0.1:4000${NC}\n"
else
  printf "  Mesin Database    : ${YELLOW}Firestore Mirror Lokal Terpadu (data/)${NC}\n"
fi
printf "  Akun Demo (1-Klik tersedia langsung di halaman Login):\n"
printf "    • CISO (Lvl 3)  : ciso@gdss-siem.test     / ciso-gdss-2026\n"
printf "    • SOC  (Lvl 2)  : soc@gdss-siem.test      / soc-gdss-2026\n"
printf "    • Net  (Lvl 1)  : netadmin@gdss-siem.test / netadmin-gdss-2026\n"
printf "  Tekan Ctrl+C untuk menghentikan server.\n"
printf "${CYAN}============================================================${NC}\n\n"

if [ "$RELEASE_MODE" -eq 1 ]; then
  if [ "$HAS_ROOT_BIN" -eq 1 ]; then
    LEPTOS_ENV=PROD LEPTOS_SITE_ROOT=site LEPTOS_SITE_PKG_DIR=pkg ./gdss-siem "${APP_ARGS[@]}"
  else
    if [ "$HAS_TARGET_BIN" -eq 0 ]; then
      info "Membangun versi release..."
      cargo leptos build --release
    fi
    LEPTOS_ENV=PROD LEPTOS_SITE_ROOT=target/site LEPTOS_SITE_PKG_DIR=pkg ./target/release/gdss-siem "${APP_ARGS[@]}"
  fi
else
  cargo leptos serve
fi
