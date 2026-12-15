//! Klien Firebase sisi server + Penyimpanan Mirror Lokal Terpadu (Dual-Engine):
//! - Mode 1: Google Cloud Firebase produksi (`GOOGLE_APPLICATION_CREDENTIALS`).
//! - Mode 2: Firebase Emulator Suite (`FIREBASE_AUTH_EMULATOR_HOST` & `FIRESTORE_EMULATOR_HOST`,
//!   atau terdeteksi otomatis aktif di `127.0.0.1:9099` & `127.0.0.1:8088`).
//!   Otomatis menyinkronkan 3 akun Auth, 5 kriteria, 5 kandidat, dan penilaian tanpa perlu skrip manual.
//! - Mode 3: Penyimpanan Mirror Lokal Terpadu (`data/runtime_firestore_mirror.json` + seed bawaan
//!   `data/gdss_seed.json` yang dikompilasi langsung ke dalam binary). Menjamin aplikasi 100% langsung
//!   berjalan sekali klik di komputer mana pun walau tanpa Java, Node.js, Python, atau internet.

use crate::gdss;
use crate::model::{
    Alternatif, Konsensus, Kriteria, Penilaian, PenilaianInput, Profil, SkenarioDemo, SESI_ID,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Map, Value};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, OnceLock};
use tokio::sync::RwLock;

const EMBEDDED_SEED: &str = include_str!("../data/gdss_seed.json");
const LOCAL_ID_PREFIX: &str = "gdss_lokal_id:";
const LOCAL_RT_PREFIX: &str = "gdss_lokal_rt:";

static FIREBASE: OnceLock<Firebase> = OnceLock::new();

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SeedSesi {
    pub id: String,
    pub judul: String,
    pub status: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SeedAkun {
    pub uid: String,
    pub email: String,
    pub password: String,
    pub nama: String,
    pub jabatan: String,
    pub level: u8,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SeedBundle {
    pub sesi: SeedSesi,
    pub akun: Vec<SeedAkun>,
    pub kriteria: Vec<Kriteria>,
    pub alternatif: Vec<Alternatif>,
    pub contoh_penilaian: BTreeMap<String, PenilaianInput>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct LocalMirror {
    token_salt: String,
    accounts: Vec<SeedAkun>,
    collections: BTreeMap<String, BTreeMap<String, Value>>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ModeDb {
    Produksi,
    Emulator,
    MirrorLokal,
}

pub struct InitConfig {
    pub skenario_awal: Option<SkenarioDemo>,
    pub paksa_offline: bool,
}

pub struct Firebase {
    http: reqwest::Client,
    api_key: String,
    auth_base: Option<String>,
    token_base: Option<String>,
    docs_base: Option<String>,
    emulator_ui: Option<String>,
    mode: RwLock<ModeDb>,
    token_provider: Option<Arc<dyn gcp_auth::TokenProvider>>,
    seed: SeedBundle,
    mirror_path: PathBuf,
    mirror: RwLock<LocalMirror>,
    token_cache: RwLock<BTreeMap<String, String>>,
}

pub struct Sesi {
    pub id_token: String,
    pub refresh_token: String,
    pub uid: String,
}

fn env_opt(k: &str) -> Option<String> {
    std::env::var(k).ok().filter(|s| !s.trim().is_empty())
}

fn sekarang_wib() -> String {
    let wib = chrono::FixedOffset::east_opt(7 * 3600).unwrap();
    chrono::Utc::now()
        .with_timezone(&wib)
        .to_rfc3339_opts(chrono::SecondsFormat::Secs, false)
}

pub fn load_seed_bundle() -> SeedBundle {
    let disk_path = Path::new("data").join("gdss_seed.json");
    if let Ok(raw) = std::fs::read_to_string(&disk_path) {
        if let Ok(parsed) = serde_json::from_str::<SeedBundle>(&raw) {
            return parsed;
        }
    }
    serde_json::from_str::<SeedBundle>(EMBEDDED_SEED)
        .expect("data/gdss_seed.json bawaan harus valid")
}

fn build_collections_for_scenario(
    seed: &SeedBundle,
    accounts: &[SeedAkun],
    skenario: SkenarioDemo,
) -> BTreeMap<String, BTreeMap<String, Value>> {
    let mut cols: BTreeMap<String, BTreeMap<String, Value>> = BTreeMap::new();

    // 1. users
    let mut users_map = BTreeMap::new();
    for a in accounts {
        let p = Profil {
            uid: a.uid.clone(),
            nama: a.nama.clone(),
            email: a.email.clone(),
            jabatan: a.jabatan.clone(),
            level: a.level,
        };
        users_map.insert(a.uid.clone(), serde_json::to_value(p).unwrap());
    }
    cols.insert("users".to_string(), users_map);

    // 2. kriteria
    let mut krit_map = BTreeMap::new();
    for k in &seed.kriteria {
        krit_map.insert(k.kode.clone(), serde_json::to_value(k).unwrap());
    }
    cols.insert("kriteria".to_string(), krit_map);

    // 3. alternatif
    let mut alt_map = BTreeMap::new();
    for al in &seed.alternatif {
        alt_map.insert(al.kode.clone(), serde_json::to_value(al).unwrap());
    }
    cols.insert("alternatif".to_string(), alt_map);

    // 4. sesi
    let status_sesi = if skenario == SkenarioDemo::KonsensusSelesai {
        "selesai"
    } else {
        "penilaian"
    };
    let mut sesi_map = BTreeMap::new();
    sesi_map.insert(
        SESI_ID.to_string(),
        json!({
            "judul": seed.sesi.judul,
            "status": status_sesi,
        }),
    );
    cols.insert("sesi".to_string(), sesi_map);

    // 5. penilaian & konsensus sesuai skenario
    let pen_col = format!("sesi/{SESI_ID}/penilaian");
    let mut pen_map = BTreeMap::new();
    let mut daftar_penilaian: Vec<Penilaian> = Vec::new();

    if matches!(
        skenario,
        SkenarioDemo::SiapVoting | SkenarioDemo::KonsensusSelesai
    ) {
        let waktu = sekarang_wib();
        for a in accounts {
            if let Some(contoh) = seed.contoh_penilaian.get(&a.jabatan) {
                let bobot = gdss::bobot_dari_urutan(&contoh.urutan_kriteria);
                let skor = gdss::saw(&seed.kriteria, &contoh.nilai, &bobot);
                let ranking = gdss::ranking(&skor);
                let p = Penilaian {
                    uid: a.uid.clone(),
                    nama: a.nama.clone(),
                    jabatan: a.jabatan.clone(),
                    level: a.level,
                    urutan_kriteria: contoh.urutan_kriteria.clone(),
                    bobot,
                    nilai: contoh.nilai.clone(),
                    skor,
                    ranking,
                    dikirim_pada: waktu.clone(),
                };
                pen_map.insert(a.uid.clone(), serde_json::to_value(&p).unwrap());
                daftar_penilaian.push(p);
            }
        }
    }
    cols.insert(pen_col, pen_map);

    let mut kon_map = BTreeMap::new();
    if skenario == SkenarioDemo::KonsensusSelesai && !daftar_penilaian.is_empty() {
        daftar_penilaian.sort_by_key(|p| std::cmp::Reverse(p.level));
        let tertinggi = &daftar_penilaian[0];
        let pasangan_dm: Vec<(&BTreeMap<String, f64>, &[String])> = daftar_penilaian
            .iter()
            .map(|p| (&p.skor, p.ranking.as_slice()))
            .collect();
        let h = gdss::borda(&pasangan_dm, &tertinggi.ranking);
        let catatan = if h.ada_seri {
            format!(
                "Terdapat alternatif dengan Poin Borda identik. Urutan ditentukan oleh ranking individual {}.",
                tertinggi.jabatan
            )
        } else {
            "Konsensus dihitung menggunakan Metode Borda Modul 7 GDSS (akumulasi Skor Preferensi SAW × Bobot Borda 5..1, dinormalisasi terhadap Total Poin Borda).".to_string()
        };
        let k = Konsensus {
            metode: "Metode Borda (Modul 7 GDSS)".to_string(),
            bobot_borda: h.bobot_borda,
            matriks_ranking: h.matriks_ranking,
            pemenang: h.ranking.first().cloned().unwrap_or_default(),
            poin: h.poin,
            total_poin: h.total_poin,
            nilai_borda: h.nilai_borda,
            ranking: h.ranking,
            diproses_oleh: tertinggi.nama.clone(),
            jabatan_pemroses: tertinggi.jabatan.clone(),
            diproses_pada: sekarang_wib(),
            catatan,
        };
        kon_map.insert(SESI_ID.to_string(), serde_json::to_value(k).unwrap());
    }
    cols.insert("konsensus".to_string(), kon_map);

    cols
}

pub async fn init() {
    init_with_config(InitConfig {
        skenario_awal: None,
        paksa_offline: false,
    })
    .await;
}

pub async fn init_with_config(cfg: InitConfig) {
    let seed = load_seed_bundle();
    let project = env_opt("FIREBASE_PROJECT_ID").unwrap_or_else(|| "demo-gdss-siem".to_string());
    let api_key = env_opt("FIREBASE_API_KEY").unwrap_or_else(|| "demo-key".to_string());

    let mirror_dir = PathBuf::from("data");
    let _ = std::fs::create_dir_all(&mirror_dir);
    let mirror_path = mirror_dir.join("runtime_firestore_mirror.json");

    let skenario_env = match env_opt("GDSS_INIT_SCENARIO").as_deref() {
        Some("kosong" | "reset") => Some(SkenarioDemo::Kosong),
        Some("siap_voting" | "contoh") => Some(SkenarioDemo::SiapVoting),
        Some("konsensus" | "hasil") => Some(SkenarioDemo::KonsensusSelesai),
        _ => None,
    };
    let target_skenario = cfg.skenario_awal.or(skenario_env);
    let paksa_offline = cfg.paksa_offline
        || matches!(
            env_opt("GDSS_OFFLINE").as_deref(),
            Some("1" | "true" | "yes")
        );

    // Muat mirror lokal bila sudah ada & valid, atau bangun default SiapVoting (3/3 penilaian lengkap)
    // agar sekali run langsung siap demo tanpa setup manual.
    let initial_mirror = if let Some(sk) = target_skenario {
        let accounts = seed.akun.clone();
        let collections = build_collections_for_scenario(&seed, &accounts, sk);
        LocalMirror {
            token_salt: "gdss-siem-2026".to_string(),
            accounts,
            collections,
        }
    } else if let Ok(raw) = std::fs::read_to_string(&mirror_path) {
        match serde_json::from_str::<LocalMirror>(&raw) {
            Ok(m)
                if !m.accounts.is_empty()
                    && m.collections.get("kriteria").is_some_and(|c| !c.is_empty())
                    && m.collections
                        .get("alternatif")
                        .is_some_and(|c| !c.is_empty()) =>
            {
                m
            }
            _ => {
                let accounts = seed.akun.clone();
                let collections =
                    build_collections_for_scenario(&seed, &accounts, SkenarioDemo::SiapVoting);
                LocalMirror {
                    token_salt: "gdss-siem-2026".to_string(),
                    accounts,
                    collections,
                }
            }
        }
    } else {
        let accounts = seed.akun.clone();
        let collections =
            build_collections_for_scenario(&seed, &accounts, SkenarioDemo::SiapVoting);
        LocalMirror {
            token_salt: "gdss-siem-2026".to_string(),
            accounts,
            collections,
        }
    };

    let http = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(4))
        .build()
        .unwrap_or_default();

    let probe_http = reqwest::Client::builder()
        .timeout(std::time::Duration::from_millis(450))
        .build()
        .unwrap_or_default();

    let mut auth_emu = env_opt("FIREBASE_AUTH_EMULATOR_HOST");
    let mut store_emu = env_opt("FIRESTORE_EMULATOR_HOST");

    // Deteksi otomatis jika Firebase Emulator sedang menyala di localhost walau env var tidak diset
    if !paksa_offline
        && auth_emu.is_none()
        && store_emu.is_none()
        && env_opt("GOOGLE_APPLICATION_CREDENTIALS").is_none()
        && probe_http
            .get("http://127.0.0.1:8088/")
            .send()
            .await
            .is_ok()
        && probe_http
            .get("http://127.0.0.1:9099/")
            .send()
            .await
            .is_ok()
    {
        store_emu = Some("127.0.0.1:8088".to_string());
        auth_emu = Some("127.0.0.1:9099".to_string());
    }

    // Validasi bahwa emulator yang dikonfigurasi benar-benar bisa dihubungi; bila tidak, fallback mulus ke MirrorLokal
    if !paksa_offline {
        if let (Some(sh), Some(ah)) = (&store_emu, &auth_emu) {
            let ok_store = probe_http.get(format!("http://{sh}/")).send().await.is_ok();
            let ok_auth = probe_http.get(format!("http://{ah}/")).send().await.is_ok();
            if !ok_store || !ok_auth {
                leptos::logging::warn!(
                    "Emulator di {sh} / {ah} belum merespons, beralih otomatis ke Firestore Mirror Lokal Terpadu."
                );
                store_emu = None;
                auth_emu = None;
            }
        }
    }

    let (mode, auth_base, token_base, docs_base, emulator_ui, token_provider) = if paksa_offline {
        (ModeDb::MirrorLokal, None, None, None, None, None)
    } else if let (Some(ah), Some(sh)) = (auth_emu, store_emu) {
        (
            ModeDb::Emulator,
            Some(format!("http://{ah}/identitytoolkit.googleapis.com/v1")),
            Some(format!("http://{ah}/securetoken.googleapis.com/v1")),
            Some(format!(
                "http://{sh}/v1/projects/{project}/databases/(default)/documents"
            )),
            Some("http://127.0.0.1:4000".to_string()),
            None,
        )
    } else if env_opt("GOOGLE_APPLICATION_CREDENTIALS").is_some() {
        match gcp_auth::provider().await {
            Ok(p) => (
                ModeDb::Produksi,
                Some("https://identitytoolkit.googleapis.com/v1".to_string()),
                Some("https://securetoken.googleapis.com/v1".to_string()),
                Some(format!(
                    "https://firestore.googleapis.com/v1/projects/{project}/databases/(default)/documents"
                )),
                None,
                Some(p),
            ),
            Err(e) => {
                leptos::logging::warn!(
                    "Gagal memuat GOOGLE_APPLICATION_CREDENTIALS ({e}), beralih ke Mirror Lokal Terpadu."
                );
                (ModeDb::MirrorLokal, None, None, None, None, None)
            }
        }
    } else {
        (ModeDb::MirrorLokal, None, None, None, None, None)
    };

    let fb = Firebase {
        http,
        api_key,
        auth_base,
        token_base,
        docs_base,
        emulator_ui,
        mode: RwLock::new(mode),
        token_provider,
        seed,
        mirror_path,
        mirror: RwLock::new(initial_mirror),
        token_cache: RwLock::new(BTreeMap::new()),
    };

    fb.simpan_mirror_ke_disk().await;
    if mode == ModeDb::Emulator {
        fb.sinkron_awal_emulator(target_skenario.is_some()).await;
    }

    leptos::logging::log!(
        "Database GDSS aktif: {} (proyek: {project})",
        fb.label_mode().await
    );
    let _ = FIREBASE.set(fb);
}

pub fn get() -> &'static Firebase {
    FIREBASE.get().expect("firebase::init() belum dipanggil")
}

impl Firebase {
    pub fn seed(&self) -> &SeedBundle {
        &self.seed
    }

    pub fn contoh_untuk_jabatan(&self, jabatan: &str) -> Option<PenilaianInput> {
        self.seed.contoh_penilaian.get(jabatan).cloned()
    }

    pub async fn mode(&self) -> ModeDb {
        *self.mode.read().await
    }

    pub async fn label_mode(&self) -> String {
        match *self.mode.read().await {
            ModeDb::Produksi => "Google Cloud Firebase (Auth + Firestore)".to_string(),
            ModeDb::Emulator => {
                "Firebase Emulator Suite (Auth :9099 · Firestore :8088)".to_string()
            }
            ModeDb::MirrorLokal => "Firestore Mirror Lokal Terpadu (Siap Offline)".to_string(),
        }
    }

    pub async fn emulator_ui_url(&self) -> Option<String> {
        if *self.mode.read().await == ModeDb::Emulator {
            self.emulator_ui.clone()
        } else {
            None
        }
    }

    async fn simpan_mirror_ke_disk(&self) {
        let guard = self.mirror.read().await;
        if let Ok(raw) = serde_json::to_string_pretty(&*guard) {
            let tmp = self.mirror_path.with_extension("json.tmp");
            if std::fs::write(&tmp, raw).is_ok() {
                let _ = std::fs::rename(&tmp, &self.mirror_path);
            }
        }
    }

    fn split_doc_path(path: &str) -> Option<(&str, &str)> {
        path.trim_matches('/').rsplit_once('/')
    }

    fn buat_token_lokal(prefix: &str, uid: &str, salt: &str) -> String {
        format!("{prefix}{uid}:{salt}")
    }

    fn verifikasi_token_lokal<'a>(token: &'a str, prefix: &str, salt: &str) -> Option<&'a str> {
        let rest = token.strip_prefix(prefix)?;
        let (uid, s) = rest.rsplit_once(':')?;
        (s == salt && !uid.is_empty()).then_some(uid)
    }

    /// Sinkronisasi penuh 2 arah saat server menyala bersama Firebase Emulator:
    /// 1. Pastikan 3 akun DM terdaftar di Firebase Auth Emulator & selaraskan UID-nya.
    /// 2. Jika diminta reset/skenario eksplisit atau Firestore Emulator masih kosong, dorong seluruh
    ///    koleksi dari mirror ke Firestore Emulator. Sebaliknya, jika Firestore Emulator sudah berisi
    ///    data sesi aktif, selaraskan ke mirror lokal.
    async fn sinkron_awal_emulator(&self, paksa_timpa_emulator: bool) {
        let Some(auth_base) = &self.auth_base else {
            return;
        };

        // 1. Pastikan 3 akun ada di Auth Emulator dan selaraskan UID jika Auth Emulator memakai UID berbeda
        let akun_awal = { self.mirror.read().await.accounts.clone() };
        let mut peta_uid_baru: Vec<(String, String)> = Vec::new();

        for a in &akun_awal {
            let body = json!({
                "email": a.email,
                "password": a.password,
                "returnSecureToken": true
            });
            let url_in = format!(
                "{auth_base}/accounts:signInWithPassword?key={}",
                self.api_key
            );
            let res_in = self.post_json(&url_in, &body).await;
            let actual_uid = match res_in {
                Ok(v) => str_of(&v, "localId"),
                Err(_) => {
                    let url_up = format!("{auth_base}/accounts:signUp?key={}", self.api_key);
                    match self.post_json(&url_up, &body).await {
                        Ok(v) => str_of(&v, "localId"),
                        Err(e) => {
                            leptos::logging::warn!(
                                "Gagal mendaftarkan akun {} ke Auth Emulator: {e}",
                                a.email
                            );
                            a.uid.clone()
                        }
                    }
                }
            };
            if !actual_uid.is_empty() && actual_uid != a.uid {
                peta_uid_baru.push((a.uid.clone(), actual_uid));
            }
        }

        if !peta_uid_baru.is_empty() {
            let mut m = self.mirror.write().await;
            for (lama, baru) in &peta_uid_baru {
                if let Some(acc) = m.accounts.iter_mut().find(|x| &x.uid == lama) {
                    acc.uid = baru.clone();
                }
                if let Some(users_col) = m.collections.get_mut("users") {
                    if let Some(mut doc) = users_col.remove(lama) {
                        if let Some(obj) = doc.as_object_mut() {
                            obj.insert("uid".to_string(), Value::String(baru.clone()));
                        }
                        users_col.insert(baru.clone(), doc);
                    }
                }
                let pen_key = format!("sesi/{SESI_ID}/penilaian");
                if let Some(pen_col) = m.collections.get_mut(&pen_key) {
                    if let Some(mut doc) = pen_col.remove(lama) {
                        if let Some(obj) = doc.as_object_mut() {
                            obj.insert("uid".to_string(), Value::String(baru.clone()));
                        }
                        pen_col.insert(baru.clone(), doc);
                    }
                }
            }
        }

        // 2. Cek apakah Firestore Emulator sudah memiliki data sesi
        let remote_users = self.remote_list("users").await.unwrap_or_default();
        if !paksa_timpa_emulator && remote_users.len() >= 3 {
            let pen_key = format!("sesi/{SESI_ID}/penilaian");
            let remote_pen = self.remote_list(&pen_key).await.unwrap_or_default();
            let remote_kon = self
                .remote_get_doc(&format!("konsensus/{SESI_ID}"))
                .await
                .ok()
                .flatten();

            // Hanya adopsi state emulator jika emulator memang sudah punya penilaian/konsensus;
            // jika emulator baru terisi user kosong tanpa penilaian padahal mirror punya data siap demo,
            // dorong mirror ke emulator agar langsung siap demo!
            if !remote_pen.is_empty() || remote_kon.is_some() {
                {
                    let mut m = self.mirror.write().await;
                    let mut u_map = BTreeMap::new();
                    for (id, v) in remote_users {
                        u_map.insert(id, v);
                    }
                    m.collections.insert("users".to_string(), u_map);

                    let mut p_map = BTreeMap::new();
                    for (id, v) in remote_pen {
                        p_map.insert(id, v);
                    }
                    m.collections.insert(pen_key, p_map);

                    let mut k_map = BTreeMap::new();
                    if let Some(kv) = remote_kon {
                        k_map.insert(SESI_ID.to_string(), kv);
                    }
                    m.collections.insert("konsensus".to_string(), k_map);
                }
                // Pastikan master kriteria & alternatif juga lengkap di emulator
                self.dorong_master_ke_remote().await;
                self.simpan_mirror_ke_disk().await;
                return;
            }
        }

        // Dorong seluruh isi mirror ke Firestore Emulator (termasuk membersihkan dokumen usang)
        self.dorong_seluruh_mirror_ke_remote().await;
        self.simpan_mirror_ke_disk().await;
    }

    async fn dorong_master_ke_remote(&self) {
        let (krit, alt, sesi) = {
            let m = self.mirror.read().await;
            (
                m.collections.get("kriteria").cloned().unwrap_or_default(),
                m.collections.get("alternatif").cloned().unwrap_or_default(),
                m.collections.get("sesi").cloned().unwrap_or_default(),
            )
        };
        for (id, doc) in krit {
            let _ = self.remote_set_doc(&format!("kriteria/{id}"), &doc).await;
        }
        for (id, doc) in alt {
            let _ = self.remote_set_doc(&format!("alternatif/{id}"), &doc).await;
        }
        for (id, doc) in sesi {
            let _ = self.remote_set_doc(&format!("sesi/{id}"), &doc).await;
        }
    }

    async fn dorong_seluruh_mirror_ke_remote(&self) {
        if self.docs_base.is_none() {
            return;
        }
        let pen_key = format!("sesi/{SESI_ID}/penilaian");

        // Bersihkan dokumen penilaian & konsensus lama di remote yang tidak ada di mirror
        if let Ok(existing_pen) = self.remote_list(&pen_key).await {
            let target_ids: Vec<String> = {
                let m = self.mirror.read().await;
                m.collections
                    .get(&pen_key)
                    .map(|c| c.keys().cloned().collect())
                    .unwrap_or_default()
            };
            for (id, _) in existing_pen {
                if !target_ids.contains(&id) {
                    let _ = self.remote_delete_doc(&format!("{pen_key}/{id}")).await;
                }
            }
        }

        let ada_konsensus = {
            let m = self.mirror.read().await;
            m.collections
                .get("konsensus")
                .is_some_and(|c| c.contains_key(SESI_ID))
        };
        if !ada_konsensus {
            let _ = self
                .remote_delete_doc(&format!("konsensus/{SESI_ID}"))
                .await;
        }

        let snapshot = { self.mirror.read().await.collections.clone() };
        for (col, docs) in snapshot {
            for (id, doc) in docs {
                let _ = self.remote_set_doc(&format!("{col}/{id}"), &doc).await;
            }
        }
    }

    /// Mengganti skenario data demo secara instan (sinkron ke Mirror Lokal + Firestore Emulator).
    pub async fn terapkan_skenario(&self, skenario: SkenarioDemo) -> Result<(), String> {
        {
            let mut m = self.mirror.write().await;
            let accounts = m.accounts.clone();
            m.collections = build_collections_for_scenario(&self.seed, &accounts, skenario);
        }
        self.simpan_mirror_ke_disk().await;
        if *self.mode.read().await != ModeDb::MirrorLokal {
            self.dorong_seluruh_mirror_ke_remote().await;
        }
        Ok(())
    }

    // ---------------------------------------------------------------- Auth

    pub async fn sign_in(&self, email: &str, password: &str) -> Result<Sesi, String> {
        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            if let Some(auth_base) = &self.auth_base {
                let url = format!(
                    "{auth_base}/accounts:signInWithPassword?key={}",
                    self.api_key
                );
                let body =
                    json!({ "email": email, "password": password, "returnSecureToken": true });
                match self.post_json(&url, &body).await {
                    Ok(v) => {
                        let sesi = Sesi {
                            id_token: str_of(&v, "idToken"),
                            refresh_token: str_of(&v, "refreshToken"),
                            uid: str_of(&v, "localId"),
                        };
                        {
                            let mut cache = self.token_cache.write().await;
                            cache.insert(sesi.id_token.clone(), sesi.uid.clone());
                            cache.insert(sesi.refresh_token.clone(), sesi.uid.clone());
                        }
                        return Ok(sesi);
                    }
                    Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                        leptos::logging::warn!(
                            "Auth Emulator terputus ({e}), beralih otomatis ke autentikasi Mirror Lokal."
                        );
                        *self.mode.write().await = ModeDb::MirrorLokal;
                    }
                    Err(e) => return Err(e),
                }
            }
        }

        // Autentikasi Mirror Lokal Terpadu
        let m = self.mirror.read().await;
        let Some(acc) = m
            .accounts
            .iter()
            .find(|a| a.email.eq_ignore_ascii_case(email))
        else {
            return Err("INVALID_LOGIN_CREDENTIALS".to_string());
        };
        if acc.password != password {
            return Err("INVALID_LOGIN_CREDENTIALS".to_string());
        }
        Ok(Sesi {
            id_token: Self::buat_token_lokal(LOCAL_ID_PREFIX, &acc.uid, &m.token_salt),
            refresh_token: Self::buat_token_lokal(LOCAL_RT_PREFIX, &acc.uid, &m.token_salt),
            uid: acc.uid.clone(),
        })
    }

    /// Memverifikasi ID token dan mengembalikan UID.
    pub async fn lookup(&self, id_token: &str) -> Result<String, String> {
        {
            let m = self.mirror.read().await;
            if let Some(uid) =
                Self::verifikasi_token_lokal(id_token, LOCAL_ID_PREFIX, &m.token_salt)
            {
                return Ok(uid.to_string());
            }
        }
        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            if let Some(auth_base) = &self.auth_base {
                let url = format!("{auth_base}/accounts:lookup?key={}", self.api_key);
                match self.post_json(&url, &json!({ "idToken": id_token })).await {
                    Ok(v) => {
                        if let Some(uid) = v["users"][0]["localId"].as_str() {
                            self.token_cache
                                .write()
                                .await
                                .insert(id_token.to_string(), uid.to_string());
                            return Ok(uid.to_string());
                        }
                        return Err("USER_NOT_FOUND".to_string());
                    }
                    Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                        *self.mode.write().await = ModeDb::MirrorLokal;
                    }
                    Err(e) => return Err(e),
                }
            }
        }
        if let Some(uid) = self.token_cache.read().await.get(id_token).cloned() {
            return Ok(uid);
        }
        Err("INVALID_ID_TOKEN".to_string())
    }

    /// Menukar refresh token dengan ID token baru.
    pub async fn refresh(&self, refresh_token: &str) -> Result<Sesi, String> {
        {
            let m = self.mirror.read().await;
            if let Some(uid) =
                Self::verifikasi_token_lokal(refresh_token, LOCAL_RT_PREFIX, &m.token_salt)
            {
                return Ok(Sesi {
                    id_token: Self::buat_token_lokal(LOCAL_ID_PREFIX, uid, &m.token_salt),
                    refresh_token: Self::buat_token_lokal(LOCAL_RT_PREFIX, uid, &m.token_salt),
                    uid: uid.to_string(),
                });
            }
        }
        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            if let Some(token_base) = &self.token_base {
                let url = format!("{token_base}/token?key={}", self.api_key);
                let body = json!({ "grant_type": "refresh_token", "refresh_token": refresh_token });
                match self.post_json(&url, &body).await {
                    Ok(v) => {
                        let sesi = Sesi {
                            id_token: str_of(&v, "id_token"),
                            refresh_token: str_of(&v, "refresh_token"),
                            uid: str_of(&v, "user_id"),
                        };
                        let mut cache = self.token_cache.write().await;
                        cache.insert(sesi.id_token.clone(), sesi.uid.clone());
                        cache.insert(sesi.refresh_token.clone(), sesi.uid.clone());
                        return Ok(sesi);
                    }
                    Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                        *self.mode.write().await = ModeDb::MirrorLokal;
                    }
                    Err(e) => return Err(e),
                }
            }
        }
        if let Some(uid) = self.token_cache.read().await.get(refresh_token).cloned() {
            let m = self.mirror.read().await;
            return Ok(Sesi {
                id_token: Self::buat_token_lokal(LOCAL_ID_PREFIX, &uid, &m.token_salt),
                refresh_token: Self::buat_token_lokal(LOCAL_RT_PREFIX, &uid, &m.token_salt),
                uid,
            });
        }
        Err("INVALID_REFRESH_TOKEN".to_string())
    }

    async fn post_json(&self, url: &str, body: &Value) -> Result<Value, String> {
        let res = self
            .http
            .post(url)
            .json(body)
            .send()
            .await
            .map_err(|e| format!("NETWORK: {e}"))?;
        let ok = res.status().is_success();
        let v: Value = res.json().await.map_err(|e| format!("PARSE: {e}"))?;
        if ok {
            Ok(v)
        } else {
            Err(v["error"]["message"]
                .as_str()
                .unwrap_or("UNKNOWN")
                .to_string())
        }
    }

    // ----------------------------------------------------------- Firestore + Mirror

    async fn bearer(&self) -> Result<String, String> {
        match &self.token_provider {
            None => Ok("Bearer owner".to_string()),
            Some(p) => p
                .token(&["https://www.googleapis.com/auth/datastore"])
                .await
                .map(|t| format!("Bearer {}", t.as_str()))
                .map_err(|e| format!("TOKEN: {e}")),
        }
    }

    async fn remote_get_doc(&self, path: &str) -> Result<Option<Value>, String> {
        let Some(docs_base) = &self.docs_base else {
            return Err("NO_REMOTE".to_string());
        };
        let res = self
            .http
            .get(format!("{docs_base}/{path}"))
            .header("Authorization", self.bearer().await?)
            .send()
            .await
            .map_err(|e| format!("NETWORK: {e}"))?;
        if res.status() == reqwest::StatusCode::NOT_FOUND {
            return Ok(None);
        }
        if !res.status().is_success() {
            return Err(format!("FIRESTORE {}", res.status()));
        }
        let v: Value = res.json().await.map_err(|e| format!("PARSE: {e}"))?;
        Ok(Some(dari_fields(&v["fields"])))
    }

    async fn remote_set_doc(&self, path: &str, data: &Value) -> Result<(), String> {
        let Some(docs_base) = &self.docs_base else {
            return Err("NO_REMOTE".to_string());
        };
        let res = self
            .http
            .patch(format!("{docs_base}/{path}"))
            .header("Authorization", self.bearer().await?)
            .json(&json!({ "fields": ke_fields(data) }))
            .send()
            .await
            .map_err(|e| format!("NETWORK: {e}"))?;
        if res.status().is_success() {
            Ok(())
        } else {
            Err(format!("FIRESTORE {}", res.status()))
        }
    }

    async fn remote_delete_doc(&self, path: &str) -> Result<(), String> {
        let Some(docs_base) = &self.docs_base else {
            return Err("NO_REMOTE".to_string());
        };
        let res = self
            .http
            .delete(format!("{docs_base}/{path}"))
            .header("Authorization", self.bearer().await?)
            .send()
            .await
            .map_err(|e| format!("NETWORK: {e}"))?;
        if res.status().is_success() || res.status() == reqwest::StatusCode::NOT_FOUND {
            Ok(())
        } else {
            Err(format!("FIRESTORE {}", res.status()))
        }
    }

    async fn remote_list(&self, collection: &str) -> Result<Vec<(String, Value)>, String> {
        let Some(docs_base) = &self.docs_base else {
            return Err("NO_REMOTE".to_string());
        };
        let res = self
            .http
            .get(format!("{docs_base}/{collection}?pageSize=300"))
            .header("Authorization", self.bearer().await?)
            .send()
            .await
            .map_err(|e| format!("NETWORK: {e}"))?;
        if !res.status().is_success() {
            return Err(format!("FIRESTORE {}", res.status()));
        }
        let v: Value = res.json().await.map_err(|e| format!("PARSE: {e}"))?;
        let docs = v["documents"].as_array().cloned().unwrap_or_default();
        Ok(docs
            .iter()
            .map(|d| {
                let name = d["name"].as_str().unwrap_or_default();
                let id = name.rsplit('/').next().unwrap_or_default().to_string();
                (id, dari_fields(&d["fields"]))
            })
            .collect())
    }

    /// Mengambil satu dokumen sebagai JSON biasa. `None` jika tidak ada.
    pub async fn get_doc(&self, path: &str) -> Result<Option<Value>, String> {
        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            match self.remote_get_doc(path).await {
                Ok(opt) => {
                    if let Some((col, id)) = Self::split_doc_path(path) {
                        let mut m = self.mirror.write().await;
                        match &opt {
                            Some(val) => {
                                m.collections
                                    .entry(col.to_string())
                                    .or_default()
                                    .insert(id.to_string(), val.clone());
                            }
                            None => {
                                if let Some(c) = m.collections.get_mut(col) {
                                    c.remove(id);
                                }
                            }
                        }
                    }
                    return Ok(opt);
                }
                Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                    leptos::logging::warn!(
                        "Firestore Emulator terputus ({e}), membaca dari Mirror Lokal."
                    );
                    *self.mode.write().await = ModeDb::MirrorLokal;
                }
                Err(e) => return Err(e),
            }
        }

        let Some((col, id)) = Self::split_doc_path(path) else {
            return Ok(None);
        };
        let m = self.mirror.read().await;
        Ok(m.collections.get(col).and_then(|c| c.get(id)).cloned())
    }

    /// Membuat atau menimpa dokumen (sinkron ke Firestore & Mirror Lokal).
    pub async fn set_doc(&self, path: &str, data: &Value) -> Result<(), String> {
        if let Some((col, id)) = Self::split_doc_path(path) {
            {
                let mut m = self.mirror.write().await;
                m.collections
                    .entry(col.to_string())
                    .or_default()
                    .insert(id.to_string(), data.clone());
            }
            self.simpan_mirror_ke_disk().await;
        }

        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            match self.remote_set_doc(path, data).await {
                Ok(()) => {}
                Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                    leptos::logging::warn!(
                        "Firestore Emulator terputus ({e}), data tetap tersimpan aman di Mirror Lokal."
                    );
                    *self.mode.write().await = ModeDb::MirrorLokal;
                }
                Err(e) => return Err(e),
            }
        }
        Ok(())
    }

    /// Menghapus satu dokumen (sinkron ke Firestore & Mirror Lokal).
    pub async fn delete_doc(&self, path: &str) -> Result<(), String> {
        if let Some((col, id)) = Self::split_doc_path(path) {
            {
                let mut m = self.mirror.write().await;
                if let Some(c) = m.collections.get_mut(col) {
                    c.remove(id);
                }
            }
            self.simpan_mirror_ke_disk().await;
        }

        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            match self.remote_delete_doc(path).await {
                Ok(()) => {}
                Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                    *self.mode.write().await = ModeDb::MirrorLokal;
                }
                Err(e) => return Err(e),
            }
        }
        Ok(())
    }

    /// Mengambil semua dokumen dalam satu koleksi: `(id, data)`.
    pub async fn list(&self, collection: &str) -> Result<Vec<(String, Value)>, String> {
        let mode = *self.mode.read().await;
        if mode != ModeDb::MirrorLokal {
            match self.remote_list(collection).await {
                Ok(docs) => {
                    {
                        let mut m = self.mirror.write().await;
                        let mut map = BTreeMap::new();
                        for (id, val) in &docs {
                            map.insert(id.clone(), val.clone());
                        }
                        m.collections.insert(collection.to_string(), map);
                    }
                    return Ok(docs);
                }
                Err(e) if e.starts_with("NETWORK:") && mode == ModeDb::Emulator => {
                    leptos::logging::warn!(
                        "Firestore Emulator terputus ({e}), memuat koleksi {collection} dari Mirror Lokal."
                    );
                    *self.mode.write().await = ModeDb::MirrorLokal;
                }
                Err(e) => return Err(e),
            }
        }

        let m = self.mirror.read().await;
        Ok(m.collections
            .get(collection)
            .map(|c| c.iter().map(|(k, v)| (k.clone(), v.clone())).collect())
            .unwrap_or_default())
    }
}

/// Mencetak laporan verifikasi audit matematis E2E (ROC + SAW 3 DM + Borda Modul 7 GDSS) di terminal.
pub fn cetak_audit_matematis_cli() {
    let seed = load_seed_bundle();
    println!("=================================================================================");
    println!("  AUDIT MATEMATIS END-TO-END — GDSS PEMILIHAN SIEM UNTUK TIM SOC");
    println!("  Metode: ROC + SAW + Voting Borda (Modul 7 GDSS: Bobot m..1 & Akumulasi SAW)");
    println!("=================================================================================\n");

    let mut akun = seed.akun.clone();
    akun.sort_by_key(|a| std::cmp::Reverse(a.level));

    let m = seed.alternatif.len();
    let bobot_b = gdss::bobot_borda(m);

    let mut semua_data_dm: Vec<(BTreeMap<String, f64>, Vec<String>)> = Vec::new();
    let mut ranking_tertinggi: Vec<String> = Vec::new();

    for a in &akun {
        let Some(contoh) = seed.contoh_penilaian.get(&a.jabatan) else {
            continue;
        };
        let bobot = gdss::bobot_dari_urutan(&contoh.urutan_kriteria);
        let rincian = gdss::rincian_saw(&seed.kriteria, &contoh.nilai, &bobot);
        let urut = gdss::ranking(&rincian.skor);
        if a.level == 3 {
            ranking_tertinggi = urut.clone();
        }
        println!(
            "[Level {}] {} ({} / {})",
            a.level, a.jabatan, a.nama, a.email
        );
        let ket_bobot: Vec<String> = contoh
            .urutan_kriteria
            .iter()
            .map(|k| format!("{k}={:.4}", bobot.get(k).copied().unwrap_or(0.0)))
            .collect();
        println!("  Bobot ROC : {}", ket_bobot.join(", "));
        for (idx, kode_alt) in urut.iter().enumerate() {
            let nm = crate::model::nama_alt(&seed.alternatif, kode_alt);
            let s = rincian.skor.get(kode_alt).copied().unwrap_or(0.0);
            let w_r = bobot_b.get(idx).copied().unwrap_or(1);
            println!(
                "    #{:<2} {:<28} ({}) -> SAW = {:.4} ({:>6.2}) | Bobot Borda = x{}",
                idx + 1,
                nm,
                kode_alt,
                s,
                s * 100.0,
                w_r
            );
        }
        println!();
        semua_data_dm.push((rincian.skor, urut));
    }

    let pasangan_dm: Vec<(&BTreeMap<String, f64>, &[String])> = semua_data_dm
        .iter()
        .map(|(s, r)| (s, r.as_slice()))
        .collect();
    let hasil = gdss::borda(&pasangan_dm, &ranking_tertinggi);

    println!("---------------------------------------------------------------------------------");
    println!(
        "  TABEL 1. BOBOT BORDA (MODUL 7 GDSS): {}",
        hasil
            .bobot_borda
            .iter()
            .enumerate()
            .map(|(i, w)| format!("Rank #{} = {}", i + 1, w))
            .collect::<Vec<_>>()
            .join(" | ")
    );
    println!("---------------------------------------------------------------------------------");
    println!("  TABEL 2. PERHITUNGAN AKHIR GDSS (METODE BORDA MODUL 7)");
    println!(
        "  {:<3} {:<26} {:>8} {:>8} {:>8} {:>8} {:>8} {:>10} {:>10}",
        "#", "Alternatif", "Rank 1", "Rank 2", "Rank 3", "Rank 4", "Rank 5", "Poin Borda", "Nilai"
    );
    println!("---------------------------------------------------------------------------------");
    for (idx, kode_alt) in hasil.ranking.iter().enumerate() {
        let nm = crate::model::nama_alt(&seed.alternatif, kode_alt);
        let baris = hasil
            .matriks_ranking
            .get(kode_alt)
            .cloned()
            .unwrap_or_else(|| vec![0.0; m]);
        let p = hasil.poin.get(kode_alt).copied().unwrap_or(0.0);
        let nb = hasil.nilai_borda.get(kode_alt).copied().unwrap_or(0.0);
        let tag = if idx == 0 { " *JUARA 1*" } else { "" };
        println!(
            "  #{:<2} {:<26} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>10.2} {:>10.4}{}",
            idx + 1,
            nm,
            baris.first().copied().unwrap_or(0.0),
            baris.get(1).copied().unwrap_or(0.0),
            baris.get(2).copied().unwrap_or(0.0),
            baris.get(3).copied().unwrap_or(0.0),
            baris.get(4).copied().unwrap_or(0.0),
            p,
            nb,
            tag
        );
    }
    println!("---------------------------------------------------------------------------------");
    let total_nb: f64 = hasil.nilai_borda.values().sum();
    println!("  TOTAL{:>69.2} {:>10.4}", hasil.total_poin, total_nb);
    if hasil.ada_seri {
        println!(
            "\n  Catatan Audit Tie-Break: Terdapat Poin Borda identik, diputuskan deterministik"
        );
        println!("  mengikuti ranking individual jabatan tertinggi (CISO).");
    } else {
        println!(
            "\n  Catatan Audit: Tidak ada Poin Borda seri; seluruh urutan terpisah secara eksak."
        );
    }
    println!("=================================================================================");
}

fn str_of(v: &Value, k: &str) -> String {
    v[k].as_str().unwrap_or_default().to_string()
}

// ------------------------------------------- konversi JSON <-> Firestore Value

fn ke_value(v: &Value) -> Value {
    match v {
        Value::Null => json!({ "nullValue": null }),
        Value::Bool(b) => json!({ "booleanValue": b }),
        Value::Number(n) if n.is_i64() || n.is_u64() => json!({ "integerValue": n.to_string() }),
        Value::Number(n) => json!({ "doubleValue": n.as_f64() }),
        Value::String(s) => json!({ "stringValue": s }),
        Value::Array(a) => {
            json!({ "arrayValue": { "values": a.iter().map(ke_value).collect::<Vec<_>>() } })
        }
        Value::Object(_) => json!({ "mapValue": { "fields": ke_fields(v) } }),
    }
}

fn ke_fields(v: &Value) -> Value {
    let mut m = Map::new();
    if let Value::Object(o) = v {
        for (k, val) in o {
            m.insert(k.clone(), ke_value(val));
        }
    }
    Value::Object(m)
}

fn dari_value(v: &Value) -> Value {
    let Some(o) = v.as_object() else {
        return Value::Null;
    };
    let Some((tipe, isi)) = o.iter().next() else {
        return Value::Null;
    };
    match tipe.as_str() {
        "integerValue" => isi
            .as_str()
            .and_then(|s| s.parse::<i64>().ok())
            .map(Value::from)
            .unwrap_or(Value::Null),
        "doubleValue" => isi.clone(),
        "booleanValue" | "stringValue" | "timestampValue" | "referenceValue" => isi.clone(),
        "arrayValue" => Value::Array(
            isi["values"]
                .as_array()
                .map(|a| a.iter().map(dari_value).collect())
                .unwrap_or_default(),
        ),
        "mapValue" => dari_fields(&isi["fields"]),
        _ => Value::Null,
    }
}

fn dari_fields(f: &Value) -> Value {
    let mut m = Map::new();
    if let Some(o) = f.as_object() {
        for (k, v) in o {
            m.insert(k.clone(), dari_value(v));
        }
    }
    Value::Object(m)
}
