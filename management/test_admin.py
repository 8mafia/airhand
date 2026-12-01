import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from admin import db_open, initialize, update_device

A = "a" * 64
B = "b" * 64


class ManagementTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "devices.db"
        initialize(self.path)
        self.db = db_open(self.path)
        for device_id in (A, B):
            self.db.execute("INSERT INTO devices(id,reported_name,os,ip,first_seen,last_seen) VALUES(?,?,?,?,?,?)", (device_id, "PC", "Linux", "127.0.0.1", 1, 1))

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def assign(self, device_id, revision, code, pairing):
        return update_device(self.db, dict(device_id=device_id, revision=str(revision), action="assign", label="Managed", control_code=str(code), pairing_code=pairing))

    def test_assignment_collision_and_revision(self):
        self.assertTrue(self.assign(A, 0, 100001, "834205"))
        with self.assertRaises(ValueError):
            self.assign(B, 0, 100001, "437185")
        with self.assertRaises(ValueError):
            self.assign(A, 0, 100002, "437185")
        with self.assertRaises(ValueError):
            self.assign(A, 1, 100002, "")
        self.assertTrue(self.assign(A, 1, 100002, "437185"))
        with self.assertRaises(ValueError):
            self.assign(B, 0, 100001, "753287")
        row = self.db.execute("SELECT control_code,revision FROM devices WHERE id=?", (A,)).fetchone()
        self.assertEqual(tuple(row), (100002, 2))

    def test_disable_and_audit(self):
        self.assign(A, 0, 100001, "834205")
        self.assertTrue(update_device(self.db, dict(device_id=A, revision="1", action="disable")))
        self.assertEqual(self.db.execute("SELECT enabled FROM devices WHERE id=?", (A,)).fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM audit").fetchone()[0], 2)
        with closing(db_open(self.path)) as reopened:
            self.assertEqual(reopened.execute("SELECT control_code FROM devices WHERE id=?", (A,)).fetchone()[0], 100001)

    def test_invalid_inputs(self):
        for code, pairing in ((12345,"123456"), (100001,"12"), (100001,""), (100001,"a12345")):
            with self.assertRaises(ValueError):
                self.assign(A, 0, code, pairing)
        self.assertEqual(self.db.execute("SELECT count(*) FROM audit").fetchone()[0], 0)


    def test_http_authentication_and_csrf(self):
        import base64
        import hashlib
        import http.client
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.parse import urlencode
        from admin import Handler

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.db_path = self.path
        server.auth_hash = hashlib.sha256(b"admin:test-password").digest()
        server.csrf = "test-csrf"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        auth = "Basic " + base64.b64encode(b"admin:test-password").decode("ascii")

        def request(method, path, headers=None, body=None):
            conn = http.client.HTTPConnection(*server.server_address, timeout=5)
            try:
                conn.request(method, path, body=body, headers=headers or {})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()

        try:
            self.assertEqual(request("GET", "/")[0], 401)
            self.assertEqual(request("GET", "/", {"Authorization": auth})[0], 200)
            form = dict(device_id=A, revision="0", action="assign", label="PC",
                        control_code="100001", pairing_code="834205", csrf="wrong")
            headers = {"Authorization": auth, "Content-Type": "application/x-www-form-urlencoded"}
            self.assertEqual(request("POST", "/device", headers, urlencode(form))[0], 403)
            self.assertIsNone(self.db.execute("SELECT control_code FROM devices WHERE id=?", (A,)).fetchone()[0])
            form["csrf"] = server.csrf
            self.assertEqual(request("POST", "/device", headers, urlencode(form))[0], 303)
            self.assertEqual(self.db.execute("SELECT control_code FROM devices WHERE id=?", (A,)).fetchone()[0], 100001)
            status, body = request("GET", "/", {"Authorization": auth})
            self.assertEqual(status, 200)
            self.assertNotIn(b"834205", body)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

if __name__ == "__main__":
    unittest.main()
