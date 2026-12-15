#!/usr/bin/env python3
"""Generator Laporan Lengkap Proyek Akhir GDSS Pemilihan SIEM (PDF & DOCX).

Menghasilkan dua dokumen identik secara struktur dan substansi:
1. docs/Laporan-Lengkap-GDSS-SIEM.pdf  (dirender via Playwright Chromium A4 editorial)
2. docs/Laporan-Lengkap-GDSS-SIEM.docx (dibangun via python-docx agar mudah diedit)

Prinsip Desain (Anti-Slop, Akademik, Minimalis):
- Latar putih bersih, tipografi rapi dan konsisten, hierarki judul jelas.
- Tabel gaya booktabs (garis horizontal bersih, TANPA warna belang-belang / zebra striping).
- Seluruh gambar merupakan tangkapan layar asli End-to-End (E2E) dari aplikasi live via Playwright,
  termasuk bukti perbandingan Sebelum vs Sesudah revisi sistem scoring Borda Modul 7 GDSS.
"""

from pathlib import Path
import base64
import sys

from playwright.sync_api import sync_playwright
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "docs" / "e2e-live"
OUT_PDF = ROOT / "docs" / "Laporan-Lengkap-GDSS-SIEM.pdf"
OUT_DOCX = ROOT / "docs" / "Laporan-Lengkap-GDSS-SIEM.docx"
OUT_HTML = ROOT / "docs" / "_laporan_source.html"


def img_data_uri(filename: str) -> str:
    path = IMG_DIR / filename
    assert path.exists(), f"Screenshot tidak ditemukan: {path}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


# SVG ERD bersih gaya akademik (latar putih, garis tipis slate, tanpa warna mencolok)
ERD_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 420" style="width:100%;height:auto;display:block;">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#334155"/>
    </marker>
  </defs>
  <rect width="920" height="420" fill="#FFFFFF"/>

  <!-- Garis relasi -->
  <line x1="250" y1="95" x2="335" y2="95" stroke="#334155" stroke-width="1.2" marker-end="url(#arr)"/>
  <text x="292" y="88" text-anchor="middle" font-family="Segoe UI, Arial" font-size="10" fill="#475569">1 : N</text>

  <line x1="585" y1="95" x2="665" y2="95" stroke="#334155" stroke-width="1.2" marker-end="url(#arr)"/>
  <text x="625" y="88" text-anchor="middle" font-family="Segoe UI, Arial" font-size="10" fill="#475569">1 : 1</text>

  <line x1="460" y1="145" x2="460" y2="195" stroke="#334155" stroke-width="1.2" marker-end="url(#arr)"/>
  <text x="492" y="174" font-family="Segoe UI, Arial" font-size="10" fill="#475569">1 : N (subkoleksi)</text>

  <line x1="135" y1="158" x2="135" y2="245" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4 3"/>
  <line x1="135" y1="245" x2="310" y2="245" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4 3" marker-end="url(#arr)"/>
  <text x="215" y="238" text-anchor="middle" font-family="Segoe UI, Arial" font-size="10" fill="#475569">uid (pengirim)</text>

  <line x1="250" y1="338" x2="310" y2="338" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4 3" marker-end="url(#arr)"/>
  <text x="280" y="330" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.5" fill="#475569">C1..C5</text>

  <line x1="665" y1="338" x2="610" y2="338" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4 3" marker-end="url(#arr)"/>
  <text x="638" y="330" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.5" fill="#475569">A1..A5</text>

  <line x1="610" y1="248" x2="785" y2="248" stroke="#334155" stroke-width="1.2"/>
  <line x1="785" y1="248" x2="785" y2="205" stroke="#334155" stroke-width="1.2" marker-end="url(#arr)"/>
  <text x="700" y="241" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.5" fill="#475569">agregasi Borda Modul 7</text>

  <!-- Box 1: users -->
  <g transform="translate(20, 28)">
    <rect width="230" height="130" rx="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.2"/>
    <line x1="0" y1="28" x2="230" y2="28" stroke="#1E3A5F" stroke-width="1"/>
    <text x="12" y="19" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#1E3A5F">users/{uid}</text>
    <text x="12" y="48" font-family="Consolas, monospace" font-size="10" fill="#18181B">PK  uid : String</text>
    <text x="12" y="65" font-family="Consolas, monospace" font-size="10" fill="#3F3F46">    nama : String</text>
    <text x="12" y="82" font-family="Consolas, monospace" font-size="10" fill="#3F3F46">    email : String (unik)</text>
    <text x="12" y="99" font-family="Consolas, monospace" font-size="10" fill="#3F3F46">    jabatan : String</text>
    <text x="12" y="116" font-family="Consolas, monospace" font-size="10" fill="#18181B">    level : u8 (1 | 2 | 3)</text>
  </g>

  <!-- Box 2: sesi -->
  <g transform="translate(335, 36)">
    <rect width="250" height="108" rx="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.2"/>
    <line x1="0" y1="28" x2="250" y2="28" stroke="#1E3A5F" stroke-width="1"/>
    <text x="12" y="19" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#1E3A5F">sesi/{sesi_id}</text>
    <text x="12" y="48" font-family="Consolas, monospace" font-size="10" fill="#18181B">PK  sesi_id : "pemilihan-siem-2026"</text>
    <text x="12" y="67" font-family="Consolas, monospace" font-size="10" fill="#3F3F46">    judul : String</text>
    <text x="12" y="86" font-family="Consolas, monospace" font-size="10" fill="#3F3F46">    status : "penilaian" | "selesai"</text>
  </g>

  <!-- Box 3: konsensus -->
  <g transform="translate(665, 22)">
    <rect width="235" height="182" rx="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.4"/>
    <line x1="0" y1="28" x2="235" y2="28" stroke="#1E3A5F" stroke-width="1"/>
    <text x="12" y="19" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#1E3A5F">konsensus/{sesi_id}</text>
    <text x="12" y="46" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">PK,FK sesi_id : String</text>
    <text x="12" y="62" font-family="Consolas, monospace" font-size="9.5" fill="#3F3F46">      metode : "Borda (Modul 7)"</text>
    <text x="12" y="78" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">      bobot_borda : [5,4,3,2,1]</text>
    <text x="12" y="94" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">      matriks_ranking : Map&lt;Alt,f64[]&gt;</text>
    <text x="12" y="110" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">      poin : Map&lt;Alt, f64&gt;</text>
    <text x="12" y="126" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">      total_poin : f64 (3655,96)</text>
    <text x="12" y="142" font-family="Consolas, monospace" font-size="9.5" fill="#18181B">      nilai_borda : Map&lt;Alt, f64&gt;</text>
    <text x="12" y="158" font-family="Consolas, monospace" font-size="9.5" fill="#3F3F46">      ranking[], pemenang ("A1")</text>
    <text x="12" y="174" font-family="Consolas, monospace" font-size="9.5" fill="#3F3F46">      diproses_oleh, diproses_pada</text>
  </g>

  <!-- Box 4: penilaian -->
  <g transform="translate(310, 196)">
    <rect width="300" height="198" rx="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.2"/>
    <line x1="0" y1="28" x2="300" y2="28" stroke="#1E3A5F" stroke-width="1"/>
    <text x="12" y="19" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#1E3A5F">sesi/{id}/penilaian/{uid}</text>
    <text x="12" y="48" font-family="Consolas, monospace" font-size="9.8" fill="#18181B">PK,FK uid : String (1 dokumen / DM)</text>
    <text x="12" y="65" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">      nama, jabatan, level</text>
    <text x="12" y="82" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">      urutan_kriteria : Array&lt;String&gt;</text>
    <text x="12" y="99" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">      bobot : Map&lt;KodeKrit, f64&gt; (ROC)</text>
    <text x="12" y="116" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">      nilai : Map&lt;Alt, Map&lt;Krit, u8&gt;&gt;</text>
    <text x="12" y="133" font-family="Consolas, monospace" font-size="9.8" fill="#18181B">      skor : Map&lt;KodeAlt, f64&gt; (SAW)</text>
    <text x="12" y="150" font-family="Consolas, monospace" font-size="9.8" fill="#18181B">      ranking : Array&lt;KodeAlt&gt;</text>
    <text x="12" y="167" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">      dikirim_pada : ISO-8601 WIB</text>
    <text x="12" y="185" font-family="Segoe UI, Arial" font-size="9.2" font-style="italic" fill="#52525B">Rahasia antar-DM sampai konsensus selesai</text>
  </g>

  <!-- Box 5: kriteria -->
  <g transform="translate(20, 278)">
    <rect width="230" height="116" rx="4" fill="#FFFFFF" stroke="#475569" stroke-width="1.1"/>
    <line x1="0" y1="26" x2="230" y2="26" stroke="#475569" stroke-width="0.9"/>
    <text x="12" y="18" font-family="Consolas, monospace" font-size="11" font-weight="700" fill="#334155">kriteria/{kode}</text>
    <text x="12" y="44" font-family="Consolas, monospace" font-size="9.8" fill="#18181B">PK  kode : "C1" .. "C5"</text>
    <text x="12" y="61" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    nama, urutan, deskripsi</text>
    <text x="12" y="78" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    jenis : "cost" | "benefit"</text>
    <text x="12" y="95" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    skala : String[5] (rubrik 1-5)</text>
  </g>

  <!-- Box 6: alternatif -->
  <g transform="translate(665, 278)">
    <rect width="235" height="116" rx="4" fill="#FFFFFF" stroke="#475569" stroke-width="1.1"/>
    <line x1="0" y1="26" x2="235" y2="26" stroke="#475569" stroke-width="0.9"/>
    <text x="12" y="18" font-family="Consolas, monospace" font-size="11" font-weight="700" fill="#334155">alternatif/{kode}</text>
    <text x="12" y="44" font-family="Consolas, monospace" font-size="9.8" fill="#18181B">PK  kode : "A1" .. "A5"</text>
    <text x="12" y="61" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    nama : Wazuh, Splunk, ...</text>
    <text x="12" y="78" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    kategori, lisensi</text>
    <text x="12" y="95" font-family="Consolas, monospace" font-size="9.8" fill="#3F3F46">    ringkasan : spesifikasi teknis</text>
  </g>
</svg>
"""


def build_html() -> str:
    imgs = {
        "before_borda": img_data_uri("00_before_borda_lama_salah.png"),
        "login": img_data_uri("01_login.png"),
        "home_siap": img_data_uri("02_beranda_siap_voting_ciso.png"),
        "penilaian_roc": img_data_uri("03_penilaian_ciso_aktif.png"),
        "penilaian_skor": img_data_uri("03b_penilaian_skor_kandidat.png"),
        "home_dark": img_data_uri("04_beranda_konsensus_dark.png"),
        "home_light": img_data_uri("05_beranda_konsensus_light.png"),
        "hasil_hero": img_data_uri("06_hasil_hero_dan_borda_modul7.png"),
        "hasil_borda_light": img_data_uri("07b_tabel_borda_modul7_light.png"),
        "hasil_borda_dark": img_data_uri("07_tabel_borda_modul7_detail.png"),
        "hasil_dm": img_data_uri("08_hasil_sudut_pandang_dm.png"),
        "hasil_math": img_data_uri("09_hasil_audit_matematis_4desimal.png"),
        "penilaian_kunci": img_data_uri("10_penilaian_terkunci.png"),
        "hasil_netadmin": img_data_uri("11_hasil_akses_netadmin.png"),
        "mobile_hasil": img_data_uri("12_mobile_hasil_390px.png"),
    }

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8"/>
<title>Laporan Proyek Akhir — GDSS Pemilihan SIEM untuk Tim SOC</title>
<style>
  @page {{
    size: A4;
    margin: 22mm 20mm 22mm 20mm;
  }}
  @page :first {{
    margin: 26mm 24mm 24mm 24mm;
  }}

  * {{
    box-sizing: border-box;
  }}
  body {{
    font-family: "Segoe UI", "Calibri", "Helvetica Neue", Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.58;
    color: #18181B;
    background: #FFFFFF;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  /* Halaman Sampul — Bersih, Akademik, Minimalis (Tanpa Slop / Tanpa Gradien) */
  .cover {{
    min-height: 242mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
  }}
  .cover-top {{
    border-bottom: 1.5pt solid #1E3A5F;
    padding-bottom: 10pt;
  }}
  .cover-kicker {{
    font-size: 9pt;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #52525B;
    margin: 0 0 4pt 0;
    font-weight: 600;
  }}
  .cover-course {{
    font-size: 10.5pt;
    color: #18181B;
    margin: 0;
    font-weight: 600;
  }}
  .cover-center {{
    margin: 36pt 0;
  }}
  .cover-title {{
    font-size: 21pt;
    line-height: 1.25;
    font-weight: 700;
    color: #111827;
    margin: 0 0 12pt 0;
    letter-spacing: -0.01em;
  }}
  .cover-subtitle {{
    font-size: 11.5pt;
    line-height: 1.5;
    color: #3F3F46;
    margin: 0 0 26pt 0;
    max-width: 92%;
  }}
  .cover-meta {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 12pt;
    border-top: 1pt solid #D4D4D8;
    border-bottom: 1pt solid #D4D4D8;
  }}
  .cover-meta td {{
    padding: 6pt 4pt;
    border: none;
    vertical-align: top;
    font-size: 10pt;
  }}
  .cover-meta td.lbl {{
    width: 155pt;
    color: #52525B;
    font-weight: 600;
  }}
  .cover-meta td.sep {{
    width: 12pt;
    color: #52525B;
  }}
  .cover-bottom {{
    border-top: 0.75pt solid #D4D4D8;
    padding-top: 12pt;
    font-size: 9.5pt;
    color: #3F3F46;
    line-height: 1.5;
  }}
  .cover-bottom strong {{
    color: #18181B;
  }}

  /* Tipografi & Struktur Bab */
  h1.bab {{
    font-size: 14pt;
    font-weight: 700;
    color: #1E3A5F;
    margin: 0 0 10pt 0;
    padding-bottom: 5pt;
    border-bottom: 1.2pt solid #1E3A5F;
    page-break-after: avoid;
  }}
  .bab-break {{
    page-break-before: always;
  }}
  h2 {{
    font-size: 11.2pt;
    font-weight: 700;
    color: #18181B;
    margin: 14pt 0 6pt 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.2pt;
    font-weight: 700;
    color: #27272A;
    margin: 10pt 0 4pt 0;
    page-break-after: avoid;
  }}
  p {{
    margin: 0 0 8pt 0;
    text-align: justify;
  }}
  ul, ol {{
    margin: 0 0 8pt 0;
    padding-left: 16pt;
  }}
  li {{
    margin-bottom: 3.5pt;
  }}
  code {{
    font-family: "Consolas", "Courier New", monospace;
    font-size: 8.8pt;
    color: #1E3A5F;
  }}

  /* Blok Rumus & Catatan Akademik Minimalis (Putih + Garis Kiri Tipis, Bukan Kotak Warna Berat) */
  .rumus {{
    margin: 8pt 0 10pt 0;
    padding: 6pt 12pt;
    border-left: 2pt solid #1E3A5F;
    background: #FFFFFF;
    font-family: "Consolas", "Cambria Math", monospace;
    font-size: 9.2pt;
    line-height: 1.55;
    color: #18181B;
    page-break-inside: avoid;
  }}
  .catatan-kecil {{
    margin: 8pt 0 10pt 0;
    padding: 6pt 10pt;
    border-left: 2pt solid #71717A;
    font-size: 9.2pt;
    color: #3F3F46;
    page-break-inside: avoid;
  }}

  /* TABEL AKADEMIK GAYA BOOKTABS — 100% PUTIH POLOS, ZERO BELANG-BELANG / ZEBRA STRIPING */
  table.data {{
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 12pt 0;
    font-size: 8.8pt;
    line-height: 1.42;
    background: #FFFFFF;
    page-break-inside: avoid;
  }}
  table.data.boleh-pecah {{
    page-break-inside: auto;
  }}
  table.data thead {{
    display: table-header-group;
  }}
  table.data tr {{
    page-break-inside: avoid;
    background: #FFFFFF;
  }}
  table.data thead th {{
    text-align: left;
    font-weight: 700;
    color: #18181B;
    background: #FFFFFF;
    padding: 6pt 5pt;
    border-top: 1.4pt solid #18181B;
    border-bottom: 0.9pt solid #18181B;
    vertical-align: bottom;
  }}
  table.data tbody td {{
    padding: 5.2pt 5pt;
    border-bottom: 0.5pt solid #E4E4E7;
    background: #FFFFFF;
    vertical-align: top;
    color: #18181B;
  }}
  table.data tbody tr:last-child td {{
    border-bottom: 1.4pt solid #18181B;
  }}
  table.data tfoot td {{
    padding: 5.5pt 5pt;
    border-top: 0.9pt solid #52525B;
    border-bottom: 1.4pt solid #18181B;
    background: #FFFFFF;
    font-weight: 700;
    color: #18181B;
  }}
  table.data .num {{
    text-align: right;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  table.data .ctr {{
    text-align: center;
  }}
  table.data .bold {{
    font-weight: 700;
  }}
  table.data .nowrap {{
    white-space: nowrap;
  }}
  table.data .muted {{
    color: #71717A;
  }}
  .tabel-caption {{
    font-size: 9pt;
    font-weight: 700;
    color: #18181B;
    margin: 10pt 0 3pt 0;
    page-break-after: avoid;
  }}

  /* Gambar Screenshot Asli & Caption */
  figure.fig {{
    margin: 10pt 0 12pt 0;
    padding: 0;
    page-break-inside: avoid;
  }}
  figure.fig img {{
    width: auto;
    max-width: 100%;
    max-height: 92mm;
    height: auto;
    margin: 0 auto;
    display: block;
    border: 0.75pt solid #D4D4D8;
    border-radius: 3pt;
    background: #FFFFFF;
  }}
  figure.fig.tall img {{
    max-height: 112mm;
  }}
  figure.fig.mobile-pair {{
    display: flex;
    gap: 12pt;
    align-items: flex-start;
  }}
  figure.fig.mobile-pair .col-wide {{
    flex: 1 1 68%;
  }}
  figure.fig.mobile-pair .col-narrow {{
    flex: 0 0 28%;
  }}
  figure.fig.mobile-pair img {{
    max-height: 94mm;
  }}
  figcaption {{
    font-size: 8.6pt;
    line-height: 1.42;
    color: #52525B;
    margin-top: 4.5pt;
    text-align: left;
  }}
  figcaption strong {{
    color: #18181B;
  }}

  .svg-frame {{
    border: 0.75pt solid #D4D4D8;
    border-radius: 3pt;
    padding: 6pt;
    background: #FFFFFF;
  }}

  /* Daftar Isi Ringkas */
  .toc-list {{
    list-style: none;
    padding: 0;
    margin: 8pt 0 14pt 0;
  }}
  .toc-list li {{
    display: flex;
    justify-content: space-between;
    padding: 3.5pt 0;
    border-bottom: 0.5pt dotted #D4D4D8;
    font-size: 9.6pt;
  }}
  .toc-list li span.bab-no {{
    font-weight: 700;
    color: #1E3A5F;
    margin-right: 8pt;
  }}
</style>
</head>
<body>

<!-- ============================ HALAMAN SAMPUL ============================ -->
<section class="cover">
  <div class="cover-top">
    <p class="cover-kicker">Laporan Proyek Akhir · Ujian Akhir Semester (UAS)</p>
    <p class="cover-course">Praktikum Sistem Informasi — Group Decision Support System (GDSS)</p>
  </div>

  <div class="cover-center">
    <h1 class="cover-title">Sistem Pendukung Keputusan Kelompok (GDSS)<br/>Pemilihan SIEM untuk Tim SOC</h1>
    <p class="cover-subtitle">
      Implementasi Web Full-Stack Berbasis Metode <em>Rank Order Centroid</em> (ROC),
      <em>Simple Additive Weighting</em> (SAW), dan Revisi Metode Borda Sesuai Modul 7 GDSS
      dengan Penyimpanan Cloud Firestore &amp; Audit End-to-End
    </p>

    <table class="cover-meta">
      <tr><td class="lbl">Nama Mahasiswa</td><td class="sep">:</td><td><strong>Farrel Faiziaulhaq Azmi</strong></td></tr>
      <tr><td class="lbl">NIM</td><td class="sep">:</td><td>240605110176</td></tr>
      <tr><td class="lbl">Kelas</td><td class="sep">:</td><td>Praktikum Sistem Informasi D</td></tr>
      <tr><td class="lbl">Dosen Pengampu</td><td class="sep">:</td><td>Ashri Shabrina Afrah, M.T.</td></tr>
      <tr><td class="lbl">Repositori Aplikasi</td><td class="sep">:</td><td><code>github.com/farrelfaiziaulhaq/gdss-siem</code> (Rilis v1.4.0)</td></tr>
      <tr><td class="lbl">Teknologi Utama</td><td class="sep">:</td><td>Rust, Leptos 0.8 (SSR + WASM), Axum, Firebase Auth &amp; Cloud Firestore</td></tr>
    </table>
  </div>

  <div class="cover-bottom">
    <strong>Program Studi Teknik Informatika</strong><br/>
    Fakultas Sains dan Teknologi · Universitas Islam Negeri Maulana Malik Ibrahim Malang<br/>
    Tahun Akademik 2025/2026
  </div>
</section>

<!-- ============================ BAB 1 ============================ -->
<h1 class="bab">BAB 1. Latar Belakang</h1>

<p>
  Serangan siber terhadap organisasi di Indonesia meningkat tajam baik dari sisi volume maupun kompleksitasnya.
  Laporan tahunan Badan Siber dan Sandi Negara (BSSN) mencatat miliaran anomali lalu lintas jaringan setiap tahun,
  yang dipertegas oleh insiden lumpuhnya Pusat Data Nasional Sementara (PDNS) 2 akibat ransomware. Di sisi regulasi,
  berlakunya Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) mewajibkan pengelola sistem
  elektronik untuk mendeteksi, mencatat, dan melaporkan insiden keamanan secara cepat dan dapat diaudit.
</p>
<p>
  Untuk memenuhi kebutuhan pemantauan keamanan tersebut, tim <em>Security Operations Center</em> (SOC) skala menengah
  (sekitar 50 <em>endpoint</em> dan perangkat jaringan) membutuhkan platform <em>Security Information and Event Management</em>
  (SIEM) yang tepat. Pemilihan solusi SIEM tidak dapat diputuskan secara sepihak oleh satu individu karena menyangkut
  tiga kepentingan teknis dan manajerial yang saling tarik-menarik: efisiensi anggaran lisensi dan kepatuhan tata kelola,
  ketajaman deteksi ancaman serta korelasi <em>alert</em> harian, dan kemudahan integrasi log maupun perawatan infrastruktur.
</p>
<p>
  Berdasarkan permasalahan nyata tersebut, dikembangkan aplikasi <strong>Ruang Keputusan SIEM</strong> — sebuah
  <em>Group Decision Support System</em> (GDSS) berbasis web yang melibatkan tiga <em>Decision Maker</em> (DM) dengan
  hierarki jabatan berbeda: <strong>Chief Information Security Officer (CISO, Level 3)</strong>,
  <strong>SOC Analyst (Level 2)</strong>, dan <strong>Network Administrator (Level 1)</strong>. Setiap penilai masuk dengan
  akun masing-masing, menyusun prioritas kriteria secara independen, dan memberikan skor terhadap lima kandidat tanpa
  saling mengintervensi. Setelah seluruh penilaian lengkap, hanya jabatan tertinggi (CISO) yang berwenang menetapkan
  konsensus kelompok menggunakan metode Borda sesuai <strong>Modul 7 Praktikum Sistem Informasi (GDSS)</strong>,
  lalu hasil beserta jejak audit matematisnya dibuka secara transparan kepada seluruh anggota tim.
</p>

<p class="tabel-caption">Tabel 1.1 Struktur Pemangku Kepentingan (Decision Maker) dalam Sistem</p>
<table class="data">
  <thead>
    <tr>
      <th>Kode</th>
      <th>Jabatan</th>
      <th class="ctr">Level</th>
      <th>Fokus Sudut Pandang</th>
      <th>Hak Akses &amp; Wewenang</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold nowrap">DM 1</td>
      <td class="bold nowrap">CISO</td>
      <td class="ctr">3</td>
      <td>Ketajaman deteksi/alerting, efisiensi lisensi, dan tata kelola risiko</td>
      <td>Menilai individual + hak eksklusif memproses konsensus Borda</td>
    </tr>
    <tr>
      <td class="bold nowrap">DM 2</td>
      <td class="bold nowrap">SOC Analyst</td>
      <td class="ctr">2</td>
      <td>Korelasi rule MITRE ATT&amp;CK, integrasi sumber log, dan kemudahan operasi harian</td>
      <td>Menilai individual + melihat hasil &amp; audit pascakonsensus</td>
    </tr>
    <tr>
      <td class="bold nowrap">DM 3</td>
      <td class="bold nowrap">Network Admin</td>
      <td class="ctr">1</td>
      <td>Integrasi syslog/perangkat jaringan, kemudahan instalasi, dan beban hardware</td>
      <td>Menilai individual + melihat hasil &amp; audit pascakonsensus</td>
    </tr>
  </tbody>
</table>

<!-- ============================ BAB 2 ============================ -->
<h1 class="bab bab-break">BAB 2. Kriteria Pengambilan Keputusan</h1>

<p>
  Evaluasi kandidat SIEM dan alat pemantauan jaringan menggunakan lima kriteria terukur (<code>C1</code> sampai <code>C5</code>)
  yang merepresentasikan aspek biaya, kapabilitas deteksi, integrasi data, kemudahan operasional, serta keberlanjutan ekosistem.
  Kriteria <code>C1</code> bersifat <strong>Cost</strong> (nilai lebih rendah berarti lebih hemat/lebih baik), sedangkan
  <code>C2</code> hingga <code>C5</code> bersifat <strong>Benefit</strong> (nilai lebih tinggi berarti lebih baik).
  Untuk menjaga objektivitas antar penilai, setiap kriteria dilengkapi rubrik penilaian baku berskala 1 sampai 5 yang tampil
  langsung pada halaman penilaian aplikasi.
</p>

<p class="tabel-caption">Tabel 2.1 Daftar Kriteria Pengambilan Keputusan dan Atribut Normalisasi</p>
<table class="data">
  <thead>
    <tr>
      <th>Kode</th>
      <th>Nama Kriteria</th>
      <th class="ctr">Jenis</th>
      <th>Cakupan Evaluasi</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">C1</td>
      <td class="bold">Biaya Lisensi</td>
      <td class="ctr">Cost</td>
      <td>Biaya lisensi atau langganan tahunan/bulanan untuk kisaran 50 <em>endpoint</em> dan perangkat jaringan.</td>
    </tr>
    <tr>
      <td class="bold">C2</td>
      <td class="bold">Fitur Alerting</td>
      <td class="ctr">Benefit</td>
      <td>Ragam kanal notifikasi, kustomisasi <em>rule</em>, korelasi kejadian lintas sumber, dan pemetaan MITRE ATT&amp;CK.</td>
    </tr>
    <tr>
      <td class="bold">C3</td>
      <td class="bold">Integrasi Log</td>
      <td class="ctr">Benefit</td>
      <td>Dukungan terhadap syslog, Windows Event Log, agen lintas sistem operasi, layanan cloud, dan API.</td>
    </tr>
    <tr>
      <td class="bold">C4</td>
      <td class="bold">Kemudahan Penggunaan</td>
      <td class="ctr">Benefit</td>
      <td>Kemudahan instalasi awal, kebutuhan spesifikasi perangkat keras, serta kurva belajar bagi tim kecil.</td>
    </tr>
    <tr>
      <td class="bold">C5</td>
      <td class="bold">Komunitas &amp; Dukungan</td>
      <td class="ctr">Benefit</td>
      <td>Kualitas dokumentasi resmi, aktivitas forum/komunitas terbuka, serta ketersediaan dukungan komersial.</td>
    </tr>
  </tbody>
</table>

<p class="tabel-caption">Tabel 2.2 Rubrik Skala Penilaian Baku (1 sampai 5) per Kriteria</p>
<table class="data">
  <thead>
    <tr>
      <th>Kode</th>
      <th>Skor 1</th>
      <th>Skor 2</th>
      <th>Skor 3</th>
      <th>Skor 4</th>
      <th>Skor 5</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">C1 (Cost)</td>
      <td>Tanpa biaya lisensi untuk fitur inti</td>
      <td>Gratis, tetapi fitur penting perlu langganan</td>
      <td>Berbayar, di bawah US$300/bulan</td>
      <td>Berbayar, US$300–US$1.000/bulan</td>
      <td>Di atas US$1.000/bulan atau lewat penawaran</td>
    </tr>
    <tr>
      <td class="bold">C2</td>
      <td>Tanpa alert otomatis pada edisi terpakai</td>
      <td>Alert dasar lewat satu kanal</td>
      <td>Beberapa kanal dengan ambang sederhana</td>
      <td>Banyak kanal (webhook/chat), rule kustom</td>
      <td>Korelasi lintas sumber &amp; rule MITRE ATT&amp;CK</td>
    </tr>
    <tr>
      <td class="bold">C3</td>
      <td>Hanya metrik, tanpa pengumpulan log</td>
      <td>Syslog atau satu jenis sumber log</td>
      <td>Syslog dan Windows Event Log</td>
      <td>Agen multi-OS, syslog, Windows, dan API</td>
      <td>Ratusan integrasi siap pakai termasuk cloud</td>
    </tr>
    <tr>
      <td class="bold">C4</td>
      <td>Instalasi &amp; operasi butuh tim khusus</td>
      <td>Banyak komponen, kurva belajar tinggi</td>
      <td>Konfigurasi manual cukup banyak</td>
      <td>Installer all-in-one &amp; dokumentasi jelas</td>
      <td>Dapat dipakai satu admin dalam satu hari</td>
    </tr>
    <tr>
      <td class="bold">C5</td>
      <td>Dokumentasi minim, tanpa forum aktif</td>
      <td>Dokumentasi resmi saja</td>
      <td>Forum resmi dan dukungan berbayar</td>
      <td>Komunitas aktif dan dukungan berbayar</td>
      <td>Komunitas besar, repo terbuka, &amp; dukungan</td>
    </tr>
  </tbody>
</table>

<!-- ============================ BAB 3 ============================ -->
<h1 class="bab bab-break">BAB 3. Pembobotan Kriteria (Plus Bobot ROC)</h1>

<p>
  Pada sistem pendukung keputusan kelompok, meminta setiap penilai menebak persentase bobot secara langsung sering
  menimbulkan inkonsistensi (jumlah tidak tepat 100% atau perbandingan bobot bias). Oleh karena itu, aplikasi menggunakan
  metode <strong>Rank Order Centroid (ROC)</strong>. Setiap <em>Decision Maker</em> cukup mengurutkan kelima kriteria dari
  prioritas paling penting (peringkat 1) sampai paling rendah (peringkat 5), lalu sistem menghitung bobot otomatis
  menggunakan rumus berikut:
</p>

<div class="rumus">
  w_k = (1 / n) × Σ (1 / i), untuk i = k sampai n   (dengan n = 5 kriteria)<br/>
  • Urutan 1: w₁ = (1/1 + 1/2 + 1/3 + 1/4 + 1/5) / 5 = 2,2833 / 5 = 0,4567 (45,67%)<br/>
  • Urutan 2: w₂ = (1/2 + 1/3 + 1/4 + 1/5) / 5       = 1,2833 / 5 = 0,2567 (25,67%)<br/>
  • Urutan 3: w₃ = (1/3 + 1/4 + 1/5) / 5             = 0,7833 / 5 = 0,1567 (15,67%)<br/>
  • Urutan 4: w₄ = (1/4 + 1/5) / 5                   = 0,4500 / 5 = 0,0900 ( 9,00%)<br/>
  • Urutan 5: w₅ = (1/5) / 5                         = 0,2000 / 5 = 0,0400 ( 4,00%)<br/>
  Total Bobot: Σ w_k = 0,4567 + 0,2567 + 0,1567 + 0,0900 + 0,0400 = 1,0000 (100,00%)
</div>

<p>
  Karena setiap jabatan memiliki tanggung jawab kerja yang berbeda, urutan prioritas kriteria yang ditetapkan masing-masing
  DM juga berbeda. Perbedaan pembobotan inilah yang membuat setiap DM menghasilkan preferensi kandidat yang unik sebelum
  disatukan melalui metode Borda.
</p>

<p class="tabel-caption">Tabel 3.1 Distribusi Urutan Prioritas dan Bobot ROC Masing-Masing Decision Maker</p>
<table class="data">
  <thead>
    <tr>
      <th>Kriteria</th>
      <th class="ctr">Jenis</th>
      <th class="num">Prioritas &amp; Bobot CISO (L3)</th>
      <th class="num">Prioritas &amp; Bobot SOC Analyst (L2)</th>
      <th class="num">Prioritas &amp; Bobot NetAdmin (L1)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">C1 · Biaya Lisensi</td>
      <td class="ctr">Cost</td>
      <td class="num">#2 · 0,2567</td>
      <td class="num">#5 · 0,0400</td>
      <td class="num">#5 · 0,0400</td>
    </tr>
    <tr>
      <td class="bold">C2 · Fitur Alerting</td>
      <td class="ctr">Benefit</td>
      <td class="num bold">#1 · 0,4567</td>
      <td class="num bold">#1 · 0,4567</td>
      <td class="num">#4 · 0,0900</td>
    </tr>
    <tr>
      <td class="bold">C3 · Integrasi Log</td>
      <td class="ctr">Benefit</td>
      <td class="num">#3 · 0,1567</td>
      <td class="num">#2 · 0,2567</td>
      <td class="num bold">#1 · 0,4567</td>
    </tr>
    <tr>
      <td class="bold">C4 · Kemudahan Penggunaan</td>
      <td class="ctr">Benefit</td>
      <td class="num">#5 · 0,0400</td>
      <td class="num">#3 · 0,1567</td>
      <td class="num">#2 · 0,2567</td>
    </tr>
    <tr>
      <td class="bold">C5 · Komunitas &amp; Dukungan</td>
      <td class="ctr">Benefit</td>
      <td class="num">#4 · 0,0900</td>
      <td class="num">#4 · 0,0900</td>
      <td class="num">#3 · 0,1567</td>
    </tr>
  </tbody>
  <tfoot>
    <tr>
      <td colspan="2">Total Bobot ROC (Σ w_j)</td>
      <td class="num">1,0000</td>
      <td class="num">1,0000</td>
      <td class="num">1,0000</td>
    </tr>
  </tfoot>
</table>

<!-- ============================ BAB 4 ============================ -->
<h1 class="bab bab-break">BAB 4. Alternatif Solusi SIEM &amp; Monitoring</h1>

<p>
  Lima kandidat nyata yang umum dibandingkan oleh tim keamanan dan jaringan skala menengah dimasukkan sebagai alternatif
  keputusan (<code>A1</code> sampai <code>A5</code>). Tiga kandidat pertama merupakan platform SIEM murni atau SIEM/XDR,
  sedangkan dua kandidat terakhir merupakan platform pemantauan infrastruktur dan jaringan yang kerap menjadi alternatif
  pembanding dari sudut pandang administrator jaringan. Seluruh data lisensi dan kapabilitas mengacu pada dokumentasi resmi
  masing-masing vendor.
</p>

<p class="tabel-caption">Tabel 4.1 Daftar Lima Alternatif Kandidat SIEM dan Alat Monitoring Jaringan</p>
<table class="data">
  <thead>
    <tr>
      <th>Kode</th>
      <th>Nama Alternatif</th>
      <th>Kategori</th>
      <th>Model Lisensi</th>
      <th>Ringkasan Spesifikasi Teknis</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">A1</td>
      <td class="bold">Wazuh</td>
      <td>SIEM &amp; XDR</td>
      <td>Open source (GPLv2), tanpa biaya lisensi</td>
      <td>Agen Linux/Windows/macOS, <em>rule</em> MITRE ATT&amp;CK, FIM, deteksi kerentanan, kepatuhan PCI DSS/GDPR, installer <em>all-in-one</em> ringan (4 vCPU / 8 GiB RAM untuk 25 agen).</td>
    </tr>
    <tr>
      <td class="bold">A2</td>
      <td class="bold">Splunk Enterprise Security</td>
      <td>SIEM Komersial</td>
      <td>Proprietary, harga lewat penawaran vendor</td>
      <td>Korelasi lintas sumber &amp; <em>Risk-Based Alerting</em> kelas enterprise. Edisi gratis dibatasi 500 MB/hari tanpa fitur alerting; referensi awal 12 core / 12 GB RAM.</td>
    </tr>
    <tr>
      <td class="bold">A3</td>
      <td class="bold">Elastic Security (ELK)</td>
      <td>SIEM</td>
      <td>Tier Basic gratis; konektor notifikasi berbayar</td>
      <td>Lebih dari 400 integrasi berbasis ECS, <em>detection engine</em> MITRE ATT&amp;CK, FIM di Basic. Konektor notifikasi email/Slack/webhook baru tersedia mulai tier Platinum.</td>
    </tr>
    <tr>
      <td class="bold">A4</td>
      <td class="bold">Zabbix</td>
      <td>Monitoring Infrastruktur</td>
      <td>Open source (AGPLv3), tanpa biaya lisensi</td>
      <td>Pemantauan ketersediaan &amp; kinerja lewat agen, SNMP, dan log file; alert email/SMS/webhook; sangat ringan (2 CPU / 8 GiB). Bukan SIEM murni untuk korelasi keamanan.</td>
    </tr>
    <tr>
      <td class="bold">A5</td>
      <td class="bold">PRTG Network Monitor</td>
      <td>Monitoring Jaringan</td>
      <td>Berlangganan per sensor (mulai US$200/bln)</td>
      <td>Pemantauan jaringan berbasis sensor (SNMP, flow, syslog, Windows Event Log), server khusus Windows, notifikasi Teams/Slack/webhook. Bukan SIEM murni.</td>
    </tr>
  </tbody>
</table>

<!-- ============================ BAB 5 ============================ -->
<h1 class="bab bab-break">BAB 5. Metode yang Digunakan &amp; Revisi Sistem Scoring Borda</h1>

<h2>5.1 Alur Gabungan Metode GDSS (ROC + SAW + Borda Modul 7)</h2>
<p>
  Sistem bekerja dalam dua lapis perhitungan berurutan. Pada tahap individual, setiap penilai menghasilkan bobot kriteria
  via <strong>ROC</strong> dan mengevaluasi kelima alternatif memakai <strong>Simple Additive Weighting (SAW)</strong>:
</p>
<div class="rumus">
  1) Normalisasi Matriks Keputusan X_ij → R_ij:<br/>
     • Kriteria Cost    (C1)        : r_ij = min(x_j) / x_ij<br/>
     • Kriteria Benefit (C2..C5)    : r_ij = x_ij / max(x_j)<br/>
  2) Skor Preferensi Individual SAW (skala 0–1 dan skala 0–100):<br/>
     • V_i = Σ (w_j × r_ij),   V_i(100) = V_i × 100
</div>

<p class="tabel-caption">Tabel 5.1 Ringkasan Skor Preferensi SAW (Skala 0–100) dan Peringkat Individual Tiga DM</p>
<table class="data">
  <thead>
    <tr>
      <th>Kode</th>
      <th>Alternatif</th>
      <th class="num">CISO (L3)</th>
      <th class="num">SOC Analyst (L2)</th>
      <th class="num">Network Admin (L1)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">A1</td>
      <td class="bold">Wazuh</td>
      <td class="num bold">96,87 (#1)</td>
      <td class="num bold">94,87 (#1)</td>
      <td class="num">78,80 (#3)</td>
    </tr>
    <tr>
      <td class="bold">A2</td>
      <td class="bold">Splunk Enterprise Security</td>
      <td class="num">75,67 (#2)</td>
      <td class="num">91,08 (#2)</td>
      <td class="num">78,27 (#4)</td>
    </tr>
    <tr>
      <td class="bold">A3</td>
      <td class="bold">Elastic Security (ELK)</td>
      <td class="num">66,90 (#4)</td>
      <td class="num">81,03 (#3)</td>
      <td class="num">79,00 (#2)</td>
    </tr>
    <tr>
      <td class="bold">A4</td>
      <td class="bold">Zabbix</td>
      <td class="num">72,67 (#3)</td>
      <td class="num">65,75 (#4)</td>
      <td class="num bold">80,80 (#1)</td>
    </tr>
    <tr>
      <td class="bold">A5</td>
      <td class="bold">PRTG Network Monitor</td>
      <td class="num">54,76 (#5)</td>
      <td class="num">65,20 (#5)</td>
      <td class="num">71,00 (#5)</td>
    </tr>
  </tbody>
</table>

<h2>5.2 Evaluasi Kesalahan Sistem Borda Lama vs Perbaikan Sesuai Modul 7 GDSS</h2>
<p>
  Pada evaluasi bimbingan bersama dosen pengampu, ditemukan bahwa <strong>implementasi sistem scoring Borda pada versi awal
  (<code>v1.3.0</code> ke bawah) salah dan tidak sesuai dengan metode Borda pada <em>MODUL 7_Group Decision Support System
  (GDSS).pdf</em></strong>. Seluruh komponen — mulai dari mesin perhitungan Rust (<code>src/gdss.rs</code>,
  <code>src/model.rs</code>, <code>src/api.rs</code>, <code>src/firebase.rs</code>), tampilan web (<code>src/app.rs</code>),
  skrip <em>seeder</em>, workbook Excel, hingga diagram Visio — telah direvisi total pada rilis <strong>v1.4.0</strong>.
</p>

<p class="tabel-caption">Tabel 5.2 Perbandingan Sistem Borda Lama (Salah) vs Sistem Borda Baru (Sesuai Modul 7 GDSS)</p>
<table class="data">
  <thead>
    <tr>
      <th>Aspek Perhitungan &amp; UI</th>
      <th>Implementasi Lama (Salah · v1.3.0)</th>
      <th>Implementasi Baru (Benar · Modul 7 GDSS · v1.4.0)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">Bobot Borda per Ranking</td>
      <td>Memakai <code>m - r</code>: #1=4, #2=3, #3=2, #4=1, #5=<strong>0</strong> (peringkat terakhir dinihilkan).</td>
      <td>Sesuai <strong>Tabel 1 Modul 7</strong> (<code>W_r = m - r + 1</code>): <strong>#1=5, #2=4, #3=3, #4=2, #5=1</strong>.</td>
    </tr>
    <tr>
      <td class="bold">Nilai yang Diakumulasikan</td>
      <td>Hanya menjumlahkan angka bulat bobot peringkat; <strong>mengabaikan besaran Skor SAW</strong> setiap DM.</td>
      <td>Setiap sel <code>(Alternatif, Ranking r)</code> menampung <strong>akumulasi Skor Preferensi SAW (0–100)</strong> dari seluruh DM yang memberi posisi Ranking <code>r</code>.</td>
    </tr>
    <tr>
      <td class="bold">Rumus Poin Borda</td>
      <td><code>Total = Poin_CISO + Poin_SOC + Poin_NetAdmin</code> (maksimal 12 poin bulat).</td>
      <td><code>Poin Borda(i) = Σ (S_(i,r) × W_r)</code> untuk r = 1..5, dengan baris <strong>Total Poin Borda</strong> di bawah tabel.</td>
    </tr>
    <tr>
      <td class="bold">Nilai Borda Ternormalisasi</td>
      <td>Tidak ada kolom Nilai Borda (tidak ternormalisasi).</td>
      <td>Ada kolom <strong>Nilai Borda = Poin Borda / Total Poin Borda</strong> yang jumlah seluruh alternatifnya tepat <strong>1,0000 (100%)</strong>.</td>
    </tr>
    <tr>
      <td class="bold">Dampak pada Hasil Kasus</td>
      <td>Splunk ES dan Zabbix mengalami <strong>seri buatan (7 vs 7)</strong>; PRTG jatuh menjadi <strong>0 poin</strong> meski skor SAW-nya 54–71.</td>
      <td>Keunggulan skor SAW Splunk di SOC Analyst (91,08 vs Zabbix 65,75) terukur akurat: <strong>Splunk 823,53 (0,2253) &gt; Zabbix 753,50 (0,2061)</strong> tanpa seri buatan; PRTG tetap proporsional <strong>190,96 (0,0522)</strong>.</td>
    </tr>
    <tr>
      <td class="bold">Tampilan UI Halaman /hasil</td>
      <td>Hanya satu tabel ringkas <code>#1 · +4</code> .. <code>#5 · +0</code> dengan total <code>10/12 poin</code>.</td>
      <td>Menampilkan <strong>Tabel 1. Bobot Borda (5..1)</strong>, <strong>Tabel 2. Perhitungan Akhir GDSS</strong> (Ranking 1..5, Poin Borda, Nilai Borda, baris Total), serta rincian kontribusi tiap DM.</td>
    </tr>
  </tbody>
</table>

<h2>5.3 Perhitungan Eksak Metode Borda Modul 7 GDSS pada Studi Kasus SIEM</h2>
<p>
  Rumus lengkap metode Borda sesuai <em>MODUL 7_Group Decision Support System (GDSS).pdf</em> yang diimplementasikan di
  <code>src/gdss.rs</code> dan <code>docs/Perhitungan-GDSS-SIEM.xlsx</code> adalah sebagai berikut:
</p>
<div class="rumus">
  • Tabel 1 (Bobot Borda untuk m = 5): W₁ = 5,  W₂ = 4,  W₃ = 3,  W₄ = 2,  W₅ = 1<br/>
  • Akumulasi Ranking: S_(i,r) = Σ V_(d,i)(100) untuk semua DM d dengan rank(d, i) = r<br/>
  • Poin Borda(i) = (S_(i,1) × 5) + (S_(i,2) × 4) + (S_(i,3) × 3) + (S_(i,4) × 2) + (S_(i,5) × 1)<br/>
  • Total Poin Borda = Σ Poin Borda(i) = 1195,07 + 823,53 + 753,50 + 692,90 + 190,96 = 3655,96<br/>
  • Nilai Borda(i) = Poin Borda(i) / Total Poin Borda   (Σ Nilai Borda = 1,0000)
</div>

<p class="tabel-caption">Tabel 5.3 Tabel 1 — Bobot Borda (m = 5 Alternatif, Modul 7 GDSS)</p>
<table class="data" style="width: 52%;">
  <thead>
    <tr>
      <th>Ranking</th>
      <th class="num">Bobot Borda (W_r)</th>
      <th>Rumus</th>
    </tr>
  </thead>
  <tbody>
    <tr><td class="bold">Ranking 1</td><td class="num bold">5</td><td>5 - 1 + 1</td></tr>
    <tr><td class="bold">Ranking 2</td><td class="num bold">4</td><td>5 - 2 + 1</td></tr>
    <tr><td class="bold">Ranking 3</td><td class="num bold">3</td><td>5 - 3 + 1</td></tr>
    <tr><td class="bold">Ranking 4</td><td class="num bold">2</td><td>5 - 4 + 1</td></tr>
    <tr><td class="bold">Ranking 5</td><td class="num bold">1</td><td>5 - 5 + 1</td></tr>
  </tbody>
</table>

<p class="tabel-caption">Tabel 5.4 Tabel 2 — Perhitungan Akhir Group Decision Support System (GDSS — Metode Borda Modul 7)</p>
<table class="data">
  <thead>
    <tr>
      <th>#</th>
      <th>Alternatif</th>
      <th class="num">Rank 1 (×5)</th>
      <th class="num">Rank 2 (×4)</th>
      <th class="num">Rank 3 (×3)</th>
      <th class="num">Rank 4 (×2)</th>
      <th class="num">Rank 5 (×1)</th>
      <th class="num">Poin Borda</th>
      <th class="num">Nilai Borda</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">1</td>
      <td class="bold">Wazuh (A1)</td>
      <td class="num">191,73</td>
      <td class="num muted">0</td>
      <td class="num">78,80</td>
      <td class="num muted">0</td>
      <td class="num muted">0</td>
      <td class="num bold">1195,07</td>
      <td class="num bold">0,3269</td>
    </tr>
    <tr>
      <td class="bold">2</td>
      <td class="bold">Splunk Enterprise Security (A2)</td>
      <td class="num muted">0</td>
      <td class="num">166,75</td>
      <td class="num muted">0</td>
      <td class="num">78,27</td>
      <td class="num muted">0</td>
      <td class="num bold">823,53</td>
      <td class="num bold">0,2253</td>
    </tr>
    <tr>
      <td class="bold">3</td>
      <td class="bold">Zabbix (A4)</td>
      <td class="num">80,80</td>
      <td class="num muted">0</td>
      <td class="num">72,67</td>
      <td class="num">65,75</td>
      <td class="num muted">0</td>
      <td class="num bold">753,50</td>
      <td class="num bold">0,2061</td>
    </tr>
    <tr>
      <td class="bold">4</td>
      <td class="bold">Elastic Security (ELK) (A3)</td>
      <td class="num muted">0</td>
      <td class="num">79,00</td>
      <td class="num">81,03</td>
      <td class="num">66,90</td>
      <td class="num muted">0</td>
      <td class="num bold">692,90</td>
      <td class="num bold">0,1895</td>
    </tr>
    <tr>
      <td class="bold">5</td>
      <td class="bold">PRTG Network Monitor (A5)</td>
      <td class="num muted">0</td>
      <td class="num muted">0</td>
      <td class="num muted">0</td>
      <td class="num muted">0</td>
      <td class="num">190,96</td>
      <td class="num bold">190,96</td>
      <td class="num bold">0,0522</td>
    </tr>
  </tbody>
  <tfoot>
    <tr>
      <td colspan="7">Total</td>
      <td class="num">3655,96</td>
      <td class="num">1,0000</td>
    </tr>
  </tfoot>
</table>

<p class="catatan-kecil">
  <strong>Verifikasi Silang Unit Test Modul 7:</strong> Selain menguji data studi kasus SIEM di atas, fungsi
  <code>gdss::borda()</code> juga diuji langsung pada contoh resmi Modul 7 PDF halaman 6–7 (kandidat Cantika, Angga, Rania
  dari 3 DM) melalui unit test <code>verifikasi_persis_modul_7_cantika_angga_rania</code> dan menghasilkan nilai identik
  (Poin Borda <code>604,2</code>; <code>512,0</code>; <code>443,4</code>; Total <code>1559,6</code>; Nilai Borda
  <code>0,387407</code>; <code>0,328289</code>; <code>0,284304</code>).
</p>

<h2>5.4 Bukti Visual Perubahan Tampilan Borda (Sebelum vs Sesudah Perbaikan)</h2>

<figure class="fig">
  <img src="{imgs['before_borda']}" alt="Tampilan lama halaman hasil sebelum perbaikan Borda"/>
  <figcaption>
    <strong>Gambar 5.1 Tampilan Lama Halaman /hasil (v1.3.0 — Sebelum Perbaikan):</strong>
    Sistem lama masih memakai bobot ordinal <code>#1 = +4 poin .. #5 = +0 poin</code> tanpa akumulasi skor SAW, menampilkan
    skor <code>10/12</code>, menimbulkan seri buatan <code>7 poin</code> antara Splunk ES dan Zabbix, menihilkan PRTG menjadi
    <code>0 poin</code>, serta belum memiliki kolom Poin Borda dan Nilai Borda sesuai Modul 7.
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['hasil_hero']}" alt="Tampilan baru halaman hasil setelah perbaikan Borda Modul 7"/>
  <figcaption>
    <strong>Gambar 5.2 Tampilan Baru Halaman /hasil (v1.4.0 — Setelah Perbaikan Sesuai Modul 7 GDSS):</strong>
    Kartu metrik utama langsung menampilkan <strong>Nilai Borda pemenang 0,3269</strong> (Poin 1195,07 / 3655,96), diikuti
    Tabel 1 Bobot Borda (5..1) dan Tabel 2 Perhitungan Akhir GDSS yang menyajikan seluruh angka secara transparan.
  </figcaption>
</figure>

<figure class="fig tall">
  <img src="{imgs['hasil_borda_light']}" alt="Detail Tabel 1 dan Tabel 2 Borda Modul 7 mode terang"/>
  <figcaption>
    <strong>Gambar 5.3 Tampilan Rinci Panel Perhitungan Akhir GDSS (Metode Borda Modul 7 — Mode Terang):</strong>
    Memperlihatkan secara berdampingan Tabel 1 Bobot Borda (Ranking 1 = 5 hingga Ranking 5 = 1), Tabel 2 Perhitungan Akhir GDSS
    beserta baris Total (<code>3655,96</code> dan <code>1,0000</code>), serta tabel rincian kontribusi peringkat dan skor SAW
    (skala 0–100) dari CISO, SOC Analyst, dan Network Admin.
  </figcaption>
</figure>

<!-- ============================ BAB 6 ============================ -->
<h1 class="bab bab-break">BAB 6. Database Aplikasi</h1>

<p>
  Aplikasi <strong>Ruang Keputusan SIEM</strong> menggunakan arsitektur <strong>Dual-Engine Database</strong> berbasis
  <strong>Firebase Authentication + Cloud Firestore</strong> yang terintegrasi dengan <strong>Mirror Lokal Atomik</strong>
  (<code>data/runtime_firestore_mirror.json</code>). Arsitektur ini memberikan dua manfaat sekaligus: ketika terhubung ke
  proyek Firebase Cloud (via kredensial Service Account &amp; Web API Key), seluruh perangkat tim berbagi satu database
  global secara real-time; sedangkan saat presentasi lokal atau tanpa internet, aplikasi tetap berjalan 1-klik dengan skema
  dokumen Firestore yang 100% identik tanpa konfigurasi manual.
</p>

<figure class="fig">
  <div class="svg-frame">{ERD_SVG}</div>
  <figcaption>
    <strong>Gambar 6.1 Entity-Relationship Diagram (ERD) dan Struktur Koleksi Cloud Firestore GDSS SIEM:</strong>
    Menunjukkan relasi 1:N dari <code>users</code> dan <code>sesi</code> ke subkoleksi <code>penilaian</code>, referensi
    master <code>kriteria</code> (C1–C5) dan <code>alternatif</code> (A1–A5), serta relasi 1:1 ke dokumen hasil
    <code>konsensus</code> yang telah diperbarui dengan struktur field Borda Modul 7.
  </figcaption>
</figure>

<p class="tabel-caption">Tabel 6.1 Skema Koleksi &amp; Dokumen Database Cloud Firestore</p>
<table class="data">
  <thead>
    <tr>
      <th>Koleksi / Path Dokumen</th>
      <th>Kunci</th>
      <th>Field Utama</th>
      <th>Peran &amp; Kontrol Akses</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>users/{{uid}}</code></td>
      <td><code>uid</code></td>
      <td><code>nama</code>, <code>email</code>, <code>jabatan</code>, <code>level</code> (1–3)</td>
      <td>Menyimpan profil dan otoritas jabatan; <code>level == 3</code> (CISO) penentu voting.</td>
    </tr>
    <tr>
      <td><code>kriteria/{{kode}}</code></td>
      <td><code>C1..C5</code></td>
      <td><code>nama</code>, <code>jenis</code> (cost/benefit), <code>urutan</code>, <code>deskripsi</code>, <code>skala[5]</code></td>
      <td>Data master kriteria dan rubrik skala 1–5 yang ditampilkan di Beranda &amp; Penilaian.</td>
    </tr>
    <tr>
      <td><code>alternatif/{{kode}}</code></td>
      <td><code>A1..A5</code></td>
      <td><code>nama</code>, <code>kategori</code>, <code>lisensi</code>, <code>ringkasan</code></td>
      <td>Data master 5 kandidat SIEM &amp; monitoring jaringan.</td>
    </tr>
    <tr>
      <td><code>sesi/{{sesi_id}}</code></td>
      <td><code>pemilihan-siem-2026</code></td>
      <td><code>judul</code>, <code>status</code> (<code>penilaian</code> | <code>selesai</code>)</td>
      <td>Mengatur siklus hidup sesi dan mekanisme penguncian form pascakonsensus.</td>
    </tr>
    <tr>
      <td><code>sesi/{{id}}/penilaian/{{uid}}</code></td>
      <td><code>uid</code></td>
      <td><code>urutan_kriteria</code>, <code>bobot</code> (ROC), <code>nilai</code> (5×5), <code>skor</code> (SAW), <code>ranking</code>, <code>dikirim_pada</code></td>
      <td>Menyimpan hasil ROC+SAW tiap DM secara rahasia; tidak dikirim ke DM lain sebelum konsensus selesai.</td>
    </tr>
    <tr>
      <td><code>konsensus/{{sesi_id}}</code></td>
      <td><code>sesi_id</code></td>
      <td><code>metode</code>, <code>bobot_borda</code>, <code>matriks_ranking</code>, <code>poin</code>, <code>total_poin</code>, <code>nilai_borda</code>, <code>ranking</code>, <code>pemenang</code>, <code>diproses_oleh</code>, <code>catatan</code></td>
      <td>Menyimpan keputusan akhir Borda Modul 7 secara permanen; terbuka dibaca oleh seluruh DM (Level 1, 2, 3).</td>
    </tr>
  </tbody>
</table>

<p>
  Dari sisi keamanan, berkas <code>firestore.rules</code> menerapkan pola <em>Server-Mediated Access</em>
  (<code>allow read, write: if false;</code> untuk akses langsung dari browser). Seluruh pembacaan dan penulisan database
  hanya melalui fungsi server Rust (<code>src/api.rs</code>) setelah memverifikasi <em>cookie</em> sesi
  <code>HttpOnly; SameSite=Lax</code>, status kelengkapan 3/3 DM, dan verifikasi jabatan <code>level == 3</code> untuk
  eksekusi konsensus.
</p>

<!-- ============================ BAB 7 ============================ -->
<h1 class="bab bab-break">BAB 7. Halaman Home (Beranda)</h1>

<p>
  Halaman Home atau <strong>Beranda</strong> (rute <code>/</code>) berfungsi sebagai pusat kendali sesi GDSS yang adaptif
  terhadap status penilaian maupun peran pengguna yang sedang masuk. Elemen-elemen utama pada Halaman Home meliputi:
</p>
<ul>
  <li><strong>Bilah Navigasi Atas:</strong> menampilkan identitas aplikasi (<em>Ruang Keputusan SIEM</em>), tautan rute aktif
  (<em>Beranda</em>, <em>Penilaian saya</em>, <em>Hasil</em>), indikator jabatan &amp; nama pengguna yang login, tombol pengalih tema
  (Mode Gelap / Mode Terang), serta tombol <em>Keluar</em>.</li>
  <li><strong>Panel Hero Status Sesi (Adaptif RBAC):</strong> menampilkan tahap sesi saat ini beserta tombol aksi utama.
  Saat seluruh 3/3 penilai telah mengirim penilaian dan pengguna adalah <strong>CISO (Level 3)</strong>, tombol
  <em>Proses voting Borda</em> muncul aktif; sedangkan bagi <strong>SOC Analyst (Level 2)</strong> dan
  <strong>Network Admin (Level 1)</strong>, tombol eksekusi voting disembunyikan dan ditolak di sisi server.</li>
  <li><strong>Tiga Kartu Metrik Ringkas:</strong> menampilkan jumlah penilai yang selesai (<code>3/3</code>), jumlah kandidat
  yang dievaluasi (<code>5</code>), dan — setelah konsensus ditetapkan — <strong>Nilai Borda pemenang (0,3269)</strong> beserta
  Poin Borda (<code>1195,07</code>).</li>
  <li><strong>Panel Progres Penilai &amp; Panel Keputusan Kelompok:</strong> memperlihatkan status pengiriman dan stempel waktu
  masing-masing DM di sisi kiri, serta grafik batang horizontal hasil konsensus Borda Modul 7 (Wazuh hingga PRTG) di sisi kanan.</li>
  <li><strong>Tab Referensi Kandidat &amp; Kriteria:</strong> akordeon interaktif di bagian bawah Beranda agar setiap penilai
  dapat meninjau spesifikasi kelima kandidat dan rubrik skala 1–5 kapan saja.</li>
</ul>

<figure class="fig">
  <img src="{imgs['home_siap']}" alt="Halaman Beranda CISO saat 3/3 siap voting"/>
  <figcaption>
    <strong>Gambar 7.1 Halaman Home (Beranda) pada Kondisi 3/3 Siap Konsensus (Akun CISO · Level 3):</strong>
    Seluruh tiga penilai berstatus <em>Selesai menilai</em> dengan indikator hijau, dan tombol aksi utama
    <em>Proses voting Borda</em> aktif khusus bagi CISO selaku pemegang jabatan tertinggi.
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['home_dark']}" alt="Halaman Beranda pascakonsensus mode gelap"/>
  <figcaption>
    <strong>Gambar 7.2 Halaman Home (Beranda) Pascakonsensus — Mode Gelap:</strong>
    Setelah CISO memproses voting Borda Modul 7, kartu metrik menampilkan <code>0,3269</code> (Nilai Borda Wazuh, Poin
    <code>1195,07</code>) dan panel <em>Keputusan kelompok</em> menampilkan peringkat proporsional kelima kandidat.
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['home_light']}" alt="Halaman Beranda pascakonsensus mode terang"/>
  <figcaption>
    <strong>Gambar 7.3 Halaman Home (Beranda) Pascakonsensus — Mode Terang (Dual-Theme):</strong>
    Pengguna dapat beralih ke tema terang melalui tombol <em>Ganti tema</em> dengan keterbacaan kontras tinggi untuk
    kebutuhan presentasi di ruang kelas berproyektor terang.
  </figcaption>
</figure>

<!-- ============================ BAB 8 ============================ -->
<h1 class="bab bab-break">BAB 8. Progress Pembuatan dari Awal sampai Akhir &amp; Fitur Lain</h1>

<h2>8.1 Kronologi Progress Pembuatan Aplikasi (v1.0 hingga v1.4.0)</h2>
<p>
  Pengembangan aplikasi <strong>Ruang Keputusan SIEM</strong> dilakukan secara bertahap dan terukur mulai dari perancangan
  domain studi kasus, implementasi mesin matematis dan web full-stack, pembuatan artefak audit pendukung, hingga perbaikan
  total algoritma Borda berdasarkan masukan dosen pengampu.
</p>

<p class="tabel-caption">Tabel 8.1 Ringkasan Progress Pembuatan Aplikasi dari Awal sampai Akhir</p>
<table class="data">
  <thead>
    <tr>
      <th>Tahap</th>
      <th>Versi</th>
      <th>Lingkup Pekerjaan Utama</th>
      <th>Hasil &amp; Bukti Verifikasi</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">Tahap 1</td>
      <td>v1.0</td>
      <td>Perancangan studi kasus SIEM Tim SOC, penentuan 3 jabatan DM, 5 kriteria + rubrik 1–5, 5 alternatif nyata, dan skema koleksi Firestore.</td>
      <td>Dokumen <code>docs/RANCANGAN.md</code> &amp; <code>data/gdss_seed.json</code> terstruktur.</td>
    </tr>
    <tr>
      <td class="bold">Tahap 2</td>
      <td>v1.1</td>
      <td>Implementasi aplikasi web full-stack Rust/Leptos 0.8 (SSR + WASM), autentikasi 3 akun dengan cookie HttpOnly, form penilaian ROC+SAW, dan otorisasi RBAC Level 3.</td>
      <td>4 rute utama aktif (<code>/login</code>, <code>/</code>, <code>/penilaian</code>, <code>/hasil</code>) dengan penguncian form pascakonsensus.</td>
    </tr>
    <tr>
      <td class="bold">Tahap 3</td>
      <td>v1.2</td>
      <td>Integrasi <em>Dual-Engine Database</em> (Firebase Auth/Firestore + Mirror Lokal Atomik), prasetel skenario demo 1-klik, dan fitur <em>white-box audit</em> 4 desimal.</td>
      <td>Aplikasi dapat dijalankan 1-klik (<code>run.bat</code> / <code>./run.sh</code>) tanpa persiapan manual.</td>
    </tr>
    <tr>
      <td class="bold">Tahap 4</td>
      <td>v1.3</td>
      <td>Pembuatan workbook Excel dinamis (7 sheet), 4 diagram Microsoft Visio (<code>.vsdx</code> &amp; <code>.svg</code>), CLI <code>--eval</code>, serta CI/CD GitHub Actions &amp; rilis.</td>
      <td>Bundel rilis multi-platform + diagram Swimlane, DFD, ERD, dan Peta Audit E2E.</td>
    </tr>
    <tr>
      <td class="bold">Tahap 5 (Revisi Akhir)</td>
      <td class="bold">v1.4.0</td>
      <td><strong>Perbaikan total metode Borda sesuai Modul 7 GDSS</strong> (Bobot 5..1, akumulasi Skor SAW per ranking, Poin Borda, Total, Nilai Borda) di Rust, UI <code>/</code> &amp; <code>/hasil</code>, CLI, Excel 597 rumus, Visio, pengujian E2E Playwright, dan laporan lengkap.</td>
      <td>Unit test Rust <strong>5/5 PASS</strong> (termasuk uji persis angka Modul 7 PDF), Playwright E2E <strong>0 error &amp; 0 overflow</strong>, workbook Excel <strong>597 rumus 0 galat</strong>.</td>
    </tr>
  </tbody>
</table>

<h2>8.2 Halaman Login &amp; Prasetel Presentasi 1-Klik</h2>
<p>
  Halaman <code>/login</code> menyediakan form autentikasi email dan kata sandi standar serta panel akun demo dan tombol
  prasetel skenario sesi (<em>0/3 Mulai dari Nol</em>, <em>3/3 Siap Voting</em>, dan <em>Hasil Konsensus</em>) yang langsung
  tersinkron ke database agar demonstrasi di kelas berlangsung lancar tanpa perlu mengetik ulang data.
</p>
<figure class="fig">
  <img src="{imgs['login']}" alt="Halaman Login GDSS SIEM"/>
  <figcaption>
    <strong>Gambar 8.1 Halaman Login (<code>/login</code>):</strong>
    Menampilkan status sesi secara real-time, form login Decision Maker, tiga akun demo (CISO, SOC Analyst, Network Admin)
    beserta tombol <em>Masuk Cepat</em>, dan prasetel skenario sesi 1-klik.
  </figcaption>
</figure>

<h2>8.3 Halaman Penilaian Individual (ROC &amp; Matriks Skor 5×5)</h2>
<p>
  Pada rute <code>/penilaian</code>, setiap DM menyusun urutan prioritas kriteria dengan tombol <em>Naik</em>/<em>Turun</em>
  sehingga persentase bobot ROC langsung berubah secara reaktif, lalu mengisi skor 1 sampai 5 untuk kelima kandidat SIEM
  berpandukan rubrik baku. Validasi sisi klien dan server memastikan seluruh 25 sel (5 kandidat × 5 kriteria) terisi sebelum
  disimpan.
</p>
<figure class="fig">
  <img src="{imgs['penilaian_roc']}" alt="Halaman penilaian bagian urutan prioritas ROC"/>
  <figcaption>
    <strong>Gambar 8.2 Halaman Penilaian Individual — Pengurutan Prioritas Kriteria (ROC):</strong>
    Setiap pergeseran urutan kriteria langsung memperbarui bobot ROC otomatis (46%, 26%, 16%, 9%, 4%; total 1,0000).
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['penilaian_skor']}" alt="Halaman penilaian bagian pengisian skor kandidat"/>
  <figcaption>
    <strong>Gambar 8.3 Halaman Penilaian Individual — Matriks Skor Kandidat 1–5 Berbasis Rubrik:</strong>
    Bilah progres memantau kelengkapan 25/25 skor, dengan indikator selesai per kandidat dan penjelasan rubrik tiap tombol angka.
  </figcaption>
</figure>

<h2>8.4 Transparansi Sudut Pandang 3 DM, Audit Matematis 4 Desimal &amp; Penguncian Form</h2>
<p>
  Setelah CISO menetapkan konsensus, halaman <code>/hasil</code> membuka perbandingan sudut pandang ketiga penilai (CISO,
  SOC Analyst, Network Admin), diagram alur audit visual, serta panel <em>white-box</em> 4 desimal yang memuat Bobot ROC,
  Matriks Mentah (<code>X</code>), Matriks Normalisasi (<code>R</code>), dan Matriks Terbobot (<code>W×R</code>) lengkap
  dengan Bobot Borda (<code>×5</code> sampai <code>×1</code>). Bersamaan dengan itu, halaman <code>/penilaian</code> otomatis
  dikunci dalam mode baca-saja (<em>read-only</em>) agar hasil konsensus tidak dapat dimanipulasi kembali.
</p>

<figure class="fig">
  <img src="{imgs['hasil_dm']}" alt="Perbandingan sudut pandang 3 DM di halaman hasil"/>
  <figcaption>
    <strong>Gambar 8.4 Perbandingan Sudut Pandang Tiga Decision Maker pada Halaman <code>/hasil</code>:</strong>
    Menunjukkan secara transparan perbedaan prioritas utama dan indeks preferensi SAW antara CISO, SOC Analyst, dan Network Admin.
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['hasil_math']}" alt="Audit matematis 4 desimal di halaman hasil"/>
  <figcaption>
    <strong>Gambar 8.5 Panel Audit Matematis Lengkap (White-Box 4 Desimal):</strong>
    Menampilkan Bobot ROC (Σ = 1,0000), Matriks Mentah <code>X_ij</code> beserta acuan <code>min</code>/<code>max</code> kolom,
    Matriks Ternormalisasi <code>R_ij</code>, hingga Matriks Terbobot <code>W×R</code> yang cocok persis dengan Excel.
  </figcaption>
</figure>

<figure class="fig">
  <img src="{imgs['penilaian_kunci']}" alt="Form penilaian terkunci pascakonsensus"/>
  <figcaption>
    <strong>Gambar 8.6 Mekanisme Penguncian Integritas Data Pascakonsensus (<code>/penilaian</code>):</strong>
    Setelah konsensus ditetapkan, seluruh kontrol pengurutan dan tombol kirim penilaian dinonaktifkan baik di antarmuka maupun
    di fungsi server.
  </figcaption>
</figure>

<h2>8.5 Verifikasi Akses Seluruh DM (Level 1) &amp; Responsivitas Perangkat Mobile</h2>
<p>
  Sesuai ketentuan proyek akhir bahwa hasil konsensus harus dapat dilihat oleh seluruh pemangku kepentingan tanpa kecuali,
  pengujian E2E memverifikasi akun <strong>Network Admin (Level 1)</strong> membuka halaman <code>/hasil</code> pascakonsensus,
  sekaligus menguji tata letak responsif pada layar ponsel selebar <code>390 px</code> dengan hasil <code>0 px</code>
  <em>horizontal overflow</em>.
</p>

<figure class="fig mobile-pair">
  <div class="col-wide">
    <img src="{imgs['hasil_netadmin']}" alt="Akses halaman hasil oleh Network Admin Level 1"/>
  </div>
  <div class="col-narrow">
    <img src="{imgs['mobile_hasil']}" alt="Tampilan responsif mobile 390px halaman hasil"/>
  </div>
</figure>
<figcaption style="margin-top:-6pt;margin-bottom:12pt;">
  <strong>Gambar 8.7 Akses Hasil Konsensus oleh Network Admin (Level 1) di Desktop (Kiri) dan Viewport Mobile 390 px (Kanan):</strong>
  Membuktikan seluruh penilai memperoleh akses hasil penuh dan antarmuka responsif rapi tanpa pemotongan horizontal.
</figcaption>

<h2>8.6 Artefak Pendukung &amp; Hasil Pengujian Otomatis</h2>
<p>
  Selain aplikasi web dan laporan ini, repositori dilengkapi perangkat verifikasi silang yang seluruhnya telah diselaraskan
  dengan metode Borda Modul 7 GDSS pada rilis <code>v1.4.0</code>:
</p>
<p class="tabel-caption">Tabel 8.2 Ringkasan Verifikasi Kualitas &amp; Artefak Pendukung Rilis v1.4.0</p>
<table class="data">
  <thead>
    <tr>
      <th>Komponen Verifikasi</th>
      <th>Lokasi File / Perintah</th>
      <th>Hasil Audit Terbaru</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td class="bold">Unit Test Algoritma Rust</td>
      <td><code>cargo test --features ssr --lib</code> (<code>src/gdss.rs</code>)</td>
      <td><strong>5/5 Lulus</strong> (ROC, SAW, Borda Modul 7 Cantika/Angga/Rania, Tie-Break CISO, Simulasi 3 DM SIEM).</td>
    </tr>
    <tr>
      <td class="bold">Static Analysis &amp; Build</td>
      <td><code>cargo clippy --features ssr -- -D warnings</code> &amp; <code>cargo leptos build --release</code></td>
      <td><strong>0 peringatan</strong>, binary SSR + bundle WASM terkompilasi bersih.</td>
    </tr>
    <tr>
      <td class="bold">Verifikasi CLI Audit</td>
      <td><code>gdss-siem --eval</code></td>
      <td>Mencetak Tabel 1 (Bobot 5..1) dan Tabel 2 Borda Modul 7 (<code>Wazuh 1195,07 / 0,3269</code>; Total <code>3655,96 / 1,0000</code>).</td>
    </tr>
    <tr>
      <td class="bold">Workbook Excel Dinamis</td>
      <td><code>docs/Perhitungan-GDSS-SIEM.xlsx</code></td>
      <td><strong>7 sheet, 597 rumus aktif</strong> (kompatibel Excel 2007–365), <strong>0 galat</strong>, nilai cache terverifikasi.</td>
    </tr>
    <tr>
      <td class="bold">Diagram Microsoft Visio</td>
      <td><code>docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx</code> &amp; <code>docs/visio-preview/*.svg</code></td>
      <td><strong>4 halaman lengkap</strong>: Swimlane E2E, DFD Level 0 &amp; 1, ERD Firestore, dan Peta Audit Matematis Modul 7.</td>
    </tr>
    <tr>
      <td class="bold">Pengujian E2E Playwright</td>
      <td><code>scripts/e2e_capture_modul7.py</code></td>
      <td><strong>Lulus 100%</strong>: verifikasi RBAC Level 2 vs Level 3, klik voting live, seluruh angka Modul 7 tampil, <strong>0 console error</strong>, <strong>0 HTTP error</strong>, <strong>0 px overflow</strong>.</td>
    </tr>
  </tbody>
</table>

</body>
</html>
"""


def render_pdf(html_str: str):
    OUT_HTML.write_text(html_str, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(OUT_HTML.as_uri(), wait_until="networkidle")
        page.wait_for_timeout(300)
        page.pdf(
            path=str(OUT_PDF),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=(
                '<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:7.5pt;'
                'color:#71717A;padding:0 20mm;display:flex;justify-content:space-between;">'
                '<span>Laporan Proyek Akhir · GDSS Pemilihan SIEM (Modul 7 Borda)</span>'
                '<span>Praktikum Sistem Informasi</span>'
                '</div>'
            ),
            footer_template=(
                '<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:7.5pt;'
                'color:#71717A;padding:0 20mm;display:flex;justify-content:space-between;">'
                '<span>Farrel Faiziaulhaq Azmi (240605110176)</span>'
                '<span>Halaman <span class="pageNumber"></span> dari <span class="totalPages"></span></span>'
                '</div>'
            ),
            margin={"top": "20mm", "bottom": "20mm", "left": "18mm", "right": "18mm"},
        )
        browser.close()
    OUT_HTML.unlink(missing_ok=True)
    print(f"✓ PDF tersimpan di: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


# --------------------------------------------------------------------------- DOCX Builder (Booktabs, Zero Zebra)

INK_MAIN = RGBColor(0x18, 0x18, 0x1B)
INK_ACCENT = RGBColor(0x1E, 0x3A, 0x5F)
INK_MUTED = RGBColor(0x52, 0x52, 0x5B)


def _set_cell_margins(cell, top=80, bottom=80, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side in ("left", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "none")
        tcBorders.append(el)
    for side, spec in (("top", top), ("bottom", bottom)):
        el = OxmlElement(f"w:{side}")
        if spec is None:
            el.set(qn("w:val"), "none")
        else:
            sz, color = spec
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def _set_table_no_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def add_heading_bab(doc: Document, text: str, page_break: bool = True):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="4" w:color="1E3A5F"/></w:pBdr>'
    )
    pPr.append(pBdr)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = INK_ACCENT


def add_sub(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = INK_MAIN


def add_body(doc: Document, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.4
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = INK_MAIN


def add_formula_box(doc: Document, lines: list[str]):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.35
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="12" w:space="8" w:color="1E3A5F"/></w:pBdr>'
    )
    pPr.append(pBdr)
    r = p.add_run("\n".join(lines))
    r.font.name = "Consolas"
    r.font.size = Pt(9.2)
    r.font.color.rgb = INK_MAIN


def add_booktabs_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    alignments: list[str] | None = None,
    footer: list[str] | None = None,
):
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.5)
    rc.font.bold = True
    rc.font.color.rgb = INK_MAIN

    total_rows = 1 + len(rows) + (1 if footer else 0)
    tbl = doc.add_table(rows=total_rows, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    _set_table_no_borders(tbl)

    aligns = alignments or ["L"] * len(headers)
    align_map = {
        "L": WD_ALIGN_PARAGRAPH.LEFT,
        "C": WD_ALIGN_PARAGRAPH.CENTER,
        "R": WD_ALIGN_PARAGRAPH.RIGHT,
    }

    # Header
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
        _set_cell_margins(cell, top=85, bottom=85, left=75, right=75)
        _set_cell_borders(cell, top=(12, "18181B"), bottom=(8, "18181B"))
        p = cell.paragraphs[0]
        p.alignment = align_map[aligns[j]]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h_text)
        run.font.name = "Calibri"
        run.font.size = Pt(9.2)
        run.font.bold = True
        run.font.color.rgb = INK_MAIN

    # Body (100% latar putih polos — ZERO zebra striping / belang-belang)
    for i, r_data in enumerate(rows):
        row = tbl.rows[1 + i]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        is_last_body = (i == len(rows) - 1) and (footer is None)
        b_bot = (12, "18181B") if is_last_body else (4, "E4E4E7")
        for j, val in enumerate(r_data):
            cell = row.cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_margins(cell, top=70, bottom=70, left=75, right=75)
            _set_cell_borders(cell, top=None, bottom=b_bot)
            p = cell.paragraphs[0]
            p.alignment = align_map[aligns[j]]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(9.0)
            run.font.bold = (j == 0)
            run.font.color.rgb = INK_MAIN

    # Optional Footer Total
    if footer:
        row = tbl.rows[1 + len(rows)]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(footer):
            cell = row.cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(cell, top=80, bottom=80, left=75, right=75)
            _set_cell_borders(cell, top=(8, "52525B"), bottom=(12, "18181B"))
            p = cell.paragraphs[0]
            p.alignment = align_map[aligns[j]]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(val)
            run.font.name = "Calibri"
            run.font.size = Pt(9.2)
            run.font.bold = True
            run.font.color.rgb = INK_MAIN

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_figure_docx(doc: Document, filename: str, caption_label: str, caption_desc: str, width_cm: float = 15.6):
    path = IMG_DIR / filename
    assert path.exists(), f"Screenshot tidak ditemukan: {path}"
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(9)
    r1 = p_cap.add_run(caption_label + " ")
    r1.font.name = "Calibri"
    r1.font.size = Pt(8.8)
    r1.font.bold = True
    r1.font.color.rgb = INK_MAIN
    r2 = p_cap.add_run(caption_desc)
    r2.font.name = "Calibri"
    r2.font.size = Pt(8.8)
    r2.font.color.rgb = INK_MUTED


def build_docx():
    doc = Document()
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.2)
        sec.right_margin = Cm(2.2)
        sec.different_first_page_header_footer = True
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("Laporan Proyek Akhir · GDSS Pemilihan SIEM (Modul 7 Borda) · Praktikum SI")
        rh.font.name = "Calibri"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = INK_MUTED
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.LEFT
        rf = ftr.add_run("Farrel Faiziaulhaq Azmi (240605110176) · UIN Maulana Malik Ibrahim Malang")
        rf.font.name = "Calibri"
        rf.font.size = Pt(8.5)
        rf.font.color.rgb = INK_MUTED

    # Cover
    p_k = doc.add_paragraph()
    rk = p_k.add_run("LAPORAN PROYEK AKHIR · UJIAN AKHIR SEMESTER (UAS)\nPraktikum Sistem Informasi — Group Decision Support System (GDSS)")
    rk.font.name = "Calibri"
    rk.font.size = Pt(10)
    rk.font.bold = True
    rk.font.color.rgb = INK_MUTED

    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(36)
    p_t.paragraph_format.space_after = Pt(10)
    rt = p_t.add_run("Sistem Pendukung Keputusan Kelompok (GDSS)\nPemilihan SIEM untuk Tim SOC")
    rt.font.name = "Calibri"
    rt.font.size = Pt(22)
    rt.font.bold = True
    rt.font.color.rgb = INK_ACCENT

    add_body(
        doc,
        "Implementasi Web Full-Stack Berbasis Metode Rank Order Centroid (ROC), Simple Additive Weighting (SAW), "
        "dan Revisi Metode Borda Sesuai Modul 7 GDSS dengan Penyimpanan Cloud Firestore & Audit End-to-End."
    )

    add_booktabs_table(
        doc,
        "Identitas Penyusun & Aplikasi",
        ["Informasi", "Keterangan"],
        [
            ["Nama Mahasiswa", "Farrel Faiziaulhaq Azmi"],
            ["NIM / Kelas", "240605110176 / Praktikum Sistem Informasi D"],
            ["Dosen Pengampu", "Ashri Shabrina Afrah, M.T."],
            ["Repositori & Rilis", "github.com/farrelfaiziaulhaq/gdss-siem (v1.4.0)"],
            ["Teknologi Utama", "Rust, Leptos 0.8 (SSR + WASM), Axum, Firebase Auth & Cloud Firestore"],
            ["Institusi", "Teknik Informatika, Fakultas Sains dan Teknologi, UIN Maulana Malik Ibrahim Malang (2025/2026)"],
        ],
        alignments=["L", "L"],
    )

    # BAB 1
    add_heading_bab(doc, "BAB 1. Latar Belakang", page_break=True)
    add_body(
        doc,
        "Serangan siber terhadap organisasi di Indonesia meningkat tajam baik dari sisi volume maupun kompleksitasnya. "
        "Laporan tahunan BSSN mencatat miliaran anomali lalu lintas jaringan setiap tahun, dipertegas oleh insiden "
        "lumpuhnya PDNS 2 serta berlakunya UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) yang "
        "mewajibkan deteksi dan audit insiden keamanan secara cepat."
    )
    add_body(
        doc,
        "Pemilihan platform Security Information and Event Management (SIEM) untuk tim SOC skala menengah (~50 endpoint) "
        "tidak dapat diputuskan sepihak oleh satu orang karena melibatkan tiga sudut pandang berbeda: CISO (Level 3), "
        "SOC Analyst (Level 2), dan Network Administrator (Level 1). Aplikasi Ruang Keputusan SIEM dibangun sebagai "
        "GDSS berbasis web agar ketiga penilai dapat menilai kandidat secara independen dengan ROC dan SAW, lalu "
        "disatukan oleh CISO menggunakan metode Borda sesuai Modul 7 Praktikum Sistem Informasi (GDSS)."
    )
    add_booktabs_table(
        doc,
        "Tabel 1.1 Struktur Pemangku Kepentingan (Decision Maker)",
        ["Kode", "Jabatan", "Level", "Fokus Sudut Pandang", "Wewenang"],
        [
            ["DM 1", "CISO", "3", "Ketajaman alerting, efisiensi lisensi, tata kelola risiko", "Menilai + Eksekusi Voting Borda"],
            ["DM 2", "SOC Analyst", "2", "Korelasi rule MITRE ATT&CK, integrasi log, operasi harian", "Menilai + Lihat Hasil & Audit"],
            ["DM 3", "Network Admin", "1", "Integrasi perangkat jaringan, kemudahan instalasi & hardware", "Menilai + Lihat Hasil & Audit"],
        ],
        alignments=["L", "L", "C", "L", "L"],
    )

    # BAB 2
    add_heading_bab(doc, "BAB 2. Kriteria Pengambilan Keputusan")
    add_body(
        doc,
        "Evaluasi kandidat menggunakan lima kriteria baku (C1–C5): C1 Biaya Lisensi bertipe Cost (semakin rendah semakin hemat), "
        "sedangkan C2–C5 bertipe Benefit (semakin tinggi semakin baik). Setiap kriteria dilengkapi rubrik skala 1 sampai 5 "
        "yang tampil langsung di antarmuka penilaian."
    )
    add_booktabs_table(
        doc,
        "Tabel 2.1 Daftar Kriteria & Rubrik Skala 1 sampai 5",
        ["Kode", "Nama Kriteria", "Jenis", "Skor 1 (Terendah)", "Skor 3 (Menengah)", "Skor 5 (Tertinggi)"],
        [
            ["C1", "Biaya Lisensi", "Cost", "Tanpa biaya lisensi fitur inti", "Berbayar < US$300/bulan", "> US$1.000/bulan atau penawaran"],
            ["C2", "Fitur Alerting", "Benefit", "Tanpa alert otomatis", "Beberapa kanal, ambang sederhana", "Korelasi lintas sumber & MITRE ATT&CK"],
            ["C3", "Integrasi Log", "Benefit", "Hanya metrik, tanpa log", "Syslog & Windows Event Log", "Ratusan integrasi termasuk cloud"],
            ["C4", "Kemudahan Penggunaan", "Benefit", "Butuh tim khusus", "Konfigurasi manual cukup banyak", "Dipakai satu admin dalam satu hari"],
            ["C5", "Komunitas & Dukungan", "Benefit", "Dokumentasi minim", "Forum resmi & dukungan berbayar", "Komunitas sangat besar & repo terbuka"],
        ],
        alignments=["L", "L", "C", "L", "L", "L"],
    )

    # BAB 3
    add_heading_bab(doc, "BAB 3. Pembobotan Kriteria (Plus Bobot ROC)")
    add_body(
        doc,
        "Untuk menghindari tebakan persentase yang tidak konsisten, pembobotan dihitung otomatis menggunakan metode "
        "Rank Order Centroid (ROC) dari urutan prioritas kriteria 1 sampai 5 yang dipilih masing-masing Decision Maker."
    )
    add_formula_box(
        doc,
        [
            "w_k = (1 / n) * SUM(1 / i, i = k..n)   untuk n = 5 kriteria:",
            "Urutan 1 = 0,4567 (45,67%) | Urutan 2 = 0,2567 (25,67%) | Urutan 3 = 0,1567 (15,67%)",
            "Urutan 4 = 0,0900 ( 9,00%) | Urutan 5 = 0,0400 ( 4,00%) | Total = 1,0000 (100,00%)",
        ],
    )
    add_booktabs_table(
        doc,
        "Tabel 3.1 Prioritas dan Bobot ROC Masing-Masing Decision Maker",
        ["Kriteria", "Jenis", "CISO (L3)", "SOC Analyst (L2)", "Network Admin (L1)"],
        [
            ["C1 · Biaya Lisensi", "Cost", "#2 · 0,2567", "#5 · 0,0400", "#5 · 0,0400"],
            ["C2 · Fitur Alerting", "Benefit", "#1 · 0,4567", "#1 · 0,4567", "#4 · 0,0900"],
            ["C3 · Integrasi Log", "Benefit", "#3 · 0,1567", "#2 · 0,2567", "#1 · 0,4567"],
            ["C4 · Kemudahan Penggunaan", "Benefit", "#5 · 0,0400", "#3 · 0,1567", "#2 · 0,2567"],
            ["C5 · Komunitas & Dukungan", "Benefit", "#4 · 0,0900", "#4 · 0,0900", "#3 · 0,1567"],
        ],
        alignments=["L", "C", "R", "R", "R"],
        footer=["Total Bobot ROC", "", "1,0000", "1,0000", "1,0000"],
    )

    # BAB 4
    add_heading_bab(doc, "BAB 4. Alternatif Solusi SIEM & Monitoring")
    add_body(
        doc,
        "Lima kandidat nyata diuji secara seragam menggunakan rubrik yang sama: tiga platform SIEM (Wazuh, Splunk ES, "
        "Elastic Security) dan dua platform pemantauan infrastruktur/jaringan (Zabbix, PRTG Network Monitor)."
    )
    add_booktabs_table(
        doc,
        "Tabel 4.1 Daftar Lima Alternatif Kandidat",
        ["Kode", "Nama Alternatif", "Kategori", "Model Lisensi", "Ringkasan Teknis"],
        [
            ["A1", "Wazuh", "SIEM & XDR", "Open source (GPLv2)", "Agen multi-OS, rule MITRE ATT&CK, FIM, deteksi kerentanan, installer all-in-one ringan."],
            ["A2", "Splunk Enterprise Security", "SIEM Komersial", "Proprietary (penawaran)", "Korelasi enterprise & Risk-Based Alerting; edisi gratis 500 MB/hari tanpa alerting."],
            ["A3", "Elastic Security (ELK)", "SIEM", "Basic gratis; alert berbayar", ">400 integrasi ECS, MITRE ATT&CK; konektor notifikasi email/Slack/webhook mulai tier Platinum."],
            ["A4", "Zabbix", "Monitoring Infrastruktur", "Open source (AGPLv3)", "Monitoring agen/SNMP/log sangat ringan (2 CPU / 8 GiB); bukan SIEM murni."],
            ["A5", "PRTG Network Monitor", "Monitoring Jaringan", "Langganan per sensor", "Berbasis sensor jaringan, server khusus Windows, mulai US$200/bln; bukan SIEM murni."],
        ],
        alignments=["L", "L", "L", "L", "L"],
    )

    # BAB 5
    add_heading_bab(doc, "BAB 5. Metode yang Digunakan & Revisi Sistem Scoring Borda")
    add_sub(doc, "5.1 Perhitungan Individual (ROC + SAW)")
    add_body(
        doc,
        "Setiap DM menghitung matriks normalisasi SAW (Cost: r = min/x; Benefit: r = x/max) dan skor preferensi V_i = SUM(w_j * r_ij) "
        "yang juga direpresentasikan dalam skala 0–100 untuk diteruskan ke tahap konsensus Borda."
    )
    add_booktabs_table(
        doc,
        "Tabel 5.1 Skor Preferensi SAW (Skala 0–100) dan Peringkat Individual 3 DM",
        ["Kode", "Alternatif", "CISO (L3)", "SOC Analyst (L2)", "Network Admin (L1)"],
        [
            ["A1", "Wazuh", "96,87 (#1)", "94,87 (#1)", "78,80 (#3)"],
            ["A2", "Splunk Enterprise Security", "75,67 (#2)", "91,08 (#2)", "78,27 (#4)"],
            ["A3", "Elastic Security (ELK)", "66,90 (#4)", "81,03 (#3)", "79,00 (#2)"],
            ["A4", "Zabbix", "72,67 (#3)", "65,75 (#4)", "80,80 (#1)"],
            ["A5", "PRTG Network Monitor", "54,76 (#5)", "65,20 (#5)", "71,00 (#5)"],
        ],
        alignments=["L", "L", "R", "R", "R"],
    )

    add_sub(doc, "5.2 Audit & Perubahan Sistem Borda Lama (Salah) ke Metode Borda Modul 7 GDSS")
    add_body(
        doc,
        "Berdasarkan evaluasi dosen pengampu, sistem scoring Borda pada versi awal (v1.3.0) dinyatakan salah karena tidak "
        "sesuai dengan MODUL 7_Group Decision Support System (GDSS).pdf. Sistem lama hanya menjumlahkan bobot ordinal 4..0 "
        "tanpa memasukkan besaran skor SAW, memunculkan seri buatan antara Splunk ES dan Zabbix (7 vs 7), menihilkan PRTG "
        "menjadi 0 poin, dan tidak menghitung Nilai Borda ternormalisasi. Pada v1.4.0, seluruh mesin Rust, UI, Excel, dan "
        "Visio diperbaiki total mengikuti Modul 7 GDSS."
    )
    add_booktabs_table(
        doc,
        "Tabel 5.2 Perbandingan Sistem Borda Lama (Salah) vs Sistem Borda Baru (Modul 7 GDSS)",
        ["Aspek", "Sistem Lama (Salah · v1.3.0)", "Sistem Baru (Modul 7 GDSS · v1.4.0)"],
        [
            ["Bobot Ranking", "m - r (4, 3, 2, 1, 0) — peringkat #5 jadi 0", "W_r = m - r + 1 (5, 4, 3, 2, 1) — sesuai Tabel 1 Modul 7"],
            ["Isi Sel Matriks", "Hanya angka bulat bobot peringkat, skor SAW dibuang", "Akumulasi Skor Preferensi SAW (0–100) dari DM per posisi Ranking"],
            ["Poin & Nilai Borda", "Total bulat maks 12 poin; tidak ada Nilai Borda", "Poin Borda = SUM(S_i,r * W_r); Nilai Borda = Poin / Total (SUM = 1,0000)"],
            ["Hasil Kasus SIEM", "Wazuh 10; Splunk 7 & Zabbix 7 (seri buatan); Elastic 6; PRTG 0", "Wazuh 1195,07 (0,3269); Splunk 823,53 (0,2253); Zabbix 753,50 (0,2061); Elastic 692,90 (0,1895); PRTG 190,96 (0,0522)"],
        ],
        alignments=["L", "L", "L"],
    )

    add_booktabs_table(
        doc,
        "Tabel 5.3 Perhitungan Akhir GDSS — Metode Borda Modul 7 (Bobot #1=5 .. #5=1)",
        ["#", "Alternatif", "Rank 1 (×5)", "Rank 2 (×4)", "Rank 3 (×3)", "Rank 4 (×2)", "Rank 5 (×1)", "Poin Borda", "Nilai Borda"],
        [
            ["1", "Wazuh (A1)", "191,73", "0", "78,80", "0", "0", "1195,07", "0,3269"],
            ["2", "Splunk ES (A2)", "0", "166,75", "0", "78,27", "0", "823,53", "0,2253"],
            ["3", "Zabbix (A4)", "80,80", "0", "72,67", "65,75", "0", "753,50", "0,2061"],
            ["4", "Elastic (A3)", "0", "79,00", "81,03", "66,90", "0", "692,90", "0,1895"],
            ["5", "PRTG (A5)", "0", "0", "0", "0", "190,96", "190,96", "0,0522"],
        ],
        alignments=["C", "L", "R", "R", "R", "R", "R", "R", "R"],
        footer=["Σ", "Total", "", "", "", "", "", "3655,96", "1,0000"],
    )

    add_figure_docx(
        doc,
        "00_before_borda_lama_salah.png",
        "Gambar 5.1 Tampilan Lama /hasil (v1.3.0 — Sebelum Perbaikan):",
        "Masih memakai bobot +4..+0 tanpa akumulasi skor SAW, menimbulkan seri buatan 7 vs 7 dan PRTG 0 poin.",
    )
    add_figure_docx(
        doc,
        "06_hasil_hero_dan_borda_modul7.png",
        "Gambar 5.2 Tampilan Baru /hasil (v1.4.0 — Sesuai Modul 7 GDSS):",
        "Menampilkan Nilai Borda pemenang 0,3269 (Poin 1195,07 / 3655,96), Tabel 1 Bobot Borda, dan Tabel 2 Perhitungan Akhir GDSS.",
    )
    add_figure_docx(
        doc,
        "07b_tabel_borda_modul7_light.png",
        "Gambar 5.3 Rincian Panel Perhitungan Akhir GDSS (Metode Borda Modul 7 — Mode Terang):",
        "Menampilkan Tabel 1 Bobot Borda (5..1), Tabel 2 Perhitungan Akhir GDSS beserta baris Total, serta kontribusi skor SAW ketiga DM.",
    )

    # BAB 6
    add_heading_bab(doc, "BAB 6. Database Aplikasi")
    add_body(
        doc,
        "Database aplikasi menggunakan arsitektur Dual-Engine berbasis Firebase Authentication + Cloud Firestore yang "
        "disandingkan dengan Mirror Lokal JSON Atomik (data/runtime_firestore_mirror.json). Seluruh akses database "
        "dimediasi server Rust (firestore.rules menolak akses langsung browser) untuk menjamin kerahasiaan penilaian "
        "antar-DM dan penegakan RBAC Level 3."
    )
    add_booktabs_table(
        doc,
        "Tabel 6.1 Skema Koleksi Cloud Firestore",
        ["Path Koleksi", "Kunci", "Field Utama", "Fungsi"],
        [
            ["users/{uid}", "uid", "nama, email, jabatan, level (1–3)", "Profil pengguna dan level otoritas voting"],
            ["kriteria/{kode}", "C1..C5", "nama, jenis, urutan, deskripsi, skala[5]", "Data master kriteria dan rubrik skala 1–5"],
            ["alternatif/{kode}", "A1..A5", "nama, kategori, lisensi, ringkasan", "Data master 5 kandidat SIEM & monitoring"],
            ["sesi/{sesi_id}", "sesi_id", "judul, status (penilaian | selesai)", "Status sesi & penguncian form pascakonsensus"],
            ["sesi/{id}/penilaian/{uid}", "uid", "urutan_kriteria, bobot, nilai, skor, ranking", "Hasil ROC & SAW rahasia per Decision Maker"],
            ["konsensus/{sesi_id}", "sesi_id", "metode, bobot_borda, matriks_ranking, poin, total_poin, nilai_borda, ranking, pemenang", "Keputusan akhir Borda Modul 7 yang terbuka bagi semua DM"],
        ],
        alignments=["L", "L", "L", "L"],
    )

    # BAB 7
    add_heading_bab(doc, "BAB 7. Halaman Home (Beranda)")
    add_body(
        doc,
        "Halaman Home (/) menyajikan pusat kendali sesi yang menyesuaikan status penilaian dan level jabatan pengguna: "
        "navigasi utama, hero status adaptif (tombol Proses voting Borda hanya tampil untuk CISO saat 3/3 DM selesai), "
        "tiga kartu metrik sesi termasuk Nilai Borda pemenang (0,3269), panel Progres Penilai, panel Keputusan Kelompok, "
        "serta tab interaktif daftar kandidat & kriteria."
    )
    add_figure_docx(
        doc,
        "02_beranda_siap_voting_ciso.png",
        "Gambar 7.1 Halaman Home pada Kondisi 3/3 Siap Voting (Akun CISO · Level 3):",
        "Tombol Proses voting Borda aktif eksklusif bagi CISO setelah seluruh penilai selesai.",
    )
    add_figure_docx(
        doc,
        "04_beranda_konsensus_dark.png",
        "Gambar 7.2 Halaman Home Pascakonsensus (Mode Gelap):",
        "Menampilkan Nilai Borda pemenang 0,3269 (Poin 1195,07) dan grafik batang konsensus kelima kandidat.",
    )
    add_figure_docx(
        doc,
        "05_beranda_konsensus_light.png",
        "Gambar 7.3 Halaman Home Pascakonsensus (Mode Terang):",
        "Mendukung pengalihan tema terang dengan kontras tinggi untuk kebutuhan presentasi kelas.",
    )

    # BAB 8
    add_heading_bab(doc, "BAB 8. Progress Pembuatan dari Awal sampai Akhir & Fitur Lain")
    add_booktabs_table(
        doc,
        "Tabel 8.1 Kronologi Progress Pembuatan Aplikasi (v1.0 sampai v1.4.0)",
        ["Tahap", "Versi", "Lingkup Pekerjaan", "Hasil Verifikasi"],
        [
            ["Tahap 1", "v1.0", "Analisis kasus SIEM Tim SOC, 3 DM, 5 kriteria, 5 kandidat, skema Firestore", "RANCANGAN.md & gdss_seed.json"],
            ["Tahap 2", "v1.1", "Full-stack Rust/Leptos 0.8 (SSR+WASM), login 3 akun, form ROC+SAW, RBAC CISO", "4 rute aktif & cookie HttpOnly"],
            ["Tahap 3", "v1.2", "Dual-Engine Firestore + Mirror Lokal, prasetel demo 1-klik, audit 4 desimal", "Jalan 1-klik (run.bat / run.sh)"],
            ["Tahap 4", "v1.3", "Workbook Excel dinamis 7 sheet, 4 diagram Visio .vsdx/.svg, CLI --eval, CI/CD", "Artefak audit lengkap & rilis"],
            ["Tahap 5", "v1.4.0", "Revisi total Borda Modul 7 di Rust, UI, Excel 597 rumus, Visio, E2E & Laporan", "5/5 unit test PASS, 0 error E2E"],
        ],
        alignments=["L", "C", "L", "L"],
    )

    add_figure_docx(doc, "01_login.png", "Gambar 8.1 Halaman Login (/login):", "Form login Decision Maker, 3 akun demo 1-klik, dan prasetel skenario sesi.")
    add_figure_docx(doc, "03_penilaian_ciso_aktif.png", "Gambar 8.2 Halaman Penilaian — Prioritas Kriteria ROC:", "Pengurutan kriteria dengan bobot ROC otomatis.")
    add_figure_docx(doc, "03b_penilaian_skor_kandidat.png", "Gambar 8.3 Halaman Penilaian — Skor Kandidat 1–5:", "Matriks skor 25/25 sel dilengkapi rubrik baku tiap kriteria.")
    add_figure_docx(doc, "08_hasil_sudut_pandang_dm.png", "Gambar 8.4 Perbandingan Sudut Pandang 3 DM (/hasil):", "Ringkasan pilihan utama dan indeks SAW CISO, SOC Analyst, dan Network Admin.")
    add_figure_docx(doc, "09_hasil_audit_matematis_4desimal.png", "Gambar 8.5 Panel Audit Matematis 4 Desimal:", "White-box Bobot ROC, Matriks Mentah X, Normalisasi R, dan Matriks Terbobot W×R.")
    add_figure_docx(doc, "10_penilaian_terkunci.png", "Gambar 8.6 Penguncian Form Pascakonsensus:", "Seluruh kontrol input penilaian otomatis read-only setelah konsensus ditetapkan.")
    add_figure_docx(doc, "11_hasil_akses_netadmin.png", "Gambar 8.7 Akses Hasil oleh Network Admin (Level 1):", "Membuktikan seluruh level jabatan dapat mengakses hasil akhir dan audit matematis.")
    add_figure_docx(doc, "12_mobile_hasil_390px.png", "Gambar 8.8 Responsivitas Layar Mobile 390 px:", "Tampilan halaman hasil rapi di layar ponsel dengan 0 px horizontal overflow.", width_cm=6.2)

    doc.save(OUT_DOCX)
    print(f"✓ DOCX tersimpan di: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


def main():
    html_str = build_html()
    render_pdf(html_str)
    build_docx()


if __name__ == "__main__":
    main()
