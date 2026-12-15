#!/usr/bin/env python3
"""Mengisi Firebase Emulator (Auth + Firestore) dari sumber tunggal data/gdss_seed.json.

Catatan: Server Rust (src/firebase.rs) kini sudah melakukan auto-seed & sinkronisasi otomatis ke
Firebase Emulator maupun Mirror Lokal saat menyala, sehingga skrip ini bersifat opsional sebagai
utilitas CLI tambahan.

Pemakaian (emulator sudah berjalan):
    python3 scripts/seed_emulator.py               # akun, kriteria, alternatif
    python3 scripts/seed_emulator.py --reset       # hapus semua data emulator (0/3 menilai)
    python3 scripts/seed_emulator.py --contoh      # isi penilaian contoh 3 DM (3/3 siap voting)
    python3 scripts/seed_emulator.py --konsensus   # isi penilaian 3 DM + konsensus Borda selesai
"""

from pathlib import Path
import json
import os
import sys
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SEED_PATH = ROOT / "data" / "gdss_seed.json"
SEED = json.loads(SEED_PATH.read_text(encoding="utf-8"))

PROJECT = os.environ.get("FIREBASE_PROJECT_ID", "demo-gdss-siem")
AUTH = os.environ.get("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9099")
STORE = os.environ.get("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8088")
DOCS = f"http://{STORE}/v1/projects/{PROJECT}/databases/(default)/documents"
SESI = SEED["sesi"]["id"]
AKUN = SEED["akun"]
KRITERIA = SEED["kriteria"]
ALTERNATIF = SEED["alternatif"]
CONTOH = SEED["contoh_penilaian"]


def http(method, url, body=None, auth=True):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if auth:
        req.add_header("Authorization", "Bearer owner")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return {"error": json.loads(e.read() or b"{}").get("error", {"message": str(e)})}


def ke_value(v):
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, list):
        return {"arrayValue": {"values": [ke_value(x) for x in v]}}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {k: ke_value(x) for k, x in v.items()}}}
    raise TypeError(type(v))


def set_doc(path, data):
    r = http("PATCH", f"{DOCS}/{path}", {"fields": {k: ke_value(x) for k, x in data.items()}})
    if "error" in r:
        sys.exit(f"Gagal menulis {path}: {r['error']}")


def buat_akun(a):
    base = f"http://{AUTH}/identitytoolkit.googleapis.com/v1"
    body = {"email": a["email"], "password": a["password"], "returnSecureToken": True}
    r = http("POST", f"{base}/accounts:signInWithPassword?key=demo-key", body, auth=False)
    if "error" in r:
        r = http("POST", f"{base}/accounts:signUp?key=demo-key", body, auth=False)
    if "error" in r:
        sys.exit(f"Gagal membuat akun {a['email']}: {r['error']}")
    return r["localId"]


def roc(n):
    return [sum(1 / i for i in range(k, n + 1)) / n for k in range(1, n + 1)]


def saw(nilai, bobot):
    skor = {a: 0.0 for a in nilai}
    for k in KRITERIA:
        kol = [nilai[a][k["kode"]] for a in nilai]
        for a in nilai:
            x = nilai[a][k["kode"]]
            r = min(kol) / x if k["jenis"] == "cost" else x / max(kol)
            skor[a] += bobot[k["kode"]] * r
    return skor


def borda(penilaian_dm, ranking_tertinggi):
    """Metode Borda sesuai Modul 7 GDSS:
    - Bobot Borda untuk m alternatif: [m, m-1, ..., 1]
    - Setiap sel (alt, rank) menampung akumulasi Skor SAW (skala 0..100) dari DM yang menempatkan alt di rank tsb
    - Poin Borda = sum(S_{alt,r} * W_r), Nilai Borda = Poin Borda / Total Poin Borda
    """
    m = max((len(d["ranking"]) for d in penilaian_dm), default=0)
    bobot_borda = [m - r for r in range(m)]
    matriks = {}
    for d in penilaian_dm:
        for idx, alt in enumerate(d["ranking"]):
            baris = matriks.setdefault(alt, [0.0] * m)
            baris[idx] += d["skor"].get(alt, 0.0) * 100.0
    poin = {
        alt: sum(s * w for s, w in zip(baris, bobot_borda))
        for alt, baris in matriks.items()
    }
    total_poin = sum(poin.values())
    nilai_borda = {
        alt: (p / total_poin if total_poin > 1e-12 else 0.0)
        for alt, p in poin.items()
    }
    pos = {alt: i for i, alt in enumerate(ranking_tertinggi)}
    urut = sorted(poin, key=lambda a: (-round(poin[a], 6), pos.get(a, 999), a))
    vals = sorted(poin.values())
    ada_seri = any(abs(vals[i + 1] - vals[i]) <= 1e-6 for i in range(len(vals) - 1))
    return bobot_borda, matriks, poin, total_poin, nilai_borda, urut, ada_seri


def main():
    isi_contoh = "--contoh" in sys.argv or "--konsensus" in sys.argv
    isi_konsensus = "--konsensus" in sys.argv

    if "--reset" in sys.argv or isi_contoh:
        http("DELETE", f"http://{STORE}/emulator/v1/projects/{PROJECT}/databases/(default)/documents")
        http("DELETE", f"http://{AUTH}/emulator/v1/projects/{PROJECT}/accounts", auth=False)
        print("Data emulator direset bersih.")

    profil = []
    for a in AKUN:
        uid = buat_akun(a)
        p = {"uid": uid, "nama": a["nama"], "email": a["email"], "jabatan": a["jabatan"], "level": a["level"]}
        set_doc(f"users/{uid}", p)
        profil.append(p)
        print(f"Akun {a['jabatan']:<14} {a['email']:<26} sandi: {a['password']}")

    for k in KRITERIA:
        set_doc(f"kriteria/{k['kode']}", k)
    for a in ALTERNATIF:
        set_doc(f"alternatif/{a['kode']}", a)

    status_sesi = "selesai" if isi_konsensus else "penilaian"
    set_doc(f"sesi/{SESI}", {"judul": SEED["sesi"]["judul"], "status": status_sesi})
    print(f"{len(KRITERIA)} kriteria dan {len(ALTERNATIF)} alternatif tersimpan.")

    daftar_penilaian = []
    if isi_contoh:
        for p in profil:
            c = CONTOH[p["jabatan"]]
            urutan = c["urutan_kriteria"]
            nilai = c["nilai"]
            bobot = dict(zip(urutan, roc(len(urutan))))
            skor = saw(nilai, bobot)
            ranking = sorted(skor, key=lambda a: (-skor[a], a))
            doc = {
                "uid": p["uid"], "nama": p["nama"], "jabatan": p["jabatan"], "level": p["level"],
                "urutan_kriteria": urutan, "bobot": bobot, "nilai": nilai, "skor": skor,
                "ranking": ranking, "dikirim_pada": "2026-12-08T09:00:00+07:00",
            }
            set_doc(f"sesi/{SESI}/penilaian/{p['uid']}", doc)
            daftar_penilaian.append(doc)
            print(f"Penilaian contoh {p['jabatan']}: " + " > ".join(ranking))

    if isi_konsensus and daftar_penilaian:
        daftar_penilaian.sort(key=lambda x: -x["level"])
        tertinggi = daftar_penilaian[0]
        bobot_borda, matriks, poin, total_poin, nilai_borda, urut, ada_seri = borda(
            daftar_penilaian, tertinggi["ranking"]
        )
        catatan = (
            f"Terdapat alternatif dengan Poin Borda identik. Urutannya diputuskan oleh ranking individual {tertinggi['jabatan']}."
            if ada_seri
            else "Tidak ada Poin Borda seri; seluruh peringkat terpisah secara eksak oleh akumulasi Skor SAW terbobot (Modul 7 GDSS)."
        )
        set_doc(f"konsensus/{SESI}", {
            "metode": "Borda (Modul 7 GDSS)",
            "bobot_borda": bobot_borda,
            "matriks_ranking": matriks,
            "poin": poin,
            "total_poin": total_poin,
            "nilai_borda": nilai_borda,
            "ranking": urut,
            "pemenang": urut[0],
            "diproses_oleh": tertinggi["nama"],
            "jabatan_pemroses": tertinggi["jabatan"],
            "diproses_pada": "2026-12-08T09:05:00+07:00",
            "catatan": catatan,
        })
        print(
            f"Konsensus Borda Modul 7 tersimpan: pemenang {urut[0]} "
            f"(Poin {poin[urut[0]]:.2f}, Nilai Borda {nilai_borda[urut[0]]:.4f})"
        )


if __name__ == "__main__":
    main()
