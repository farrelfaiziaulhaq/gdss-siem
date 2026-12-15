//! Perhitungan inti GDSS: bobot ROC, SAW per decision maker (beserta matriks audit), dan voting Borda.
//! Modul ini murni (tanpa I/O) sehingga dapat diuji penuh dengan `cargo test` serta dipakai di SSR maupun WASM.

use crate::model::{Jenis, Kriteria};
use std::collections::BTreeMap;

/// Bobot Rank Order Centroid untuk `n` kriteria yang sudah diurutkan.
/// w_k = (1/n) * sum_{i=k}^{n} (1/i), dengan k = 1 untuk prioritas tertinggi.
pub fn roc(n: usize) -> Vec<f64> {
    if n == 0 {
        return vec![];
    }
    (1..=n)
        .map(|k| (k..=n).map(|i| 1.0 / i as f64).sum::<f64>() / n as f64)
        .collect()
}

/// Memetakan urutan prioritas kriteria ke bobot ROC.
pub fn bobot_dari_urutan(urutan: &[String]) -> BTreeMap<String, f64> {
    urutan.iter().cloned().zip(roc(urutan.len())).collect()
}

/// Rincian tahapan matematis SAW untuk audit white-box end-to-end.
#[derive(Clone, Debug, PartialEq)]
pub struct RincianSaw {
    /// Nilai acuan kolom tiap kriteria: min(x) untuk Cost, max(x) untuk Benefit.
    pub acuan: BTreeMap<String, u8>,
    /// Matriks ternormalisasi r_ij = x/max (Benefit) atau min/x (Cost).
    pub normalisasi: BTreeMap<String, BTreeMap<String, f64>>,
    /// Matriks terbobot y_ij = w_j * r_ij.
    pub terbobot: BTreeMap<String, BTreeMap<String, f64>>,
    /// Skor akhir preferensi SAW V_i = sum_j (w_j * r_ij).
    pub skor: BTreeMap<String, f64>,
}

/// Menghitung seluruh matriks antara (acuan min/max, normalisasi R, terbobot W*R) dan skor akhir SAW.
pub fn rincian_saw(
    kriteria: &[Kriteria],
    nilai: &BTreeMap<String, BTreeMap<String, u8>>,
    bobot: &BTreeMap<String, f64>,
) -> RincianSaw {
    let mut acuan: BTreeMap<String, u8> = BTreeMap::new();
    let mut normalisasi: BTreeMap<String, BTreeMap<String, f64>> =
        nilai.keys().map(|a| (a.clone(), BTreeMap::new())).collect();
    let mut terbobot: BTreeMap<String, BTreeMap<String, f64>> =
        nilai.keys().map(|a| (a.clone(), BTreeMap::new())).collect();
    let mut skor: BTreeMap<String, f64> = nilai.keys().map(|a| (a.clone(), 0.0)).collect();

    if nilai.is_empty() {
        return RincianSaw {
            acuan,
            normalisasi,
            terbobot,
            skor,
        };
    }

    for k in kriteria {
        let kolom: Vec<u8> = nilai
            .values()
            .map(|baris| (*baris.get(&k.kode).unwrap_or(&1)).max(1))
            .collect();
        let maks_u8 = kolom.iter().copied().max().unwrap_or(1);
        let min_u8 = kolom.iter().copied().min().unwrap_or(1);
        let nilai_acuan = match k.jenis {
            Jenis::Benefit => maks_u8,
            Jenis::Cost => min_u8,
        };
        acuan.insert(k.kode.clone(), nilai_acuan);

        let maks = maks_u8 as f64;
        let min = min_u8 as f64;
        let w = *bobot.get(&k.kode).unwrap_or(&0.0);

        for (alt, baris) in nilai {
            let x = (*baris.get(&k.kode).unwrap_or(&1)).max(1) as f64;
            let r = match k.jenis {
                Jenis::Benefit => x / maks,
                Jenis::Cost => min / x,
            };
            let y = w * r;
            if let Some(m) = normalisasi.get_mut(alt) {
                m.insert(k.kode.clone(), r);
            }
            if let Some(m) = terbobot.get_mut(alt) {
                m.insert(k.kode.clone(), y);
            }
            if let Some(total) = skor.get_mut(alt) {
                *total += y;
            }
        }
    }

    RincianSaw {
        acuan,
        normalisasi,
        terbobot,
        skor,
    }
}

/// Simple Additive Weighting.
/// Benefit: r = x / max(x). Cost: r = min(x) / x. V = sum(w * r).
pub fn saw(
    kriteria: &[Kriteria],
    nilai: &BTreeMap<String, BTreeMap<String, u8>>,
    bobot: &BTreeMap<String, f64>,
) -> BTreeMap<String, f64> {
    rincian_saw(kriteria, nilai, bobot).skor
}

/// Mengurutkan alternatif dari skor tertinggi. Skor sama diurutkan menurut kode.
pub fn ranking(skor: &BTreeMap<String, f64>) -> Vec<String> {
    let mut v: Vec<(&String, &f64)> = skor.iter().collect();
    v.sort_by(|a, b| {
        b.1.partial_cmp(a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.0.cmp(b.0))
    });
    v.into_iter().map(|(k, _)| k.clone()).collect()
}

/// Bobot Borda sesuai Modul 7 Praktikum Sistem Informasi (GDSS):
/// untuk `m` alternatif, Ranking 1 memperoleh bobot `m`, Ranking 2 = `m - 1`, ..., Ranking m = `1`.
pub fn bobot_borda(m: usize) -> Vec<u32> {
    (1..=m).rev().map(|x| x as u32).collect()
}

/// Hasil voting Borda sesuai Modul 7 GDSS (Weighted-Score Borda).
#[derive(Clone, Debug, PartialEq)]
pub struct HasilBorda {
    pub bobot_borda: Vec<u32>,
    /// matriks_ranking[kode_alt][r_idx] = jumlah Skor Preferensi SAW (skala 0..100) pada Ranking (r_idx+1).
    pub matriks_ranking: BTreeMap<String, Vec<f64>>,
    /// Poin Borda = sum_r (matriks_ranking[alt][r] * bobot_borda[r]).
    pub poin: BTreeMap<String, f64>,
    /// Total Poin Borda seluruh alternatif.
    pub total_poin: f64,
    /// Nilai Borda = poin[alt] / total_poin (jumlah seluruh alternatif = 1,0).
    pub nilai_borda: BTreeMap<String, f64>,
    pub ranking: Vec<String>,
    pub ada_seri: bool,
}

/// Metode Borda sesuai Modul 7 Praktikum Sistem Informasi (GDSS):
/// 1. Bobot Borda tiap ranking `r` (1..=m) adalah `W_r = m - r + 1`.
/// 2. Setiap sel `(alt, r)` menampung jumlah Skor Preferensi SAW (skala 0..100) dari seluruh DM
///    yang menempatkan `alt` di Ranking `r`.
/// 3. `Poin Borda(alt) = sum_r (S_{alt, r} * W_r)`.
/// 4. `Nilai Borda(alt) = Poin Borda(alt) / Total Poin Borda`.
/// 5. Jika ada Poin Borda identik (seri), urutan ditentukan oleh ranking individual jabatan tertinggi.
pub fn borda(
    penilaian_dm: &[(&BTreeMap<String, f64>, &[String])],
    ranking_tertinggi: &[String],
) -> HasilBorda {
    let m = penilaian_dm.iter().map(|(_, r)| r.len()).max().unwrap_or(0);
    let wb = bobot_borda(m);

    let mut matriks_ranking: BTreeMap<String, Vec<f64>> = BTreeMap::new();
    for (skor_map, r) in penilaian_dm {
        for (pos_idx, alt) in r.iter().enumerate() {
            let baris = matriks_ranking
                .entry(alt.clone())
                .or_insert_with(|| vec![0.0; m]);
            if pos_idx < baris.len() {
                let v_100 = skor_map.get(alt).copied().unwrap_or(0.0) * 100.0;
                baris[pos_idx] += v_100;
            }
        }
    }

    let mut poin: BTreeMap<String, f64> = BTreeMap::new();
    for (alt, baris) in &matriks_ranking {
        let p: f64 = baris
            .iter()
            .zip(wb.iter())
            .map(|(s, &w)| s * w as f64)
            .sum();
        poin.insert(alt.clone(), p);
    }

    let total_poin: f64 = poin.values().sum();
    let mut nilai_borda: BTreeMap<String, f64> = BTreeMap::new();
    for (alt, &p) in &poin {
        let nb = if total_poin > 1e-12 {
            p / total_poin
        } else {
            0.0
        };
        nilai_borda.insert(alt.clone(), nb);
    }

    let posisi = |a: &String| {
        ranking_tertinggi
            .iter()
            .position(|x| x == a)
            .unwrap_or(usize::MAX)
    };
    let mut urut: Vec<String> = poin.keys().cloned().collect();
    urut.sort_by(|a, b| {
        let diff = poin[b] - poin[a];
        if diff.abs() > 1e-6 {
            diff.partial_cmp(&0.0).unwrap_or(std::cmp::Ordering::Equal)
        } else {
            posisi(a).cmp(&posisi(b)).then_with(|| a.cmp(b))
        }
    });

    let ada_seri = urut
        .windows(2)
        .any(|w| (poin[&w[0]] - poin[&w[1]]).abs() <= 1e-6);

    HasilBorda {
        bobot_borda: wb,
        matriks_ranking,
        poin,
        total_poin,
        nilai_borda,
        ranking: urut,
        ada_seri,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn k(kode: &str, jenis: Jenis) -> Kriteria {
        Kriteria {
            kode: kode.into(),
            nama: kode.into(),
            jenis,
            deskripsi: String::new(),
            urutan: 0,
            skala: vec![],
        }
    }

    #[test]
    fn roc_lima_kriteria() {
        let w = roc(5);
        let harap = [0.4567, 0.2567, 0.1567, 0.0900, 0.0400];
        for (a, b) in w.iter().zip(harap) {
            assert!((a - b).abs() < 1e-4, "{a} != {b}");
        }
        assert!((w.iter().sum::<f64>() - 1.0).abs() < 1e-9);
    }

    #[test]
    fn saw_benefit_dan_cost() {
        let kriteria = vec![k("C1", Jenis::Cost), k("C2", Jenis::Benefit)];
        let mut nilai = BTreeMap::new();
        nilai.insert(
            "A1".into(),
            BTreeMap::from([("C1".into(), 1u8), ("C2".into(), 4u8)]),
        );
        nilai.insert(
            "A2".into(),
            BTreeMap::from([("C1".into(), 4u8), ("C2".into(), 5u8)]),
        );
        let bobot = BTreeMap::from([("C1".into(), 0.5), ("C2".into(), 0.5)]);
        let rincian = rincian_saw(&kriteria, &nilai, &bobot);
        assert_eq!(rincian.acuan["C1"], 1);
        assert_eq!(rincian.acuan["C2"], 5);
        assert!((rincian.normalisasi["A2"]["C1"] - 0.25).abs() < 1e-9);
        assert!((rincian.normalisasi["A1"]["C2"] - 0.80).abs() < 1e-9);
        assert!((rincian.skor["A1"] - 0.9).abs() < 1e-9);
        assert!((rincian.skor["A2"] - 0.625).abs() < 1e-9);
        assert_eq!(ranking(&rincian.skor), vec!["A1", "A2"]);
    }

    /// Verifikasi angka 100% identik dengan contoh resmi di
    /// `MODUL 7_Group Decision Support System (GDSS).pdf` (hlm. 6-7: Cantika, Angga, Rania).
    #[test]
    fn verifikasi_persis_modul_7_cantika_angga_rania() {
        // Skor Preferensi (0..1) = skor Modul 7 / 100
        let s_kajur = BTreeMap::from([
            ("Cantika".into(), 0.876),
            ("Angga".into(), 0.880),
            ("Rania".into(), 0.946),
        ]);
        let r_kajur = vec!["Rania".into(), "Angga".into(), "Cantika".into()];

        let s_kabid = BTreeMap::from([
            ("Cantika".into(), 0.888),
            ("Angga".into(), 0.860),
            ("Rania".into(), 0.798),
        ]);
        let r_kabid = vec!["Cantika".into(), "Angga".into(), "Rania".into()];

        let s_purek = BTreeMap::from([
            ("Cantika".into(), 0.834),
            ("Angga".into(), 0.820),
            ("Rania".into(), 0.798),
        ]);
        let r_purek = vec!["Cantika".into(), "Angga".into(), "Rania".into()];

        let h = borda(
            &[
                (&s_kajur, &r_kajur),
                (&s_kabid, &r_kabid),
                (&s_purek, &r_purek),
            ],
            &r_purek,
        );
        assert_eq!(h.bobot_borda, vec![3, 2, 1]);
        assert!((h.matriks_ranking["Cantika"][0] - 172.2).abs() < 1e-6);
        assert!((h.matriks_ranking["Cantika"][2] - 87.6).abs() < 1e-6);
        assert!((h.matriks_ranking["Angga"][1] - 256.0).abs() < 1e-6);
        assert!((h.matriks_ranking["Rania"][0] - 94.6).abs() < 1e-6);
        assert!((h.matriks_ranking["Rania"][2] - 159.6).abs() < 1e-6);

        assert!((h.poin["Cantika"] - 604.2).abs() < 1e-6);
        assert!((h.poin["Angga"] - 512.0).abs() < 1e-6);
        assert!((h.poin["Rania"] - 443.4).abs() < 1e-6);
        assert!((h.total_poin - 1559.6).abs() < 1e-6);

        assert!((h.nilai_borda["Cantika"] - 0.387407027).abs() < 1e-6);
        assert!((h.nilai_borda["Angga"] - 0.328289305).abs() < 1e-6);
        assert!((h.nilai_borda["Rania"] - 0.284303668).abs() < 1e-6);
        assert_eq!(h.ranking, vec!["Cantika", "Angga", "Rania"]);
    }

    #[test]
    fn borda_dengan_seri_dipecahkan_jabatan_tertinggi() {
        let s1 = BTreeMap::from([("A".into(), 0.9), ("B".into(), 0.8), ("C".into(), 0.7)]);
        let r1: Vec<String> = ["A", "B", "C"].map(String::from).to_vec();
        let s2 = BTreeMap::from([("A".into(), 0.8), ("B".into(), 0.9), ("C".into(), 0.7)]);
        let r2: Vec<String> = ["B", "A", "C"].map(String::from).to_vec();
        let h = borda(&[(&s1, &r1), (&s2, &r2)], &r1);
        assert!((h.poin["A"] - h.poin["B"]).abs() < 1e-6);
        assert!(h.ada_seri);
        assert_eq!(h.ranking, vec!["A", "B", "C"]);
    }

    #[test]
    fn simulasi_lengkap_tiga_dm_sesuai_excel() {
        let kriteria = vec![
            k("C1", Jenis::Cost),
            k("C2", Jenis::Benefit),
            k("C3", Jenis::Benefit),
            k("C4", Jenis::Benefit),
            k("C5", Jenis::Benefit),
        ];
        let kode_k = ["C1", "C2", "C3", "C4", "C5"];
        let buat_nilai = |rows: [(&str, [u8; 5]); 5]| -> BTreeMap<String, BTreeMap<String, u8>> {
            rows.into_iter()
                .map(|(alt, vals)| {
                    (
                        alt.to_string(),
                        kode_k
                            .iter()
                            .zip(vals)
                            .map(|(c, v)| ((*c).to_string(), v))
                            .collect(),
                    )
                })
                .collect()
        };

        // 1. CISO
        let u_ciso: Vec<String> = ["C2", "C1", "C3", "C5", "C4"].map(String::from).to_vec();
        let b_ciso = bobot_dari_urutan(&u_ciso);
        let n_ciso = buat_nilai([
            ("A1", [1, 5, 4, 4, 5]),
            ("A2", [5, 5, 5, 2, 4]),
            ("A3", [2, 3, 5, 2, 5]),
            ("A4", [1, 3, 3, 3, 4]),
            ("A5", [3, 3, 3, 4, 3]),
        ]);
        let s_ciso = saw(&kriteria, &n_ciso, &b_ciso);
        assert!((s_ciso["A1"] - 0.9687).abs() < 1e-4);
        let r_ciso = ranking(&s_ciso);
        assert_eq!(r_ciso, vec!["A1", "A2", "A4", "A3", "A5"]);

        // 2. SOC Analyst
        let u_soc: Vec<String> = ["C2", "C3", "C4", "C5", "C1"].map(String::from).to_vec();
        let b_soc = bobot_dari_urutan(&u_soc);
        let n_soc = buat_nilai([
            ("A1", [1, 5, 4, 4, 5]),
            ("A2", [5, 5, 5, 3, 4]),
            ("A3", [2, 4, 5, 2, 5]),
            ("A4", [1, 3, 3, 3, 4]),
            ("A5", [3, 3, 3, 4, 3]),
        ]);
        let s_soc = saw(&kriteria, &n_soc, &b_soc);
        assert!((s_soc["A1"] - 0.9487).abs() < 1e-4);
        let r_soc = ranking(&s_soc);
        assert_eq!(r_soc, vec!["A1", "A2", "A3", "A4", "A5"]);

        // 3. Network Admin
        let u_net: Vec<String> = ["C3", "C4", "C5", "C2", "C1"].map(String::from).to_vec();
        let b_net = bobot_dari_urutan(&u_net);
        let n_net = buat_nilai([
            ("A1", [1, 4, 4, 3, 5]),
            ("A2", [5, 5, 5, 2, 4]),
            ("A3", [2, 3, 5, 2, 5]),
            ("A4", [1, 4, 4, 4, 4]),
            ("A5", [3, 4, 3, 5, 3]),
        ]);
        let s_net = saw(&kriteria, &n_net, &b_net);
        assert!((s_net["A4"] - 0.8080).abs() < 1e-4);
        let r_net = ranking(&s_net);
        assert_eq!(r_net, vec!["A4", "A3", "A1", "A2", "A5"]);

        // 4. Konsensus Borda sesuai Modul 7 GDSS
        let hasil = borda(
            &[(&s_ciso, &r_ciso), (&s_soc, &r_soc), (&s_net, &r_net)],
            &r_ciso,
        );
        assert_eq!(hasil.bobot_borda, vec![5, 4, 3, 2, 1]);
        assert!((hasil.poin["A1"] - 1195.0667).abs() < 1e-2);
        assert!((hasil.poin["A2"] - 823.5333).abs() < 1e-2);
        assert!((hasil.poin["A4"] - 753.5000).abs() < 1e-2);
        assert!((hasil.poin["A3"] - 692.9000).abs() < 1e-2);
        assert!((hasil.poin["A5"] - 190.9556).abs() < 1e-2);
        assert!((hasil.total_poin - 3655.9556).abs() < 1e-2);
        assert!((hasil.nilai_borda["A1"] - 0.326882).abs() < 1e-4);
        assert!((hasil.nilai_borda.values().sum::<f64>() - 1.0).abs() < 1e-9);
        assert!(!hasil.ada_seri);
        assert_eq!(hasil.ranking, vec!["A1", "A2", "A4", "A3", "A5"]);
    }
}
