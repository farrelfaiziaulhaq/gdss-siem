#!/usr/bin/env python3
"""Generator Diagram Microsoft Visio (.vsdx) & Pratinjau SVG End-to-End untuk Audit UAS GDSS SIEM.

Menghasilkan:
1. docs/Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx (OpenXML Visio 2013-2024+, 4 halaman lengkap):
   - Halaman 1: 01_Swimlane_Alur_E2E (Cross-Functional Flowchart 5 Swimlane End-to-End)
   - Halaman 2: 02_DFD_Konteks_dan_Level_1 (Diagram Konteks DFD Level 0 & DFD Level 1)
   - Halaman 3: 03_ERD_dan_Skema_Database (ERD Konseptual & Struktur Koleksi Cloud Firestore)
   - Halaman 4: 04_Audit_Matematis_dan_RBAC (Peta Audit 5 Ketentuan UAS, Keamanan & Verifikasi Hitungan)
2. docs/visio-preview/*.svg (4 diagram vektor resolusi tinggi agar dapat langsung dilihat di GitHub/Browser
   tanpa harus membuka aplikasi Microsoft Visio).

Pemakaian:
    python3 scripts/generate_visio.py
"""

from pathlib import Path
from xml.sax.saxutils import escape
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT_VSDX = ROOT / "docs" / "Analisa-dan-Audit-E2E-GDSS-SIEM.vsdx"
PREVIEW_DIR = ROOT / "docs" / "visio-preview"

NS_MAIN = "http://schemas.microsoft.com/office/visio/2012/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

# Ukuran kanvas tiap halaman: 16 x 10 inci (setara 1600 x 1000 px pada SVG)
PAGE_W = 16.0
PAGE_H = 10.0
PX = 100.0


class DiagramPage:
    def __init__(self, page_id: int, name: str, slug: str, title: str, subtitle: str):
        self.page_id = page_id
        self.name = name
        self.slug = slug
        self.title = title
        self.subtitle = subtitle
        self._next_id = 1
        self.boxes = []
        self.lines = []

    def add_box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: list[str] | None = None,
        fill: str = "#111827",
        stroke: str = "#6366F1",
        title_color: str = "#F8FAFC",
        body_color: str = "#CBD5E1",
        header_tag: str | None = None,
        tag_color: str = "#A5B4FC",
        dashed: bool = False,
        align: str = "left",
    ) -> int:
        sid = self._next_id
        self._next_id += 1
        self.boxes.append(
            {
                "id": sid,
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "title": title,
                "lines": lines or [],
                "fill": fill,
                "stroke": stroke,
                "title_color": title_color,
                "body_color": body_color,
                "header_tag": header_tag,
                "tag_color": tag_color,
                "dashed": dashed,
                "align": align,
            }
        )
        return sid

    def add_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        label: str = "",
        color: str = "#818CF8",
        from_id: int | None = None,
        to_id: int | None = None,
        dashed: bool = False,
    ) -> int:
        sid = self._next_id
        self._next_id += 1
        self.lines.append(
            {
                "id": sid,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "label": label,
                "color": color,
                "from_id": from_id,
                "to_id": to_id,
                "dashed": dashed,
            }
        )
        return sid

    def to_visio_page_xml(self) -> str:
        shapes_xml = []
        connects_xml = []

        # Header banner shape
        header_id = self._next_id + 500
        shapes_xml.append(
            _visio_rect_shape(
                sid=header_id,
                x=0.35,
                y_top=0.25,
                w=PAGE_W - 0.70,
                h=0.82,
                text=f"{self.title}\n{self.subtitle}",
                fill="#0F172A",
                stroke="#4F46E5",
                text_color="#F8FAFC",
                font_pt=13,
                bold=True,
                dashed=False,
            )
        )

        for b in self.boxes:
            parts = []
            if b["header_tag"]:
                parts.append(f"[{b['header_tag']}]")
            if b["title"]:
                parts.append(b["title"])
            parts.extend(b["lines"])
            full_text = "\n".join(parts)
            shapes_xml.append(
                _visio_rect_shape(
                    sid=b["id"],
                    x=b["x"],
                    y_top=b["y"],
                    w=b["w"],
                    h=b["h"],
                    text=full_text,
                    fill=b["fill"],
                    stroke=b["stroke"],
                    text_color=b["title_color"],
                    font_pt=9,
                    bold=False,
                    dashed=b["dashed"],
                )
            )

        for ln in self.lines:
            shapes_xml.append(
                _visio_line_shape(
                    sid=ln["id"],
                    x1=ln["x1"],
                    y1_top=ln["y1"],
                    x2=ln["x2"],
                    y2_top=ln["y2"],
                    label=ln["label"],
                    stroke=ln["color"],
                    dashed=ln["dashed"],
                )
            )
            if ln["from_id"] is not None:
                connects_xml.append(
                    f'<Connect FromSheet="{ln["id"]}" FromCell="BeginX" FromPart="9" ToSheet="{ln["from_id"]}" ToCell="PinX" ToPart="3"/>'
                )
            if ln["to_id"] is not None:
                connects_xml.append(
                    f'<Connect FromSheet="{ln["id"]}" FromCell="EndX" FromPart="12" ToSheet="{ln["to_id"]}" ToCell="PinX" ToPart="3"/>'
                )

        connects_block = (
            f"<Connects>{''.join(connects_xml)}</Connects>" if connects_xml else ""
        )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<PageContents xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
            f"<Shapes>{''.join(shapes_xml)}</Shapes>"
            f"{connects_block}"
            "</PageContents>"
        )

    def to_svg(self) -> str:
        vw = int(PAGE_W * PX)
        vh = int(PAGE_H * PX)
        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" width="{vw}" height="{vh}">',
            "<defs>",
            '<linearGradient id="bg-grad" x1="0" y1="0" x2="1" y2="1">',
            '<stop offset="0%" stop-color="#070913"/>',
            '<stop offset="100%" stop-color="#0D1326"/>',
            "</linearGradient>",
            '<marker id="arrow-indigo" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#818CF8"/>',
            "</marker>",
            '<marker id="arrow-gold" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#F6C97A"/>',
            "</marker>",
            '<marker id="arrow-emerald" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#34D399"/>',
            "</marker>",
            "</defs>",
            f'<rect width="{vw}" height="{vh}" fill="url(#bg-grad)"/>',
            # Header bar
            f'<rect x="35" y="24" width="{vw - 70}" height="78" rx="14" fill="#10172B" stroke="#4F46E5" stroke-width="1.6"/>',
            f'<text x="58" y="57" fill="#F8FAFC" font-family="Segoe UI, Plus Jakarta Sans, Arial, sans-serif" font-size="21" font-weight="700">{escape(self.title)}</text>',
            f'<text x="58" y="83" fill="#A6B4CF" font-family="Consolas, IBM Plex Mono, monospace" font-size="13">{escape(self.subtitle)}</text>',
            f'<text x="{vw - 58}" y="58" text-anchor="end" fill="#F6C97A" font-family="Consolas, monospace" font-size="13" font-weight="700">GDSS-SIEM · AUDIT E2E VISIO</text>',
            f'<text x="{vw - 58}" y="82" text-anchor="end" fill="#818CF8" font-family="Consolas, monospace" font-size="12">Halaman {self.page_id + 1} / 4 · {escape(self.name)}</text>',
        ]

        # Render boxes first (lanes/containers are added before inner boxes)
        for b in self.boxes:
            bx = b["x"] * PX
            by = b["y"] * PX
            bw = b["w"] * PX
            bh = b["h"] * PX
            dash = ' stroke-dasharray="6 4"' if b["dashed"] else ""
            out.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="12" '
                f'fill="{b["fill"]}" stroke="{b["stroke"]}" stroke-width="1.6"{dash}/>'
            )
            cur_y = by + 22
            tx = bx + (bw / 2 if b["align"] == "center" else 15)
            anchor = "middle" if b["align"] == "center" else "start"
            if b["header_tag"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["tag_color"]}" '
                    f'font-family="Consolas, IBM Plex Mono, monospace" font-size="10.5" font-weight="700">{escape(b["header_tag"])}</text>'
                )
                cur_y += 19
            if b["title"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["title_color"]}" '
                    f'font-family="Segoe UI, Plus Jakarta Sans, Arial, sans-serif" font-size="13.5" font-weight="700">{escape(b["title"])}</text>'
                )
                cur_y += 19
            for line in b["lines"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["body_color"]}" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="11.5">{escape(line)}</text>'
                )
                cur_y += 16.5

        # Render arrows on top
        for ln in self.lines:
            x1, y1 = ln["x1"] * PX, ln["y1"] * PX
            x2, y2 = ln["x2"] * PX, ln["y2"] * PX
            marker = "arrow-indigo"
            if ln["color"].upper() == "#F6C97A":
                marker = "arrow-gold"
            elif ln["color"].upper() == "#34D399":
                marker = "arrow-emerald"
            dash = ' stroke-dasharray="5 4"' if ln["dashed"] else ""
            out.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{ln["color"]}" stroke-width="2"{dash} marker-end="url(#{marker})"/>'
            )
            if ln["label"]:
                mx = (x1 + x2) / 2
                my = (y1 + y2) / 2 - 6
                lw = max(len(ln["label"]) * 6.8 + 14, 48)
                out.append(
                    f'<rect x="{mx - lw / 2:.1f}" y="{my - 12:.1f}" width="{lw:.1f}" height="17" rx="5" fill="#0B1021" stroke="{ln["color"]}" stroke-width="0.9"/>'
                )
                out.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" fill="#E2E8F0" '
                    f'font-family="Consolas, monospace" font-size="10.5">{escape(ln["label"])}</text>'
                )

        out.append("</svg>")
        return "\n".join(out)


def _visio_rect_shape(
    sid: int,
    x: float,
    y_top: float,
    w: float,
    h: float,
    text: str,
    fill: str,
    stroke: str,
    text_color: str,
    font_pt: int = 9,
    bold: bool = False,
    dashed: bool = False,
) -> str:
    pin_x = x + w / 2.0
    pin_y = PAGE_H - (y_top + h / 2.0)
    loc_x = w / 2.0
    loc_y = h / 2.0
    line_pattern = "2" if dashed else "1"
    style_val = "1" if bold else "0"
    size_in_pt = f"{font_pt / 72.0:.5f}"
    return (
        f'<Shape ID="{sid}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
        f'<Cell N="PinX" V="{pin_x:.4f}"/>'
        f'<Cell N="PinY" V="{pin_y:.4f}"/>'
        f'<Cell N="Width" V="{w:.4f}"/>'
        f'<Cell N="Height" V="{h:.4f}"/>'
        f'<Cell N="LocPinX" V="{loc_x:.4f}"/>'
        f'<Cell N="LocPinY" V="{loc_y:.4f}"/>'
        f'<Cell N="FillForegnd" V="{fill}"/>'
        f'<Cell N="FillPattern" V="1"/>'
        f'<Cell N="LineColor" V="{stroke}"/>'
        f'<Cell N="LineWeight" V="0.018"/>'
        f'<Cell N="LinePattern" V="{line_pattern}"/>'
        f'<Cell N="Rounding" V="0.10"/>'
        f'<Cell N="VerticalAlign" V="1"/>'
        '<Section N="Character"><Row IX="0">'
        f'<Cell N="Color" V="{text_color}"/>'
        f'<Cell N="Size" V="{size_in_pt}"/>'
        f'<Cell N="Style" V="{style_val}"/>'
        "</Row></Section>"
        '<Section N="Paragraph"><Row IX="0"><Cell N="HorzAlign" V="1"/></Row></Section>'
        '<Section N="Geometry" IX="0">'
        '<Cell N="NoFill" V="0"/><Cell N="NoLine" V="0"/>'
        '<Row T="MoveTo" IX="1"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="2"><Cell N="X" V="{w:.4f}"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="3"><Cell N="X" V="{w:.4f}"/><Cell N="Y" V="{h:.4f}"/></Row>'
        f'<Row T="LineTo" IX="4"><Cell N="X" V="0"/><Cell N="Y" V="{h:.4f}"/></Row>'
        '<Row T="LineTo" IX="5"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        "</Section>"
        f"<Text>{escape(text)}</Text>"
        "</Shape>"
    )


def _visio_line_shape(
    sid: int,
    x1: float,
    y1_top: float,
    x2: float,
    y2_top: float,
    label: str,
    stroke: str,
    dashed: bool = False,
) -> str:
    import math

    bx, by = x1, PAGE_H - y1_top
    ex, ey = x2, PAGE_H - y2_top
    dx, dy = ex - bx, ey - by
    length = max(math.hypot(dx, dy), 0.05)
    angle = math.atan2(dy, dx)
    pin_x = (bx + ex) / 2.0
    pin_y = (by + ey) / 2.0
    line_pattern = "2" if dashed else "1"
    text_tag = f"<Text>{escape(label)}</Text>" if label else ""
    return (
        f'<Shape ID="{sid}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
        '<Cell N="ObjType" V="2"/>'
        f'<Cell N="PinX" V="{pin_x:.4f}"/>'
        f'<Cell N="PinY" V="{pin_y:.4f}"/>'
        f'<Cell N="Width" V="{length:.4f}"/>'
        '<Cell N="Height" V="0"/>'
        f'<Cell N="LocPinX" V="{length / 2.0:.4f}"/>'
        '<Cell N="LocPinY" V="0"/>'
        f'<Cell N="Angle" V="{angle:.6f}"/>'
        f'<Cell N="BeginX" V="{bx:.4f}"/>'
        f'<Cell N="BeginY" V="{by:.4f}"/>'
        f'<Cell N="EndX" V="{ex:.4f}"/>'
        f'<Cell N="EndY" V="{ey:.4f}"/>'
        f'<Cell N="LineColor" V="{stroke}"/>'
        '<Cell N="LineWeight" V="0.020"/>'
        f'<Cell N="LinePattern" V="{line_pattern}"/>'
        '<Cell N="EndArrow" V="4"/>'
        '<Section N="Character"><Row IX="0">'
        '<Cell N="Color" V="#E2E8F0"/><Cell N="Size" V="0.11111"/>'
        "</Row></Section>"
        '<Section N="Geometry" IX="0">'
        '<Cell N="NoFill" V="1"/><Cell N="NoLine" V="0"/>'
        '<Row T="MoveTo" IX="1"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="2"><Cell N="X" V="{length:.4f}"/><Cell N="Y" V="0"/></Row>'
        "</Section>"
        f"{text_tag}"
        "</Shape>"
    )


def build_page_1_swimlane() -> DiagramPage:
    p = DiagramPage(
        0,
        "01_Swimlane_Alur_E2E",
        "01_swimlane_alur_e2e",
        "Diagram 1 · Cross-Functional Swimlane End-to-End (Alur GDSS Pemilihan SIEM)",
        "Pemisahan tanggung jawab 3 Decision Maker, Antarmuka Web Leptos (SSR+WASM), Backend Rust (RBAC), Mesin ROC+SAW+Borda, & Database",
    )

    lanes = [
        ("LANE 1 · 3 DECISION MAKER", "Peran Penilai", ["CISO (Lvl 3) · SOC (Lvl 2)", "Network Admin (Lvl 1)"], 1.22, 1.55, "#0D1528", "#3B82F6"),
        ("LANE 2 · WEB CLIENT (WASM)", "Leptos 0.8 Hydrate", ["Rute: /login, /,", "/penilaian, /hasil"], 2.90, 1.55, "#0F172A", "#6366F1"),
        ("LANE 3 · RUST SERVER (SSR)", "Axum + Leptos ServerFn", ["Cookie HttpOnly &", "Otorisasi Level Jabatan"], 4.58, 1.55, "#111827", "#818CF8"),
        ("LANE 4 · ENGINE GDSS MURNI", "Modul src/gdss.rs", ["ROC -> SAW -> Borda", "+ Tie-Breaker CISO"], 6.26, 1.55, "#131B2E", "#A5B4FC"),
        ("LANE 5 · FIREBASE & MIRROR", "Dual-Engine Database", ["Firebase Auth & Firestore", "+ Mirror Lokal Terpadu"], 7.94, 1.72, "#0E1A2B", "#34D399"),
    ]
    for tag, ttl, sub_lines, y, h, fill, stroke in lanes:
        p.add_box(0.35, y, 2.55, h, ttl, sub_lines, fill=fill, stroke=stroke, header_tag=tag, tag_color=stroke)
        p.add_box(2.98, y, 12.67, h, "", [], fill="#090D1C", stroke="#1E293B", dashed=True)

    # Langkah E2E di sepanjang swimlane
    s1 = p.add_box(3.20, 1.34, 2.25, 1.30, "1. Login Per Jabatan", ["Masuk akun masing-masing", "Penilaian bersifat independen"], "#162038", "#3B82F6", header_tag="AKTOR DM")
    s2 = p.add_box(3.20, 3.02, 2.25, 1.30, "2. Form /login", ["Kirim kredensial via ActionForm", "1-klik akun demo tersedia"], "#17213A", "#6366F1", header_tag="UI LEPTOS")
    s3 = p.add_box(3.20, 4.70, 2.25, 1.30, "3. Verifikasi & Sesi", ["api::masuk() -> sign_in()", "Set-Cookie HttpOnly + SameSite"], "#1A2440", "#818CF8", header_tag="SERVER FN")
    s4 = p.add_box(3.20, 8.08, 2.25, 1.42, "4. Auth & Profil Level", ["Validasi sandi Identity Toolkit", "Baca users/{uid} (level 1..3)"], "#10262B", "#34D399", header_tag="AUTH + DB", tag_color="#34D399")

    s5 = p.add_box(5.85, 1.34, 2.35, 1.30, "5. Susun Prioritas & Skor", ["Urutkan 5 kriteria C1..C5", "Isi 25 skor (5 alt × 5 krit)"], "#162038", "#3B82F6", header_tag="TIAP DM (3x)")
    s6 = p.add_box(5.85, 3.02, 2.35, 1.30, "6. Validasi Stepper 5×5", ["Cek 25/25 sel terisi penuh", "Pratinjau persen bobot ROC"], "#17213A", "#6366F1", header_tag="FORM /penilaian")
    s7 = p.add_box(5.85, 4.70, 2.35, 1.30, "7. Guard Pra-Konsensus", ["Tolak bila konsensus sudah ada", "Validasi rentang skor 1..5"], "#1A2440", "#818CF8", header_tag="kirim_penilaian()")
    s8 = p.add_box(5.85, 6.38, 2.35, 1.30, "8. Hitung ROC & SAW", ["ROC: Σw = 1,0000", "SAW: Cost min/x, Ben x/max"], "#1E2646", "#A5B4FC", header_tag="gdss::roc + saw")
    s9 = p.add_box(5.85, 8.08, 2.35, 1.42, "9. Simpan Penilaian Rahasia", ["sesi/{id}/penilaian/{uid}", "Tertutup dari DM lain"], "#10262B", "#34D399", header_tag="FIRESTORE + MIRROR", tag_color="#34D399")

    s10 = p.add_box(8.62, 1.34, 2.25, 1.30, "10. Eksekusi Voting", ["Hanya CISO (Level 3)", "Setelah 3/3 DM selesai"], "#251E18", "#F6C97A", header_tag="KHUSUS CISO", tag_color="#F6C97A")
    s11 = p.add_box(8.62, 4.70, 2.25, 1.30, "11. Gerbang RBAC Server", ["Cek semua_selesai == true", "Cek user.level == 3 (CISO)"], "#251E28", "#F6C97A", header_tag="proses_konsensus()", tag_color="#F6C97A")
    s12 = p.add_box(8.62, 6.38, 2.25, 1.30, "12. Borda Modul 7 GDSS", ["Bobot W = 5, 4, 3, 2, 1", "Poin = Σ(SAW×W), Nilai = P/ΣP"], "#1E2646", "#F6C97A", header_tag="gdss::borda()", tag_color="#F6C97A")
    s13 = p.add_box(8.62, 8.08, 2.25, 1.42, "13. Kunci & Catat Hasil", ["Tulis konsensus/{sesi_id}", "Kunci permanen form nilai"], "#10262B", "#34D399", header_tag="WRITE-LOCK DB", tag_color="#34D399")

    s14 = p.add_box(11.30, 3.02, 4.10, 1.30, "14. Dasbor Hasil & Audit White-Box (/hasil)", ["Terbuka bagi SEMUA DM (CISO, SOC, Network Admin)", "Tabel Bobot Borda + Tabel Akhir GDSS + Matriks 4 desimal"], "#1B2544", "#F6C97A", header_tag="TRANSPARANSI PENUH", tag_color="#F6C97A")
    s15 = p.add_box(11.30, 1.34, 4.10, 1.30, "15. Keputusan Konsensus Ditetapkan", ["Pemenang: WAZUH (Poin 1195,07 · Nilai Borda 0,3269)", "#2 Splunk ES (823,53 / 0,2253) > #3 Zabbix (753,50 / 0,2061)"], "#262015", "#F6C97A", header_tag="KEPUTUSAN KELOMPOK", tag_color="#F6C97A")

    p.add_arrow(4.32, 2.64, 4.32, 3.02, "", from_id=s1, to_id=s2)
    p.add_arrow(4.32, 4.32, 4.32, 4.70, "POST", from_id=s2, to_id=s3)
    p.add_arrow(4.32, 6.00, 4.32, 8.08, "REST", color="#34D399", from_id=s3, to_id=s4)
    p.add_arrow(5.45, 1.98, 5.85, 1.98, "Sesi OK", from_id=s1, to_id=s5)
    p.add_arrow(7.02, 2.64, 7.02, 3.02, "", from_id=s5, to_id=s6)
    p.add_arrow(7.02, 4.32, 7.02, 4.70, "JSON", from_id=s6, to_id=s7)
    p.add_arrow(7.02, 6.00, 7.02, 6.38, "", from_id=s7, to_id=s8)
    p.add_arrow(7.02, 7.68, 7.02, 8.08, "Simpan", color="#34D399", from_id=s8, to_id=s9)
    p.add_arrow(8.20, 1.98, 8.62, 1.98, "3/3 Masuk", color="#F6C97A", from_id=s5, to_id=s10)
    p.add_arrow(9.74, 2.64, 9.74, 4.70, "Klik Vote", color="#F6C97A", from_id=s10, to_id=s11)
    p.add_arrow(9.74, 6.00, 9.74, 6.38, "RBAC OK", color="#F6C97A", from_id=s11, to_id=s12)
    p.add_arrow(9.74, 7.68, 9.74, 8.08, "Simpan", color="#34D399", from_id=s12, to_id=s13)
    p.add_arrow(10.87, 8.75, 13.35, 4.32, "Buka Hasil Semua DM", color="#F6C97A", from_id=s13, to_id=s14)
    p.add_arrow(13.35, 3.02, 13.35, 2.64, "Audit E2E", color="#F6C97A", from_id=s14, to_id=s15)
    return p


def build_page_2_dfd() -> DiagramPage:
    p = DiagramPage(
        1,
        "02_DFD_Konteks_dan_Level_1",
        "02_dfd_konteks_dan_level_1",
        "Diagram 2 · Data Flow Diagram — Konteks (Level 0) & Dekomposisi Proses (DFD Level 1)",
        "Aliran data lengkap antara 3 Entitas Eksternal (CISO, SOC Analyst, Network Admin), 4 Proses Utama, dan 5 Data Store Firestore",
    )

    # Panel kiri: DFD Level 0 (Konteks)
    p.add_box(0.35, 1.25, 4.65, 8.40, "A. DIAGRAM KONTEKS (DFD LEVEL 0)", [], "#0A0F1F", "#334155", header_tag="LEVEL 0", dashed=True)
    e0_ciso = p.add_box(0.65, 2.05, 1.75, 1.25, "CISO", ["Level 3 (Tertinggi)", "Nilai + Eksekusi Vote"], "#1E2238", "#F6C97A", header_tag="ENTITAS 1", tag_color="#F6C97A")
    e0_soc = p.add_box(0.65, 4.65, 1.75, 1.25, "SOC Analyst", ["Level 2", "Penilai Operasional"], "#162038", "#6366F1", header_tag="ENTITAS 2")
    e0_net = p.add_box(0.65, 7.25, 1.75, 1.25, "Network Admin", ["Level 1", "Penilai Infrastruktur"], "#162038", "#3B82F6", header_tag="ENTITAS 3")
    proc0 = p.add_box(2.90, 4.20, 1.85, 2.25, "0.0 Sistem GDSS Pemilihan SIEM", ["Rust/Leptos SSR+WASM", "ROC + SAW + Borda", "Firestore + Mirror"], "#1B2545", "#818CF8", header_tag="SISTEM UTAMA", align="center")

    p.add_arrow(2.40, 2.65, 3.65, 4.20, "Nilai + Perintah Vote", color="#F6C97A", from_id=e0_ciso, to_id=proc0)
    p.add_arrow(2.40, 5.25, 2.90, 5.25, "Urutan & 25 Skor", from_id=e0_soc, to_id=proc0)
    p.add_arrow(2.40, 7.85, 3.65, 6.45, "Urutan & 25 Skor", from_id=e0_net, to_id=proc0)
    p.add_arrow(3.95, 6.45, 1.85, 8.50, "Hasil Konsensus", color="#34D399", dashed=True)

    # Panel kanan: DFD Level 1
    p.add_box(5.25, 1.25, 10.40, 8.40, "B. DEKOMPOSISI DFD LEVEL 1 (4 PROSES INTI & 5 DATA STORE)", [], "#0A0F1F", "#334155", header_tag="LEVEL 1", dashed=True)

    dm_box = p.add_box(5.55, 2.05, 2.15, 2.35, "3 Decision Maker", ["• CISO (Level 3)", "• SOC Analyst (Level 2)", "• Network Admin (Level 1)", "Login & Input Independen"], "#162038", "#6366F1", header_tag="ENTITAS LUAR")
    ciso_only = p.add_box(5.55, 5.55, 2.15, 1.65, "CISO (Jabatan Tertinggi)", ["Wewenang eksklusif", "memicu konsensus Borda"], "#262015", "#F6C97A", header_tag="OTORITAS LEVEL 3", tag_color="#F6C97A")
    semua_dm = p.add_box(5.55, 7.75, 2.15, 1.55, "Seluruh Decision Maker", ["Menerima laporan akhir", "& rincian audit 4 desimal"], "#10262B", "#34D399", header_tag="PENERIMA HASIL", tag_color="#34D399")

    p1 = p.add_box(8.55, 1.95, 2.85, 1.45, "1.0 Autentikasi & Sesi", ["sign_in / lookup / refresh", "Terbitkan Cookie HttpOnly"], "#1B2440", "#818CF8", header_tag="PROSES 1.0")
    p2 = p.add_box(8.55, 3.85, 2.85, 1.55, "2.0 Evaluasi ROC & SAW", ["Validasi 25 skor (1..5)", "Hitung bobot ROC & skor SAW"], "#1B2440", "#818CF8", header_tag="PROSES 2.0")
    p3 = p.add_box(8.55, 5.85, 2.85, 1.55, "3.0 Konsensus Voting Borda", ["Verifikasi 3/3 selesai & Level 3", "Borda Count + Tie-Break CISO"], "#251F24", "#F6C97A", header_tag="PROSES 3.0", tag_color="#F6C97A")
    p4 = p.add_box(8.55, 7.80, 2.85, 1.50, "4.0 Pelaporan & Audit E2E", ["Buka penilaian pascakonsensus", "Sajikan matriks X, R, W×R"], "#132930", "#34D399", header_tag="PROSES 4.0", tag_color="#34D399")

    d1 = p.add_box(12.45, 1.95, 2.90, 1.15, "D1 · users/{uid}", ["Profil, email, jabatan, level"], "#0E1F28", "#34D399", header_tag="DATA STORE 1", tag_color="#34D399")
    d2 = p.add_box(12.45, 3.35, 2.90, 1.15, "D2 · kriteria & alternatif", ["C1..C5 (rubrik) & A1..A5"], "#0E1F28", "#34D399", header_tag="DATA STORE 2", tag_color="#34D399")
    d3 = p.add_box(12.45, 4.75, 2.90, 1.25, "D3 · sesi/{id}/penilaian/{uid}", ["Bobot ROC, nilai 5×5, ranking SAW"], "#0E1F28", "#34D399", header_tag="DATA STORE 3", tag_color="#34D399")
    d4 = p.add_box(12.45, 6.25, 2.90, 1.25, "D4 · konsensus/{sesi_id}", ["Poin Borda, pemenang, catatan seri"], "#0E1F28", "#F6C97A", header_tag="DATA STORE 4", tag_color="#F6C97A")
    d5 = p.add_box(12.45, 7.75, 2.90, 1.45, "D5 · runtime_firestore_mirror", ["Sinkronisasi JSON atomik (.tmp)", "Menjamin jalan 1-klik offline"], "#152336", "#818CF8", header_tag="DATA STORE 5")

    p.add_arrow(7.70, 2.65, 8.55, 2.65, "Email+Sandi", from_id=dm_box, to_id=p1)
    p.add_arrow(7.70, 3.85, 8.55, 4.55, "Prioritas+Skor", from_id=dm_box, to_id=p2)
    p.add_arrow(7.70, 6.45, 8.55, 6.55, "Trigger Vote", color="#F6C97A", from_id=ciso_only, to_id=p3)
    p.add_arrow(8.55, 8.55, 7.70, 8.55, "Hasil & Bukti", color="#34D399", from_id=p4, to_id=semua_dm)

    p.add_arrow(11.40, 2.55, 12.45, 2.55, "Baca Profil", color="#34D399", from_id=p1, to_id=d1)
    p.add_arrow(12.45, 3.95, 11.40, 4.35, "Master C/A", color="#34D399", from_id=d2, to_id=p2)
    p.add_arrow(11.40, 4.95, 12.45, 5.25, "Tulis SAW", color="#34D399", from_id=p2, to_id=d3)
    p.add_arrow(12.45, 5.65, 11.40, 6.25, "3 Ranking", color="#34D399", from_id=d3, to_id=p3)
    p.add_arrow(11.40, 6.75, 12.45, 6.85, "Tulis Borda", color="#F6C97A", from_id=p3, to_id=d4)
    p.add_arrow(12.45, 7.15, 11.40, 8.35, "Baca Hasil", color="#F6C97A", from_id=d4, to_id=p4)
    p.add_arrow(13.90, 7.50, 13.90, 7.75, "Mirror", color="#818CF8", from_id=d4, to_id=d5)
    return p


def build_page_3_erd() -> DiagramPage:
    p = DiagramPage(
        2,
        "03_ERD_dan_Skema_Database",
        "03_erd_dan_skema_database",
        "Diagram 3 · Entity-Relationship Diagram (ERD Konseptual) & Skema Dokumen Cloud Firestore",
        "Pemetaan relasi 1:N dan 1:1 antar koleksi NoSQL Cloud Firestore beserta aturan keamanan Server-Mediated Access",
    )

    u = p.add_box(
        0.55, 1.55, 3.35, 2.65,
        "users/{uid}",
        [
            "PK  uid : String (Firebase Auth UID)",
            "    nama : String",
            "    email : String (Unique)",
            "    jabatan : String (CISO | SOC | NetAdmin)",
            "    level : u8 (3 = Tertinggi, 2, 1)",
        ],
        "#131D36", "#3B82F6", header_tag="ENTITAS / KOLEKSI 1"
    )

    s = p.add_box(
        6.15, 1.55, 3.55, 2.25,
        "sesi/{sesi_id}",
        [
            'PK  sesi_id : "pemilihan-siem-2026"',
            '    judul : "Pemilihan SIEM untuk tim SOC"',
            '    status : "penilaian" | "selesai"',
        ],
        "#161F38", "#818CF8", header_tag="ENTITAS / KOLEKSI 2"
    )

    kon = p.add_box(
        11.80, 1.55, 3.75, 3.05,
        "konsensus/{sesi_id}",
        [
            "PK,FK sesi_id : String (Relasi 1:1 ke sesi)",
            "      metode : \"Borda (Modul 7 GDSS)\"",
            "      bobot_borda : [5, 4, 3, 2, 1]",
            "      matriks_ranking : Map<Alt, Vec<f64>>",
            "      poin & total_poin : f64 (3655,96)",
            "      nilai_borda : Map<Alt, f64> (Σ=1,0000)",
            "      pemenang : \"A1\" (Wazuh · 0,3269)",
            "      diproses_oleh, diproses_pada, catatan",
        ],
        "#251F17", "#F6C97A", header_tag="ENTITAS / KOLEKSI 6 (HASIL)", tag_color="#F6C97A"
    )

    pen = p.add_box(
        5.55, 4.85, 4.75, 3.55,
        "sesi/{sesi_id}/penilaian/{uid}",
        [
            "PK,FK sesi_id : String (Subcollection sesi)",
            "PK,FK uid : String (1 penilaian per DM per sesi)",
            "      nama, jabatan, level : Snapshot penilai",
            "      urutan_kriteria : Array<KodeKriteria> (5 item)",
            "      bobot : Map<KodeKriteria, f64> (Bobot ROC, Σ=1)",
            "      nilai : Map<KodeAlt, Map<KodeKrit, u8>> (25 sel)",
            "      skor : Map<KodeAlt, f64> (Preferensi SAW)",
            "      ranking : Array<KodeAlt> (Urut skor tertinggi)",
            "      dikirim_pada : ISO-8601 WIB",
        ],
        "#17243E", "#6366F1", header_tag="ENTITAS / SUBKOLEKSI 5 (INTI)"
    )

    kr = p.add_box(
        0.55, 5.15, 3.55, 2.85,
        "kriteria/{kode}",
        [
            "PK  kode : \"C1\" .. \"C5\"",
            "    nama : String",
            "    jenis : \"cost\" (C1) | \"benefit\" (C2..C5)",
            "    urutan : u8 (1..5)",
            "    deskripsi : String",
            "    skala : Array<String> (Rubrik skor 1..5)",
        ],
        "#10252C", "#34D399", header_tag="MASTER REFERENSI 3", tag_color="#34D399"
    )

    al = p.add_box(
        11.80, 5.35, 3.75, 2.75,
        "alternatif/{kode}",
        [
            "PK  kode : \"A1\" .. \"A5\"",
            "    nama : Wazuh | Splunk | Elastic | Zabbix | PRTG",
            "    kategori : SIEM/XDR | Monitoring",
            "    lisensi : Model biaya lisensi",
            "    ringkasan : Spesifikasi teknis kandidat",
        ],
        "#10252C", "#34D399", header_tag="MASTER REFERENSI 4", tag_color="#34D399"
    )

    sec = p.add_box(
        0.55, 8.65, 15.00, 1.05,
        "Arsitektur Keamanan & Portabilitas Database: firestore.rules menolak seluruh akses langsung browser (allow read, write: if false) — 100% akses dimediasi backend Rust.",
        ["Dilengkapi Dual-Engine Sync: otomatis terhubung ke Cloud Firestore / Emulator (:8088) sekaligus menyimpan salinan atomik di data/runtime_firestore_mirror.json (jalan 1-klik tanpa setup manual)."],
        "#0F172A", "#4F46E5", header_tag="KEAMANAN & RELIABILITAS DATA"
    )
    _ = sec

    p.add_arrow(3.90, 2.95, 5.55, 5.65, "1 : N (mengirim)", from_id=u, to_id=pen)
    p.add_arrow(7.92, 3.80, 7.92, 4.85, "1 : N (memuat)", from_id=s, to_id=pen)
    p.add_arrow(9.70, 2.65, 11.80, 2.65, "1 : 1 (menghasilkan)", color="#F6C97A", from_id=s, to_id=kon)
    p.add_arrow(4.10, 6.55, 5.55, 6.55, "referensi kode C1..C5", color="#34D399", from_id=kr, to_id=pen, dashed=True)
    p.add_arrow(11.80, 6.65, 10.30, 6.65, "referensi kode A1..A5", color="#34D399", from_id=al, to_id=pen, dashed=True)
    p.add_arrow(10.30, 5.60, 12.60, 4.60, "agregasi 3 ranking -> Borda", color="#F6C97A", from_id=pen, to_id=kon)
    return p


def build_page_4_audit() -> DiagramPage:
    p = DiagramPage(
        3,
        "04_Audit_Matematis_dan_RBAC",
        "04_audit_matematis_dan_rbac",
        "Diagram 4 · Peta Audit Kepatuhan UAS, Verifikasi Silang Hitungan Matematis & Kontrol Keamanan RBAC",
        "Ketertelusuran 100% antara Ketentuan Proyek Akhir, Rumus ROC-SAW-Borda, Kode Rust (Unit Test), dan 588 Rumus Excel",
    )

    # Baris atas: 5 ketentuan UAS
    ketentuan = [
        ("KETENTUAN 1", "Tema Studi Kasus Nyata", ["Pemilihan SIEM Tim SOC", "Data BSSN & Insiden PDNS 2", "5 Kandidat × 5 Kriteria"]),
        ("KETENTUAN 2", "Minimal 3 Decision Maker", ["1. CISO (Level 3)", "2. SOC Analyst (Level 2)", "3. Network Admin (Level 1)"]),
        ("KETENTUAN 3", "Website dengan 3 Akun", ["Leptos 0.8 SSR + WASM", "Autentikasi per email/sandi", "Cookie sesi HttpOnly"]),
        ("KETENTUAN 4", "Nilai Individu + Vote CISO", ["ROC + SAW per akun (rahasia)", "Voting Borda dikunci khusus", "akun Level 3 (CISO)"]),
        ("KETENTUAN 5", "Hasil Terbuka Semua DM", ["Pascakonsensus semua level", "(Level 1, 2, 3) akses penuh", "/hasil & audit matematis"]),
    ]
    kx = 0.45
    for tag, ttl, lines in ketentuan:
        p.add_box(kx, 1.35, 2.92, 1.85, ttl, lines, "#131D35", "#34D399", header_tag=f"✓ {tag} · LULUS", tag_color="#34D399")
        kx += 3.06

    # Baris tengah: Verifikasi matematis 3 DM -> Borda (Modul 7 GDSS)
    dm1 = p.add_box(
        0.45, 3.60, 3.55, 3.25,
        "DM 1 · CISO (Level 3)",
        [
            "Prioritas: C2 > C1 > C3 > C5 > C4",
            "Bobot ROC: 0,4567 | 0,2567 | 0,1567 | 0,09 | 0,04",
            "#1 Wazuh (A1)       SAW = 96,87 (×5)",
            "#2 Splunk ES (A2)   SAW = 75,67 (×4)",
            "#3 Zabbix (A4)      SAW = 72,67 (×3)",
            "#4 Elastic (A3)     SAW = 66,90 (×2)",
            "#5 PRTG (A5)        SAW = 54,76 (×1)",
        ],
        "#1B223B", "#F6C97A", header_tag="HASIL SAW CISO", tag_color="#F6C97A"
    )

    dm2 = p.add_box(
        4.25, 3.60, 3.55, 3.25,
        "DM 2 · SOC Analyst (Level 2)",
        [
            "Prioritas: C2 > C3 > C4 > C5 > C1",
            "Bobot ROC: 0,4567 | 0,2567 | 0,1567 | 0,09 | 0,04",
            "#1 Wazuh (A1)       SAW = 94,87 (×5)",
            "#2 Splunk ES (A2)   SAW = 91,08 (×4)",
            "#3 Elastic (A3)     SAW = 81,03 (×3)",
            "#4 Zabbix (A4)      SAW = 65,75 (×2)",
            "#5 PRTG (A5)        SAW = 65,20 (×1)",
        ],
        "#162038", "#6366F1", header_tag="HASIL SAW SOC ANALYST"
    )

    dm3 = p.add_box(
        8.05, 3.60, 3.55, 3.25,
        "DM 3 · Network Admin (Level 1)",
        [
            "Prioritas: C3 > C4 > C5 > C2 > C1",
            "Bobot ROC: 0,4567 | 0,2567 | 0,1567 | 0,09 | 0,04",
            "#1 Zabbix (A4)      SAW = 80,80 (×5)",
            "#2 Elastic (A3)     SAW = 79,00 (×4)",
            "#3 Wazuh (A1)       SAW = 78,80 (×3)",
            "#4 Splunk ES (A2)   SAW = 78,27 (×2)",
            "#5 PRTG (A5)        SAW = 71,00 (×1)",
        ],
        "#162038", "#3B82F6", header_tag="HASIL SAW NETWORK ADMIN"
    )

    borda_box = p.add_box(
        12.05, 3.60, 3.50, 3.25,
        "Borda Modul 7 GDSS (W = 5..1)",
        [
            "#1 WAZUH     1195,07 -> 0,3269 (32,69%)",
            "#2 Splunk ES  823,53 -> 0,2253 (22,53%)",
            "#3 Zabbix     753,50 -> 0,2061 (20,61%)",
            "#4 Elastic    692,90 -> 0,1895 (18,95%)",
            "#5 PRTG       190,96 -> 0,0522 ( 5,22%)",
            "Total Poin = 3655,96 · Σ Nilai = 1,0000",
            "100% Cocok Modul 7, Rust & Excel Dinamis",
        ],
        "#262015", "#F6C97A", header_tag="KEPUTUSAN FINAL", tag_color="#F6C97A"
    )

    p.add_arrow(11.60, 5.20, 12.05, 5.20, "Σ(SAW×W)", color="#F6C97A", from_id=dm3, to_id=borda_box)
    _ = (dm1, dm2)

    # Baris bawah: Bukti Audit Kode, Excel, E2E
    p.add_box(
        0.45, 7.25, 4.85, 2.30,
        "Audit Keamanan & Integritas Sesi",
        [
            "• Server Guard 1: Non-CISO panggil proses_konsensus() -> Ditolak Server",
            "• Server Guard 2: Voting sebelum 3/3 DM selesai -> Ditolak Server",
            "• Server Guard 3: Edit nilai pascakonsensus -> Ditolak & Form Terkunci",
            "• Kerahasiaan: Skor DM lain tidak dikirim ke klien sebelum konsensus",
        ],
        "#11192E", "#818CF8", header_tag="BUKTI AUDIT KEAMANAN"
    )
    p.add_box(
        5.55, 7.25, 4.85, 2.30,
        "Verifikasi Silang 3 Sumber Independen",
        [
            "• Unit Test Rust (src/gdss.rs): 5 test lulus (termasuk uji Modul 7 PDF)",
            "• CLI Verifier: gdss-siem --eval (cetak Tabel 1 & Tabel 2 Modul 7)",
            "• Workbook Excel: docs/Perhitungan-GDSS-SIEM.xlsx (7 sheet rumus aktif)",
            "• Web White-Box: /hasil menampilkan Bobot Borda, Matriks Ranking & 4 desimal",
        ],
        "#11192E", "#34D399", header_tag="BUKTI AUDIT MATEMATIS", tag_color="#34D399"
    )
    p.add_box(
        10.65, 7.25, 4.90, 2.30,
        "Kesiapan Presentasi 1-Klik Tanpa Setup Manual",
        [
            "• Dual-Engine DB: Firebase Emulator (:8088/:4000) + Mirror Lokal Terpadu",
            "• Data Terintegrasi: data/gdss_seed.json tertanam langsung di binary",
            "• Peluncur 1-Klik: run.bat, demo-siap-voting.bat, demo-hasil-konsensus.bat",
            "• Prasetel Langsung di UI Login: 0/3 Kosong | 3/3 Siap Vote | Konsensus",
        ],
        "#11192E", "#F6C97A", header_tag="BUKTI KESIAPAN DEMO UAS", tag_color="#F6C97A"
    )
    return p


def write_vsdx(pages: list[DiagramPage], out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)

    page_overrides = "".join(
        f'<Override PartName="/visio/pages/page{i + 1}.xml" ContentType="application/vnd.ms-visio.page+xml"/>'
        for i in range(len(pages))
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/visio/document.xml" ContentType="application/vnd.ms-visio.drawing.main+xml"/>'
        '<Override PartName="/visio/pages/pages.xml" ContentType="application/vnd.ms-visio.pages+xml"/>'
        f"{page_overrides}"
        '<Override PartName="/visio/windows.xml" ContentType="application/vnd.ms-visio.windows+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>"
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/document" Target="visio/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
        "</Relationships>"
    )

    core_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        "<dc:title>Analisa dan Audit End-to-End GDSS Pemilihan SIEM untuk Tim SOC</dc:title>"
        "<dc:subject>Proyek Akhir UAS Praktikum Sistem Informasi - ROC, SAW, Borda Count</dc:subject>"
        "<dc:creator>Farrel Faiziaulhaq Azmi &amp; Tim GDSS SIEM</dc:creator>"
        "<dc:description>Diagram Swimlane E2E, DFD Level 0 &amp; 1, ERD Cloud Firestore, dan Peta Audit Matematis GDSS SIEM</dc:description>"
        '<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-08T11:30:00Z</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-08T11:30:00Z</dcterms:modified>'
        "</cp:coreProperties>"
    )

    app_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Microsoft Visio</Application>"
        "<AppVersion>16.0000</AppVersion>"
        "</Properties>"
    )

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<VisioDocument xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
        '<DocumentSettings TopPage="0" DefaultTextStyle="0" DefaultLineStyle="0" DefaultFillStyle="0"/>'
        "<Colors>"
        '<ColorEntry IX="0" RGB="#000000"/>'
        '<ColorEntry IX="1" RGB="#FFFFFF"/>'
        '<ColorEntry IX="2" RGB="#4F46E5"/>'
        '<ColorEntry IX="3" RGB="#34D399"/>'
        '<ColorEntry IX="4" RGB="#F6C97A"/>'
        "</Colors>"
        "<FaceNames>"
        '<FaceName ID="1" Name="Segoe UI" UnicodeRanges="-536870145 1073786111 1 0" CharSets="536871423 -65536" Panos="2 11 5 2 4 2 4 2 2 3" Flags="325"/>'
        "</FaceNames>"
        "<StyleSheets>"
        '<StyleSheet ID="0" NameU="Normal" Name="Normal">'
        '<Cell N="LineWeight" V="0.01389"/>'
        '<Cell N="LineColor" V="#6366F1"/>'
        '<Cell N="LinePattern" V="1"/>'
        '<Cell N="FillForegnd" V="#111827"/>'
        '<Cell N="FillBkgnd" V="#070913"/>'
        '<Cell N="FillPattern" V="1"/>'
        '<Section N="Character"><Row IX="0"><Cell N="Font" V="1"/><Cell N="Color" V="#F8FAFC"/><Cell N="Size" V="0.125"/></Row></Section>'
        '<Section N="Paragraph"><Row IX="0"><Cell N="HorzAlign" V="1"/></Row></Section>'
        "</StyleSheet>"
        "</StyleSheets>"
        "</VisioDocument>"
    )

    document_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/pages" Target="pages/pages.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.microsoft.com/visio/2010/relationships/windows" Target="windows.xml"/>'
        "</Relationships>"
    )

    pages_entries = []
    pages_rels_entries = []
    for idx, pg in enumerate(pages):
        rid = f"rId{idx + 1}"
        pages_entries.append(
            f'<Page ID="{idx}" NameU="{escape(pg.name)}" Name="{escape(pg.name)}" ViewScale="-1" ViewCenterX="{PAGE_W / 2:.2f}" ViewCenterY="{PAGE_H / 2:.2f}">'
            "<PageSheet>"
            f'<Cell N="PageWidth" V="{PAGE_W:.4f}"/>'
            f'<Cell N="PageHeight" V="{PAGE_H:.4f}"/>'
            '<Cell N="PageScale" V="1" U="IN_F"/>'
            '<Cell N="DrawingScale" V="1" U="IN_F"/>'
            '<Cell N="DrawingSizeType" V="0"/>'
            '<Cell N="DrawingScaleType" V="0"/>'
            '<Cell N="InhibitSnap" V="0"/>'
            "</PageSheet>"
            f'<Rel r:id="{rid}"/>'
            "</Page>"
        )
        pages_rels_entries.append(
            f'<Relationship Id="{rid}" Type="http://schemas.microsoft.com/visio/2010/relationships/page" Target="page{idx + 1}.xml"/>'
        )

    pages_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Pages xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
        f"{''.join(pages_entries)}"
        "</Pages>"
    )
    pages_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{''.join(pages_rels_entries)}"
        "</Relationships>"
    )

    windows_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Windows xmlns="{NS_MAIN}" ClientWidth="1440" ClientHeight="900">'
        '<Window ID="0" WindowType="Drawing" WindowState="1073741824" WindowLeft="0" WindowTop="0" WindowWidth="1440" WindowHeight="900" ContainerType="Page" Page="0" ViewScale="-1" ViewCenterX="8.0" ViewCenterY="5.0"/>'
        "</Windows>"
    )

    files_to_pack = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "docProps/core.xml": core_xml,
        "docProps/app.xml": app_xml,
        "visio/document.xml": document_xml,
        "visio/_rels/document.xml.rels": document_rels,
        "visio/pages/pages.xml": pages_xml,
        "visio/pages/_rels/pages.xml.rels": pages_rels,
        "visio/windows.xml": windows_xml,
    }
    for idx, pg in enumerate(pages):
        files_to_pack[f"visio/pages/page{idx + 1}.xml"] = pg.to_visio_page_xml()

    # Validasi seluruh XML well-formed sebelum ditulis ke .vsdx
    for name, xml_content in files_to_pack.items():
        ET.fromstring(xml_content.encode("utf-8"))

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_content in files_to_pack.items():
            zf.writestr(name, xml_content.encode("utf-8"))


def main():
    pages = [
        build_page_1_swimlane(),
        build_page_2_dfd(),
        build_page_3_erd(),
        build_page_4_audit(),
    ]
    write_vsdx(pages, OUT_VSDX)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for pg in pages:
        svg_path = PREVIEW_DIR / f"{pg.slug}.svg"
        svg_xml = pg.to_svg()
        ET.fromstring(svg_xml.encode("utf-8"))
        svg_path.write_text(svg_xml, encoding="utf-8")
        print(f"SVG dibuat  : {svg_path.relative_to(ROOT)}")
    print(f"VSDX dibuat : {OUT_VSDX.relative_to(ROOT)} ({OUT_VSDX.stat().st_size:,} bytes, {len(pages)} halaman)")


if __name__ == "__main__":
    main()
