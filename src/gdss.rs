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

/// Hasil voting Borda.
pub struct HasilBorda {
    pub poin: BTreeMap<String, u32>,
    pub ranking: Vec<String>,
    pub ada_seri: bool,
}

/// Borda count: alternatif di posisi r (mulai 1) dari m alternatif mendapat m - r poin.
/// Poin seri dipecahkan dengan ranking individual decision maker berjabatan tertinggi.
pub fn borda(rankings: &[Vec<String>], ranking_tertinggi: &[String]) -> HasilBorda {
    let mut poin: BTreeMap<String, u32> = BTreeMap::new();
    for r in rankings {
        let m = r.len() as u32;
        for (i, alt) in r.iter().enumerate() {
            *poin.entry(alt.clone()).or_insert(0) += m - 1 - i as u32;
        }
    }
    let posisi = |a: &String| {
        ranking_tertinggi
            .iter()
            .position(|x| x == a)
            .unwrap_or(usize::MAX)
    };
    let mut urut: Vec<String> = poin.keys().cloned().collect();
    urut.sort_by(|a, b| {
        poin[b]
            .cmp(&poin[a])
            .then_with(|| posisi(a).cmp(&posisi(b)))
    });
    let mut nilai: Vec<u32> = poin.values().cloned().collect();
    nilai.sort_unstable();
    let ada_seri = nilai.windows(2).any(|w| w[0] == w[1]);
    HasilBorda {
        poin,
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
        // A1: 0.5*(1/1) + 0.5*(4/5) = 0.9 ; A2: 0.5*(1/4) + 0.5*(5/5) = 0.625
        assert!((rincian.skor["A1"] - 0.9).abs() < 1e-9);
        assert!((rincian.skor["A2"] - 0.625).abs() < 1e-9);
        assert_eq!(ranking(&rincian.skor), vec!["A1", "A2"]);
    }

    #[test]
    fn borda_dengan_seri() {
        let r1: Vec<String> = ["A", "B", "C"].map(String::from).to_vec();
        let r2: Vec<String> = ["B", "A", "C"].map(String::from).to_vec();
        let h = borda(&[r1.clone(), r2], &r1);
        assert_eq!(h.poin["A"], 3);
        assert_eq!(h.poin["B"], 3);
        assert!(h.ada_seri);
        // seri dipecahkan oleh ranking jabatan tertinggi (r1): A di atas B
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
        assert!((s_ciso["A2"] - 0.7567).abs() < 1e-4);
        assert!((s_ciso["A4"] - 0.7267).abs() < 1e-4);
        assert!((s_ciso["A3"] - 0.6690).abs() < 1e-4);
        assert!((s_ciso["A5"] - 0.5476).abs() < 1e-4);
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
        assert!((s_soc["A2"] - 0.9108).abs() < 1e-4);
        assert!((s_soc["A3"] - 0.8103).abs() < 1e-4);
        assert!((s_soc["A4"] - 0.6575).abs() < 1e-4);
        assert!((s_soc["A5"] - 0.6520).abs() < 1e-4);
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
        assert!((s_net["A3"] - 0.7900).abs() < 1e-4);
        assert!((s_net["A1"] - 0.7880).abs() < 1e-4);
        assert!((s_net["A2"] - 0.7827).abs() < 1e-4);
        assert!((s_net["A5"] - 0.7100).abs() < 1e-4);
        let r_net = ranking(&s_net);
        assert_eq!(r_net, vec!["A4", "A3", "A1", "A2", "A5"]);

        // 4. Konsensus Voting Borda + Tie-Break CISO
        let hasil = borda(&[r_ciso.clone(), r_soc, r_net], &r_ciso);
        assert_eq!(hasil.poin["A1"], 10);
        assert_eq!(hasil.poin["A2"], 7);
        assert_eq!(hasil.poin["A4"], 7);
        assert_eq!(hasil.poin["A3"], 6);
        assert_eq!(hasil.poin["A5"], 0);
        assert!(hasil.ada_seri);
        assert_eq!(hasil.ranking, vec!["A1", "A2", "A4", "A3", "A5"]);
    }
}
