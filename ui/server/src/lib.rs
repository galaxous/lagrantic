//! Lagrantic UI server: serves the embedded web UI and proxies a safe subset of the
//! gateway API (`/api/*` -> gateway), injecting the API key so it never reaches the browser.

use axum::{
    body::Body,
    extract::{Path, State},
    http::{header, HeaderMap, Method, StatusCode, Uri},
    response::{IntoResponse, Response},
    routing::{any, get, post},
    Router,
};
use rust_embed::RustEmbed;

#[derive(RustEmbed)]
#[folder = "web/"]
struct Assets;

#[derive(Clone)]
pub struct Config {
    pub gateway_url: String,
    pub api_key: Option<String>,
    pub ui_password: Option<String>,
}

impl Config {
    /// Same sources as the `lagrant` client: env, `<magent home>/.env`, then macOS Keychain.
    pub fn from_env() -> Self {
        let dotenv = read_dotenv();
        let pick = |names: &[&str]| -> Option<String> {
            names.iter().find_map(|n| {
                std::env::var(n).ok().or_else(|| dotenv.get(*n).cloned()).filter(|v| !v.trim().is_empty())
            })
        };
        let url = pick(&["LAGRANTIC_GATEWAY_URL", "MAGENT_URL"])
            .or_else(config_yaml_url)
            .unwrap_or_else(|| "http://127.0.0.1:8000".into());
        let key = pick(&["LAGRANTIC_API_KEY", "MAGENT_API_KEY"]).or_else(keychain_key);
        let ui_password = pick(&["LAGRANTIC_UI_PASSWORD", "LAGRANTIC_UI_TOKEN"]);
        Self { gateway_url: url.trim().trim_end_matches('/').to_string(), api_key: key, ui_password }
    }
}

fn read_dotenv() -> std::collections::HashMap<String, String> {
    let home = std::env::var("MAGENT_HOME").map(std::path::PathBuf::from).unwrap_or_else(|_| {
        std::path::PathBuf::from(std::env::var("HOME").unwrap_or_default()).join(".config/middle-agentic")
    });
    let text = std::fs::read_to_string(home.join(".env")).unwrap_or_default();
    text.lines()
        .filter_map(|l| l.trim().strip_prefix("export ").or(Some(l.trim())).and_then(|l| l.split_once('=')))
        .map(|(k, v)| (k.trim().to_string(), v.trim().trim_matches('"').trim_matches('\'').to_string()))
        .collect()
}

fn config_yaml_url() -> Option<String> {
    let home = std::env::var("MAGENT_HOME").map(std::path::PathBuf::from).unwrap_or_else(|_| {
        std::path::PathBuf::from(std::env::var("HOME").unwrap_or_default()).join(".config/middle-agentic")
    });
    let text = std::fs::read_to_string(home.join("config.yaml")).ok()?;
    text.lines()
        .find_map(|l| l.trim().strip_prefix("url:"))
        .map(|v| v.trim().trim_matches('"').trim_matches('\'').to_string())
        .filter(|v| !v.is_empty())
}

fn keychain_key() -> Option<String> {
    let user = std::env::var("USER").ok()?;
    let out = std::process::Command::new("security")
        .args(["find-generic-password", "-a", &user, "-s", "gateway-api-key", "-w"])
        .output()
        .ok()?;
    let v = String::from_utf8(out.stdout).ok()?.trim().to_string();
    (out.status.success() && !v.is_empty()).then_some(v)
}

#[derive(Clone)]
struct AppState {
    cfg: Config,
    http: reqwest::Client,
}

pub fn router(cfg: Config) -> Router {
    let state = AppState { cfg, http: reqwest::Client::new() };
    Router::new()
        .route("/auth/me", get(auth_me))
        .route("/auth/login", post(auth_login))
        .route("/auth/logout", post(auth_logout))
        .route("/api/{*path}", any(proxy))
        .fallback(static_files)
        .with_state(state)
}

fn is_authed(cfg: &Config, headers: &HeaderMap) -> bool {
    let Some(expected) = &cfg.ui_password else {
        return true;
    };
    if let Some(cookie) = headers.get(header::COOKIE).and_then(|v| v.to_str().ok()) {
        for part in cookie.split(';') {
            if let Some(val) = part.trim().strip_prefix("lagrantic_session=") {
                if val == expected {
                    return true;
                }
            }
        }
    }
    if let Some(auth) = headers.get(header::AUTHORIZATION).and_then(|v| v.to_str().ok()) {
        if let Some(tok) = auth.strip_prefix("Bearer ") {
            if tok == expected {
                return true;
            }
        }
    }
    false
}

async fn auth_me(State(st): State<AppState>, headers: HeaderMap) -> Response {
    let body = format!(
        r#"{{"auth_required":{},"authenticated":{}}}"#,
        st.cfg.ui_password.is_some(),
        is_authed(&st.cfg, &headers)
    );
    ([(header::CONTENT_TYPE, "application/json")], body).into_response()
}

async fn auth_login(State(st): State<AppState>, body: String) -> Response {
    let Some(expected) = &st.cfg.ui_password else {
        return (StatusCode::OK, r#"{"ok":true}"#).into_response();
    };
    let pass = body
        .split("\"password\"")
        .nth(1)
        .and_then(|s| s.split(':').nth(1))
        .and_then(|s| s.split('"').nth(1))
        .unwrap_or("");
    if pass != expected {
        return (StatusCode::UNAUTHORIZED, r#"{"detail":"invalid password"}"#).into_response();
    }
    let cookie = format!("lagrantic_session={expected}; HttpOnly; SameSite=Lax; Path=/");
    (
        StatusCode::OK,
        [(header::SET_COOKIE, cookie), (header::CONTENT_TYPE, "application/json".into())],
        r#"{"ok":true}"#,
    )
        .into_response()
}

async fn auth_logout() -> Response {
    (
        StatusCode::OK,
        [
            (header::SET_COOKIE, "lagrantic_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0".to_string()),
            (header::CONTENT_TYPE, "application/json".to_string()),
        ],
        r#"{"ok":true}"#,
    )
        .into_response()
}

pub async fn serve(cfg: Config, listener: tokio::net::TcpListener) -> std::io::Result<()> {
    axum::serve(listener, router(cfg)).await
}

fn allowed(path: &str, method: &Method) -> bool {
    path == "health"
        || path.starts_with("admin/")
        || (path == "v1/chat/completions" && method == Method::POST)
        || (path.starts_with("v1/memory/")
            && (method == Method::GET || path.ends_with("/context") || path.ends_with("/forget") || path.ends_with("/events")))
}

async fn proxy(
    State(st): State<AppState>,
    Path(path): Path<String>,
    method: Method,
    uri: Uri,
    headers: HeaderMap,
    body: Body,
) -> Response {
    if !is_authed(&st.cfg, &headers) {
        return (StatusCode::UNAUTHORIZED, r#"{"detail":"authentication required"}"#).into_response();
    }
    if !allowed(&path, &method) {
        return (StatusCode::FORBIDDEN, "path not exposed by UI").into_response();
    }
    let mut url = format!("{}/{}", st.cfg.gateway_url, path);
    if let Some(q) = uri.query() {
        url.push('?');
        url.push_str(q);
    }
    let bytes = match axum::body::to_bytes(body, 2 * 1024 * 1024).await {
        Ok(b) => b,
        Err(_) => return (StatusCode::PAYLOAD_TOO_LARGE, "body too large").into_response(),
    };
    let mut req = st.http.request(method, url).body(bytes);
    for h in [header::CONTENT_TYPE, header::HeaderName::from_static("x-session-id"), header::HeaderName::from_static("x-memory")] {
        if let Some(v) = headers.get(&h) {
            req = req.header(h, v);
        }
    }
    if let Some(key) = &st.cfg.api_key {
        req = req.bearer_auth(key);
    }
    match req.send().await {
        Ok(resp) => {
            let status = StatusCode::from_u16(resp.status().as_u16()).unwrap_or(StatusCode::BAD_GATEWAY);
            let resp_headers = resp.headers().clone();
            let mut out = Response::new(Body::from_stream(resp.bytes_stream()));
            *out.status_mut() = status;
            for h in [
                header::CONTENT_TYPE,
                header::CACHE_CONTROL,
                header::HeaderName::from_static("x-gateway-tier-name"),
                header::HeaderName::from_static("x-gateway-model"),
            ] {
                if let Some(v) = resp_headers.get(&h) {
                    out.headers_mut().insert(h, v.clone());
                }
            }
            out
        }
        Err(e) => (StatusCode::BAD_GATEWAY, format!("gateway unreachable: {e}")).into_response(),
    }
}

async fn static_files(uri: Uri) -> Response {
    let p = uri.path().trim_start_matches('/');
    let p = if p.is_empty() { "index.html" } else { p };
    if let Some(file) = Assets::get(p) {
        let mime = mime_guess::from_path(p).first_or_text_plain();
        return ([(header::CONTENT_TYPE, mime.as_ref().to_string())], file.data.into_owned()).into_response();
    }
    match Assets::get("index.html") {
        Some(file) => ([(header::CONTENT_TYPE, "text/html; charset=utf-8".to_string())], file.data.into_owned()).into_response(),
        None => StatusCode::NOT_FOUND.into_response(),
    }
}
