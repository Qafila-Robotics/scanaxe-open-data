"""Tests for check_data.py: python3 -m unittest scripts.test_check_data (from the repo root),
or python3 scripts/test_check_data.py. Small fixture files only, standard library only."""
import gzip
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_data


class CheckData(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        opener = gzip.open if name.endswith(".gz") else open
        with opener(path, "wt", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def rows(self, n, country="QA"):
        return "name,country\n" + "".join(f"Co{i},{country}\n" for i in range(n))

    def test_ok_and_manifest(self):
        prev = self.write("prev.csv", self.rows(10))
        new = self.write("data.csv.gz", self.rows(12))
        manifest = os.path.join(self.dir, "manifest.json")
        self.assertEqual(check_data.main(["--manifest", manifest, f"{new}={prev}"]), 0)
        doc = json.load(open(manifest))
        self.assertEqual(doc["files"][0]["rows"], 12)
        self.assertEqual(len(doc["files"][0]["sha256"]), 64)
        self.assertIn("date", doc)

    def test_schema_change_fails(self):
        prev = self.write("prev.csv", self.rows(10))
        new = self.write("new.csv", "name,country,website\n" + "A,QA,x\n" * 10)
        self.assertEqual(check_data.main([f"{new}={prev}"]), 1)

    def test_row_swing_fails_but_derived_passes(self):
        prev = self.write("prev.csv", self.rows(100))
        new = self.write("new.csv", self.rows(50))
        self.assertEqual(check_data.main([f"{new}={prev}"]), 1)
        self.assertEqual(check_data.main([f"!{new}={prev}"]), 0)

    def test_iran_and_cuba_rows_fail(self):
        for cc in ("IR", "CU", "Iran", "Cuba"):
            new = self.write(f"new{cc}.csv", self.rows(3, cc))
            self.assertEqual(check_data.main([new]), 1, cc)

    def test_personal_column_fails(self):
        new = self.write("new.csv", "name,contact_email\nA,a@example.com\n")
        self.assertEqual(check_data.main([new]), 1)

    def test_tsv_and_no_previous(self):
        new = self.write("QA.tsv.gz", "@type\tISO3166-1\tname\narea\tQA\t\nnode\t\tCafe\n")
        self.assertEqual(check_data.main([f"{new}=-"]), 0)


if __name__ == "__main__":
    unittest.main()
