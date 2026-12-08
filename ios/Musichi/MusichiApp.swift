import SwiftUI
import WebKit
import AVFoundation

// Musichi — app iPhone native qui fait tourner le lecteur web Musichi.
// La lecture passe par une session audio iOS « playback » : la musique continue
// écran verrouillé et même quand le bouton silencieux est activé.

private let appURL = URL(string: "https://dihe91.github.io/Musichi/")!
private let darkBackground = UIColor(red: 0.027, green: 0.024, blue: 0.039, alpha: 1)

@main
struct MusichiApp: App {
    init() {
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.playback, mode: .default, options: [])
        try? session.setActive(true)
    }

    var body: some Scene {
        WindowGroup {
            MusichiWebView()
                .ignoresSafeArea()
                .background(Color(darkBackground))
                .preferredColorScheme(.dark)
        }
    }
}

struct MusichiWebView: UIViewRepresentable {
    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []
        // Domaine autorisé (Info.plist › WKAppBoundDomains) : permet le mode hors ligne.
        config.limitsNavigationsToAppBoundDomains = true
        config.websiteDataStore = .default()
        config.userContentController.add(context.coordinator, name: "musichi")

        let webView = WKWebView(frame: .zero, configuration: config)
        webView.isOpaque = false
        webView.backgroundColor = darkBackground
        webView.scrollView.backgroundColor = darkBackground
        webView.scrollView.contentInsetAdjustmentBehavior = .never
        webView.scrollView.bounces = false
        webView.allowsBackForwardNavigationGestures = false
        webView.navigationDelegate = context.coordinator
        if #available(iOS 16.4, *) { webView.isInspectable = true }

        webView.load(URLRequest(url: appURL))
        return webView
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKScriptMessageHandler, WKNavigationDelegate {
        // Messages envoyés par la page : { wake: true/false } garde l'écran allumé pendant la lecture.
        func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
            guard let body = message.body as? [String: Any] else { return }
            if let on = body["wake"] as? Bool {
                DispatchQueue.main.async { UIApplication.shared.isIdleTimerDisabled = on }
            }
        }

        // Les liens vers d'autres sites s'ouvrent dans Safari.
        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            if let url = action.request.url, let host = url.host,
               host != appURL.host, url.scheme == "https" || url.scheme == "http" {
                UIApplication.shared.open(url)
                decisionHandler(.cancel)
                return
            }
            decisionHandler(.allow)
        }

        // Tout premier lancement sans internet : petit message au lieu d'un écran vide.
        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            showOffline(webView)
        }

        func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            showOffline(webView)
        }

        private func showOffline(_ webView: WKWebView) {
            let html = """
            <!doctype html><html lang="fr"><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <style>body{margin:0;height:100vh;display:flex;flex-direction:column;justify-content:center;align-items:center;
            gap:14px;background:#07060a;color:#f6f3f8;font:17px -apple-system,system-ui;text-align:center;padding:30px}
            h1{margin:0;font-size:40px;letter-spacing:-.03em}h1 span{color:#ff7aa8}p{margin:0;color:#a9a3b0;max-width:22em}
            a{margin-top:10px;padding:14px 26px;border-radius:999px;background:#f6f3f8;color:#0b0a0f;font-weight:700;text-decoration:none}</style></head>
            <body><h1>Musichi<span>.</span></h1><p>Connecte-toi à internet pour le tout premier lancement. Ensuite, Musichi marche sans réseau.</p>
            <a href="\(appURL.absoluteString)">Réessayer</a></body></html>
            """
            webView.loadHTMLString(html, baseURL: appURL)
        }
    }
}
