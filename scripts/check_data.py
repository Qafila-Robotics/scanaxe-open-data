"""Check freshly written data files before they are committed, and write the run manifest.

Usage: check_data.py [--manifest PATH] [--source TEXT] [!]NEW[=PREVIOUS] ...
Each NEW is a .csv/.tsv file, optionally gzipped. PREVIOUS is the file it replaces ('-' or omitted
when there is none); a leading '!' marks a derived file (data/new) whose row count may swing, so
only its schema, excluded-country and personal-column checks run. A run fails (exit 1, no manifest)
when a header differs from the previous file, the row count moves by more than 30%, a row is in
Iran or Cuba, or a column looks personal (email, phone, address, coordinates, officer, ...).
Standard library only. data/people is never passed to this script (DEC-P021 a).
"""
import csv
import gzip
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

EXCLUDED = {"IR", "CU", "IRAN", "CUBA"}
COUNTRY_COLS = {"country", "iso3166-1", "cc", "country_code", "countrycode"}
PERSONAL = {"email", "phone", "telephone", "mobile", "address", "postcode", "zipcode", "latitude",
            "longitude", "lat", "lon", "lng", "person", "officer", "director", "passport", "birth"}
SOURCES = [("data/world/", "OpenStreetMap extracts from Geofabrik (ODbL 1.0)"),
           ("data/new/", "OpenStreetMap extracts from Geofabrik, new places only (ODbL 1.0)"),
           ("data/wikidata/", "Wikidata Query Service (CC0 1.0)"),
           ("data/new-companies/", "Companies House free company data product")]


def read(path):
    """Return (header, row count, excluded-country rows) for a csv/tsv, gzipped or not."""
    opener = gzip.open if path.endswith(".gz") else open
    delim = "\t" if ".tsv" in path else ","
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        rows = csv.reader(f, delimiter=delim)
        header = next(rows, [])
        at = [i for i, h in enumerate(header) if h.strip().lower() in COUNTRY_COLS]
        count = bad = 0
        for row in rows:
            if not row:
                continue
            count += 1
            if any(i < len(row) and row[i].strip().upper() in EXCLUDED for i in at):
                bad += 1
    return header, count, bad


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_of(path, override):
    return override or next((s for prefix, s in SOURCES if path.startswith(prefix)), "unknown")


def check(spec, override):
    derived = spec.startswith("!")
    new, _, prev = spec.lstrip("!").partition("=")
    problems = []
    if os.path.basename(new).split(".")[0].upper() in EXCLUDED:
        problems.append(f"{new}: excluded country file")
    header, rows, bad = read(new)
    if not header or len(set(header)) != len(header):
        problems.append(f"{new}: missing or duplicated header columns")
    personal = [h for h in header if set(re.split(r"[^a-z]+", h.lower())) & PERSONAL]
    if personal:
        problems.append(f"{new}: personal-looking columns {personal}")
    if bad:
        problems.append(f"{new}: {bad} Iran/Cuba rows")
    if prev and prev != "-":
        old_header, old_rows, _ = read(prev)
        if header != old_header:
            problems.append(f"{new}: schema changed {old_header} -> {header}")
        if not derived and old_rows and abs(rows - old_rows) > 0.30 * old_rows:
            problems.append(f"{new}: rows {old_rows} -> {rows} (more than 30%)")
    entry = {"file": new, "rows": rows, "sha256": sha256(new), "source": source_of(new, override)}
    print(f"{new}: {rows} rows" + (f", previous {prev}" if prev else ", no previous file"))
    return entry, problems


def main(argv):
    manifest, override, specs = None, None, []
    it = iter(argv)
    for arg in it:
        if arg == "--manifest":
            manifest = next(it)
        elif arg == "--source":
            override = next(it)
        else:
            specs.append(arg)
    if not specs:
        raise SystemExit(__doc__)
    entries, problems = [], []
    for spec in specs:
        entry, found = check(spec, override)
        entries.append(entry)
        problems += found
    if problems:
        for p in problems:
            print(f"FAIL {p}", file=sys.stderr)
        return 1
    if manifest:
        kept = []
        if os.path.exists(manifest):  # keep entries for datasets this run did not touch
            kept = [e for e in json.load(open(manifest)).get("files", [])
                    if e["file"] not in {e["file"] for e in entries}]
        doc = {"date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
               "files": sorted(kept + entries, key=lambda e: e["file"])}
        with open(manifest, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"{manifest}: {len(doc['files'])} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
