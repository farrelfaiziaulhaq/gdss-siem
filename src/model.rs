//! Tipe data yang dipakai bersama oleh server (SSR) dan klien (WASM).

use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Identitas sesi keputusan yang aktif. Satu proyek ini hanya memakai satu sesi.
pub const SESI_ID: &str = "pemilihan-siem-2026";

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SkenarioDemo {
    /// 0 dari 3 DM menilai (siap demo input dari nol).
    Kosong,
    /// 3 dari 3 DM sudah menilai lengkap (siap CISO klik Proses voting Borda).
    SiapVoting,
    /// 3 dari 3 DM menilai + konsensus Borda telah ditetapkan (Wazuh terpilih).
    KonsensusSelesai,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct StatusSesiPublik {
    pub mode_db: String,
    pub emulator_aktif: bool,
    pub emulator_ui: Option<String>,
    pub jumlah_dm: usize,
    pub selesai_menilai: usize,
    pub konsensus_selesai: bool,
    pub pemenang: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Profil {
    pub uid: String,
    pub nama: String,
    pub email: String,
    pub jabatan: String,
    /// Semakin besar, semakin tinggi jabatannya. CISO = 3.
    pub level: u8,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Jenis {
    Benefit,
    Cost,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Kriteria {
    pub kode: String,
    pub nama: String,
    pub jenis: Jenis,
    pub deskripsi: String,
    pub urutan: u8,
    /// Rubrik skala 1 sampai 5, indeks 0 = skor 1.
    pub skala: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Alternatif {
    pub kode: String,
    pub nama: String,
    pub kategori: String,
    pub lisensi: String,
    pub ringkasan: String,
}

/// Penilaian individual satu decision maker.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Penilaian {
    pub uid: String,
    pub nama: String,
    pub jabatan: String,
    pub level: u8,
    /// Kode kriteria, urut dari prioritas tertinggi.
    pub urutan_kriteria: Vec<String>,
    /// Bobot ROC hasil urutan prioritas.
    pub bobot: BTreeMap<String, f64>,
    /// nilai[kode_alternatif][kode_kriteria] = skor 1..5
    pub nilai: BTreeMap<String, BTreeMap<String, u8>>,
    /// Skor preferensi SAW per alternatif.
    pub skor: BTreeMap<String, f64>,
    /// Kode alternatif, urut dari skor tertinggi.
    pub ranking: Vec<String>,
    pub dikirim_pada: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Konsensus {
    pub metode: String,
    /// Bobot Borda tiap peringkat 1..=m sesuai Modul 7 GDSS: [m, m-1, ..., 1].
    #[serde(default)]
    pub bobot_borda: Vec<u32>,
    /// Matriks akumulasi Skor Preferensi SAW (skala 0..100) per peringkat (Modul 7):
    /// matriks_ranking[kode_alt][r_idx] = jumlah V_d,i dari semua DM yang menempatkan alt di Ranking (r_idx+1).
    #[serde(default)]
    pub matriks_ranking: BTreeMap<String, Vec<f64>>,
    /// Poin Borda per alternatif = sum_r (matriks_ranking[alt][r] * bobot_borda[r]).
    pub poin: BTreeMap<String, f64>,
    /// Total seluruh Poin Borda (penyebut Nilai Borda).
    #[serde(default)]
    pub total_poin: f64,
    /// Nilai Borda ternormalisasi = poin[alt] / total_poin (jumlah seluruh alternatif = 1,0000).
    #[serde(default)]
    pub nilai_borda: BTreeMap<String, f64>,
    pub ranking: Vec<String>,
    pub pemenang: String,
    pub diproses_oleh: String,
    pub jabatan_pemroses: String,
    pub diproses_pada: String,
    pub catatan: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct StatusDm {
    pub uid: String,
    pub nama: String,
    pub jabatan: String,
    pub level: u8,
    pub selesai: bool,
    pub dikirim_pada: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Dashboard {
    pub user: Profil,
    pub dms: Vec<StatusDm>,
    pub semua_selesai: bool,
    pub saya_tertinggi: bool,
    pub saya_selesai: bool,
    pub konsensus: Option<Konsensus>,
    pub alternatif: Vec<Alternatif>,
    pub kriteria: Vec<Kriteria>,
    pub mode_db: String,
    pub emulator_ui: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct PenilaianInput {
    pub urutan_kriteria: Vec<String>,
    pub nilai: BTreeMap<String, BTreeMap<String, u8>>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FormPenilaian {
    pub user: Profil,
    pub kriteria: Vec<Kriteria>,
    pub alternatif: Vec<Alternatif>,
    pub tersimpan: Option<Penilaian>,
    /// Nilai referensi sesuai profil jabatan untuk pengisian cepat saat demo.
    pub contoh_acuan: Option<PenilaianInput>,
    /// true jika konsensus sudah diproses sehingga penilaian tidak dapat diubah.
    pub terkunci: bool,
    pub mode_db: String,
    pub emulator_ui: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct HasilData {
    pub user: Profil,
    pub konsensus: Option<Konsensus>,
    pub penilaian: Vec<Penilaian>,
    pub alternatif: Vec<Alternatif>,
    pub kriteria: Vec<Kriteria>,
    pub jumlah_dm: usize,
    pub mode_db: String,
    pub emulator_ui: Option<String>,
}

impl HasilData {
    pub fn nama_alternatif(&self, kode: &str) -> String {
        nama_alt(&self.alternatif, kode)
    }
}

/// "2026-11-25T14:05:33+07:00" menjadi "25 Nov 2026, 14.05 WIB".
pub fn waktu_tampil(iso: &str) -> String {
    const BULAN: [&str; 12] = [
        "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
    ];
    let parse = || -> Option<String> {
        let (tgl, jam) = iso.split_once('T')?;
        let mut t = tgl.split('-');
        let (y, m, d) = (t.next()?, t.next()?.parse::<usize>().ok()?, t.next()?);
        let hh = jam.get(0..2)?;
        let mm = jam.get(3..5)?;
        let d = d.trim_start_matches('0');
        Some(format!(
            "{d} {} {y}, {hh}.{mm} WIB",
            BULAN.get(m.checked_sub(1)?)?
        ))
    };
    parse().unwrap_or_else(|| iso.to_string())
}

/// Angka desimal dengan koma, sesuai kebiasaan penulisan Indonesia.
pub fn desimal(x: f64, digit: usize) -> String {
    format!("{x:.digit$}").replace('.', ",")
}

/// Skala indeks 0,00 sampai 100,00 (2 desimal koma) sesuai tampilan Skor Preferensi Modul 7 GDSS.
pub fn indeks_100_dua(x: f64) -> String {
    format!("{:.2}", x * 100.0).replace('.', ",")
}

/// Skala indeks 0,0 sampai 100,0 (1 desimal koma) agar pembeda tipis seperti 79,0 vs 78,8 tetap terlihat jelas.
pub fn indeks_100_satu(x: f64) -> String {
    format!("{:.1}", x * 100.0).replace('.', ",")
}

pub fn nama_alt(list: &[Alternatif], kode: &str) -> String {
    list.iter()
        .find(|a| a.kode == kode)
        .map(|a| a.nama.clone())
        .unwrap_or_else(|| kode.to_string())
}
