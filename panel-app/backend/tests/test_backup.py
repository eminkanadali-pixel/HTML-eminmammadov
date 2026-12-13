import json
import os
import sqlite3
import tempfile
import unittest
import zipfile

from app.backup import create_backup


class BackupTests(unittest.TestCase):
    def test_backup_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            data = os.path.join(td, "data")
            out = os.path.join(td, "out")
            os.makedirs(os.path.join(data, "opportunities"))
            conn = sqlite3.connect(os.path.join(data, "app.db"))
            conn.execute("CREATE TABLE state (uid TEXT PRIMARY KEY, value TEXT)")
            conn.execute("INSERT INTO state VALUES ('u1', 'v1')")
            conn.commit()
            conn.close()
            with open(os.path.join(data, "opportunities", "a.json"), "w", encoding="utf-8") as f:
                json.dump([{"id": "a"}], f)
            path = create_backup(out_dir=out, data_dir=data)
            self.assertTrue(os.path.exists(path))
            with zipfile.ZipFile(path) as z:
                self.assertIn("app.db", z.namelist())
                self.assertIn("opportunities/a.json", z.namelist())
                self.assertIn("manifest.json", z.namelist())
                extracted = os.path.join(td, "extracted")
                z.extractall(extracted)
            conn = sqlite3.connect(os.path.join(extracted, "app.db"))
            self.assertEqual(conn.execute("select value from state").fetchone()[0], "v1")
            conn.close()


if __name__ == "__main__":
    unittest.main()
