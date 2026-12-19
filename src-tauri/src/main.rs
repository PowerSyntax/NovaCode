#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri_plugin_opener::OpenerExt;

#[tauri::command]
fn nova_version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

#[tauri::command]
fn nova_open_releases(app: tauri::AppHandle) -> Result<(), String> {
    app.opener()
        .open_url("https://github.com/PowerSyntax/NovaCode/releases/latest", None::<&str>)
        .map_err(|error| error.to_string())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![nova_version, nova_open_releases])
        .run(tauri::generate_context!())
        .expect("Error al iniciar NovaCode");
}
