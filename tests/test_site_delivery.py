"""Verify direct website delivery through the same WSGI app used by production."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import server


class SiteDeliveryTests(unittest.TestCase):
    public_host = "www.shanhai.invalid"
    admin_host = "crm.shanhai.invalid"

    def request(self, path, host=None, verb="GET"):
        result = []
        response = b"".join(server.app({
            "PATH_INFO":path, "REQUEST_METHOD":verb, "HTTP_HOST":host or self.public_host,
            "REMOTE_ADDR":"127.0.0.1", "wsgi.input":io.BytesIO(),
        }, lambda *parts: result.extend(parts)))
        return int(result[0].split()[0]), dict(result[1]), response

    def test_production_entry_points(self):
        with patch.multiple(server, PRODUCTION=True, SECURE=True, ORIGIN=f"https://{self.public_host}",
                            ADMIN_ORIGIN=f"https://{self.admin_host}"):
            for path in server.SITE_PAGES:
                code, headers, html = self.request(path)
                self.assertEqual(code, 200, path)
                self.assertIn(b"/website.js", html, path)
                self.assertNotIn(b"noindex", html, path)
                self.assertNotIn("X-Robots-Tag", headers, path)
            self.assertIn(b'rel="preload" as="image"', self.request("/")[2])
            self.assertEqual(self.request("/trips/unknown")[0],404)
            self.assertEqual(self.request("/phone")[0],404)
            self.assertEqual(self.request("/api/contact-options",self.admin_host)[0],404)
            self.assertEqual(self.request("/admin")[0],404)
            self.assertEqual(self.request("/",self.admin_host)[0],404)
            self.assertEqual(self.request("/admin",self.admin_host)[1]["X-Robots-Tag"],"noindex, nofollow")
            self.assertFalse(json.loads(self.request("/api/inquiry-settings")[2])["preview"])
            self.assertEqual(self.request("/media/optimized/logo.webp")[1]["Content-Type"],"image/webp")
            self.assertEqual(self.request("/media/optimized/../fonts/OFL.txt")[0],404)
            code,headers,body = self.request("/website.js",verb="HEAD")
            self.assertEqual((code,headers["Content-Type"],body),(200,"text/javascript; charset=utf-8",b""))
            self.assertGreater(int(headers["Content-Length"]),0)

    def test_separate_preview_and_checkout_media_behavior(self):
        with tempfile.TemporaryDirectory() as folder:
            shell = Path(folder)/"index.html"
            shell.write_bytes(server.FRONT.read_bytes())
            with patch.multiple(server, FRONT=shell, PRODUCTION=False, PREVIEW_MODE=True):
                code,headers,html = self.request("/")
                self.assertEqual(code,200)
                self.assertIn(b"/media/optimized/shore-480.webp",html)
                self.assertNotIn(b"data-originals",html)
                self.assertEqual(headers["X-Frame-Options"],"SAMEORIGIN")
                self.assertIn("noindex",headers["X-Robots-Tag"])
                self.assertTrue(json.loads(self.request("/api/inquiry-settings")[2])["preview"])


if __name__=="__main__":
    unittest.main(verbosity=2)
