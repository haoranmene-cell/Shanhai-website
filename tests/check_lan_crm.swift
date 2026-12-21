import AppKit
import WebKit

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
guard [2, 3].contains(CommandLine.arguments.count) else { exit(2) }
let receipt = CommandLine.arguments[1]
let expectedContact = CommandLine.arguments.count == 3 ? CommandLine.arguments[2] : nil
let app = NSApplication.shared
app.setActivationPolicy(.accessory)

@MainActor final class Check {
    let web: WKWebView
    let window: NSWindow
    init() {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        let bounds = NSRect(x: 0, y: 0, width: 1000, height: 750)
        web = WKWebView(frame: bounds, configuration: configuration)
        window = NSWindow(contentRect: bounds, styleMask: [.borderless], backing: .buffered, defer: false)
        window.contentView = web
        window.setFrameOrigin(NSPoint(x: -5000, y: 0))
        window.orderBack(nil)
    }
    func js(_ code: String) async throws -> Any? {
        try await web.evaluateJavaScript("(()=>{\(code)})()")
    }
    func until(_ condition: String) async throws {
        for _ in 0..<80 {
            if let matches = try? await js("return !!(\(condition))") as? Bool, matches { return }
            try await Task.sleep(for: .milliseconds(100))
        }
        throw NSError(domain: "CRM check", code: 1)
    }
    func search() async throws {
        try await until("!document.querySelector('#desk')?.hidden && document.querySelector('#identity')?.textContent.includes('管理员')")
        _ = try await js("""
            const input=document.querySelector('#search');
            input.value='\(receipt)';
            input.dispatchEvent(new Event('input'));
        """)
        try await until("document.querySelector('#rows')?.textContent.includes('\(receipt)')")
        if let expectedContact {
            try await until("document.querySelector('#rows')?.textContent.includes('\(expectedContact)')")
        }
    }
    func run() async throws {
        let state = root.appendingPathComponent(".local-preview/local-login.json")
        let secrets = try JSONDecoder().decode([String:String].self, from: Data(contentsOf: state))
        guard let password = secrets["v3-admin"] else { throw NSError(domain:"CRM account", code:2) }
        web.load(URLRequest(url:URL(string:"http://127.0.0.1:4223/admin")!))
        try await until("!!document.querySelector('#loginForm') && !document.querySelector('#login')?.hidden")
        let encoded = String(data: try JSONEncoder().encode(password), encoding: .utf8)!
        _ = try await js("""
            const form=document.querySelector('#loginForm');
            form.elements.username.value='v3-admin';
            form.elements.password.value=\(encoded);
            form.requestSubmit();
        """)
        try await search()
        _ = web.reloadFromOrigin()
        try await Task.sleep(for:.milliseconds(500))
        try await search()
        _ = try await js("document.querySelector('#logout').click()")
        try await until("!document.querySelector('#login').hidden")
        print("PASS Mac CRM browser login, receipt found, reload from origin, receipt found, logout: \(receipt)")
    }
}
guard receipt.range(of: "^SH-[A-F0-9]{10}$", options: .regularExpression) != nil,
      expectedContact == nil || expectedContact?.range(of: "^[a-z0-9-]+@example.invalid$", options: .regularExpression) != nil else { exit(2) }
Task { @MainActor in
    do { try await Check().run(); exit(0) }
    catch { print("CRM browser verification failed"); exit(1) }
}
app.run()
