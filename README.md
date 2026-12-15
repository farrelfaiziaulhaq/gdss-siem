# Ruang Keputusan SIEM — GDSS Pemilihan SIEM untuk Tim SOC

[![CI](https://github.com/farrelfaiziaulhaq/gdss-siem/actions/workflows/ci.yml/badge.svg)](https://github.com/farrelfaiziaulhaq/gdss-siem/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/farrelfaiziaulhaq/gdss-siem)](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20%7C%20Linux-0078D4)](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest)
[![Rust](https://img.shields.io/badge/Full--Stack-Rust%20Leptos%200.8%20SSR%2BWASM-D47432)](src/)
[![Database](https://img.shields.io/badge/Database-Firebase%20%2B%20Local%20Mirror%20Auto--Sync-FFCA28)](src/firebase.rs)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Group Decision Support System (GDSS)** berbasis web untuk memilih solusi *Security Information and Event Management* (SIEM) dan alat monitoring jaringan bagi tim *Security Operation Center* (SOC).

Dibangun dengan **Rust (`Leptos 0.8` Full-Stack: `Axum` SSR + WebAssembly Hydrate)** dan **Dual-Engine Database (`Firebase Auth + Cloud Firestore` yang tersinkronisasi otomatis dua arah dengan `Firestore Mirror Lokal Terpadu`)** untuk **Proyek Akhir / Penilaian UAS Mata Kuliah Praktikum Sistem Informasi** (Dosen Pengampu: Ibu Ashri Shabrina Afrah, M.T.).

> **Sekali Run Langsung Jalan & Siap Demo (Zero Manual Setup):** Seluruh data akun *decision maker*, kriteria, rubrik skala 1–5, kandidat SIEM, matriks simulasi global, **Laporan Lengkap (`.pdf` & `.docx`)**, diagram **Microsoft Visio E2E (`.vsdx`)**, workbook **Excel (`.xlsx` 597 rumus — Metode Borda Modul 7 GDSS)**, serta **Slide Presentasi (`.pptx` & `.pdf`)** telah disatukan penuh di repositori dan paket rilis. Setiap anggota kelompok yang menjalankan proyek langsung memperoleh data dan tampilan global yang **100% identik** tanpa konfigurasi manual.

---

## Unduh Cepat & Navigasi Seluruh Artefak UAS (1 Klik)

| Komponen / Paket Siap Pakai | Tautan Langsung | Keterangan |
|---|---|---|
| **Paket Rilis Windows 10/11 (`x86_64`)** | [**Download `gdss-siem-windows-x86_64.zip`**](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest/download/gdss-siem-windows-x86_64.zip) | **Tanpa install Rust!** Extract All -> klik dua kali **`start.bat`** -> database & web langsung buka di `http://127.0.0.1:3000`. |
| **Paket Rilis Linux (`x86_64`)** | [**Download `gdss-siem-linux-x86_64.tar.gz`**](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest/download/gdss-siem-linux-x86_64.tar.gz) | `tar -xzf gdss-siem-linux-x86_64.tar.gz && cd gdss-siem-*-linux-x86_64 && ./start.sh` |
| **Laporan Lengkap Proyek Akhir (`.pdf` & `.docx`)** | **[`docs/Laporan-Lengkap-GDSS-SIEM.pdf`](docs/Laporan-Lengkap-GDSS-SIEM.pdf)** <br/>📝 [`docs/Laporan-Lengkap-GDSS-SIEM.docx`](docs/Laporan-Lengkap-GDSS-SIEM.docx) | **Laporan akademik lengkap Bab 1–8** (Latar Belakang, Kriteria, Bobot ROC, Alternatif, Metode & Revisi Borda Modul 7, Database/ERD, Halaman Home, Progress & Screenshot E2E asli). |
| **Diagram Microsoft Visio Audit E2E (`.vsdx`)** | **[`docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx`](docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx)** <br/>📘 [`docs/AUDIT-DAN-ANALISA-E2E.md`](docs/AUDIT-DAN-ANALISA-E2E.md) | **4 Halaman Visio OpenXML** (*Swimlane E2E*, *DFD Level 0 & 1*, *ERD Cloud Firestore*, & *Peta Audit Matematis/RBAC*) + pratinjau vektor `.svg`. |
| **Workbook Audit Rumus Excel (`.xlsx`)** | **[`docs/Perhitungan-GDSS-SIEM.xlsx`](docs/Perhitungan-GDSS-SIEM.xlsx)** | **7 Sheet interaktif dengan 597 rumus dinamis** (ROC, normalisasi & matriks terbobot SAW 3 DM, **Metode Borda Modul 7 GDSS: Bobot 5..1, Poin & Nilai Borda**, & grafik). |
| **Slide Presentasi Siap Sidang** | **[`docs/Presentasi-GDSS-SIEM-AI.pptx`](docs/Presentasi-GDSS-SIEM-AI.pptx)** <br/>📄 [`docs/Presentasi-GDSS-SIEM-AI.pdf`](docs/Presentasi-GDSS-SIEM-AI.pdf) | 14 slide presentasi lengkap beserta alur penjelasan masalah, metode, arsitektur, dan skenario demo. |
| **Rancangan Akademik & Panduan Q&A Dosen** | **[`docs/RANCANGAN.md`](docs/RANCANGAN.md)** <br/>🎤 [`docs/LAPORAN-DAN-TANYA-JAWAB.md`](docs/LAPORAN-DAN-TANYA-JAWAB.md) | Laporan lengkap Bab 1–7 (referensi BSSN, PDNS 2, jurnal ber-DOI) + daftar tanya-jawab sidang & lokasi bukti kode. |
| **Database Master Terpadu** | **[`data/gdss_seed.json`](data/gdss_seed.json)** | Sumber data tunggal (*single source of truth*) yang juga tertanam langsung di dalam binary aplikasi (`include_str!`). |

---

## Daftar Isi

1. [Cara Paling Mudah: Jalankan Paket Release (Tanpa Install Rust)](#1-cara-paling-mudah-jalankan-paket-release-tanpa-install-rust)
2. [Jalankan dari Source Code Git (Windows & Linux)](#2-jalankan-dari-source-code-git-windows--linux)
3. [Akun Demo (3 Decision Maker) & Kontrol Skenario 1-Klik](#3-akun-demo-3-decision-maker--kontrol-skenario-1-klik)
4. [Analisa & Audit Sistem End-to-End (Diagram Microsoft Visio)](#4-analisa--audit-sistem-end-to-end-diagram-microsoft-visio)
5. [Demo Visual Antarmuka Aplikasi (End-to-End)](#5-demo-visual-antarmuka-aplikasi-end-to-end)
6. [Bukti Pemenuhan 5 Ketentuan UAS & Verifikasi Perhitungan](#6-bukti-pemenuhan-5-ketentuan-uas--verifikasi-perhitungan)
7. [Struktur Repositori & CI/CD Multi-Platform](#7-struktur-repositori--cicd-multi-platform)

---

## 1. Cara Paling Mudah: Jalankan Paket Release (Tanpa Install Rust)

Rekomendasi tercepat untuk seluruh anggota kelompok saat latihan maupun saat penilaian UAS di kelas:

### A. Windows 10 / 11 (`x86_64`)

1. Unduh langsung **[`gdss-siem-windows-x86_64.zip`](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest/download/gdss-siem-windows-x86_64.zip)** dari halaman **[GitHub Releases Terbaru](https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest)**.
2. Klik kanan berkas `.zip` -> pilih **Extract All...**
3. Buka folder hasil ekstrak, lalu **klik dua kali `start.bat`**:
   - Bila Java >= 21 & Firebase CLI tersedia, skrip otomatis menyalakan **Firebase Emulator Suite (`Auth :9099`, `Firestore :8088`, `UI :4000`)** dan server Rust menyinkronkan seluruh akun serta data awal secara otomatis.
   - Bila laptop tidak memiliki Java / Node.js / internet (misalnya di ruang kelas *offline*), aplikasi **otomatis beralih tanpa galat ke *Firestore Mirror Lokal Terpadu*** dalam `< 1 detik` dengan fungsi & data yang **100% sama persis**!
   - Browser otomatis terbuka ke **`http://127.0.0.1:3000`**.

Peluncur `.bat` siap klik lainnya yang sudah tersedia di dalam folder:
- **`start.bat`** : menjalankan aplikasi siap demo (data sesi tersimpan otomatis di `data/runtime_firestore_mirror.json`).
- **`demo-siap-voting.bat`** : memuat 3/3 penilaian *decision maker* sehingga Anda cukup klik **Masuk Cepat CISO** lalu tekan **Proses voting Borda**.
- **`demo-hasil-konsensus.bat`** : memuat sesi lengkap hingga konsensus selesai (**Wazuh terpilih: Nilai Borda 0,3269 / Poin 1195,07**) agar halaman `/hasil` & matriks audit 4 desimal langsung siap ditunjukkan.
- **`reset-data.bat`** : mereset sesi ke `0/3 menilai` untuk mendemonstrasikan pengisian dari nol.
- **`start-offline.bat`** : peluncur instan `< 1 detik` memakai *Firestore Mirror Lokal Terpadu* tanpa menyalakan emulator Java.
- **`cek-audit-perhitungan.bat`** : mencetak laporan audit matematis lengkap (ROC + SAW 3 DM + Borda + *Tie-Break*) di jendela terminal.

### B. Linux (`x86_64`)

```bash
curl -fL https://github.com/farrelfaiziaulhaq/gdss-siem/releases/latest/download/gdss-siem-linux-x86_64.tar.gz | tar -xz
cd gdss-siem-*-linux-x86_64
./start.sh
```

Opsi tambahan: `./start.sh --contoh` (3/3 siap voting), `./start.sh --konsensus` (hasil lengkap), `./start.sh --reset` (0/3 dari nol), `./start.sh --offline` (mode instan tanpa Java/Firebase CLI), atau `./start.sh --eval` (audit terminal).

---

## 2. Jalankan dari Source Code Git (Windows & Linux)

```powershell
# Windows (PowerShell / File Explorer)
git clone https://github.com/farrelfaiziaulhaq/gdss-siem.git
cd gdss-siem

# Klik dua kali run.bat di File Explorer, ATAU jalankan di PowerShell:
.\run.ps1
```

```bash
# Linux (Bash)
git clone https://github.com/farrelfaiziaulhaq/gdss-siem.git
cd gdss-siem
./run.sh
```

| Skenario Eksekusi | Perintah Windows | Perintah Linux |
|---|---|---|
| Jalankan normal (siap demo) | `.\run.ps1` *(atau klik `run.bat`)* | `./run.sh` |
| Muat 3/3 penilaian (siap voting CISO) | `.\run.ps1 -Contoh` *(atau `demo-siap-voting.bat`)* | `./run.sh --contoh` |
| Muat hasil konsensus lengkap | `.\run.ps1 -Konsensus` *(atau `demo-hasil-konsensus.bat`)* | `./run.sh --konsensus` |
| Reset ke 0/3 penilai (input dari nol) | `.\run.ps1 -Reset` *(atau `reset-data.bat`)* | `./run.sh --reset` |
| Mode instan tanpa emulator Java | `.\run.ps1 -Offline` *(atau `start-offline.bat`)* | `./run.sh --offline` |
| Cetak tabel audit matematis CLI | `.\run.ps1 -Eval` *(atau `cek-audit-perhitungan.bat`)* | `./run.sh --eval` |
| Kemas bundel rilis mandiri | `.\scripts\package_release.ps1` | `bash scripts/package_release.sh` |

---

## 3. Akun Demo (3 Decision Maker) & Kontrol Skenario 1-Klik

Ketiga jabatan memiliki akun terpisah dengan jenjang otorisasi berurutan:

| Level | Jabatan | Email | Kata Sandi | Wewenang di Sistem |
|:---:|---|---|---|---|
| **3 (Tertinggi)** | **CISO** | `ciso@gdss-siem.test` | `ciso-gdss-2026` | Menilai secara individual **dan** mengeksekusi **Voting Borda** setelah 3/3 DM selesai |
| **2** | **SOC Analyst** | `soc@gdss-siem.test` | `soc-gdss-2026` | Menilai secara individual & mengakses hasil/audit pascakonsensus |
| **1** | **Network Admin** | `netadmin@gdss-siem.test` | `netadmin-gdss-2026` | Menilai secara individual & mengakses hasil/audit pascakonsensus |

Kemudahan presentasi langsung di antarmuka web:
- Pada halaman **`/login`**, tersedia tombol **`Masuk Cepat`** di samping tiap akun demo serta 3 tombol prasetel sesi langsung (**`0/3 Mulai dari Nol`**, **`3/3 Siap Voting`**, dan **`Hasil Konsensus`**) yang langsung memperbarui database tanpa perlu me-*restart* terminal.
- Pada halaman **`/penilaian`** (selama sesi belum dikunci), tersedia tombol **`Muat nilai acuan {Jabatan}`** agar pengisian 25 skor saat demo langsung dari nol dapat dilakukan dalam 1 klik lalu dimodifikasi secara *live* di depan dosen.

---

## 4. Analisa & Audit Sistem End-to-End (Diagram Microsoft Visio)

Berkas master **[`docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx`](docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx)** memuat 4 halaman diagram analisa sistem dan audit *end-to-end* (penjelasan rinci tersedia di **[`docs/AUDIT-DAN-ANALISA-E2E.md`](docs/AUDIT-DAN-ANALISA-E2E.md)**):

### 4.1 Cross-Functional Swimlane End-to-End (`01_Swimlane_Alur_E2E`)
![Swimlane Alur E2E](docs/visio-preview/01_swimlane_alur_e2e.svg)

### 4.2 Data Flow Diagram — Konteks Level 0 & DFD Level 1 (`02_DFD_Konteks_dan_Level_1`)
![DFD Konteks dan Level 1](docs/visio-preview/02_dfd_konteks_dan_level_1.svg)

### 4.3 Entity-Relationship Diagram & Skema Cloud Firestore (`03_ERD_dan_Skema_Database`)
![ERD dan Skema Database](docs/visio-preview/03_erd_dan_skema_database.svg)

### 4.4 Peta Audit 5 Ketentuan UAS, Keamanan RBAC & Verifikasi Hitungan (`04_Audit_Matematis_dan_RBAC`)
![Peta Audit Matematis dan RBAC](docs/visio-preview/04_audit_matematis_dan_rbac.svg)

---

## 5. Demo Visual Antarmuka Aplikasi (End-to-End)

| 1. Halaman Masuk & Panel Demo 1-Klik (`/login`) | 2. Beranda Siap Voting CISO (`/`) |
|---|---|
| ![Halaman Login](docs/e2e-live/01_login.png) | ![Beranda Siap Voting](docs/e2e-live/02_beranda_siap_voting_ciso.png) |

| 3. Beranda Konsensus Mode Gelap (`/`) | 4. Beranda Konsensus Mode Terang (`/`) |
|---|---|
| ![Beranda Gelap](docs/e2e-live/04_beranda_konsensus_dark.png) | ![Beranda Terang](docs/e2e-live/05_beranda_konsensus_light.png) |

| 5. Hasil Konsensus Metode Borda Modul 7 (`/hasil`) | 6. Audit Matematis Lengkap 4 Desimal (`/hasil`) |
|---|---|
| ![Tabel Borda Modul 7](docs/e2e-live/07_tabel_borda_modul7_detail.png) | ![Audit Matematis](docs/e2e-live/09_hasil_audit_matematis_4desimal.png) |

---

## 6. Bukti Pemenuhan 5 Ketentuan UAS & Verifikasi Perhitungan

| No | Ketentuan Proyek Akhir | Status | Lokasi Bukti Implementasi |
|:---:|---|:---:|---|
| **1** | **Tema bebas (dipilih kelompok)** | **Terpenuhi** | Pemilihan SIEM / Monitoring Jaringan untuk Tim SOC berdasarkan data LKj BSSN 2025 & kronologi insiden PDNS 2 ([`docs/RANCANGAN.md`](docs/RANCANGAN.md)). |
| **2** | **Minimal 3 decision maker** | **Terpenuhi** | 3 jabatan berjenjang: **CISO** (`level: 3`), **SOC Analyst** (`level: 2`), **Network Admin** (`level: 1`) pada [`data/gdss_seed.json`](data/gdss_seed.json) & [`src/model.rs`](src/model.rs). |
| **3** | **Berbentuk website dengan 3 akun pengguna** | **Terpenuhi** | Web Full-Stack Leptos 0.8 (SSR Axum + WASM) dengan autentikasi per akun dan cookie sesi `HttpOnly` ([`src/firebase.rs`](src/firebase.rs), [`src/api.rs`](src/api.rs)). |
| **4** | **Penilaian individual, lalu konsensus Metode Voting dari akun jabatan tertinggi** | **Terpenuhi** | Penilaian individual **ROC + SAW** (`kirim_penilaian`), konsensus **Voting Borda** (`proses_konsensus`) yang divalidasi di server khusus `user.level == tertinggi.level`. |
| **5** | **Semua decision maker dapat melihat hasil konsensus** | **Terpenuhi** | Rute `/` dan `/hasil` beserta 4 tabel pembuktian matematis 4 desimal terbuka bagi ketiga akun DM begitu konsensus ditetapkan. |

### Ringkasan Hasil Simulasi Global (Metode Borda Modul 7 GDSS — 100% Identik Rust, Web `/hasil` & 597 Rumus Excel)

Bobot Borda (Tabel 1 Modul 7, $m = 5$): **Rank #1 = 5, Rank #2 = 4, Rank #3 = 3, Rank #4 = 2, Rank #5 = 1**. Setiap sel Ranking menampung akumulasi Skor Preferensi SAW (skala 0–100) dari seluruh DM pada posisi ranking tersebut.

| # | Alternatif | Rank 1 (`×5`) | Rank 2 (`×4`) | Rank 3 (`×3`) | Rank 4 (`×2`) | Rank 5 (`×1`) | Poin Borda | Nilai Borda |
|:---:|---|---:|---:|---:|---:|---:|---:|---:|
| **1** | **Wazuh (`A1`)** | `191,73` | `0` | `78,80` | `0` | `0` | **1195,07** | **0,3269** *(Terpilih)* |
| **2** | **Splunk Enterprise Security (`A2`)** | `0` | `166,75` | `0` | `78,27` | `0` | **823,53** | **0,2253** |
| **3** | **Zabbix (`A4`)** | `80,80` | `0` | `72,67` | `65,75` | `0` | **753,50** | **0,2061** |
| **4** | **Elastic Security / ELK (`A3`)** | `0` | `79,00` | `81,03` | `66,90` | `0` | **692,90** | **0,1895** |
| **5** | **PRTG Network Monitor (`A5`)** | `0` | `0` | `0` | `0` | `190,96` | **190,96** | **0,0522** |
| **Σ** | **Total** | — | — | — | — | — | **3655,96** | **1,0000** |

---

## 7. Struktur Repositori & CI/CD Multi-Platform

```text
gdss-siem/
├── run.bat / run.ps1                 # Runner 1-klik Windows (auto-sync Firebase / Mirror Lokal)
├── demo-siap-voting.bat              # Peluncur 1-klik skenario 3/3 DM selesai (siap voting CISO)
├── demo-hasil-konsensus.bat          # Peluncur 1-klik skenario konsensus selesai (Wazuh 0,3269)
├── reset-data.bat                    # Peluncur 1-klik reset 0/3 DM (mulai dari nol)
├── start-offline.bat                 # Peluncur instan <1 detik tanpa emulator Java
├── cek-audit-perhitungan.bat         # Peluncur verifikasi tabel audit matematis di terminal
├── run.sh / setup.sh / setup.ps1     # Runner & setup otomatis lintas OS (Windows & Linux)
├── data/
│   └── gdss_seed.json                # Master database terpadu (juga tertanam di dalam binary)
├── src/
│   ├── main.rs                       # Server HTTP Axum + CLI flags (--contoh, --konsensus, --eval)
│   ├── lib.rs                        # Entry point hidrasi WASM di browser
│   ├── model.rs                      # Tipe data bersama SSR & WASM
│   ├── gdss.rs                       # Mesin murni ROC, SAW, Borda Modul 7 + 5 unit test
│   ├── firebase.rs                   # Dual-Engine: Firebase Auth/Firestore + Mirror Lokal Terpadu
│   ├── api.rs                        # Server Functions Leptos, validasi RBAC & prasetel skenario
│   └── app.rs                        # Antarmuka Web + Diagram Visual E2E + Tabel Audit 4 Desimal
├── style/main.css                    # Desain Dark Obsidian Spotlight & Sky-Glass (WCAG AA, >=44px)
├── scripts/
│   ├── generate_visio.py             # Generator berkas Microsoft Visio (.vsdx) 4 halaman + SVG
│   ├── generate_excel.py             # Generator workbook Excel 7 sheet (597 rumus Modul 7)
│   ├── generate_laporan.py           # Generator Laporan Lengkap PDF & DOCX (anti-slop)
│   ├── e2e_capture_modul7.py         # Uji E2E Playwright & tangkapan layar asli Modul 7
│   ├── seed_emulator.py              # Utilitas CLI seed Firebase Emulator dari data/gdss_seed.json
│   └── package_release.ps1 / .sh     # Pengemas rilis mandiri Windows (.zip) & Linux (.tar.gz)
└── docs/
    ├── Laporan-Lengkap-GDSS-SIEM.pdf / .docx # Laporan akademik lengkap Bab 1–8 + screenshot E2E
    ├── Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx  # Berkas Microsoft Visio 4 halaman E2E
    ├── AUDIT-DAN-ANALISA-E2E.md              # Laporan audit total & analisa sistem E2E
    ├── Perhitungan-GDSS-SIEM.xlsx            # Workbook Excel 597 rumus dinamis (Modul 7)
    ├── Presentasi-GDSS-SIEM-AI.pptx / .pdf   # Slide presentasi siap sidang
    ├── RANCANGAN.md                          # Dokumen akademik Bab 1–7
    ├── LAPORAN-DAN-TANYA-JAWAB.md            # Peta bukti kode & panduan tanya-jawab dosen
    ├── visio-preview/                        # Pratinjau vektor SVG keempat halaman Visio
    └── e2e-live/                             # Bukti tangkapan layar verifikasi E2E browser
```

## Lisensi

Dirilis di bawah lisensi [MIT](LICENSE).
