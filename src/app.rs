use crate::api::*;
use crate::gdss::{rincian_saw, roc};
use crate::model::*;
use leptos::ev::SubmitEvent;
use leptos::prelude::*;
use leptos_meta::{provide_meta_context, MetaTags, Stylesheet, Title};
use leptos_router::{
    components::{Redirect, Route, Router, Routes, A},
    StaticSegment,
};
use std::collections::BTreeMap;

const MEREK: &str = "Ruang Keputusan SIEM";

pub fn shell(options: LeptosOptions) -> impl IntoView {
    view! {
        <!DOCTYPE html>
        <html lang="id" data-theme="dark">
            <head>
                <meta charset="utf-8"/>
                <meta name="viewport" content="width=device-width, initial-scale=1"/>
                // Default memakai tema gelap sesuai referensi; pilihan pengguna di localStorage tetap diprioritaskan.
                <script>
                    "try{var t=localStorage.getItem('tema');document.documentElement.setAttribute('data-theme',t==='light'?'light':'dark')}catch(e){}"
                </script>
                <link rel="icon" href="data:,"/>
                <link rel="preload" href="/fonts/plus-jakarta-sans-latin-500-normal.woff2" r#as="font" r#type="font/woff2" crossorigin="anonymous"/>
                <link rel="preload" href="/fonts/plus-jakarta-sans-latin-700-normal.woff2" r#as="font" r#type="font/woff2" crossorigin="anonymous"/>
                <AutoReload options=options.clone()/>
                <HydrationScripts options/>
                <MetaTags/>
            </head>
            <body>
                <App/>
            </body>
        </html>
    }
}

#[component]
pub fn App() -> impl IntoView {
    provide_meta_context();
    view! {
        <Stylesheet id="leptos" href="/pkg/gdss-siem.css"/>
        <Title text=MEREK/>
        <Router>
            <Routes fallback=|| view! { <TidakDitemukan/> }>
                <Route path=StaticSegment("") view=HalamanBeranda/>
                <Route path=StaticSegment("login") view=HalamanMasuk/>
                <Route path=StaticSegment("penilaian") view=HalamanPenilaian/>
                <Route path=StaticSegment("hasil") view=HalamanHasil/>
            </Routes>
        </Router>
    }
}

fn persen_bulat(x: f64) -> String {
    format!("{}%", (x * 100.0).round() as i64)
}

fn inisial(jabatan: &str) -> String {
    jabatan
        .chars()
        .next()
        .map(|c| c.to_uppercase().to_string())
        .unwrap_or_else(|| "D".to_string())
}

// ------------------------------------------------------------------ kerangka

#[component]
fn Kerangka(
    user: Profil,
    mode_db: String,
    emulator_ui: Option<String>,
    children: Children,
) -> impl IntoView {
    let keluar = ServerAction::<Keluar>::new();
    let emu_tautan = emulator_ui.filter(|u| !u.is_empty());
    view! {
        <a class="lewati" href="#isi">"Lewati ke konten utama"</a>
        <div class="atmosfer" aria-hidden="true"></div>
        <header class="kepala-bungkus">
            <div class="kepala-kapsul">
                <a href="/" class="merek">
                    <span class="merek-emblem" aria-hidden="true">"S"</span>
                    <span class="merek-utama">{MEREK}</span>
                </a>
                <nav aria-label="Navigasi utama" class="nav">
                    <A href="/" exact=true>"Beranda"</A>
                    <A href="/penilaian">"Penilaian saya"</A>
                    <A href="/hasil">"Hasil"</A>
                </nav>
                <div class="akun">
                    <p class="akun-id">
                        <span class="akun-jabatan">{user.jabatan}</span>
                        <span class="akun-nama">{user.nama}</span>
                    </p>
                    <TombolTema/>
                    <ActionForm action=keluar>
                        <button type="submit" class="btn-kapsul-keluar">"Keluar"</button>
                    </ActionForm>
                </div>
            </div>
        </header>
        <main id="isi" class="wadah isi">{children()}</main>
        <footer class="wadah kaki">
            <p class="tanpa-margin">"GDSS Pemilihan SIEM Tim SOC · Metode ROC, SAW & Voting Borda · Praktikum Sistem Informasi"</p>
            <p class="kaki-db kecil mono">
                <span class="lampu nyala" aria-hidden="true"></span>
                <span>{format!("Database: {mode_db}")}</span>
                {emu_tautan.map(|u| view! {
                    <a href=u target="_blank" rel="noopener noreferrer" class="tautan-db">"Buka Emulator UI"</a>
                })}
            </p>
        </footer>
    }
}

#[component]
fn TombolTema() -> impl IntoView {
    let ganti = move |_| {
        #[cfg(feature = "hydrate")]
        {
            if let Some(el) = document().document_element() {
                let gelap = el.get_attribute("data-theme").as_deref() != Some("light");
                let baru = if gelap { "light" } else { "dark" };
                let _ = el.set_attribute("data-theme", baru);
                if let Ok(Some(s)) = window().local_storage() {
                    let _ = s.set_item("tema", baru);
                }
            }
        }
    };
    view! {
        <button type="button" class="btn-teks" on:click=ganti>"Ganti tema"</button>
    }
}

#[component]
fn Memuat(teks: &'static str) -> impl IntoView {
    view! {
        <main id="isi" class="wadah isi">
            <div class="panel memuat" role="status" aria-live="polite">
                <span class="lampu kedip" aria-hidden="true"></span>
                <span>{teks}</span>
            </div>
        </main>
    }
}

#[component]
fn Galat(pesan: String, ulang: Callback<()>) -> impl IntoView {
    view! {
        <main id="isi" class="wadah isi">
            <div class="panel galat" role="alert">
                <h1>"Data gagal dimuat"</h1>
                <p>{pesan}</p>
                <button type="button" class="btn" on:click=move |_| ulang.run(())>
                    "Muat ulang data"
                </button>
            </div>
        </main>
    }
}

#[component]
fn TidakDitemukan() -> impl IntoView {
    view! {
        <Title text=format!("Halaman tidak ada · {MEREK}")/>
        <main id="isi" class="wadah isi">
            <div class="panel">
                <h1>"Halaman tidak ditemukan"</h1>
                <p>"Alamat yang diminta tidak tersedia di aplikasi ini."</p>
                <a class="btn utama" href="/">"Kembali ke beranda"</a>
            </div>
        </main>
    }
}

// ------------------------------------------------------------------ masuk

#[component]
fn HalamanMasuk() -> impl IntoView {
    let masuk = ServerAction::<Masuk>::new();
    let skenario_act = ServerAction::<AturSkenarioDemo>::new();
    let sudah = Resource::new(|| (), |_| saya());
    let info_sesi = Resource::new(
        move || skenario_act.version().get(),
        |_| ambil_status_publik(),
    );
    let email_val = RwSignal::new(String::new());
    let pass_val = RwSignal::new(String::new());

    let isi_demo = move |e: &'static str, p: &'static str| {
        email_val.set(e.to_string());
        pass_val.set(p.to_string());
    };

    let masuk_cepat = move |e: &'static str, p: &'static str| {
        email_val.set(e.to_string());
        pass_val.set(p.to_string());
        masuk.dispatch(Masuk {
            email: e.to_string(),
            password: p.to_string(),
        });
    };

    let galat = move || match masuk.value().get() {
        Some(Err(e)) => Some(view! { <p class="pesan galat-teks" role="alert">{pesan(&e)}</p> }),
        _ => None,
    };

    view! {
        <Title text=format!("Masuk · {MEREK}")/>
        <Suspense fallback=|| ()>
            {move || Suspend::new(async move {
                match sudah.await {
                    Ok(Some(_)) => view! { <Redirect path="/"/> }.into_any(),
                    _ => ().into_any(),
                }
            })}
        </Suspense>
        <div class="atmosfer" aria-hidden="true"></div>
        <div class="halaman-masuk">
            <header class="kepala-bungkus">
                <div class="kepala-kapsul">
                    <span class="merek">
                        <span class="merek-emblem" aria-hidden="true">"S"</span>
                        <span class="merek-utama">{MEREK}</span>
                    </span>
                    <div class="akun">
                        <TombolTema/>
                    </div>
                </div>
            </header>

            <main id="isi" class="wadah masuk-panggung">
                <div class="masuk-grid">
                    <section class="panggung-spotlight masuk-hero" aria-label="Gambaran sistem">
                        <div class="orb-latar" aria-hidden="true"></div>
                        <div class="spotlight-isi">
                            <p class="kapsul-eyebrow">"Group Decision Support System"</p>
                            <h1 class="judul-dua-warna">
                                "Keputusan Kolektif "
                                <span class="aksen-indigo">"Pemilihan SIEM"</span>
                                " untuk "
                                <span class="aksen-emas">"Tim SOC"</span>
                            </h1>
                            <p class="subjudul-hero">
                                "Tiga pemangku kepentingan menilai kandidat secara independen dengan metode ROC dan SAW, lalu disatukan lewat konsensus voting Borda."
                            </p>
                            <div class="strip-avatar" aria-label="Tiga peran penilai">
                                <div class="avatar-tumpuk" aria-hidden="true">
                                    <span class="bulat-inisial aktif">"C"</span>
                                    <span class="bulat-inisial aktif">"S"</span>
                                    <span class="bulat-inisial aktif">"N"</span>
                                </div>
                                <span class="kecil redup">"CISO · SOC Analyst · Network Admin"</span>
                            </div>

                            <Suspense fallback=|| ()>
                                {move || Suspend::new(async move {
                                    match info_sesi.await {
                                        Ok(st) => {
                                            let ringkas = if let Some(p) = st.pemenang {
                                                format!("Konsensus selesai · {p} terpilih")
                                            } else if st.selesai_menilai == st.jumlah_dm && st.jumlah_dm > 0 {
                                                format!("{}/{} penilai selesai · Siap voting CISO", st.selesai_menilai, st.jumlah_dm)
                                            } else {
                                                format!("{}/{} penilai selesai · Tahap penilaian", st.selesai_menilai, st.jumlah_dm)
                                            };
                                            view! {
                                                <div class="status-db-kapsul" role="status" aria-live="polite">
                                                    <span class="lampu nyala" aria-hidden="true"></span>
                                                    <span class="kecil">{ringkas}</span>
                                                    <span class="pemisah-titik" aria-hidden="true">"·"</span>
                                                    <span class="kecil redup mono">{st.mode_db}</span>
                                                </div>
                                            }.into_any()
                                        }
                                        Err(_) => ().into_any(),
                                    }
                                })}
                            </Suspense>
                        </div>
                    </section>

                    <section class="kartu-kaca masuk-kartu" aria-labelledby="judul-masuk-form">
                        <h2 id="judul-masuk-form">"Masuk sebagai Decision Maker"</h2>
                        <p class="kecil redup">"Penilaian Anda bersifat rahasia hingga konsensus ditetapkan."</p>

                        <ActionForm action=masuk>
                            <div class="form">
                                <div class="field-blok">
                                    <label for="email">"Email"</label>
                                    <input
                                        id="email"
                                        name="email"
                                        type="email"
                                        autocomplete="username"
                                        required
                                        prop:value=move || email_val.get()
                                        on:input=move |ev| email_val.set(event_target_value(&ev))
                                    />
                                </div>
                                <div class="field-blok">
                                    <label for="password">"Kata sandi"</label>
                                    <input
                                        id="password"
                                        name="password"
                                        type="password"
                                        autocomplete="current-password"
                                        required
                                        prop:value=move || pass_val.get()
                                        on:input=move |ev| pass_val.set(event_target_value(&ev))
                                    />
                                </div>
                                {galat}
                                <button type="submit" class="btn utama penuh" disabled=move || masuk.pending().get()>
                                    {move || if masuk.pending().get() { "Memeriksa akun…" } else { "Masuk" }}
                                </button>
                            </div>
                        </ActionForm>

                        <details class="demo-akun" open>
                            <summary>"Akun demo & skenario presentasi (1-klik)"</summary>
                            <p class="kecil redup">"Klik peran untuk mengisi form, atau tekan Masuk Cepat untuk langsung masuk:"</p>
                            <div class="demo-daftar">
                                <div class="baris-demo-akun">
                                    <button
                                        type="button"
                                        class="btn-demo"
                                        on:click=move |_| isi_demo("ciso@gdss-siem.test", "ciso-gdss-2026")
                                    >
                                        <span>"CISO"</span>
                                        <span class="redup kecil">"Level 3 · Voting"</span>
                                    </button>
                                    <button
                                        type="button"
                                        class="btn-demo-cepat"
                                        disabled=move || masuk.pending().get()
                                        on:click=move |_| masuk_cepat("ciso@gdss-siem.test", "ciso-gdss-2026")
                                    >
                                        "Masuk Cepat"
                                    </button>
                                </div>
                                <div class="baris-demo-akun">
                                    <button
                                        type="button"
                                        class="btn-demo"
                                        on:click=move |_| isi_demo("soc@gdss-siem.test", "soc-gdss-2026")
                                    >
                                        <span>"SOC Analyst"</span>
                                        <span class="redup kecil">"Level 2 · Penilai"</span>
                                    </button>
                                    <button
                                        type="button"
                                        class="btn-demo-cepat"
                                        disabled=move || masuk.pending().get()
                                        on:click=move |_| masuk_cepat("soc@gdss-siem.test", "soc-gdss-2026")
                                    >
                                        "Masuk Cepat"
                                    </button>
                                </div>
                                <div class="baris-demo-akun">
                                    <button
                                        type="button"
                                        class="btn-demo"
                                        on:click=move |_| isi_demo("netadmin@gdss-siem.test", "netadmin-gdss-2026")
                                    >
                                        <span>"Network Admin"</span>
                                        <span class="redup kecil">"Level 1 · Penilai"</span>
                                    </button>
                                    <button
                                        type="button"
                                        class="btn-demo-cepat"
                                        disabled=move || masuk.pending().get()
                                        on:click=move |_| masuk_cepat("netadmin@gdss-siem.test", "netadmin-gdss-2026")
                                    >
                                        "Masuk Cepat"
                                    </button>
                                </div>
                            </div>

                            <div class="skenario-demo-blok">
                                <p class="kecil redup skenario-label">"Prasetel data sesi langsung (sinkron otomatis ke database):"</p>
                                <div class="skenario-grup">
                                    <button
                                        type="button"
                                        class="btn-skenario"
                                        disabled=move || skenario_act.pending().get()
                                        on:click=move |_| {
                                            skenario_act.dispatch(AturSkenarioDemo {
                                                skenario: SkenarioDemo::Kosong,
                                            });
                                        }
                                    >
                                        "0/3 Mulai dari Nol"
                                    </button>
                                    <button
                                        type="button"
                                        class="btn-skenario"
                                        disabled=move || skenario_act.pending().get()
                                        on:click=move |_| {
                                            skenario_act.dispatch(AturSkenarioDemo {
                                                skenario: SkenarioDemo::SiapVoting,
                                            });
                                        }
                                    >
                                        "3/3 Siap Voting"
                                    </button>
                                    <button
                                        type="button"
                                        class="btn-skenario"
                                        disabled=move || skenario_act.pending().get()
                                        on:click=move |_| {
                                            skenario_act.dispatch(AturSkenarioDemo {
                                                skenario: SkenarioDemo::KonsensusSelesai,
                                            });
                                        }
                                    >
                                        "Hasil Konsensus"
                                    </button>
                                </div>
                            </div>
                        </details>
                    </section>
                </div>
            </main>
        </div>
    }
}

// ------------------------------------------------------------------ beranda

#[component]
fn HalamanBeranda() -> impl IntoView {
    let proses = ServerAction::<ProsesKonsensus>::new();
    let data = Resource::new(move || proses.version().get(), |_| ambil_dashboard());
    view! {
        <Title text=format!("Beranda · {MEREK}")/>
        <Suspense fallback=|| view! { <Memuat teks="Memuat status sesi…"/> }>
            {move || Suspend::new(async move {
                match data.await {
                    Ok(Some(d)) => view! { <Beranda d=d proses=proses/> }.into_any(),
                    Ok(None) => view! { <Redirect path="/login"/> }.into_any(),
                    Err(e) => {
                        view! { <Galat pesan=pesan(&e) ulang=Callback::new(move |_| data.refetch())/> }
                            .into_any()
                    }
                }
            })}
        </Suspense>
    }
}

#[component]
fn Beranda(d: Dashboard, proses: ServerAction<ProsesKonsensus>) -> impl IntoView {
    let jumlah = d.dms.len();
    let masuk = d.dms.iter().filter(|s| s.selesai).count();
    let tertinggi = d.dms.first().map(|s| s.jabatan.clone()).unwrap_or_default();
    let level_maks = d.dms.first().map(|s| s.level).unwrap_or(0);
    let alternatif = d.alternatif.clone();
    let jml_alt = d.alternatif.len();
    let jml_krit = d.kriteria.len();
    let tab_info = RwSignal::new(0u8);

    let (tahap, status, aksi) = if let Some(k) = &d.konsensus {
        (
            "Konsensus ditetapkan",
            format!(
                "{} terpilih sebagai solusi utama melalui voting Borda oleh {}.",
                nama_alt(&alternatif, &k.pemenang),
                k.jabatan_pemroses
            ),
            view! {
                <a class="btn utama" href="/hasil">"Buka rincian hasil & audit"</a>
                <a class="btn sekunder" href="/penilaian">"Lihat penilaian saya"</a>
            }
            .into_any(),
        )
    } else if !d.saya_selesai {
        (
            "Tahap 1 dari 2 · Penilaian individual",
            format!("Anda belum mengirim penilaian ({masuk} dari {jumlah} penilai sudah selesai)."),
            view! {
                <a class="btn utama" href="/penilaian">"Isi penilaian saya"</a>
                <a class="btn sekunder" href="#judul-referensi">"Lihat kandidat & kriteria"</a>
            }
            .into_any(),
        )
    } else if d.semua_selesai && d.saya_tertinggi {
        (
            "Tahap 2 dari 2 · Siap konsensus",
            format!(
                "Seluruh penilaian telah masuk. Sebagai {}, tetapkan keputusan kelompok melalui voting Borda.",
                d.user.jabatan
            ),
            view! {
                <ActionForm action=proses>
                    <button type="submit" class="btn utama" disabled=move || proses.pending().get()>
                        {move || if proses.pending().get() { "Memproses voting…" } else { "Proses voting Borda" }}
                    </button>
                </ActionForm>
                <a class="btn sekunder" href="/penilaian">"Tinjau penilaian saya"</a>
            }
            .into_any(),
        )
    } else if d.semua_selesai {
        (
            "Tahap 2 dari 2 · Menunggu penetapan",
            format!(
                "Seluruh penilaian sudah lengkap. Menunggu {tertinggi} memproses voting Borda."
            ),
            view! { <a class="btn sekunder" href="/penilaian">"Ubah penilaian saya"</a> }
                .into_any(),
        )
    } else {
        (
            "Tahap 1 dari 2 · Penilaian individual",
            format!(
                "Penilaian Anda sudah tersimpan. Menunggu {} penilai lagi sebelum tahap voting dibuka.",
                jumlah - masuk
            ),
            view! { <a class="btn sekunder" href="/penilaian">"Ubah penilaian saya"</a> }.into_any(),
        )
    };

    let galat_proses = move || match proses.value().get() {
        Some(Err(e)) => Some(view! { <p class="pesan galat-teks" role="alert">{pesan(&e)}</p> }),
        _ => None,
    };

    // Strip avatar status nyata 3 DM di dalam panggung hero
    let avatar_dm = d
        .dms
        .iter()
        .map(|s| {
            view! {
                <span
                    class="bulat-inisial"
                    class:aktif=s.selesai
                    title=format!("{}: {}", s.jabatan, if s.selesai { "Selesai" } else { "Belum menilai" })
                >
                    {inisial(&s.jabatan)}
                </span>
            }
        })
        .collect_view();

    // Kolom kanan: 3 kartu kaca metrik nyata
    let (metrik_tiga_angka, metrik_tiga_ket) = match &d.konsensus {
        Some(k) => {
            let nb = k.nilai_borda.get(&k.pemenang).copied().unwrap_or(0.0);
            let p = k.poin.get(&k.pemenang).copied().unwrap_or(0.0);
            (
                desimal(nb, 4),
                format!(
                    "Nilai Borda {} (Poin {})",
                    nama_alt(&alternatif, &k.pemenang),
                    desimal(p, 2)
                ),
            )
        }
        None => (
            format!("{jml_krit} kriteria"),
            "pembobotan ROC & perhitungan SAW".to_string(),
        ),
    };

    let lampu_meter = d
        .dms
        .iter()
        .map(|s| view! { <span class="lampu besar" class:nyala=s.selesai></span> })
        .collect_view();

    let daftar_dm = if d.dms.is_empty() {
        view! {
            <p class="kosong">"Belum ada penilai terdaftar."</p>
        }
        .into_any()
    } else {
        let uid_saya = d.user.uid.clone();
        view! {
            <ul class="daftar-dm">
                {d.dms.iter().map(|s| {
                    let ket_status = if s.selesai { "Selesai menilai" } else { "Belum menilai" };
                    let waktu = s.dikirim_pada.as_deref().map(waktu_tampil);
                    let peran = if s.level == level_maks { "Penentu voting" } else { "Penilai" };
                    let anda = if s.uid == uid_saya { " · Anda" } else { "" };
                    view! {
                        <li>
                            <span class="lampu" class:nyala=s.selesai aria-hidden="true"></span>
                            <div class="dm-id">
                                <p class="dm-nama">{s.jabatan.clone()}<span class="redup normal">{anda}</span></p>
                                <p class="dm-jabatan">{format!("{} · {peran}", s.nama)}</p>
                            </div>
                            <div class="dm-kanan">
                                <p class="dm-status" class:status-ok=s.selesai class:redup=!s.selesai>{ket_status}</p>
                                {waktu.map(|w| view! { <p class="dm-waktu redup kecil mono">{w}</p> })}
                            </div>
                        </li>
                    }
                }).collect_view()}
            </ul>
        }
        .into_any()
    };

    let panel_hasil = match &d.konsensus {
        Some(k) => {
            let alt = alternatif.clone();
            let nb_maks = k
                .nilai_borda
                .values()
                .copied()
                .fold(0.0_f64, f64::max)
                .max(0.01);
            view! {
                <ol class="bar-daftar">
                    {k.ranking.iter().enumerate().map(|(i, kode)| {
                        let poin = k.poin.get(kode).copied().unwrap_or(0.0);
                        let nb = k.nilai_borda.get(kode).copied().unwrap_or(0.0);
                        let lebar = format!("width: {:.1}%", ((nb / nb_maks) * 100.0).clamp(0.0, 100.0));
                        view! {
                            <li class="bar-item" class:juara=i == 0>
                                <div class="bar-atas">
                                    <span class="bar-judul">
                                        <span class="no mono">{i + 1}</span>
                                        <span class="alt">{nama_alt(&alt, kode)}</span>
                                    </span>
                                    <span
                                        class="poin mono"
                                        title=format!("Poin Borda: {} · Nilai Borda: {}", desimal(poin, 2), desimal(nb, 4))
                                    >
                                        {format!("{} · {}", desimal(nb, 4), desimal(poin, 2))}
                                    </span>
                                </div>
                                <div class="bar-rel" aria-hidden="true">
                                    <span class="bar-isi" style=lebar></span>
                                </div>
                            </li>
                        }
                    }).collect_view()}
                </ol>
                <p class="catatan">{k.catatan.clone()}</p>
            }
            .into_any()
        }
        None => view! {
            <div class="kosong-kotak">
                <p class="kosong">
                    "Hasil konsensus akan tampil di sini setelah ketiga penilai selesai dan "
                    {tertinggi.clone()}
                    " memproses voting Borda."
                </p>
            </div>
        }
        .into_any(),
    };

    let alt_list = d.alternatif.clone();
    let krit_list = d.kriteria.clone();

    view! {
        <Kerangka
            user=d.user.clone()
            mode_db=d.mode_db.clone()
            emulator_ui=d.emulator_ui.clone()
        >
            <div class="hero-gabungan">
                <section class="panggung-spotlight fokus" aria-labelledby="judul-sesi">
                    <div class="orb-latar" aria-hidden="true"></div>
                    <div class="spotlight-isi">
                        <p class="kapsul-eyebrow">{tahap}</p>
                        <h1 id="judul-sesi" class="judul-dua-warna">
                            "Pemilihan SIEM "
                            <span class="aksen-indigo">"untuk Tim SOC"</span>
                        </h1>
                        <p class="status">{status}</p>
                        <div class="strip-avatar">
                            <div class="avatar-tumpuk" aria-hidden="true">{avatar_dm}</div>
                            <span class="kecil redup">{format!("{masuk} dari {jumlah} decision maker selesai menilai")}</span>
                        </div>
                        <div class="aksi aksi-tengah">{aksi}</div>
                        {galat_proses}
                    </div>
                </section>

                <aside class="kolom-metrik-kaca" aria-label="Ringkasan metrik sesi">
                    <div class="kartu-metrik-kaca">
                        <p class="metrik-angka">{format!("{masuk}/{jumlah}")}</p>
                        <p class="metrik-ket">"decision maker telah mengirim penilaian"</p>
                    </div>
                    <div class="kartu-metrik-kaca">
                        <p class="metrik-angka">{jml_alt}</p>
                        <p class="metrik-ket">"kandidat SIEM & monitoring jaringan"</p>
                    </div>
                    <div class="kartu-metrik-kaca aksen">
                        <p class="metrik-angka emas">{metrik_tiga_angka}</p>
                        <p class="metrik-ket">{metrik_tiga_ket}</p>
                    </div>
                </aside>
            </div>

            <div class="grid-dua">
                <section class="panel" aria-labelledby="judul-dm">
                    <div class="kepala-panel">
                        <h2 id="judul-dm">"Progres penilai"</h2>
                        <p class="hitung mono">{format!("{masuk} dari {jumlah} selesai")}</p>
                    </div>
                    <div class="meter" aria-hidden="true">{lampu_meter}</div>
                    {daftar_dm}
                </section>

                <section class="panel" aria-labelledby="judul-hasil">
                    <div class="kepala-panel">
                        <h2 id="judul-hasil">"Keputusan kelompok"</h2>
                        {d.konsensus.as_ref().map(|_| view! { <a class="tautan-kecil" href="/hasil">"Rincian lengkap"</a> })}
                    </div>
                    {panel_hasil}
                </section>
            </div>

            <section class="panel" aria-labelledby="judul-referensi">
                <div class="kepala-tab">
                    <div>
                        <h2 id="judul-referensi">"Daftar kandidat & kriteria"</h2>
                        <p class="kecil redup tanpa-margin">"Klik baris mana pun untuk membuka spesifikasi atau rubrik penilaian."</p>
                    </div>
                    <div class="tab-bar" role="tablist" aria-label="Data acuan sesi">
                        <button
                            type="button"
                            role="tab"
                            id="tab-kandidat"
                            aria-controls="panel-kandidat"
                            aria-selected=move || (tab_info.get() == 0).to_string()
                            class="tab-btn"
                            class:aktif=move || tab_info.get() == 0
                            on:click=move |_| tab_info.set(0)
                        >
                            {format!("Kandidat ({jml_alt})")}
                        </button>
                        <button
                            type="button"
                            role="tab"
                            id="tab-kriteria"
                            aria-controls="panel-kriteria"
                            aria-selected=move || (tab_info.get() == 1).to_string()
                            class="tab-btn"
                            class:aktif=move || tab_info.get() == 1
                            on:click=move |_| tab_info.set(1)
                        >
                            {format!("Kriteria ({jml_krit})")}
                        </button>
                    </div>
                </div>

                {move || if tab_info.get() == 0 {
                    if alt_list.is_empty() {
                        view! {
                            <div id="panel-kandidat" role="tabpanel" aria-labelledby="tab-kandidat">
                                <p class="kosong">"Belum ada kandidat di database."</p>
                            </div>
                        }.into_any()
                    } else {
                        view! {
                            <div id="panel-kandidat" role="tabpanel" aria-labelledby="tab-kandidat" class="akordeon-daftar">
                                {alt_list.iter().map(|a| view! {
                                    <details class="akordeon">
                                        <summary>
                                            <span class="kode mono">{a.kode.clone()}</span>
                                            <span class="akordeon-utama">{a.nama.clone()}</span>
                                            <span class="akordeon-meta">{format!("{} · {}", a.kategori, a.lisensi)}</span>
                                        </summary>
                                        <p class="akordeon-isi">{a.ringkasan.clone()}</p>
                                    </details>
                                }).collect_view()}
                            </div>
                        }.into_any()
                    }
                } else {
                    view! {
                        <div id="panel-kriteria" role="tabpanel" aria-labelledby="tab-kriteria" class="akordeon-daftar">
                            {krit_list.iter().map(|k| {
                                let sifat = match k.jenis {
                                    Jenis::Benefit => "Manfaat · skor tinggi lebih baik",
                                    Jenis::Cost => "Biaya · skor rendah lebih hemat",
                                };
                                view! {
                                    <details class="akordeon">
                                        <summary>
                                            <span class="kode mono">{k.kode.clone()}</span>
                                            <span class="akordeon-utama">{k.nama.clone()}</span>
                                            <span class="akordeon-meta">{sifat}</span>
                                        </summary>
                                        <div class="akordeon-isi">
                                            <p>{k.deskripsi.clone()}</p>
                                            <ol class="rubrik">
                                                {k.skala.iter().map(|s| view! { <li>{s.clone()}</li> }).collect_view()}
                                            </ol>
                                        </div>
                                    </details>
                                }
                            }).collect_view()}
                        </div>
                    }.into_any()
                }}
            </section>
        </Kerangka>
    }
}

// ------------------------------------------------------------------ penilaian

#[component]
fn HalamanPenilaian() -> impl IntoView {
    let data = Resource::new(|| (), |_| ambil_form_penilaian());
    view! {
        <Title text=format!("Penilaian saya · {MEREK}")/>
        <Suspense fallback=|| view! { <Memuat teks="Memuat lembar penilaian…"/> }>
            {move || Suspend::new(async move {
                match data.await {
                    Ok(Some(f)) => {
                        let user = f.user.clone();
                        let mode_db = f.mode_db.clone();
                        let emu = f.emulator_ui.clone();
                        view! {
                            <Kerangka user=user mode_db=mode_db emulator_ui=emu>
                                <FormNilai f=f/>
                            </Kerangka>
                        }.into_any()
                    }
                    Ok(None) => view! { <Redirect path="/login"/> }.into_any(),
                    Err(e) => {
                        view! { <Galat pesan=pesan(&e) ulang=Callback::new(move |_| data.refetch())/> }
                            .into_any()
                    }
                }
            })}
        </Suspense>
    }
}

#[component]
fn FormNilai(f: FormPenilaian) -> impl IntoView {
    let kirim = ServerAction::<KirimPenilaian>::new();
    let kriteria = StoredValue::new(f.kriteria.clone());
    let alternatif = StoredValue::new(f.alternatif.clone());
    let contoh_acuan = StoredValue::new(f.contoh_acuan.clone());
    let terkunci = f.terkunci;
    let ada_tersimpan = f.tersimpan.is_some();
    let jabatan_label = f.user.jabatan.clone();

    let urutan = RwSignal::new(
        f.tersimpan
            .as_ref()
            .map(|p| p.urutan_kriteria.clone())
            .unwrap_or_else(|| f.kriteria.iter().map(|k| k.kode.clone()).collect()),
    );
    let awal: BTreeMap<String, BTreeMap<String, u8>> = f
        .tersimpan
        .as_ref()
        .map(|p| p.nilai.clone())
        .unwrap_or_default();
    let nilai = RwSignal::new(awal);
    let tab_alt = RwSignal::new(0usize);
    let pesan_lokal = RwSignal::new(None::<String>);
    let belum_simpan = RwSignal::new(false);

    let jml_krit = f.kriteria.len();
    let jml_alt = f.alternatif.len();
    let jumlah_sel = jml_krit * jml_alt;

    let terisi_total = move || {
        nilai.with(|m| {
            m.values()
                .map(|r| r.values().filter(|v| (1..=5).contains(*v)).count())
                .sum::<usize>()
        })
    };

    let geser = move |i: usize, naik: bool| {
        belum_simpan.set(true);
        urutan.update(|u| {
            let j = if naik { i - 1 } else { i + 1 };
            u.swap(i, j);
        })
    };

    let isi_acuan_jabatan = move |_| {
        contoh_acuan.with_value(|opt| {
            if let Some(acuan) = opt {
                urutan.set(acuan.urutan_kriteria.clone());
                nilai.set(acuan.nilai.clone());
                pesan_lokal.set(None);
                belum_simpan.set(true);
            }
        });
    };

    let on_submit = move |ev: SubmitEvent| {
        ev.prevent_default();
        let belum = alternatif.with_value(|alts| {
            kriteria.with_value(|ks| {
                alts.iter().enumerate().find_map(|(idx, a)| {
                    let kurang = nilai.with(|m| {
                        ks.iter()
                            .filter(|k| {
                                !m.get(&a.kode)
                                    .and_then(|r| r.get(&k.kode))
                                    .map(|v| (1..=5).contains(v))
                                    .unwrap_or(false)
                            })
                            .count()
                    });
                    (kurang > 0).then(|| (idx, a.nama.clone(), kurang))
                })
            })
        });

        if let Some((idx, nama_kandidat, kurang)) = belum {
            tab_alt.set(idx);
            let sisa = jumlah_sel - terisi_total();
            pesan_lokal.set(Some(format!(
                "Masih ada {sisa} skor kosong. Lengkapi {kurang} kriteria pada kandidat {nama_kandidat}."
            )));
            return;
        }
        pesan_lokal.set(None);
        belum_simpan.set(false);
        kirim.dispatch(KirimPenilaian {
            input: PenilaianInput {
                urutan_kriteria: urutan.get(),
                nilai: nilai.get(),
            },
        });
    };

    let bobot = StoredValue::new(roc(jml_krit));
    let bobot_maks = bobot.with_value(|b| b.first().copied().unwrap_or(1.0).max(0.01));

    let daftar_prioritas = move || {
        let n = urutan.with(|u| u.len());
        urutan
            .get()
            .into_iter()
            .enumerate()
            .map(|(i, kode)| {
                let k = kriteria
                    .with_value(|ks| ks.iter().find(|k| k.kode == kode).cloned())
                    .expect("kriteria tersedia");
                let w = bobot.with_value(|b| b[i]);
                let w_persen = persen_bulat(w);
                let lebar = format!("width: {:.1}%", (w / bobot_maks) * 100.0);
                let nama_naik = format!("Naikkan prioritas {}", k.nama);
                let nama_turun = format!("Turunkan prioritas {}", k.nama);
                let sifat = match k.jenis {
                    Jenis::Benefit => "Manfaat",
                    Jenis::Cost => "Biaya",
                };
                view! {
                    <li class="prioritas-baris">
                        <span class="no mono">{i + 1}</span>
                        <div class="prioritas-utama">
                            <div class="prioritas-judul">
                                <span class="prioritas-nama">{k.nama.clone()}</span>
                                <span class="tag-sifat">{sifat}</span>
                            </div>
                            <div class="bobot-mini" aria-hidden="true">
                                <span class="bobot-isi" style=lebar></span>
                            </div>
                            <details class="detail-mini">
                                <summary>"Penjelasan & skala 1 sampai 5"</summary>
                                <p class="kecil redup">{k.deskripsi.clone()}</p>
                                <ol class="rubrik">
                                    {k.skala.iter().map(|s| view! { <li>{s.clone()}</li> }).collect_view()}
                                </ol>
                            </details>
                        </div>
                        <p class="bobot-angka mono" title=format!("Bobot desimal ROC: {}", desimal(w, 4))>
                            {w_persen}
                        </p>
                        <div class="geser">
                            <button
                                type="button"
                                class="btn-kecil"
                                aria-label=nama_naik
                                disabled=terkunci || i == 0
                                on:click=move |_| geser(i, true)
                            >
                                "Naik"
                            </button>
                            <button
                                type="button"
                                class="btn-kecil"
                                aria-label=nama_turun
                                disabled=terkunci || i + 1 == n
                                on:click=move |_| geser(i, false)
                            >
                                "Turun"
                            </button>
                        </div>
                    </li>
                }
            })
            .collect_view()
    };

    let bobot_rinci = move || {
        urutan
            .get()
            .into_iter()
            .enumerate()
            .map(|(i, kode)| {
                let nama = kriteria.with_value(|ks| {
                    ks.iter()
                        .find(|k| k.kode == kode)
                        .map(|k| k.nama.clone())
                        .unwrap_or(kode.clone())
                });
                let w = bobot.with_value(|b| b[i]);
                view! {
                    <tr>
                        <td class="kode mono">{i + 1}</td>
                        <td>{format!("{kode} · {nama}")}</td>
                        <td class="angka-kanan mono">{desimal(w, 4)}</td>
                    </tr>
                }
            })
            .collect_view()
    };

    let pemilih_kandidat = move || {
        alternatif.with_value(|alts| {
            alts.iter()
                .enumerate()
                .map(|(idx, a)| {
                    let ak = a.kode.clone();
                    let jml_terisi = Memo::new(move |_| {
                        nilai.with(|m| {
                            m.get(&ak)
                                .map(|r| r.values().filter(|v| (1..=5).contains(*v)).count())
                                .unwrap_or(0)
                        })
                    });
                    let lengkap = move || jml_terisi.get() == jml_krit;
                    let nama = a.nama.clone();
                    view! {
                        <button
                            type="button"
                            role="tab"
                            id=format!("tab-alt-{idx}")
                            aria-controls="panel-skor-aktif"
                            aria-selected=move || (tab_alt.get() == idx).to_string()
                            class="kandidat-tab"
                            class:aktif=move || tab_alt.get() == idx
                            on:click=move |_| tab_alt.set(idx)
                        >
                            <span class="lampu" class:nyala=lengkap aria-hidden="true"></span>
                            <span class="kandidat-tab-nama">{nama}</span>
                            <span class="kandidat-tab-hitung mono">{move || format!("{}/{jml_krit}", jml_terisi.get())}</span>
                        </button>
                    }
                })
                .collect_view()
        })
    };

    let kartu_aktif = move || {
        let idx = tab_alt.get();
        let Some(a) = alternatif.with_value(|alts| alts.get(idx).cloned()) else {
            return ().into_any();
        };
        let nama_sebelum = (idx > 0)
            .then(|| alternatif.with_value(|alts| alts.get(idx - 1).map(|x| x.nama.clone())))
            .flatten();
        let nama_lanjut = alternatif.with_value(|alts| alts.get(idx + 1).map(|x| x.nama.clone()));

        let baris_kriteria = kriteria.with_value(|ks| {
            ks.iter()
                .map(|k| {
                    let ak = a.kode.clone();
                    let kk = k.kode.clone();
                    let skala = k.skala.clone();
                    let sifat = match k.jenis {
                        Jenis::Benefit => "Manfaat",
                        Jenis::Cost => "Biaya · 1 termurah, 5 termahal",
                    };
                    let ak_ket = ak.clone();
                    let kk_ket = kk.clone();
                    let ket_pilihan = move || {
                        let skor = nilai.with(|m| m.get(&ak_ket).and_then(|r| r.get(&kk_ket)).copied().unwrap_or(0));
                        if (1..=5).contains(&skor) {
                            let teks = skala.get((skor - 1) as usize).cloned().unwrap_or_default();
                            format!("Skor {skor}: {teks}")
                        } else {
                            "Belum dipilih. Klik angka 1 sampai 5.".to_string()
                        }
                    };
                    let ak_cek = ak.clone();
                    let kk_cek = kk.clone();
                    let sudah_pilih = move || {
                        nilai.with(|m| {
                            m.get(&ak_cek)
                                .and_then(|r| r.get(&kk_cek))
                                .map(|v| (1..=5).contains(v))
                                .unwrap_or(false)
                        })
                    };

                    let tombol_skor = (1u8..=5)
                        .map(|n| {
                            let ak_klik = ak.clone();
                            let kk_klik = kk.clone();
                            let ak_aktif = ak.clone();
                            let kk_aktif = kk.clone();
                            let ket_n = k.skala.get((n - 1) as usize).cloned().unwrap_or_default();
                            let label_aria = format!("Skor {n} untuk {} pada {}: {ket_n}", k.nama, a.nama);
                            let terpilih = Memo::new(move |_| {
                                nilai.with(|m| m.get(&ak_aktif).and_then(|r| r.get(&kk_aktif)).copied() == Some(n))
                            });
                            view! {
                                <button
                                    type="button"
                                    class="skor-btn mono"
                                    class:terpilih=move || terpilih.get()
                                    aria-pressed=move || terpilih.get().to_string()
                                    aria-label=label_aria
                                    title=format!("{n}. {ket_n}")
                                    disabled=terkunci
                                    on:click=move |_| {
                                        pesan_lokal.set(None);
                                        belum_simpan.set(true);
                                        nilai.update(|m| {
                                            m.entry(ak_klik.clone()).or_default().insert(kk_klik.clone(), n);
                                        });
                                    }
                                >
                                    {n}
                                </button>
                            }
                        })
                        .collect_view();

                    view! {
                        <div class="baris-skor" role="group" aria-label=format!("{} untuk {}", k.nama, a.nama)>
                            <div class="baris-skor-info">
                                <p class="baris-skor-judul">
                                    <span class="kode mono">{k.kode.clone()}</span>
                                    <span>{k.nama.clone()}</span>
                                    <span class="tag-sifat">{sifat}</span>
                                </p>
                                <p class="baris-skor-ket" class:redup=move || !sudah_pilih()>{ket_pilihan}</p>
                            </div>
                            <div class="skor-grup">{tombol_skor}</div>
                        </div>
                    }
                })
                .collect_view()
        });

        view! {
            <div id="panel-skor-aktif" role="tabpanel" aria-labelledby=format!("tab-alt-{idx}") class="kartu-kandidat">
                <div class="kandidat-kepala">
                    <p class="kecil redup tanpa-margin">{format!("Kandidat {} dari {jml_alt} · {} · {}", idx + 1, a.kategori, a.lisensi)}</p>
                    <h3 class="kandidat-judul">{a.nama.clone()}</h3>
                    <p class="alt-ringkas">{a.ringkasan.clone()}</p>
                </div>

                <div class="daftar-baris-skor">{baris_kriteria}</div>

                <div class="navigasi-kandidat">
                    {match nama_sebelum {
                        Some(nm) => view! {
                            <button type="button" class="btn sekunder" on:click=move |_| tab_alt.set(idx - 1)>
                                {format!("Sebelumnya: {nm}")}
                            </button>
                        }.into_any(),
                        None => view! { <span></span> }.into_any(),
                    }}
                    {match nama_lanjut {
                        Some(nm) => view! {
                            <button type="button" class="btn sekunder" on:click=move |_| tab_alt.set(idx + 1)>
                                {format!("Berikutnya: {nm}")}
                            </button>
                        }.into_any(),
                        None => view! { <span class="kecil redup">"Kandidat terakhir. Tinjau lalu kirim penilaian di bawah."</span> }.into_any(),
                    }}
                </div>
            </div>
        }
        .into_any()
    };

    let matriks_ringkas = move || {
        let kepala = kriteria.with_value(|ks| {
            ks.iter()
                .map(|k| view! { <th scope="col" class="angka-tengah mono">{k.kode.clone()}</th> })
                .collect_view()
        });
        let baris = alternatif.with_value(|alts| {
            alts.iter()
                .enumerate()
                .map(|(idx, a)| {
                    let sel = kriteria.with_value(|ks| {
                        ks.iter()
                            .map(|k| {
                                let ak = a.kode.clone();
                                let kk = k.kode.clone();
                                let isi = move || {
                                    nilai.with(|m| {
                                        m.get(&ak)
                                            .and_then(|r| r.get(&kk))
                                            .copied()
                                            .filter(|v| (1..=5).contains(v))
                                            .map(|v| v.to_string())
                                            .unwrap_or_else(|| "-".to_string())
                                    })
                                };
                                view! { <td class="angka-tengah mono">{isi}</td> }
                            })
                            .collect_view()
                    });
                    let nm = a.nama.clone();
                    view! {
                        <tr>
                            <th scope="row">
                                <button type="button" class="tautan-baris" on:click=move |_| tab_alt.set(idx)>
                                    {nm}
                                </button>
                            </th>
                            {sel}
                        </tr>
                    }
                })
                .collect_view()
        });
        view! {
            <div class="tabel-wrap">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">"Kandidat"</th>
                            {kepala}
                        </tr>
                    </thead>
                    <tbody>{baris}</tbody>
                </table>
            </div>
        }
    };

    let hasil_kirim = move || match kirim.value().get() {
        Some(Ok(p)) => {
            if belum_simpan.get() {
                return Some(
                    view! {
                        <p class="pesan kecil redup" role="status">
                            "Ada perubahan baru yang belum disimpan. Klik Simpan perubahan penilaian untuk memperbarui skor SAW Anda."
                        </p>
                    }
                    .into_any(),
                );
            }
            let urut = alternatif.with_value(|alts| {
                p.ranking
                    .iter()
                    .enumerate()
                    .map(|(i, kode)| {
                        let s = p.skor.get(kode).copied().unwrap_or(0.0);
                        let lebar = format!("width: {:.1}%", (s * 100.0).clamp(0.0, 100.0));
                        view! {
                            <li class="bar-item" class:juara=i == 0>
                                <div class="bar-atas">
                                    <span class="bar-judul">
                                        <span class="no mono">{i + 1}</span>
                                        <span class="alt">{nama_alt(alts, kode)}</span>
                                    </span>
                                    <span class="poin mono" title=format!("Skor SAW: {}", desimal(s, 4))>
                                        {format!("{} / 100", indeks_100_satu(s))}
                                    </span>
                                </div>
                                <div class="bar-rel" aria-hidden="true">
                                    <span class="bar-isi" style=lebar></span>
                                </div>
                            </li>
                        }
                    })
                    .collect_view()
            });
            Some(
                view! {
                    <div class="panel sukses" role="status">
                        <h2>"Penilaian tersimpan"</h2>
                        <p class="redup">{format!("Tercatat {}. Urutan preferensi SAW versi Anda:", waktu_tampil(&p.dikirim_pada))}</p>
                        <ol class="bar-daftar">{urut}</ol>
                        <div class="aksi">
                            <a class="btn utama" href="/">"Kembali ke beranda"</a>
                        </div>
                    </div>
                }
                .into_any(),
            )
        }
        Some(Err(e)) => {
            Some(view! { <p class="pesan galat-teks" role="alert">{pesan(&e)}</p> }.into_any())
        }
        None => None,
    };

    let punya_acuan = f.contoh_acuan.is_some();

    view! {
        <section class="panggung-spotlight ringkas fokus" aria-labelledby="judul-form">
            <div class="orb-latar" aria-hidden="true"></div>
            <div class="spotlight-isi">
                <p class="kapsul-eyebrow">{format!("Sudut pandang {}", f.user.jabatan)}</p>
                <h1 id="judul-form" class="judul-dua-warna">
                    "Penilaian "
                    <span class="aksen-indigo">"Individual"</span>
                </h1>
                <p class="status">
                    {if terkunci {
                        "Konsensus telah ditetapkan, sehingga lembar penilaian ini dikunci dan hanya dapat ditinjau.".to_string()
                    } else {
                        "Susun urutan prioritas kriteria, lalu pilih skor 1 sampai 5 untuk kelima kandidat.".to_string()
                    }}
                </p>
                {(!terkunci && punya_acuan).then(|| view! {
                    <div class="aksi aksi-tengah">
                        <button type="button" class="btn sekunder" on:click=isi_acuan_jabatan>
                            {format!("Muat nilai acuan {jabatan_label}")}
                        </button>
                    </div>
                })}
            </div>
        </section>

        <form on:submit=on_submit class="form-nilai" novalidate>
            <section class="panel" aria-labelledby="judul-prioritas">
                <div class="kepala-panel">
                    <h2 id="judul-prioritas">"1. Urutan prioritas kriteria"</h2>
                    <span class="hitung mono">"Bobot otomatis ROC"</span>
                </div>
                <p class="bantu">"Kriteria di urutan teratas memperoleh porsi bobot terbesar."</p>
                <ol class="daftar-prioritas">{daftar_prioritas}</ol>
                <details class="rincian-bawah">
                    <summary>"Lihat angka desimal bobot ROC (4 desimal)"</summary>
                    <div class="tabel-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th scope="col">"Urutan"</th>
                                    <th scope="col">"Kriteria"</th>
                                    <th scope="col" class="angka-kanan">"Bobot ROC"</th>
                                </tr>
                            </thead>
                            <tbody>{bobot_rinci}</tbody>
                            <tfoot>
                                <tr class="baris-total">
                                    <td class="kode mono">"Σ"</td>
                                    <td>"Total bobot ROC"</td>
                                    <td class="angka-kanan total mono">"1,0000"</td>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                </details>
            </section>

            <section class="panel" aria-labelledby="judul-isian">
                <div class="kepala-panel">
                    <h2 id="judul-isian">"2. Skor kandidat SIEM"</h2>
                    <p class="hitung mono" aria-live="polite">{move || format!("{} dari {jumlah_sel} skor terisi", terisi_total())}</p>
                </div>
                <div class="bar-rel progres-isian" aria-hidden="true">
                    <span
                        class="bar-isi ok-isi"
                        style=move || format!("width: {:.1}%", (terisi_total() as f64 / jumlah_sel.max(1) as f64) * 100.0)
                    ></span>
                </div>

                <div class="kandidat-tab-bar" role="tablist" aria-label="Pilih kandidat yang dinilai">
                    {pemilih_kandidat}
                </div>

                {kartu_aktif}

                <details class="rincian-bawah">
                    <summary>"Lihat ringkasan matriks 5×5 seluruh skor Anda"</summary>
                    {matriks_ringkas}
                </details>
            </section>

            <div class="kirim">
                {move || pesan_lokal.get().map(|m| view! { <p class="pesan galat-teks" role="alert">{m}</p> })}
                {hasil_kirim}
                <button type="submit" class="btn utama" disabled=move || terkunci || kirim.pending().get()>
                    {move || {
                        if kirim.pending().get() {
                            "Menyimpan penilaian…"
                        } else if ada_tersimpan || matches!(kirim.value().get(), Some(Ok(_))) {
                            "Simpan perubahan penilaian"
                        } else {
                            "Kirim penilaian"
                        }
                    }}
                </button>
            </div>
        </form>
    }
    .into_any()
}

// ------------------------------------------------------------------ hasil

#[component]
fn HalamanHasil() -> impl IntoView {
    let data = Resource::new(|| (), |_| ambil_hasil());
    view! {
        <Title text=format!("Hasil · {MEREK}")/>
        <Suspense fallback=|| view! { <Memuat teks="Memuat hasil konsensus…"/> }>
            {move || Suspend::new(async move {
                match data.await {
                    Ok(Some(h)) => {
                        let user = h.user.clone();
                        let mode_db = h.mode_db.clone();
                        let emu = h.emulator_ui.clone();
                        view! {
                            <Kerangka user=user mode_db=mode_db emulator_ui=emu>
                                <Hasil h=h/>
                            </Kerangka>
                        }.into_any()
                    }
                    Ok(None) => view! { <Redirect path="/login"/> }.into_any(),
                    Err(e) => {
                        view! { <Galat pesan=pesan(&e) ulang=Callback::new(move |_| data.refetch())/> }
                            .into_any()
                    }
                }
            })}
        </Suspense>
    }
}

#[component]
fn DiagramAlurAuditE2e(
    pemenang: String,
    poin_juara: f64,
    nilai_borda_juara: f64,
    ada_seri: bool,
) -> impl IntoView {
    let ket_seri = if ada_seri {
        "Tie-Break CISO Aktif"
    } else {
        "Tanpa Seri (Eksak)"
    };
    let label_juara = format!(
        "{pemenang} ({} · {})",
        desimal(nilai_borda_juara, 4),
        desimal(poin_juara, 2)
    );
    view! {
        <div class="diagram-e2e-wrap" role="img" aria-label="Diagram Alur Audit End-to-End GDSS Pemilihan SIEM">
            <svg viewBox="0 0 1000 220" class="diagram-e2e-svg" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <marker id="panah-e2e" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor"/>
                    </marker>
                </defs>

                // Lajur konektor antar-tahap
                <line x1="184" y1="110" x2="210" y2="110" class="e2e-garis" marker-end="url(#panah-e2e)"/>
                <line x1="384" y1="110" x2="410" y2="110" class="e2e-garis" marker-end="url(#panah-e2e)"/>
                <line x1="584" y1="110" x2="610" y2="110" class="e2e-garis" marker-end="url(#panah-e2e)"/>
                <line x1="784" y1="110" x2="810" y2="110" class="e2e-garis" marker-end="url(#panah-e2e)"/>

                // Tahap 1
                <g transform="translate(14, 24)">
                    <rect width="170" height="172" rx="14" class="e2e-kotak"/>
                    <text x="16" y="30" class="e2e-tahap">"TAHAP 1 · AUTH & INPUT"</text>
                    <text x="16" y="56" class="e2e-judul">"3 Akun Independen"</text>
                    <text x="16" y="82" class="e2e-sub">"• CISO (Level 3)"</text>
                    <text x="16" y="102" class="e2e-sub">"• SOC Analyst (Level 2)"</text>
                    <text x="16" y="122" class="e2e-sub">"• Network Admin (Level 1)"</text>
                    <text x="16" y="152" class="e2e-lencana">"Cookie HttpOnly · Rahasia"</text>
                </g>

                // Tahap 2
                <g transform="translate(214, 24)">
                    <rect width="170" height="172" rx="14" class="e2e-kotak"/>
                    <text x="16" y="30" class="e2e-tahap">"TAHAP 2 · PEMBOBOTAN"</text>
                    <text x="16" y="56" class="e2e-judul">"Rank Order Centroid"</text>
                    <text x="16" y="82" class="e2e-sub">"Urutan 5 kriteria C1..C5"</text>
                    <text x="16" y="102" class="e2e-sub">"w₁=0,4567 .. w₅=0,0400"</text>
                    <text x="16" y="122" class="e2e-sub">"Konsisten tanpa tebak %"</text>
                    <text x="16" y="152" class="e2e-lencana">"Σ Bobot = 1,0000"</text>
                </g>

                // Tahap 3
                <g transform="translate(414, 24)">
                    <rect width="170" height="172" rx="14" class="e2e-kotak"/>
                    <text x="16" y="30" class="e2e-tahap">"TAHAP 3 · PERANGKINGAN"</text>
                    <text x="16" y="56" class="e2e-judul">"Metode SAW"</text>
                    <text x="16" y="82" class="e2e-sub">"C1 Cost: r = min(x) / x"</text>
                    <text x="16" y="102" class="e2e-sub">"C2-C5 Benefit: r = x / max"</text>
                    <text x="16" y="122" class="e2e-sub">"Skor Vᵢ = Σ (wⱼ × rᵢⱼ)"</text>
                    <text x="16" y="152" class="e2e-lencana">"3 Ranking + Skor SAW"</text>
                </g>

                // Tahap 4
                <g transform="translate(614, 24)">
                    <rect width="170" height="172" rx="14" class="e2e-kotak"/>
                    <text x="16" y="30" class="e2e-tahap">"TAHAP 4 · BORDA MODUL 7"</text>
                    <text x="16" y="56" class="e2e-judul">"Weighted-Score Borda"</text>
                    <text x="16" y="82" class="e2e-sub">"Bobot Rank #1=5 .. #5=1"</text>
                    <text x="16" y="102" class="e2e-sub">"Poin = Σ(Skor SAW × Wᵣ)"</text>
                    <text x="16" y="122" class="e2e-sub">{format!("Nilai = Poin/Total · {ket_seri}")}</text>
                    <text x="16" y="152" class="e2e-lencana">"Otorisasi: Level 3 CISO"</text>
                </g>

                // Tahap 5
                <g transform="translate(814, 24)">
                    <rect width="172" height="172" rx="14" class="e2e-kotak juara-kotak"/>
                    <text x="16" y="30" class="e2e-tahap emas-svg">"TAHAP 5 · KONSENSUS"</text>
                    <text x="16" y="56" class="e2e-judul emas-svg">"Keputusan Terkunci"</text>
                    <text x="16" y="84" class="e2e-sub">{label_juara}</text>
                    <text x="16" y="104" class="e2e-sub">"Form penilaian read-only"</text>
                    <text x="16" y="124" class="e2e-sub">"Terbuka bagi semua DM"</text>
                    <text x="16" y="152" class="e2e-lencana emas-svg">"Firestore + Audit E2E"</text>
                </g>
            </svg>
        </div>
    }
}

#[component]
fn Hasil(h: HasilData) -> impl IntoView {
    let Some(k) = h.konsensus.clone() else {
        return view! {
            <section class="panggung-spotlight ringkas fokus" aria-labelledby="judul-hasil-kosong">
                <div class="orb-latar" aria-hidden="true"></div>
                <div class="spotlight-isi">
                    <p class="kapsul-eyebrow">"Menunggu konsensus"</p>
                    <h1 id="judul-hasil-kosong" class="judul-dua-warna">"Hasil belum tersedia"</h1>
                    <p class="status">
                        {format!(
                            "Keputusan kelompok beserta rincian penilaian tiap jabatan akan dibuka setelah seluruh {} penilai selesai dan voting Borda ditetapkan.",
                            h.jumlah_dm
                        )}
                    </p>
                    <div class="aksi aksi-tengah"><a class="btn sekunder" href="/">"Kembali ke beranda"</a></div>
                </div>
            </section>
        }
        .into_any();
    };

    let m = h.alternatif.len();
    let jml_dm_nilai = h.penilaian.len().max(1);
    let bobot_borda_list: Vec<u32> = if k.bobot_borda.len() == m {
        k.bobot_borda.clone()
    } else {
        crate::gdss::bobot_borda(m)
    };
    let poin_juara = k.poin.get(&k.pemenang).copied().unwrap_or(0.0);
    let total_poin = if k.total_poin > 0.0 {
        k.total_poin
    } else {
        k.poin.values().sum()
    };
    let nilai_borda_juara = k.nilai_borda.get(&k.pemenang).copied().unwrap_or_else(|| {
        if total_poin > 1e-12 {
            poin_juara / total_poin
        } else {
            0.0
        }
    });
    let total_nilai_borda: f64 = k.nilai_borda.values().sum();
    let nb_maks = k
        .nilai_borda
        .values()
        .copied()
        .fold(0.0_f64, f64::max)
        .max(0.01);

    let dukung_satu = h
        .penilaian
        .iter()
        .filter(|p| p.ranking.first().map(|x| x == &k.pemenang).unwrap_or(false))
        .count();

    // Deteksi apakah ada Poin Borda identik (seri dalam toleransi 1e-6)
    let mut urut_poin: Vec<f64> = k.poin.values().copied().collect();
    urut_poin.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let ada_seri = urut_poin.windows(2).any(|w| (w[1] - w[0]).abs() <= 1e-6);

    // Tabel 1 (Modul 7): Bobot Borda (Ranking 1 -> m, ..., Ranking m -> 1)
    let baris_bobot_borda = bobot_borda_list
        .iter()
        .enumerate()
        .map(|(r_idx, &w)| {
            view! {
                <tr>
                    <td class="kode mono">{format!("Ranking {}", r_idx + 1)}</td>
                    <td class="angka-kanan total mono">{w}</td>
                </tr>
            }
        })
        .collect_view();

    // Kepala kolom Ranking 1..m untuk Tabel 2 (Perhitungan Akhir GDSS Modul 7)
    let kepala_rank_borda = bobot_borda_list
        .iter()
        .enumerate()
        .map(|(r_idx, &w)| {
            view! {
                <th scope="col" class="angka-kanan mono" title=format!("Akumulasi Skor SAW (0..100) di Ranking {}, dikali Bobot Borda {}", r_idx + 1, w)>
                    {format!("Rank {} (×{w})", r_idx + 1)}
                </th>
            }
        })
        .collect_view();

    // Baris Tabel 2 (Perhitungan Akhir GDSS — Metode Borda Modul 7)
    let baris_borda_modul7 = k
        .ranking
        .iter()
        .enumerate()
        .map(|(i, kode)| {
            let poin = k.poin.get(kode).copied().unwrap_or(0.0);
            let nb = k.nilai_borda.get(kode).copied().unwrap_or(0.0);
            let is_seri = k
                .poin
                .values()
                .filter(|&&p| (p - poin).abs() <= 1e-6)
                .count()
                > 1;
            let lebar = format!("width: {:.1}%", ((nb / nb_maks) * 100.0).clamp(0.0, 100.0));
            let baris_r = k
                .matriks_ranking
                .get(kode)
                .cloned()
                .unwrap_or_else(|| vec![0.0; m]);

            let sel_ranking = (0..m)
                .map(|r_idx| {
                    let s_r = baris_r.get(r_idx).copied().unwrap_or(0.0);
                    let kontributor: Vec<String> = h
                        .penilaian
                        .iter()
                        .filter_map(|p| {
                            let pos = p.ranking.iter().position(|x| x == kode)?;
                            if pos == r_idx {
                                let v100 = p.skor.get(kode).copied().unwrap_or(0.0) * 100.0;
                                Some(format!("{}: {}", p.jabatan, desimal(v100, 2)))
                            } else {
                                None
                            }
                        })
                        .collect();
                    let ket_tip = if kontributor.is_empty() {
                        format!("Tidak ada DM di Ranking {}", r_idx + 1)
                    } else {
                        format!(
                            "Ranking {} ({}) -> {} × Bobot {}",
                            r_idx + 1,
                            kontributor.join(" + "),
                            desimal(s_r, 2),
                            bobot_borda_list.get(r_idx).copied().unwrap_or(1)
                        )
                    };
                    let tampilan = if s_r > 1e-9 {
                        desimal(s_r, 2)
                    } else {
                        "0".to_string()
                    };
                    view! {
                        <td
                            class="angka-kanan mono"
                            class:redup=s_r <= 1e-9
                            title=ket_tip
                        >
                            {tampilan}
                        </td>
                    }
                })
                .collect_view();

            view! {
                <tr class:juara=i == 0>
                    <td class="kode mono">{i + 1}</td>
                    <th scope="row">
                        <div class="sel-bar">
                            <div class="baris-kandidat-rekap">
                                <span>{h.nama_alternatif(kode)}</span>
                                {is_seri.then(|| view! {
                                    <span class="lencana-seri mono">"Tie-break CISO"</span>
                                })}
                            </div>
                            <div class="bar-rel kecil-bar" aria-hidden="true">
                                <span class="bar-isi" style=lebar></span>
                            </div>
                        </div>
                    </th>
                    {sel_ranking}
                    <td class="total angka-kanan mono">{desimal(poin, 2)}</td>
                    <td class="total angka-kanan mono">{desimal(nb, 4)}</td>
                </tr>
            }
        })
        .collect_view();

    // Tabel ringkas kontribusi tiap DM (jabatan -> peringkat & skor SAW 0..100 yang masuk ke matriks)
    let kepala_dm = h
        .penilaian
        .iter()
        .map(|p| view! { <th scope="col" class="angka-tengah">{p.jabatan.clone()}</th> })
        .collect_view();

    let baris_kontribusi_dm = k
        .ranking
        .iter()
        .enumerate()
        .map(|(i, kode)| {
            let poin = k.poin.get(kode).copied().unwrap_or(0.0);
            let nb = k.nilai_borda.get(kode).copied().unwrap_or(0.0);
            let sel_dm = h
                .penilaian
                .iter()
                .map(|p| {
                    let pos = p
                        .ranking
                        .iter()
                        .position(|x| x == kode)
                        .map(|x| x + 1)
                        .unwrap_or(0);
                    let w_r = m.saturating_sub(pos) + 1;
                    let v100 = p.skor.get(kode).copied().unwrap_or(0.0) * 100.0;
                    view! {
                        <td
                            class="angka-tengah"
                            title=format!(
                                "Peringkat #{pos} (Bobot Borda ×{w_r}), Skor SAW = {} -> kontribusi Poin = {}",
                                desimal(v100, 2),
                                desimal(v100 * w_r as f64, 2)
                            )
                        >
                            <span class="chip-peringkat mono" class:chip-satu=pos == 1>
                                {format!("#{pos} · {}", desimal(v100, 2))}
                            </span>
                        </td>
                    }
                })
                .collect_view();
            view! {
                <tr class:juara=i == 0>
                    <td class="kode mono">{i + 1}</td>
                    <th scope="row">{h.nama_alternatif(kode)}</th>
                    {sel_dm}
                    <td class="total angka-kanan mono">{desimal(poin, 2)}</td>
                    <td class="total angka-kanan mono">{desimal(nb, 4)}</td>
                </tr>
            }
        })
        .collect_view();

    let kartu_individu = h
        .penilaian
        .iter()
        .map(|p| {
            let juara_dm = p
                .ranking
                .first()
                .map(|kode| h.nama_alternatif(kode))
                .unwrap_or_default();
            let fokus_utama = p
                .urutan_kriteria
                .first()
                .map(|kode| {
                    let nm = h
                        .kriteria
                        .iter()
                        .find(|x| &x.kode == kode)
                        .map(|x| x.nama.clone())
                        .unwrap_or_else(|| kode.clone());
                    let w = p.bobot.get(kode).copied().unwrap_or(0.0);
                    format!("{nm} ({})", persen_bulat(w))
                })
                .unwrap_or_default();

            let daftar_skor = p
                .ranking
                .iter()
                .enumerate()
                .map(|(idx, kode)| {
                    let s = p.skor.get(kode).copied().unwrap_or(0.0);
                    let lebar = format!("width: {:.1}%", (s * 100.0).clamp(0.0, 100.0));
                    view! {
                        <li class="bar-item padat" class:juara=idx == 0>
                            <div class="bar-atas">
                                <span class="bar-judul">
                                    <span class="no mono">{idx + 1}</span>
                                    <span class="alt">{h.nama_alternatif(kode)}</span>
                                </span>
                                <span class="poin mono" title=format!("Skor SAW 4 desimal: {}", desimal(s, 4))>
                                    {indeks_100_satu(s)}
                                </span>
                            </div>
                            <div class="bar-rel tipis" aria-hidden="true">
                                <span class="bar-isi" style=lebar></span>
                            </div>
                        </li>
                    }
                })
                .collect_view();

            view! {
                <article class="kartu-kaca individu">
                    <div class="individu-kepala">
                        <h3>{p.jabatan.clone()}</h3>
                        <p class="redup kecil tanpa-margin">{p.nama.clone()}</p>
                    </div>
                    <dl class="ringkasan-dm">
                        <div>
                            <dt>"Pilihan #1"</dt>
                            <dd>{juara_dm}</dd>
                        </div>
                        <div>
                            <dt>"Prioritas utama"</dt>
                            <dd>{fokus_utama}</dd>
                        </div>
                    </dl>
                    <h4>"Indeks preferensi SAW (0,0 sampai 100,0)"</h4>
                    <ol class="bar-daftar">{daftar_skor}</ol>
                </article>
            }
        })
        .collect_view();

    let tabel_teknis_dm = h
        .penilaian
        .iter()
        .map(|p| {
            let rincian = rincian_saw(&h.kriteria, &p.nilai, &p.bobot);
            let total_bobot: f64 = p.bobot.values().sum();

            let baris_roc = p
                .urutan_kriteria
                .iter()
                .enumerate()
                .map(|(i, kode)| {
                    let kr_opt = h.kriteria.iter().find(|x| &x.kode == kode);
                    let nama = kr_opt
                        .map(|x| x.nama.clone())
                        .unwrap_or_else(|| kode.clone());
                    let sifat = match kr_opt.map(|x| x.jenis) {
                        Some(Jenis::Cost) => "Cost",
                        _ => "Benefit",
                    };
                    let w = p.bobot.get(kode).copied().unwrap_or(0.0);
                    view! {
                        <tr>
                            <td class="kode mono">{i + 1}</td>
                            <td>{format!("{kode} · {nama}")}</td>
                            <td class="kode mono">{sifat}</td>
                            <td class="angka-kanan mono">{desimal(w, 4)}</td>
                        </tr>
                    }
                })
                .collect_view();

            let kepala_k1 = h
                .kriteria
                .iter()
                .map(|kr| view! { <th scope="col" class="angka-tengah mono">{kr.kode.clone()}</th> })
                .collect_view();

            let kepala_k2 = h
                .kriteria
                .iter()
                .map(|kr| view! { <th scope="col" class="angka-tengah mono">{kr.kode.clone()}</th> })
                .collect_view();

            let kepala_k3 = h
                .kriteria
                .iter()
                .map(|kr| view! { <th scope="col" class="angka-tengah mono">{kr.kode.clone()}</th> })
                .collect_view();

            let sel_acuan = h
                .kriteria
                .iter()
                .map(|kr| {
                    let ac = rincian.acuan.get(&kr.kode).copied().unwrap_or(1);
                    let lbl = match kr.jenis {
                        Jenis::Cost => format!("min={ac}"),
                        Jenis::Benefit => format!("max={ac}"),
                    };
                    view! { <td class="angka-tengah kode mono">{lbl}</td> }
                })
                .collect_view();

            let baris_mentah = p
                .ranking
                .iter()
                .enumerate()
                .map(|(i, kode)| {
                    let sel_mentah = h
                        .kriteria
                        .iter()
                        .map(|kr| {
                            let v = p
                                .nilai
                                .get(kode)
                                .and_then(|r| r.get(&kr.kode))
                                .copied()
                                .unwrap_or(0);
                            view! { <td class="angka-tengah mono">{v}</td> }
                        })
                        .collect_view();
                    view! {
                        <tr>
                            <td class="kode mono">{i + 1}</td>
                            <th scope="row">{h.nama_alternatif(kode)}</th>
                            {sel_mentah}
                        </tr>
                    }
                })
                .collect_view();

            let baris_norm = p
                .ranking
                .iter()
                .enumerate()
                .map(|(i, kode)| {
                    let sel_r = h
                        .kriteria
                        .iter()
                        .map(|kr| {
                            let r = rincian
                                .normalisasi
                                .get(kode)
                                .and_then(|row| row.get(&kr.kode))
                                .copied()
                                .unwrap_or(0.0);
                            view! { <td class="angka-tengah mono">{desimal(r, 4)}</td> }
                        })
                        .collect_view();
                    view! {
                        <tr>
                            <td class="kode mono">{i + 1}</td>
                            <th scope="row">{h.nama_alternatif(kode)}</th>
                            {sel_r}
                        </tr>
                    }
                })
                .collect_view();

            let baris_terbobot = p
                .ranking
                .iter()
                .enumerate()
                .map(|(i, kode)| {
                    let sel_y = h
                        .kriteria
                        .iter()
                        .map(|kr| {
                            let y = rincian
                                .terbobot
                                .get(kode)
                                .and_then(|row| row.get(&kr.kode))
                                .copied()
                                .unwrap_or(0.0);
                            view! { <td class="angka-tengah mono">{desimal(y, 4)}</td> }
                        })
                        .collect_view();
                    let s = p.skor.get(kode).copied().unwrap_or(0.0);
                    let bobot_b = m.saturating_sub(i);
                    view! {
                        <tr class:juara=i == 0>
                            <td class="kode mono">{i + 1}</td>
                            <th scope="row">{h.nama_alternatif(kode)}</th>
                            {sel_y}
                            <td class="angka-kanan total mono">{format!("{} ({})", desimal(s, 4), indeks_100_dua(s))}</td>
                            <td class="angka-kanan kode mono">{format!("×{bobot_b}")}</td>
                        </tr>
                    }
                })
                .collect_view();

            view! {
                <div class="blok-teknis">
                    <h3>{format!("{} ({}) · Level {}", p.jabatan, p.nama, p.level)}</h3>
                    <p class="kecil redup mono">{format!("Tercatat {}", waktu_tampil(&p.dikirim_pada))}</p>
                    <div class="grid-dua">
                        <div>
                            <h4>"A. Bobot Kriteria ROC (wⱼ, 4 desimal)"</h4>
                            <div class="tabel-wrap">
                                <table>
                                    <thead>
                                        <tr>
                                            <th scope="col">"#"</th>
                                            <th scope="col">"Kriteria"</th>
                                            <th scope="col">"Sifat"</th>
                                            <th scope="col" class="angka-kanan">"Bobot"</th>
                                        </tr>
                                    </thead>
                                    <tbody>{baris_roc}</tbody>
                                    <tfoot>
                                        <tr class="baris-total">
                                            <td class="kode mono">"Σ"</td>
                                            <td colspan="2">"Total bobot ROC"</td>
                                            <td class="angka-kanan total mono">{desimal(total_bobot, 4)}</td>
                                        </tr>
                                    </tfoot>
                                </table>
                            </div>
                        </div>
                        <div>
                            <h4>"B. Matriks Nilai Mentah (xᵢⱼ, 1–5) & Acuan Kolom"</h4>
                            <div class="tabel-wrap">
                                <table>
                                    <thead>
                                        <tr>
                                            <th scope="col">"#"</th>
                                            <th scope="col">"Kandidat"</th>
                                            {kepala_k1}
                                        </tr>
                                    </thead>
                                    <tbody>{baris_mentah}</tbody>
                                    <tfoot>
                                        <tr class="baris-total">
                                            <td class="kode mono">"*"</td>
                                            <td>"Acuan normalisasi"</td>
                                            {sel_acuan}
                                        </tr>
                                    </tfoot>
                                </table>
                            </div>
                        </div>
                    </div>

                    <div class="tumpuk-audit">
                        <div>
                            <h4>"C. Matriks Ternormalisasi SAW (rᵢⱼ, 4 desimal)"</h4>
                            <div class="tabel-wrap">
                                <table>
                                    <thead>
                                        <tr>
                                            <th scope="col">"#"</th>
                                            <th scope="col">"Kandidat"</th>
                                            {kepala_k2}
                                        </tr>
                                    </thead>
                                    <tbody>{baris_norm}</tbody>
                                </table>
                            </div>
                        </div>
                        <div>
                            <h4>"D. Matriks Terbobot (wⱼ×rᵢⱼ), Skor SAW (Vᵢ) & Bobot Borda (Modul 7)"</h4>
                            <div class="tabel-wrap">
                                <table>
                                    <thead>
                                        <tr>
                                            <th scope="col">"#"</th>
                                            <th scope="col">"Kandidat"</th>
                                            {kepala_k3}
                                            <th scope="col" class="angka-kanan">"SAW (Vᵢ / 100)"</th>
                                            <th scope="col" class="angka-kanan">"Bobot Borda"</th>
                                        </tr>
                                    </thead>
                                    <tbody>{baris_terbobot}</tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            }
        })
        .collect_view();

    let nama_pemenang = h.nama_alternatif(&k.pemenang);

    view! {
        <div class="hero-gabungan">
            <section class="panggung-spotlight fokus" aria-labelledby="judul-pemenang">
                <div class="orb-latar" aria-hidden="true"></div>
                <div class="spotlight-isi">
                    <p class="kapsul-eyebrow">"Keputusan konsensus kelompok"</p>
                    <h1 id="judul-pemenang" class="judul-dua-warna">
                        <span class="aksen-emas">{nama_pemenang.clone()}</span>
                    </h1>
                    <p class="status">
                        {format!(
                            "Ditetapkan melalui {} oleh {} ({}) pada {}.",
                            k.metode,
                            k.diproses_oleh,
                            k.jabatan_pemroses,
                            waktu_tampil(&k.diproses_pada)
                        )}
                    </p>
                    <p class="catatan-konsol">{k.catatan.clone()}</p>
                </div>
            </section>

            <aside class="kolom-metrik-kaca" aria-label="Metrik hasil konsensus">
                <div class="kartu-metrik-kaca aksen">
                    <p class="metrik-angka emas">{desimal(nilai_borda_juara, 4)}</p>
                    <p class="metrik-ket">{format!("Nilai Borda pemenang (Poin {} / {})", desimal(poin_juara, 2), desimal(total_poin, 2))}</p>
                </div>
                <div class="kartu-metrik-kaca">
                    <p class="metrik-angka">{format!("{dukung_satu}/{jml_dm_nilai}")}</p>
                    <p class="metrik-ket">"penilai menempatkan di peringkat #1"</p>
                </div>
                <div class="kartu-metrik-kaca">
                    <p class="metrik-angka">{m}</p>
                    <p class="metrik-ket">"kandidat dievaluasi secara menyeluruh"</p>
                </div>
            </aside>
        </div>

        <section class="panel" aria-labelledby="judul-borda-modul7">
            <div class="kepala-panel">
                <h2 id="judul-borda-modul7">"Perhitungan Akhir GDSS (Metode Borda · Modul 7)"</h2>
                <span class="hitung mono">
                    {format!("Bobot #1 = {} .. #{} = 1 · Poin = Σ(SAW × Wᵣ)", m, m)}
                </span>
            </div>
            <p class="bantu">
                "Sesuai Modul 7 GDSS, setiap sel Ranking berisi akumulasi Skor Preferensi SAW (skala 0–100) dari seluruh Decision Maker yang menempatkan alternatif tersebut pada posisi ranking terkait. Poin Borda adalah jumlah perkalian tiap kolom Ranking dengan Bobot Borda, lalu Nilai Borda = Poin Borda / Total Poin Borda."
            </p>

            <div class="grid-borda-modul7">
                <div class="kotak-bobot-borda">
                    <h3 class="sub-tabel-judul">"Tabel 1. Bobot Borda"</h3>
                    <div class="tabel-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th scope="col">"Ranking"</th>
                                    <th scope="col" class="angka-kanan">"Bobot (Wᵣ)"</th>
                                </tr>
                            </thead>
                            <tbody>{baris_bobot_borda}</tbody>
                        </table>
                    </div>
                </div>

                <div class="kotak-matriks-borda">
                    <h3 class="sub-tabel-judul">"Tabel 2. Perhitungan Akhir Group Decision Support System (GDSS)"</h3>
                    <div class="tabel-wrap">
                        <table class="tabel-borda-padat">
                            <thead>
                                <tr>
                                    <th scope="col">"#"</th>
                                    <th scope="col">"Alternatif"</th>
                                    {kepala_rank_borda}
                                    <th scope="col" class="angka-kanan">"Poin Borda"</th>
                                    <th scope="col" class="angka-kanan">"Nilai Borda"</th>
                                </tr>
                            </thead>
                            <tbody>{baris_borda_modul7}</tbody>
                            <tfoot>
                                <tr class="baris-total">
                                    <td class="kode mono">"Σ"</td>
                                    <th scope="row" colspan=m + 1>"Total"</th>
                                    <td class="total angka-kanan mono">{desimal(total_poin, 2)}</td>
                                    <td class="total angka-kanan mono">{desimal(total_nilai_borda, 4)}</td>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                </div>
            </div>

            <details class="rincian-bawah" open>
                <summary>"Rincian kontribusi Peringkat & Skor SAW (0–100) dari tiap Decision Maker"</summary>
                <div class="tabel-wrap">
                    <table>
                        <thead>
                            <tr>
                                <th scope="col">"#"</th>
                                <th scope="col">"Alternatif"</th>
                                {kepala_dm}
                                <th scope="col" class="angka-kanan">"Poin Borda"</th>
                                <th scope="col" class="angka-kanan">"Nilai Borda"</th>
                            </tr>
                        </thead>
                        <tbody>{baris_kontribusi_dm}</tbody>
                    </table>
                </div>
            </details>
        </section>

        <section aria-labelledby="judul-sudut-pandang">
            <div class="judul-bagian">
                <h2 id="judul-sudut-pandang">"Perbandingan sudut pandang penilai"</h2>
                <p class="kecil redup tanpa-margin">"Ringkasan pilihan utama dan indeks SAW (skala 0,0 sampai 100,0) dari tiap jabatan."</p>
            </div>
            <div class="grid-individu">{kartu_individu}</div>
        </section>

        <details class="panel rincian-teknis" open>
            <summary>"Alur Arsitektur & Audit End-to-End (Visual Swimlane E2E)"</summary>
            <div class="rincian-teknis-isi">
                <DiagramAlurAuditE2e
                    pemenang=nama_pemenang
                    poin_juara=poin_juara
                    nilai_borda_juara=nilai_borda_juara
                    ada_seri=ada_seri
                />
            </div>
        </details>

        <details class="panel rincian-teknis">
            <summary>"Buka rincian perhitungan matematis lengkap (Bobot ROC, matriks mentah X, normalisasi R, matriks terbobot W×R, dan skor SAW 4 desimal)"</summary>
            <div class="rincian-teknis-isi">
                {tabel_teknis_dm}
            </div>
        </details>
    }
    .into_any()
}
