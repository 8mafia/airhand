import base64
import hashlib
import http.client
import socket
import socketserver
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.parse import urlencode

import access_policy
from admin import Handler, db_open, initialize

AUTH = "Basic " + base64.b64encode(b"admin:test-password").decode("ascii")

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=5)
        self.socket_path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.socket_path)

class AccessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "devices.db"
        initialize(self.path)
        self.db = db_open(self.path)
        self.db.execute("INSERT INTO devices(id,reported_name,os,ip,first_seen,last_seen) VALUES(?,?,?,?,?,?)", ("a" * 64, "PC", "Linux", "127.0.0.1", 1, 1))

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def save(self, path, networks, revision, source=None):
        return access_policy.save(self.db, dict(admin_path=path, networks=networks, revision=str(revision)), source)

    def test_validation(self):
        for path in ("/", "//a", "/a/../b", "/a%2fb", "/a?b", "/a b", "/a/", "https://x.com"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                access_policy.path_value(path)
        self.assertEqual(access_policy.path_value("my-admin/noc_2"), "/my-admin/noc_2")
        for value in ("0.0.0.0/0", "::/0", "0.0.0.0/1,128.0.0.0/1", "300.1.1.1", "192.0.2.20-192.0.2.10", "192.0.2.1-2001:db8::1", "fe80::1%eth0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                access_policy.networks_value(value)
        nets = access_policy.networks_value("192.0.2.10, 192.0.2.10\n198.51.100.10-198.51.100.20\n2001:db8::/48")
        self.assertTrue(access_policy.allowed(nets, "::ffff:192.0.2.10"))
        self.assertTrue(access_policy.allowed(nets, "198.51.100.20"))
        self.assertFalse(access_policy.allowed(nets, "198.51.100.21"))
        self.assertTrue(access_policy.allowed(nets, "2001:db8::123"))
        self.assertFalse(access_policy.allowed(nets, "192.0.2.10, 198.51.100.1"))

    def test_persistence_audit_lockout(self):
        self.assertEqual(access_policy.load(self.db), ("/admin", (), 0))
        self.save("/noc", "192.0.2.10", 0)
        with self.assertRaises(ValueError):
            self.save("/other", "", 1, "192.0.2.10")
        with self.assertRaises(ValueError):
            self.save("/other", "192.0.2.10", 0)
        self.save("/other", "", 1)
        with closing(db_open(self.path)) as db:
            self.assertEqual(access_policy.load(db), ("/other", (), 2))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM admin_access_audit").fetchone()[0], 2)

    @unittest.skipUnless(hasattr(socket, "AF_UNIX"), "Unix socket required")
    def test_public_routes_and_recovery(self):
        from http.server import ThreadingHTTPServer
        class Public(socketserver.ThreadingUnixStreamServer):
            daemon_threads = True
        sock = str(Path(self.tmp.name) / "admin.sock")
        public = Public(sock, Handler)
        public.public = True
        recovery = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        for server in (public, recovery):
            server.db_path = self.path
            server.auth_hash = hashlib.sha256(b"admin:test-password").digest()
            server.csrf = "test-csrf"
            threading.Thread(target=server.serve_forever, daemon=True).start()

        def request(path, source="192.0.2.10", method="GET", fields=None, local=False, auth=True, forwarded=None):
            conn = http.client.HTTPConnection(*recovery.server_address, timeout=5) if local else UnixHTTP(sock)
            headers = {}
            if auth:
                headers["Authorization"] = AUTH
            if source is not None:
                headers["X-AirHand-Client-IP"] = source
            if forwarded is not None:
                headers["X-Forwarded-For"] = forwarded
            if fields is not None:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            try:
                conn.request(method, path, body=urlencode(fields) if fields is not None else None, headers=headers)
                response = conn.getresponse()
                return response.status, response.getheader("Location"), response.read()
            finally:
                conn.close()

        try:
            self.assertEqual(request("/admin")[0], 403)
            self.assertEqual(request("/", local=True)[0], 200)
            form = dict(admin_path="/noc/private", networks="192.0.2.10\n2001:db8::/48", revision="0", csrf="test-csrf")
            self.assertEqual(request("/access", method="POST", fields=form, local=True)[0], 303)
            self.assertEqual(request("/")[0], 404)
            self.assertEqual(request("/admin")[0], 404)
            self.assertEqual(request("/noc/private", auth=False)[0], 401)
            self.assertEqual(request("/noc/private", source=None)[0], 403)
            self.assertEqual(request("/noc/private", source="198.51.100.10", forwarded="192.0.2.10")[0], 403)
            self.assertEqual(request("/noc/private/device", source="198.51.100.10", method="POST", fields={})[0], 403)
            self.assertEqual(request("/device", method="POST", fields={})[0], 404)
            status, _, body = request("/noc/private", source="2001:db8::5")
            self.assertEqual(status, 200)
            self.assertIn(b'action="/noc/private/device"', body)
            self.assertIn(b'action="/noc/private/access"', body)
            form.update(admin_path="/new", revision="1", csrf="wrong")
            self.assertEqual(request("/noc/private/access", method="POST", fields=form)[0], 403)
            form["csrf"] = "test-csrf"
            self.assertEqual(request("/noc/private/access", method="POST", fields=form)[:2], (303, "/new"))
            self.assertEqual(request("/noc/private")[0], 404)
            self.assertEqual(request("/new")[0], 200)
            form.update(networks="", revision="2")
            self.assertEqual(request("/new/access", method="POST", fields=form)[0], 400)
            self.assertEqual(request("/access", method="POST", fields=form, local=True)[0], 303)
            self.assertEqual(request("/new")[0], 403)
            self.assertEqual(request("/", local=True, auth=False)[0], 401)
            self.assertEqual(request("/", local=True)[0], 200)
        finally:
            for server in (public, recovery):
                server.shutdown()
                server.server_close()

if __name__ == "__main__":
    unittest.main()
