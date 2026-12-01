import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402


class DemoServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(app.Store()))
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def req(self, path, method="GET", body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r) as res:
                return res.status, res.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_page_marks_server_mode(self):
        status, body = self.req("/")
        self.assertEqual(status, 200)
        self.assertIn(b"window.MM_SERVER = true", body)
        self.assertIn(b"MediMitra", body)

    def test_state_revisions(self):
        self.req("/api/reset", "POST")
        status, body = self.req("/api/state")
        start = json.loads(body)
        self.assertIsNone(start["state"])
        status, body = self.req("/api/state", "PUT", {"rev": start["rev"], "state": {"n": 1}})
        self.assertEqual(status, 200)
        rev = json.loads(body)["rev"]
        # a second screen still on the old revision is refused and gets the newer state back
        status, body = self.req("/api/state", "PUT", {"rev": start["rev"], "state": {"n": 2}})
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body), {"rev": rev, "state": {"n": 1}})
        status, body = self.req("/api/state", "PUT", {"rev": rev, "state": {"n": 3}})
        self.assertEqual(status, 200)

    def test_bad_input(self):
        self.assertEqual(self.req("/api/state", "PUT", {"nope": 1})[0], 400)
        self.assertEqual(self.req("/api/state", "PUT", {"rev": 0, "state": [1]})[0], 400)
        self.assertEqual(self.req("/nothing")[0], 404)


if __name__ == "__main__":
    unittest.main()
