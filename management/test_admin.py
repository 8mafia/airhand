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


if __name__ == "__main__":
    unittest.main()
