import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from domain_tls import normalize_domain, save_domain, requested, status

class DomainTest(unittest.TestCase):
    def test_domain_validation(self):
        self.assertEqual(normalize_domain("Panel.Example.COM."), "panel.example.com")
        for value in ("https://example.com", "x.com:443", "x.com/path", "x.com\nreverse_proxy evil", "127.0.0.1", "*.example.com", "localhost", "-x.com", "x..com", "x.local"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_domain(value)

    def test_persistence_and_status(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(status(d)["state"], "Not configured")
            save_domain(d, "panel.example.com")
            self.assertEqual(requested(d), "panel.example.com")
            self.assertEqual(status(d)["state"], "Pending proxy configuration")
            Path(d, "status.json").write_text('{"domain":"panel.example.com","state":"loaded"}')
            with patch("domain_tls.socket.create_connection", side_effect=OSError):
                self.assertIn("pending", status(d)["state"])
            with self.assertRaises(ValueError):
                save_domain(d, "bad\nhost.com")
            self.assertEqual(requested(d), "panel.example.com")
