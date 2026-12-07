import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import build_bdpm  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
LOW_FLOORS = {"specialite": 1, "presentation": 1, "composition": 1, "generique": 1, "min_unites_share": 0.0}


class BdpmTest(unittest.TestCase):
    def test_decode_utf8_and_latin1(self):
        self.assertEqual(build_bdpm.decode_bdpm("comprimé".encode("utf-8")), "comprimé")
        self.assertEqual(build_bdpm.decode_bdpm("comprimé".encode("latin-1")), "comprimé")

    def test_parse_units(self):
        cases = {
            "plaquette(s) PVC PVDC aluminium de 30 comprimé(s)": 30,
            "plaquette(s) PVC PVDC aluminium de 90 comprimé(s)": 90,
            "3 plaquette(s) aluminium de 10 gélule(s)": 30,
            "20 récipient(s) unidose(s) polyéthylène de 2 ml suremballée(s)/surpochée(s) par plaquette de 5 récipients unidoses": 20,
            "1 flacon(s) en verre brun de 30 ml": None,
            "1 ampoule(s) buvable(s) en verre de 2 ml": 1,
            "sachet(s)-dose(s) papier aluminium polyéthylène de 1 g": None,
            "tube(s) polypropylène de 16  comprimé(s)": 16,
            "84 flacon(s) en verre - 88 ampoule(s) polyéthylène basse densité (PEBD) avec nébulisateur Altera": None,
            "plaquette(s) thermoformée(s) PVC aluminium de 72 comprimé(s) - plaquette(s) thermoformée(s) PVC aluminium de 12 comprimé(s)": None,
            "3 piluliers polypropylène avec système de fermeture inviolable de 30 comprimés (conditionnement multiple)": 90,
        }
        for libelle, expected in cases.items():
            with self.subTest(libelle=libelle):
                self.assertEqual(build_bdpm.parse_units(libelle), expected)

    def test_build_from_fixtures(self):
        with tempfile.TemporaryDirectory() as out:
            build_bdpm.build(out, FIXTURES, LOW_FLOORS)
            db_path = os.path.join(out, "bdpm.sqlite")
            con = sqlite3.connect(db_path)
            try:
                row = con.execute(
                    "SELECT cis, libelle, unites FROM presentation WHERE cip13='3400949497294'"
                ).fetchone()
                self.assertEqual(row[0], "60002283")
                self.assertEqual(row[2], 30)
                fts = con.execute(
                    "SELECT cis FROM specialite_fts WHERE specialite_fts MATCH 'abaca*'"
                ).fetchall()
                self.assertGreaterEqual(len(fts), 1)
                # LAMIVUDINE is only in CIS_COMPO for KIVEXA (not in its denomination).
                by_substance = con.execute(
                    "SELECT cis FROM specialite_fts WHERE specialite_fts MATCH 'substances:lamivudine*'"
                ).fetchall()
                self.assertGreaterEqual(len(by_substance), 1)
                self.assertEqual(
                    con.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0], "1"
                )
            finally:
                con.close()
            with open(os.path.join(out, "bdpm.json"), encoding="utf-8") as f:
                meta = json.load(f)
            with open(db_path, "rb") as f:
                raw = f.read()
            self.assertEqual(meta["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(meta["size"], len(raw))
            self.assertEqual(meta["schema_version"], 1)

    def test_default_floors_fail_on_small_build(self):
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(build_bdpm.FormatError):
                build_bdpm.build(out, FIXTURES)
            self.assertFalse(os.path.exists(os.path.join(out, "bdpm.sqlite")))

    def test_decode_cp1252_fallback(self):
        self.assertEqual(build_bdpm.decode_bdpm("l’arc".encode("cp1252")), "l’arc")

    def test_too_many_ignored_lines_fails(self):
        rows = [b"60002283\t4949729\tx\ta\tb\tc\t3400949497294\toui\t100%\t1\t2\t3\t"] * 10
        rows.append(b"broken line")
        with self.assertRaises(build_bdpm.FormatError):
            build_bdpm.parse_rows("CIS_CIP_bdpm.txt", b"\n".join(rows), 13)


if __name__ == "__main__":
    unittest.main()
