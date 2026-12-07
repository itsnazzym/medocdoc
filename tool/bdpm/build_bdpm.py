"""Build the Medocdoc BDPM snapshot (bdpm.sqlite + bdpm.json) from the public BDPM files.

Usage: python tool/bdpm/build_bdpm.py --out <dir> [--source-dir <dir>]
Standard library only.
"""
import argparse
import datetime
import email.utils
import hashlib
import json
import os
import re
import sqlite3
import sys
import urllib.request

BASE_URL = "https://base-donnees-publique.medicaments.gouv.fr/download/file/"
SCHEMA_VERSION = 1
MAX_IGNORED_RATIO = 0.01

# Sanity floors sized for the real data (Dec 2026: 15.9k / 21k / 32k / 10.7k rows, 69% unites).
DEFAULT_FLOORS = {
    "specialite": 10000,
    "presentation": 10000,
    "composition": 10000,
    "generique": 1000,
    "min_unites_share": 0.4,
}
# file name -> expected number of tab-separated columns (observed Dec 2026).
FILES = {
    "CIS_bdpm.txt": 12,
    "CIS_CIP_bdpm.txt": 13,
    "CIS_COMPO_bdpm.txt": 8,
    "CIS_GENER_bdpm.txt": 5,
}

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE specialite(cis TEXT PRIMARY KEY, denomination TEXT, forme TEXT, voies TEXT, commercialisee INTEGER);
CREATE TABLE presentation(cip13 TEXT PRIMARY KEY, cis TEXT, libelle TEXT, unites INTEGER NULL);
CREATE TABLE composition(cis TEXT, substance TEXT, dosage TEXT, reference TEXT);
CREATE TABLE generique(groupe_id TEXT, libelle TEXT, cis TEXT, type INTEGER);
CREATE INDEX presentation_cis ON presentation(cis);
CREATE INDEX composition_cis ON composition(cis);
CREATE INDEX generique_cis ON generique(cis);
CREATE VIRTUAL TABLE specialite_fts USING fts5(
  denomination, substances, cis UNINDEXED,
  tokenize='unicode61 remove_diacritics 2', prefix='2 3');
"""


class FormatError(Exception):
    """The source files do not look like the expected BDPM format."""


def decode_bdpm(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        # The legacy files are cp1252 (0x92 = right quote), a superset of Latin-1 for text.
        try:
            return raw.decode("cp1252")
        except UnicodeDecodeError:
            return raw.decode("latin-1")


_UNIT = (
    r"(?:comprimé|gélule|capsule|ampoule|récipient|sachet|pastille"
    r"|suppositoire|unidose|dose)s?(?:\(s\))?(?![a-zà-ÿ])"
)
_COUNTED = re.compile(r"(\d+)\s+" + _UNIT, re.IGNORECASE)
_LEADING = re.compile(r"^\s*(\d+)\s")


def parse_units(libelle: str) -> "int | None":
    """Number of countable intake units in a package, or None if unknown."""
    # " - " separates the components of a multi-product kit: ambiguous, so unknown.
    m = None if " - " in libelle else _COUNTED.search(libelle)
    if not m:
        return None
    n = int(m.group(1))
    lead = _LEADING.match(libelle)
    # "3 plaquette(s) ... de 10 gelule(s)": the leading count multiplies the inner one.
    if lead and lead.start(1) != m.start(1):
        n *= int(lead.group(1))
    return n


def parse_rows(name: str, raw: bytes, ncols: int):
    """Return (rows, ignored). Fails if more than 1% of the lines are unexpected."""
    rows, ignored, total = [], 0, 0
    for line in decode_bdpm(raw).split("\n"):
        line = line.rstrip("\r")
        if not line.strip():
            continue
        total += 1
        cols = line.split("\t")
        if len(cols) != ncols:
            ignored += 1
            continue
        rows.append(cols)
    if total == 0 or ignored / total > MAX_IGNORED_RATIO:
        raise FormatError(f"{name}: {ignored} of {total} lines ignored (>1%): format change?")
    return rows, ignored


def _download(name: str):
    req = urllib.request.Request(BASE_URL + name, headers={"User-Agent": "bdpm-snapshot-builder"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read(), resp.headers.get("Last-Modified")


def _load(source_dir):
    data, last_modified = {}, None
    for name in FILES:
        if source_dir:
            with open(os.path.join(source_dir, name), "rb") as f:
                data[name] = f.read()
        else:
            data[name], lm = _download(name)
            if name == "CIS_bdpm.txt":
                last_modified = lm
    return data, last_modified


def _source_date(last_modified):
    if last_modified:
        try:
            return email.utils.parsedate_to_datetime(last_modified).date().isoformat()
        except (TypeError, ValueError):
            pass
    return datetime.date.today().isoformat()


def _check_floors(con, floors):
    """Fail on a silently degraded snapshot (truncated download, reordered columns)."""
    problems = []
    for table in ("specialite", "presentation", "composition", "generique"):
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if n < floors[table]:
            problems.append(f"{table}: {n} rows < {floors[table]}")
    if con.execute("SELECT COUNT(*) FROM specialite WHERE commercialisee = 1").fetchone()[0] < 1:
        problems.append("no specialite with commercialisee=1")
    total, with_units = con.execute("SELECT COUNT(*), COUNT(unites) FROM presentation").fetchone()
    if total and with_units / total < floors["min_unites_share"]:
        problems.append(f"unites non-null share {with_units / total:.2f} < {floors['min_unites_share']}")
    if problems:
        raise FormatError("degraded snapshot: " + "; ".join(problems))


def build(out_dir: str, source_dir: "str | None" = None, floors: "dict | None" = None) -> dict:
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE VIRTUAL TABLE _probe USING fts5(a)")
    except sqlite3.OperationalError:
        sys.exit("This Python's sqlite3 was built without FTS5.")
    con.close()

    data, last_modified = _load(source_dir)
    parsed, stats = {}, {}
    for name, ncols in FILES.items():
        parsed[name], stats[name] = parse_rows(name, data[name], ncols)

    os.makedirs(out_dir, exist_ok=True)
    db_path = os.path.join(out_dir, "bdpm.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)

    con.executemany(
        "INSERT OR REPLACE INTO specialite VALUES (?,?,?,?,?)",
        ((r[0], r[1], r[2], r[3], 1 if r[6] == "Commercialisée" else 0) for r in parsed["CIS_bdpm.txt"]),
    )
    con.executemany(
        "INSERT OR REPLACE INTO presentation VALUES (?,?,?,?)",
        ((r[6], r[0], r[2], parse_units(r[2])) for r in parsed["CIS_CIP_bdpm.txt"] if r[6]),
    )
    con.executemany(
        "INSERT INTO composition VALUES (?,?,?,?)",
        ((r[0], r[3], r[4], r[5]) for r in parsed["CIS_COMPO_bdpm.txt"]),
    )
    con.executemany(
        "INSERT INTO generique VALUES (?,?,?,?)",
        ((r[0], r[1], r[2], int(r[3]) if r[3].isdigit() else None) for r in parsed["CIS_GENER_bdpm.txt"]),
    )
    con.execute(
        "INSERT INTO specialite_fts(denomination, substances, cis) "
        "SELECT s.denomination, COALESCE((SELECT group_concat(substance, ' ') FROM "
        "(SELECT DISTINCT substance FROM composition c WHERE c.cis = s.cis)), ''), s.cis "
        "FROM specialite s"
    )
    source_date = _source_date(last_modified)
    con.executemany(
        "INSERT INTO meta VALUES (?,?)",
        [
            ("schema_version", str(SCHEMA_VERSION)),
            ("source_date", source_date),
            ("built_at", datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")),
        ],
    )
    con.commit()
    try:
        _check_floors(con, {**DEFAULT_FLOORS, **(floors or {})})
    except FormatError:
        con.close()
        os.remove(db_path)
        raise
    con.execute("VACUUM")
    con.close()

    with open(db_path, "rb") as f:
        raw = f.read()
    info = {
        "schema_version": SCHEMA_VERSION,
        "source_date": source_date,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size": len(raw),
    }
    with open(os.path.join(out_dir, "bdpm.json"), "w", encoding="utf-8") as f:
        json.dump(info, f)
    for name, ignored in stats.items():
        print(f"{name}: {len(parsed[name])} rows, {ignored} ignored")
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    ap.add_argument("--source-dir")
    args = ap.parse_args()
    try:
        info = build(args.out, args.source_dir)
    except FormatError as e:
        sys.exit(str(e))
    print(json.dumps(info))


if __name__ == "__main__":
    main()
