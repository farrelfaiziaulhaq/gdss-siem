#![recursion_limit = "512"]

#[cfg(feature = "ssr")]
#[tokio::main]
async fn main() {
    use axum::Router;
    use gdss_siem::app::*;
    use gdss_siem::firebase::{cetak_audit_matematis_cli, init_with_config, InitConfig};
    use gdss_siem::model::SkenarioDemo;
    use leptos::logging::log;
    use leptos::prelude::*;
    use leptos_axum::{generate_route_list, LeptosRoutes};

    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|a| a == "--eval" || a == "--audit") {
        cetak_audit_matematis_cli();
        return;
    }

    let mut skenario_awal = None;
    let mut paksa_offline = false;
    for arg in &args {
        match arg.as_str() {
            "--reset" => skenario_awal = Some(SkenarioDemo::Kosong),
            "--contoh" => skenario_awal = Some(SkenarioDemo::SiapVoting),
            "--konsensus" => skenario_awal = Some(SkenarioDemo::KonsensusSelesai),
            "--offline" | "--no-emulator" => paksa_offline = true,
            _ => {}
        }
    }

    // Klien Firebase (Auth + Firestore + Mirror Lokal Terpadu) disiapkan otomatis saat server mulai.
    init_with_config(InitConfig {
        skenario_awal,
        paksa_offline,
    })
    .await;

    let conf = get_configuration(None).unwrap();
    let addr = conf.leptos_options.site_addr;
    let leptos_options = conf.leptos_options;
    let routes = generate_route_list(App);

    let app = Router::new()
        .leptos_routes(&leptos_options, routes, {
            let leptos_options = leptos_options.clone();
            move || shell(leptos_options.clone())
        })
        .fallback(leptos_axum::file_and_error_handler(shell))
        .with_state(leptos_options);

    log!("GDSS SIEM berjalan di http://{}", &addr);
    let listener = tokio::net::TcpListener::bind(&addr).await.unwrap();
    axum::serve(listener, app.into_make_service())
        .await
        .unwrap();
}

#[cfg(not(feature = "ssr"))]
pub fn main() {}
