use lagrantic_ui::{serve, Config};

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let addr = std::env::var("LAGRANTIC_UI_ADDR").unwrap_or_else(|_| "127.0.0.1:4178".into());
    let listener = tokio::net::TcpListener::bind(&addr).await?;
    println!("Lagrantic UI → http://{addr}");
    serve(Config::from_env(), listener).await
}
