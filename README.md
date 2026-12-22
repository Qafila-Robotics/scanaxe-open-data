# ScanAxe open data

Open company data for testing ScanAxe. The company files hold no phones, emails, addresses, coordinates or
people. `data/people/` is the one exception: the names and roles of living public executives (CEO, founder,
chair) of businesses, as published on Wikidata (CC0), for local tests only. They are not your connections:
import them with a basis other than `connected`; ScanAxe's strict compliance default blocks cold outreach.

| File | Source | Licence |
|---|---|---|
| `data/world/<CC>.tsv.gz` (`GCC` holds AE, SA, QA, KW, BH and OM) | OpenStreetMap extracts from Geofabrik | © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| `data/new/<CC>.tsv.gz` | Places the latest run found that the run before it did not have (matched by `@id`; on the first run, places first mapped in the last 90 days) | © OpenStreetMap contributors, ODbL 1.0 |
| `data/new-companies/GB.csv.gz` | Active UK companies incorporated in the 45 days before the monthly Companies House snapshot (number, name, category, date, SIC codes, post town) | Companies House free company data product, Crown copyright; Companies House imposes no rules on reuse of the public register |
| `data/wikidata/world-companies.csv.gz` | Wikidata Query Service | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

Each OpenStreetMap row ends with `@id`, `@version` and `@timestamp` (the object's last edit, UTC). A newly mapped
place is not always a newly opened one: mapping can come later than the opening.

The OpenStreetMap files are a derived database under the ODbL. Keep the credit
"© OpenStreetMap contributors" with any copy, and share any changed version under the same licence.

## Excluded countries
Iran (IR) and Cuba (CU) are not published, for sanctions: they are left out of `countries.tsv`, the
Wikidata queries, and any multi-country extract (`scripts/osm_extract.py`, `EXCLUDED`).

## Checks and manifest

Before a data commit on the **world**/**commit-run** path, and in **uk-new** once its workflow
step lands (`data/people/` and its workflow are deliberately not covered), `scripts/check_data.py` checks each new file against the one
it replaces and fails the run on: a changed header, a row count more than 30% up or down (derived
`data/new/` files are exempt from the count check, their size swings by design), any Iran or Cuba
row, or a personal-looking column (email, phone, address, coordinates, officer, ...). It then
writes `data/manifest.json`: the run date and, per file, its path, row count, sha256 and source.
Entries for datasets a run did not touch are kept, so the manifest starts with the next run and
fills in as each dataset refreshes. Tests: `python3 scripts/test_check_data.py`.

Python packages are pinned with hashes in `requirements.txt` and installed with
`pip install --require-hashes --no-deps -r requirements.txt`. Workflow dispatch inputs reach shell
steps only through `env:` variables, never inline.

## Proposal: large files as Release assets (not done)

`data/world/` is most of this repository's size and every refresh rewrites it in Git history.
Proposal for a later change: publish each run's data files as GitHub Release assets (one release per
run, `data/manifest.json` in the repo pointing at the asset names and sha256 values), and keep only
the manifest, scripts and queries in Git. That keeps clones small and makes each run downloadable as
one bundle, at the cost of raw-file URLs changing to release-asset URLs, so ScanAxe's import docs
would need updating in the same change. Nothing has been moved yet.

## Refresh

Actions → **world** → Run workflow (optionally `only` with a few codes from `countries.tsv`). Each country's
OpenStreetMap extract is downloaded from Geofabrik and filtered by `scripts/osm_extract.py`; Wikidata is asked
one country at a time with pauses.

## Use in ScanAxe

```sh
cd infra/local
curl -L -o data/QA.tsv.gz https://raw.githubusercontent.com/Qafila-Robotics/scanaxe-open-data/main/data/world/GCC.tsv.gz
gunzip -f data/QA.tsv.gz
docker compose exec api php artisan companies:import /data/QA.tsv --format=osm --workspace=<name> --icp-only
```
