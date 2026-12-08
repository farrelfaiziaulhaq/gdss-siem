# Laporan Audit Total & Analisa Sistem End-to-End (Visio E2E)

**Proyek**: Ruang Keputusan SIEM — *Group Decision Support System* (GDSS) Pemilihan SIEM untuk Tim SOC  
**Mata Kuliah**: Praktikum Sistem Informasi (Proyek Akhir / Penilaian UAS)  
**Dosen Pengampu**: Ibu Ashri Shabrina Afrah, M.T.  
**Berkas Master Microsoft Visio (`.vsdx`)**: [`docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx`](Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx) *(4 Halaman OpenXML Visio 2013–2024+, dapat dibuka langsung di Microsoft Visio, Draw.io / diagrams.net, maupun LibreOffice Draw)*  
**Workbook Audit Rumus Excel (`.xlsx`)**: [`docs/Perhitungan-GDSS-SIEM.xlsx`](Perhitungan-GDSS-SIEM.xlsx) *(7 Sheet, 588 Rumus Dinamis)*

---

## Daftar Isi

1. [Ringkasan Eksekutif Audit End-to-End](#1-ringkasan-eksekutif-audit-end-to-end)
2. [Halaman 1 Visio — Cross-Functional Swimlane Alur End-to-End](#2-halaman-1-visio--cross-functional-swimlane-alur-end-to-end)
3. [Halaman 2 Visio — Data Flow Diagram (DFD Level 0 & Level 1)](#3-halaman-2-visio--data-flow-diagram-dfd-level-0--level-1)
4. [Halaman 3 Visio — ERD Konseptual & Skema Cloud Firestore](#4-halaman-3-visio--erd-konseptual--skema-cloud-firestore)
5. [Halaman 4 Visio — Peta Audit Kepatuhan UAS, Keamanan RBAC & Verifikasi Hitungan](#5-halaman-4-visio--peta-audit-kepatuhan-uas-keamanan-rbac--verifikasi-hitungan)
6. [Matriks Ketertelusuran Audit (Kode Rust ↔ Database ↔ Excel ↔ UI)](#6-matriks-ketertelusuran-audit-kode-rust--database--excel--ui)
7. [Arsitektur Dual-Engine Database (Sekali Run Jalan di Semua Laptop Kelompok)](#7-arsitektur-dual-engine-database-sekali-run-jalan-di-semua-laptop-kelompok)

---

## 1. Ringkasan Eksekutif Audit End-to-End

Seluruh komponen sistem **GDSS Pemilihan SIEM** telah diaudit secara menyeluruh dari hulu ke hilir (*end-to-end*), meliputi ketepatan rumus matematis, keamanan otorisasi berbasis jenjang jabatan (*Role-Based Access Control*), integrasi database tanpa konfigurasi manual, serta konsistensi tampilan antarmuka pengguna pada mode gelap, mode terang, desktop, dan ponsel.

| Dimensi Audit | Cakupan Pemeriksaan | Hasil Audit | Bukti Artefak |
|---|---|:---:|---|
| **Kepatuhan 5 Syarat UAS** | Tema SOC/SIEM, 3 DM berjenjang, Web 3 akun, Nilai individu + Voting DM tertinggi, Hasil terbuka bagi semua DM | **100% Lulus** | [`src/api.rs`](../src/api.rs), [`src/app.rs`](../src/app.rs) |
| **Akurasi Matematis (4 Desimal)** | Bobot ROC ($\sum w = 1{,}0000$), Normalisasi SAW (*Cost* $\min/x$ & *Benefit* $x/\max$), Skor $V_i$, Voting Borda + *Tie-Break* CISO | **100% Identik** | 4 Unit Test [`src/gdss.rs`](../src/gdss.rs) + 588 Rumus [`Perhitungan-GDSS-SIEM.xlsx`](Perhitungan-GDSS-SIEM.xlsx) |
| **Keamanan & Integritas Sesi** | Cookie `HttpOnly; SameSite=Lax`, Firestore Rules `deny-all` dari browser, blokir non-CISO di server, kunci form pascakonsensus | **100% Aman** | [`firestore.rules`](../firestore.rules), `proses_konsensus()` & `kirim_penilaian()` |
| **Portabilitas Database 1-Klik** | Data benih (`data/gdss_seed.json`) tertanam langsung di binary Rust + sinkron otomatis ke Firebase Emulator & Mirror Lokal | **Zero Manual Setup** | [`src/firebase.rs`](../src/firebase.rs), [`data/gdss_seed.json`](../data/gdss_seed.json) |
| **Kualitas UI/UX & Aksesibilitas** | Kontras WCAG AA (gelap & terang), kontrol $\ge 44\text{px}$, responsif $375\text{px}$ tanpa *overflow*, audit *white-box* langsung di `/hasil` | **Nol Bug Visual** | [`style/main.css`](../style/main.css), tangkapan layar E2E [`docs/e2e-live/`](e2e-live/) |

---

## 2. Halaman 1 Visio — Cross-Functional Swimlane Alur End-to-End

Diagram pertama pada [`Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx`](Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx) (`01_Swimlane_Alur_E2E`) memetakan interaksi lintas **5 lajur (*swimlane*)**:
1. **Aktor 3 Decision Maker**: `CISO` (Level 3), `SOC Analyst` (Level 2), dan `Network Admin` (Level 1).
2. **Web Client (Leptos 0.8 WASM)**: Rute `/login`, `/`, `/penilaian`, dan `/hasil`.
3. **Server Backend Rust (Axum SSR)**: Validasi sesi cookie `HttpOnly`, penjaga kerahasiaan pra-konsensus, dan gerbang otorisasi Level 3.
4. **Mesin Algoritma GDSS (`src/gdss.rs`)**: Fungsi murni `roc()`, `rincian_saw()`, `ranking()`, dan `borda()`.
5. **Lapisan Persistensi Dual-Engine (`src/firebase.rs`)**: Firebase Auth + Cloud Firestore yang disinkronkan dua arah dengan *Firestore Mirror Lokal Terpadu*.

![Diagram 1 - Cross-Functional Swimlane Alur E2E](visio-preview/01_swimlane_alur_e2e.svg)

---

## 3. Halaman 2 Visio — Data Flow Diagram (DFD Level 0 & Level 1)

Diagram kedua (`02_DFD_Konteks_dan_Level_1`) menyajikan:
- **DFD Level 0 (Diagram Konteks)**: Menggambarkan aliran masuk berupa urutan prioritas kriteria & 25 skor kandidat dari masing-masing DM, perintah eksklusif pemicu voting dari `CISO`, serta aliran keluar berupa papan hasil konsensus & matriks pembuktian matematis ke seluruh DM.
- **DFD Level 1 (4 Proses & 5 Data Store)**:
  - **Proses 1.0 Autentikasi & Manajemen Sesi** ↔ `D1 users/{uid}`
  - **Proses 2.0 Pembobotan ROC & Perangkingan SAW** ↔ `D2 kriteria & alternatif`, `D3 sesi/{id}/penilaian/{uid}`
  - **Proses 3.0 Konsensus Voting Borda & Tie-Breaker** ↔ `D3 penilaian`, `D4 konsensus/{sesi_id}`
  - **Proses 4.0 Pelaporan & Audit White-Box E2E** ↔ `D4 konsensus`, `D5 runtime_firestore_mirror.json`

![Diagram 2 - DFD Konteks dan Level 1](visio-preview/02_dfd_konteks_dan_level_1.svg)

---

## 4. Halaman 3 Visio — ERD Konseptual & Skema Cloud Firestore

Diagram ketiga (`03_ERD_dan_Skema_Database`) memetakan relasi konseptual basis data Sistem Informasi ke struktur dokumen Cloud Firestore:
- `users` (`1 : N`) `penilaian` — satu akun DM menyimpan tepat satu dokumen penilaian pada suatu sesi keputusan.
- `sesi` (`1 : N`) `penilaian` — diimplementasikan sebagai *subcollection* `sesi/pemilihan-siem-2026/penilaian/{uid}`.
- `sesi` (`1 : 1`) `konsensus` — satu sesi menghasilkan tepat satu dokumen ketetapan akhir `konsensus/pemilihan-siem-2026` yang otomatis mengunci perubahan nilai lebih lanjut.
- `kriteria` (`C1..C5`) dan `alternatif` (`A1..A5`) berperan sebagai tabel referensi master yang diacu oleh peta `bobot`, `nilai`, `skor`, `poin`, dan larik `ranking`.

![Diagram 3 - ERD dan Skema Database Cloud Firestore](visio-preview/03_erd_dan_skema_database.svg)

---

## 5. Halaman 4 Visio — Peta Audit Kepatuhan UAS, Keamanan RBAC & Verifikasi Hitungan

Diagram keempat (`04_Audit_Matematis_dan_RBAC`) merangkum hasil pembuktian matematis ketiga *decision maker* yang memunculkan perbedaan pemenang individual (`Wazuh` pada CISO & SOC Analyst vs `Zabbix` pada Network Admin) serta penyelesaian kasus seri Borda (`Splunk ES` 7 poin vs `Zabbix` 7 poin) oleh peringkat jabatan tertinggi (`CISO`):

![Diagram 4 - Peta Audit Matematis dan Keamanan RBAC](visio-preview/04_audit_matematis_dan_rbac.svg)

---

## 6. Matriks Ketertelusuran Audit (Kode Rust ↔ Database ↔ Excel ↔ UI)

Tabel ini memudahkan dosen penguji maupun anggota kelompok untuk menelusuri setiap tahapan perhitungan saat sesi tanya-jawab UAS:

| Tahap Proses E2E | Rumus Matematis | Fungsi Kode Rust | Lokasi Koleksi Database | Sheet Workbook Excel | Tampilan Audit di Web |
|---|---|---|---|---|---|
| **1. Bobot Kriteria** | $w_k = \frac{1}{n}\sum_{i=k}^{n}\frac{1}{i}$ | `gdss::roc()` & `bobot_dari_urutan()` ([`src/gdss.rs`](../src/gdss.rs)) | `sesi/{id}/penilaian/{uid}.bobot` | `03_DM1_CISO` s.d. `05_DM3_Network_Admin` (Blok ROC) | `/penilaian` (tabel 4 desimal + total `1,0000`) & `/hasil` Tabel A |
| **2. Normalisasi SAW** | *Cost*: $r_{ij}=\frac{\min_i x_{ij}}{x_{ij}}$ <br/> *Benefit*: $r_{ij}=\frac{x_{ij}}{\max_i x_{ij}}$ | `gdss::rincian_saw()` ([`src/gdss.rs`](../src/gdss.rs)) | Dihitung deterministik dari `.nilai` & master `kriteria` | `03_DM1_CISO` s.d. `05_DM3_Network_Admin` (Matriks $R$) | `/hasil` -> Rincian Matematis Tabel B (Acuan `min`/`max`) & Tabel C ($r_{ij}$) |
| **3. Skor Preferensi SAW** | $V_i = \sum_{j=1}^{5} w_j \cdot r_{ij}$ | `gdss::saw()` & `gdss::ranking()` ([`src/gdss.rs`](../src/gdss.rs)) | `sesi/{id}/penilaian/{uid}.skor` & `.ranking` | `03_DM1_CISO` s.d. `05_DM3_Network_Admin` (Matriks Terbobot & Skor $V_i$) | Kartu perbandingan 3 jabatan (`0,0–100,0`) & `/hasil` Tabel D ($w_j \times r_{ij}$, $V_i$) |
| **4. Voting Borda & Tie-Break** | $\text{Poin}(a) = \sum_{d=1}^{3} (m - r_{d,a})$ | `gdss::borda()` ([`src/gdss.rs`](../src/gdss.rs)) + guard `proses_konsensus()` ([`src/api.rs`](../src/api.rs)) | `konsensus/pemilihan-siem-2026` | `06_Konsensus_Borda` & `01_Panduan_dan_Ringkasan` | `/` (Keputusan kelompok) & `/hasil` (Tabel Rekap `#pos · +poin` + lencana `Tie-break CISO`) |

---

## 7. Arsitektur Dual-Engine Database (Sekali Run Jalan di Semua Laptop Kelompok)

Untuk memastikan seluruh anggota kelompok mendapatkan **data global awal yang sama persis** tanpa persiapan manual apa pun:

1. **Single Source of Truth (`data/gdss_seed.json` + Embedded Binary)**:
   Seluruh 3 akun *decision maker*, 5 kriteria beserta rubrik skala 1–5, 5 kandidat SIEM/monitoring, serta matriks penilaian acuan ketiga jabatan disatukan di [`data/gdss_seed.json`](../data/gdss_seed.json) dan ikut ditanamkan ke dalam binary menggunakan `include_str!`.
2. **Auto-Seed & Sinkronisasi 2 Arah ke Firebase Emulator**:
   Saat Firebase Emulator aktif (`Auth :9099`, `Firestore :8088`, `UI :4000`), server Rust otomatis mendaftarkan ketiga akun, menyelaraskan UID, dan menyinkronkan seluruh dokumen ke Cloud Firestore tanpa perlu menjalankan skrip Python secara terpisah.
3. **Failover Instan ke Firestore Mirror Lokal Terpadu**:
   Apabila laptop anggota kelompok atau komputer ruang kelas tidak memiliki Java 21, Node.js, Firebase CLI, ataupun koneksi internet, aplikasi **otomatis beralih tanpa galat** ke mesin *Firestore Mirror Lokal Terpadu* (`data/runtime_firestore_mirror.json`) dengan perilaku autentikasi, cookie `HttpOnly`, perhitungan ROC-SAW-Borda, serta penguncian konsensus yang **100% identik**.
4. **Pengendali Skenario Presentasi 1-Klik**:
   Selain file peluncur `.bat` (`run.bat`, `demo-siap-voting.bat`, `demo-hasil-konsensus.bat`, `reset-data.bat`, `start-offline.bat`, `cek-audit-perhitungan.bat`), halaman `/login` menyediakan tombol prasetel langsung (**`0/3 Mulai dari Nol`**, **`3/3 Siap Voting`**, dan **`Hasil Konsensus`**) agar pergantian skenario di depan dosen penguji berlangsung kurang dari 1 detik tanpa perlu me-*restart* server.
