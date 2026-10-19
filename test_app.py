import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import app


class StorageTests(unittest.TestCase):
    def test_create_and_get(self):
        s = app.LinkStorage()
        code = s.create("https://ktu.edu.kz")
        self.assertEqual(len(code), app.CODE_LENGTH)
        self.assertEqual(s.get(code)["url"], "https://ktu.edu.kz")

    def test_invalid_url(self):
        s = app.LinkStorage()
        for bad in ["", "ftp://x.kz", "not a url", None, "http://"]:
            with self.assertRaises(ValueError):
                s.create(bad)

    def test_too_long_url(self):
        s = app.LinkStorage()
        with self.assertRaises(ValueError):
            s.create("https://x.kz/" + "a" * app.MAX_URL_LENGTH)

    def test_clicks(self):
        s = app.LinkStorage()
        code = s.create("https://example.com")
        s.hit(code)
        s.hit(code)
        self.assertEqual(s.get(code)["clicks"], 2)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.Handler.log_message = lambda *args: None  # тихий режим
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def request(self, method, path, body=None):
        conn = HTTPConnection("127.0.0.1", self.port)
        data = json.dumps(body) if body is not None else None
        conn.request(method, path, body=data,
                     headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        return resp, resp.read()

    def test_health(self):
        resp, body = self.request("GET", "/health")
        self.assertEqual(resp.status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

    def test_create_and_redirect(self):
        resp, body = self.request("POST", "/api/links", {"url": "https://github.com"})
        self.assertEqual(resp.status, 201)
        code = json.loads(body)["code"]
        resp, _ = self.request("GET", "/" + code)
        self.assertEqual(resp.status, 302)
        self.assertEqual(resp.getheader("Location"), "https://github.com")

    def test_stats_and_delete(self):
        _, body = self.request("POST", "/api/links", {"url": "https://ktu.edu.kz"})
        code = json.loads(body)["code"]
        _, body = self.request("GET", "/api/stats")
        self.assertGreaterEqual(json.loads(body)["links"], 1)
        resp, _ = self.request("DELETE", "/api/links/" + code)
        self.assertEqual(resp.status, 200)
        resp, _ = self.request("GET", "/api/links/" + code)
        self.assertEqual(resp.status, 404)

    def test_bad_request(self):
        resp, _ = self.request("POST", "/api/links", {"url": "bad"})
        self.assertEqual(resp.status, 400)

    def test_not_found(self):
        resp, _ = self.request("GET", "/nope42")
        self.assertEqual(resp.status, 404)


if __name__ == "__main__":
    unittest.main()
