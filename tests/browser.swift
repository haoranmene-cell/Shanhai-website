import AppKit
import WebKit

let port = 4214
let base = "http://127.0.0.1:\(port)"
let directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let output = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
struct CheckError: Error { let message: String }

@MainActor final class Tests {
    let web: WKWebView
    let window: NSWindow
    init() {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        let rect = NSRect(x: 0, y: 0, width: 1440, height: 960)
        web = WKWebView(frame: rect, configuration: config)
        window = NSWindow(contentRect: rect, styleMask: [.borderless], backing: .buffered, defer: false)
        window.contentView = web
        window.setFrameOrigin(NSPoint(x: -5000, y: 0))
        window.orderBack(nil)
    }
    func js(_ text: String) async throws -> Any? {
        try await web.evaluateJavaScript("(()=>{\(text)})()")
    }
    func check(_ predicate: String) async throws {
        for _ in 0..<50 {
            if let result = try? await js("return !!(\(predicate))") as? Bool, result { return }
            try await Task.sleep(for: .milliseconds(100))
        }
        throw CheckError(message: predicate)
    }
    func open(_ path: String, _ ready: String) async throws {
        web.load(URLRequest(url: URL(string: base + path)!))
        try await check("location.href === '\(base + path)' && document.readyState === 'complete' && (\(ready))")
    }
    func click(_ selector: String) async throws {
        try await check("document.querySelector('\(selector)')")
        _ = try await js("document.querySelector('\(selector)').click()")
    }
    func picture(_ name: String, width: Int, height: Int) async throws {
        try await Task.sleep(for: .milliseconds(350))
        let config = WKSnapshotConfiguration()
        config.rect = CGRect(x: 0, y: 0, width: width, height: height)
        config.snapshotWidth = NSNumber(value: width)
        let image = try await web.takeSnapshot(configuration: config)
        guard let tiff = image.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
              let bytes = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.92])
        else { throw CheckError(message: "Screenshot \(name)") }
        try bytes.write(to: output.appendingPathComponent(name + ".jpg"), options: .atomic)
    }
    func run() async throws {
        let products = ["intro","ow-aow","ocean","land","private","island-stay"]
        var receipts: [String] = []
        for (device, width, height) in [("desktop", 1440, 960), ("tablet", 820, 1080), ("mobile", 390, 844)] {
            window.setContentSize(NSSize(width: width, height: height))
            for lang in ["en","ru","zh"] {
                try await open("/?lang=\(lang)", "document.querySelector('h1')?.textContent")
                try await check("document.documentElement.lang==='\(lang == "zh" ? "zh-Hans":lang)' && document.documentElement.scrollWidth<=innerWidth+1")
                for product in products {
                    try await open("/trips/\(product)?lang=\(lang)","document.querySelector('.details-body h2')")
                    try await check("document.querySelector('.details-lead .cta').href.includes('trip=\(product)') && document.documentElement.scrollWidth<=innerWidth+1")
                    if product == "intro" {
                        try await check("Array.from(document.querySelectorAll('.dive-rates strong'), n=>n.textContent).join(',')==='1100,950' && document.querySelectorAll('.dive-inclusions li').length===6 && document.querySelectorAll('.dive-schedule time').length===9")
                    } else if product == "ow-aow" {
                        try await check("Array.from(document.querySelectorAll('.dive-rates strong'), n=>n.textContent).join(',')==='3000,3800,2680,3000' && document.querySelectorAll('.certification-course li').length===6")
                    } else {
                        try await check("!document.querySelector('.dive-rates')")
                    }
                }
            }
            try await open("/", "document.querySelector('#scene-pictures img')?.naturalWidth")
            try await picture("home-\(device)",width:width,height:height)
            try await click("[data-scene=\"1\"]")
            try await check("document.querySelector('#scene-credit').textContent.includes('一艘长尾船')")
            if device == "mobile" {
                try await click("[data-menu]")
                try await check("document.querySelector('#panel.nav-panel')?.open")
                try await click("#panel .close")
                try await open("/trips/ow-aow", "document.querySelector('.certification-course')")
                try await click(".mobile-book [data-contact]")
                try await check("document.querySelector('#panel.contact-panel').open && document.querySelector('#panel .cta').href.includes('trip=ow-aow')")
                try await click("#panel .close")
            }
            try await open("/trips", "document.querySelectorAll('.journey').length === 6")
            try await click("[data-filter=\"2\"]")
            try await check("document.querySelectorAll('.journey').length === 2")
            try await open("/trips/intro", "document.querySelector('.details-lead img')?.naturalWidth")
            try await picture("details-\(device)",width:width,height:height)
            try await click(".details-lead .cta")
            try await check("document.querySelector('#inquiry [name=date]')?.min && document.querySelector('#inquiry [name=product]').value==='intro'")
            try await check("!document.querySelector('#inquiry [name=contact]').placeholder && !document.querySelector('#inquiry [data-preview]').hidden")
            try await picture("booking-\(device)",width:width,height:height)
            _ = try await js("""
              const form=document.querySelector('#inquiry');
              form.elements.date.value=form.elements.date.min;
              form.elements.contact.value='web-acceptance@example.invalid';
              form.requestSubmit();
            """)
            try await check("/^SH-[0-9A-F]{10}$/.test(document.querySelector('#receipt')?.textContent)")
            receipts.append(try await js("return document.querySelector('#receipt').textContent") as! String)
            try await open("/gallery", "document.querySelector('.gallery-grid img')?.naturalWidth")
            try await picture("gallery-\(device)",width:width,height:height)
            try await click(".gallery-grid [data-photo]")
            try await check("document.querySelector('#lightbox').open")
            try await click("#lightbox [data-move=\"1\"]")
            try await click("#lightbox .close")
            print("PASS \(device): 18 translated detail pages, gallery, booking receipt and homepage")
            fflush(stdout)
        }
        window.setContentSize(NSSize(width: 320, height: 720))
        for lang in ["zh","en","ru"] {
            try await open("/?lang=\(lang)","document.querySelector('h1')")
            try await check("document.documentElement.scrollWidth<=320")
            try await open("/book?lang=\(lang)","document.querySelector('#inquiry')")
            try await check("document.documentElement.scrollWidth<=320")
        }
        try await open("/trips/missing?lang=ru","document.querySelector('.missing-page')")
        try await check("document.querySelector('h1').textContent==='Страница не найдена' && !document.querySelector('#inquiry')")
        try await open("/about","document.querySelector('#guide')")
        try await click("#guide summary")
        try await check("document.querySelector('#guide details').open")
        try await check("document.querySelector('[data-wa]').href === 'https://wa.me/12025550123'")
        try await click(".head-end [data-contact]")
        try await check("document.querySelector('#panel.contact-panel').open && document.querySelector('#panel [data-wa]').href === 'https://wa.me/12025550123'")
        try await click("#panel .close")
        try await click("[data-wx]")
        try await check("document.querySelector('#lightbox img')?.naturalWidth>0 && document.querySelector('#lightbox a[download]')")
        try await click("#lightbox .close")
        print("PASS 320 px, FAQ and configured consultation channels (no external opening)")
        window.setContentSize(NSSize(width: 820, height: 950))
        try await open("/phone", "document.querySelector('iframe')?.contentDocument?.querySelector('h1')")
        try await check("document.querySelector('iframe').contentWindow.innerWidth<=390")
        try await open("/admin","document.querySelector('#loginForm')")
        let credentials = try JSONDecoder().decode([String:String].self, from: Data(contentsOf: directory.appendingPathComponent("local-login.json")))
        _ = try await js("""
          const form=document.querySelector('#loginForm');
          form.elements.username.value='v3-admin';
          form.elements.password.value='\(credentials["v3-admin"]!)';
          form.requestSubmit();
        """)
        try await check("document.querySelector('#identity').textContent.includes('管理员')")
        try await click("#contactArea summary")
        try await check("!document.querySelector('#contactForm').hidden")
        _ = try await js("""
          const form=document.querySelector('#contactForm');
          form.elements.phone.value='+1 (202) 555-0148';
          form.requestSubmit();
        """)
        try await check("document.querySelector('#contactsMsg').textContent.includes('设置已保存')")
        _ = try await js("""
          fetch('/api/contact-options').then(r=>r.json()).then(data=>window.contactsOk=data.phone==='+12025550148');
        """)
        try await check("window.contactsOk")
        for id in receipts { try await check("document.querySelector('#rows').textContent.includes('\(id)')") }
        _ = try await js("""
          const input=document.querySelector('#search');
          input.value='\(receipts[0])';input.dispatchEvent(new Event('input'));
        """)
        try await check("document.querySelector('#rows').textContent.includes('\(receipts[0])')&&!document.querySelector('#rows').textContent.includes('\(receipts[1])')&&!document.querySelector('#rows').textContent.includes('\(receipts[2])')")
        try await click("#rows article button")
        try await check("document.querySelector('#orderDlg').open")
        _ = try await js("""
          const form=document.querySelector('#orderForm');
          form.elements.status.value='已确认';form.elements.entity.value='海口公司';
          form.elements.verified.value='1';form.requestSubmit();
        """)
        do { try await check("document.querySelector('#rows').textContent.includes('已确认')") }
        catch {
            let diagnostic = try await js("""
              const f=document.querySelector('#orderForm');
              return JSON.stringify({open:f.closest('dialog').open, invalid:[...f.elements].filter(e=>e.validity&&!e.validity.valid).map(e=>e.name), error:f.querySelector('[data-error]').textContent, notice:document.querySelector('#notice').textContent});
            """) as? String
            throw CheckError(message: "Order status: \(diagnostic ?? "unknown")")
        }
        _ = try await js("""
            fetch('/api/admin/exports').then(r=>r.text()).then(csv=>window.exportOk=\(receipts.map{"csv.includes('\($0)')"}.joined(separator:"&&"))&&!csv.includes('example.invalid'));
        """)
        try await check("window.exportOk")
        try await click("#logout")
        try await check("!document.querySelector('#login').hidden")
        _ = try await js("""
          const form=document.querySelector('#loginForm');
          form.elements.username.value='v3-finance';
          form.elements.password.value='\(credentials["v3-finance"]!)';
          form.requestSubmit();
        """)
        try await check("document.querySelector('#identity').textContent.includes('财务只读') && !document.querySelector('#desk').hidden")
        try await check("document.querySelector('#rows').textContent.includes('\(receipts[0])') && !document.querySelector('#rows').textContent.includes('\(receipts[1])') && !document.querySelector('#rows').textContent.includes('example.invalid')")
        try await check("document.querySelector('#new').hidden && document.querySelector('#adminTools').hidden && document.querySelector('#contactArea').hidden")
        try await click("#logout")
        try await check("!document.querySelector('#login').hidden")
        print("PASS mobile frame, CRM lookup, status update, masked export, finance scope and logout")
    }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
Task { @MainActor in
    do { try await Tests().run(); exit(0) }
    catch { print("FAIL", error); exit(1) }
}
app.run()

