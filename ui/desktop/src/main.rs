use lagrantic_ui::{serve, Config};
use tao::{
    event::{Event, WindowEvent},
    event_loop::{ControlFlow, EventLoop},
    window::WindowBuilder,
};
use wry::WebViewBuilder;

fn main() {
    let rt = tokio::runtime::Runtime::new().expect("tokio runtime");
    let listener = rt
        .block_on(tokio::net::TcpListener::bind("127.0.0.1:0"))
        .expect("bind");
    let port = listener.local_addr().unwrap().port();
    rt.spawn(async move {
        let _ = serve(Config::from_env(), listener).await;
    });

    let event_loop = EventLoop::new();
    let window = WindowBuilder::new()
        .with_title("Lagrantic")
        .with_inner_size(tao::dpi::LogicalSize::new(1200.0, 780.0))
        .build(&event_loop)
        .expect("window");
    let _webview = WebViewBuilder::new()
        .with_url(format!("http://127.0.0.1:{port}"))
        .build(&window)
        .expect("webview");

    event_loop.run(move |event, _, flow| {
        *flow = ControlFlow::Wait;
        if let Event::WindowEvent { event: WindowEvent::CloseRequested, .. } = event {
            *flow = ControlFlow::Exit;
        }
    });
}
