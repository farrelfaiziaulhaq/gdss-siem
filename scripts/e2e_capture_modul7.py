#!/usr/bin/env python3
"""Uji E2E Playwright & Pengambilan Screenshot Asli GDSS SIEM (Modul 7 Borda).

Menjalankan binary release `gdss-siem`, mengeksekusi alur penuh End-to-End di browser Chromium
(Login, RBAC Non-CISO vs CISO, Penilaian ROC+SAW, Eksekusi Voting Borda Modul 7, Verifikasi
seluruh angka 4 desimal, Penguncian Form, Dual-Theme Dark/Light, Akses Level 1, Mobile 390px),
dan menyimpan tangkapan layar resolusi tinggi (2x HiDPI) di `docs/e2e-live/`.
"""

from pathlib import Path
import os
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "e2e-live"
BIN_PATH = ROOT / "target" / "release" / ("gdss-siem.exe" if os.name == "nt" else "gdss-siem")
BASE_URL = "http://127.0.0.1:3017"


def wait_server(url: str, timeout: float = 20.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Server tidak merespons di {url} dalam {timeout} detik.")


def main():
    assert BIN_PATH.exists(), f"Binary belum dibangun: {BIN_PATH}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Gunakan mirror lokal sementara khusus E2E agar tidak mengotori state lain
    e2e_mirror = ROOT / "data" / "runtime_firestore_mirror.json"
    env = os.environ.copy()
    env["LEPTOS_SITE_ADDR"] = "127.0.0.1:3017"
    env["LEPTOS_SITE_ROOT"] = str(ROOT / "target" / "site")
    env["GDSS_MODE"] = "siap-voting"
    env["GDSS_MIRROR_PATH"] = str(e2e_mirror)
    env["GDSS_USE_EMULATOR"] = "0"

    proc = subprocess.Popen(
        [str(BIN_PATH)],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        wait_server(f"{BASE_URL}/login")
        print(f"✓ Server gdss-siem v1.4.0 aktif di {BASE_URL}")

        console_errors: list[str] = []
        page_errors: list[str] = []
        http_errors: list[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(
                viewport={"width": 1440, "height": 900},
                device_scale_factor=2,
                locale="id-ID",
            )
            page = ctx.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "response",
                lambda res: http_errors.append(f"{res.status} {res.url}")
                if res.status >= 400 and not res.url.endswith("/favicon.ico")
                else None,
            )

            # 1. Halaman Login (Dark Mode)
            page.goto(f"{BASE_URL}/login", wait_until="networkidle")
            page.wait_for_timeout(500)
            # Pastikan skenario 3/3 Siap Voting aktif
            page.get_by_role("button", name="3/3 Siap Voting").click()
            page.wait_for_timeout(700)
            page.screenshot(path=str(OUT_DIR / "01_login.png"), full_page=False)
            print("✓ 01_login.png")

            # 2. Uji RBAC: Login SOC Analyst (Level 2) -> tombol voting TIDAK boleh muncul
            soc_row = page.locator(".baris-demo-akun", has_text="SOC Analyst")
            soc_row.get_by_role("button", name="Masuk Cepat").click()
            page.wait_for_url(f"{BASE_URL}/", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            assert page.get_by_role("button", name="Proses voting Borda").count() == 0, (
                "BUG RBAC: SOC Analyst tidak boleh melihat tombol Proses voting Borda!"
            )
            print("✓ Verifikasi RBAC Level 2 (SOC Analyst): tombol voting tersembunyi")

            # Logout SOC Analyst
            page.get_by_role("button", name="Keluar").click()
            page.wait_for_url(f"{BASE_URL}/login", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)

            # 3. Login CISO (Level 3) pada kondisi 3/3 Siap Voting
            ciso_row = page.locator(".baris-demo-akun", has_text="CISO")
            ciso_row.get_by_role("button", name="Masuk Cepat").click()
            page.wait_for_url(f"{BASE_URL}/", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(600)
            assert page.get_by_role("button", name="Proses voting Borda").count() == 1, (
                "Tombol Proses voting Borda harus tampil untuk CISO (Level 3) saat 3/3 selesai!"
            )
            page.screenshot(path=str(OUT_DIR / "02_beranda_siap_voting_ciso.png"), full_page=False)
            print("✓ 02_beranda_siap_voting_ciso.png")

            # 4. Halaman /penilaian CISO (sebelum terkunci)
            page.goto(f"{BASE_URL}/penilaian", wait_until="networkidle")
            page.wait_for_timeout(600)
            page.screenshot(path=str(OUT_DIR / "03_penilaian_ciso_aktif.png"), full_page=False)
            # Capture bagian matriks skor kandidat Wazuh
            page.locator("section[aria-labelledby='judul-isian']").scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT_DIR / "03b_penilaian_skor_kandidat.png"), full_page=False)
            print("✓ 03_penilaian_ciso_aktif.png & 03b_penilaian_skor_kandidat.png")

            # 5. Kembali ke Beranda dan EKSEKUSI VOTING BORDA MODUL 7 secara nyata!
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.wait_for_timeout(500)
            page.get_by_role("button", name="Proses voting Borda").click()
            page.wait_for_timeout(1200)
            page.wait_for_load_state("networkidle")

            # Cek apakah sudah pindah ke /hasil atau tetap di /
            if page.url.rstrip("/").endswith("/hasil"):
                page.goto(f"{BASE_URL}/", wait_until="networkidle")
                page.wait_for_timeout(500)

            body_home = page.inner_text("body")
            assert "0,3269" in body_home, f"Nilai Borda 0,3269 tidak ditemukan di Beranda!"
            assert "1195,07" in body_home, f"Poin Borda 1195,07 tidak ditemukan di Beranda!"
            page.screenshot(path=str(OUT_DIR / "04_beranda_konsensus_dark.png"), full_page=False)
            print("✓ 04_beranda_konsensus_dark.png")

            # 6. Beranda Mode Terang (Light Mode)
            page.get_by_role("button", name="Ganti tema").click()
            page.wait_for_timeout(450)
            page.screenshot(path=str(OUT_DIR / "05_beranda_konsensus_light.png"), full_page=False)
            print("✓ 05_beranda_konsensus_light.png")
            # Kembalikan ke Mode Gelap untuk konsistensi dokumentasi utama
            page.get_by_role("button", name="Ganti tema").click()
            page.wait_for_timeout(350)

            # 7. Halaman /hasil — Borda Modul 7 GDSS
            page.goto(f"{BASE_URL}/hasil", wait_until="networkidle")
            page.wait_for_timeout(700)
            body_hasil = page.inner_text("body")
            wajib_angka = [
                "0,3269",
                "1195,07",
                "0,2253",
                "823,53",
                "0,2061",
                "753,50",
                "0,1895",
                "692,90",
                "0,0522",
                "190,96",
                "3655,96",
                "1,0000",
                "Tabel 1. Bobot Borda",
                "Tabel 2. Perhitungan Akhir Group Decision Support System (GDSS)",
            ]
            for tok in wajib_angka:
                assert tok in body_hasil, f"Token wajib Modul 7 '{tok}' tidak tampil di /hasil!"

            # Cek zero horizontal overflow desktop
            overflow_desktop = page.evaluate(
                "document.documentElement.scrollWidth - window.innerWidth"
            )
            assert overflow_desktop <= 1, f"Horizontal overflow desktop: {overflow_desktop}px"

            page.screenshot(path=str(OUT_DIR / "06_hasil_hero_dan_borda_modul7.png"), full_page=False)
            print("✓ 06_hasil_hero_dan_borda_modul7.png")

            # Element screenshot tajam pada panel Tabel 1 & Tabel 2 Borda Modul 7
            panel_borda = page.locator("section[aria-labelledby='judul-borda-modul7']")
            panel_borda.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            panel_borda.screenshot(path=str(OUT_DIR / "07_tabel_borda_modul7_detail.png"))
            print("✓ 07_tabel_borda_modul7_detail.png")

            # Juga ambil versi Light Mode khusus panel Tabel Borda Modul 7 (sangat bagus & terbaca jelas jika dicetak!)
            page.get_by_role("button", name="Ganti tema").click()
            page.wait_for_timeout(350)
            panel_borda.screenshot(path=str(OUT_DIR / "07b_tabel_borda_modul7_light.png"))
            page.get_by_role("button", name="Ganti tema").click()
            page.wait_for_timeout(350)
            print("✓ 07b_tabel_borda_modul7_light.png")

            # 8. Perbandingan sudut pandang 3 DM & Swimlane E2E
            sec_dm = page.locator("section[aria-labelledby='judul-sudut-pandang']")
            sec_dm.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT_DIR / "08_hasil_sudut_pandang_dm.png"), full_page=False)
            print("✓ 08_hasil_sudut_pandang_dm.png")

            # 9. Buka rincian matematis 4 desimal (ROC, X, R, W*R)
            det_math = page.locator("details.rincian-teknis").nth(1)
            det_math.locator("summary").click()
            page.wait_for_timeout(400)
            det_math.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT_DIR / "09_hasil_audit_matematis_4desimal.png"), full_page=False)
            print("✓ 09_hasil_audit_matematis_4desimal.png")

            # 10. Cek penguncian form /penilaian pascakonsensus
            page.goto(f"{BASE_URL}/penilaian", wait_until="networkidle")
            page.wait_for_timeout(500)
            assert page.locator("form.form-nilai button[type='submit']").is_disabled(), (
                "Tombol kirim penilaian harus dikunci (disabled) pascakonsensus!"
            )
            page.screenshot(path=str(OUT_DIR / "10_penilaian_terkunci.png"), full_page=False)
            print("✓ 10_penilaian_terkunci.png")

            # 11. Logout CISO, login sebagai Network Admin (Level 1) & buka /hasil
            page.get_by_role("button", name="Keluar").click()
            page.wait_for_url(f"{BASE_URL}/login", timeout=10000)
            page.wait_for_load_state("networkidle")
            net_row = page.locator(".baris-demo-akun", has_text="Network Admin")
            net_row.get_by_role("button", name="Masuk Cepat").click()
            page.wait_for_url(f"{BASE_URL}/", timeout=10000)
            page.goto(f"{BASE_URL}/hasil", wait_until="networkidle")
            page.wait_for_timeout(500)
            assert "Network Admin" in page.inner_text("header")
            assert "1195,07" in page.inner_text("body")
            page.screenshot(path=str(OUT_DIR / "11_hasil_akses_netadmin.png"), full_page=False)
            print("✓ 11_hasil_akses_netadmin.png")

            # 12. Responsif Mobile 390px
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(400)
            overflow_mobile = page.evaluate(
                "document.documentElement.scrollWidth - window.innerWidth"
            )
            assert overflow_mobile <= 1, f"Horizontal overflow mobile 390px: {overflow_mobile}px"
            page.screenshot(path=str(OUT_DIR / "12_mobile_hasil_390px.png"), full_page=False)
            print(f"✓ 12_mobile_hasil_390px.png (overflow={overflow_mobile}px)")

            browser.close()

        assert not console_errors, f"Console errors: {console_errors}"
        assert not page_errors, f"Page errors: {page_errors}"
        assert not http_errors, f"HTTP errors: {http_errors}"

        print("\n===================================================================")
        print("  SEMUA AUDIT E2E PLAYWRIGHT MODUL 7 LULUS (0 ERROR, 0 OVERFLOW)")
        print(f"  Screenshot tersimpan di: {OUT_DIR}")
        print("===================================================================")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
