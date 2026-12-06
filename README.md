# Parking Fines Pipeline

A Python pipeline that validates a month of parking fine (Penalty Charge Notice) records from a JSON feed, rejects bad records with a reason, and produces a per-zone summary of fines issued and money collected.

## Business problem

A council's Parking Services Manager needs to know, for each enforcement zone, how many fines were issued, how many have been paid, how much was charged and how much has been collected. The feed from the enforcement system contains malformed records, which must be excluded from the figures and returned to the supplier with a reason.

## How it works

```
data/pcns_november.json
        │
        ▼
  read (json.load) ──► validate each record ──► valid fines ──► per-zone summary
                              │                                      │
                              ▼                                      ▼
                     rejected_pcns.csv              zone_summary.csv, run_summary.json
```

1. **Read** the nested JSON feed (a list of records with nested `charge` and `payment` objects).
2. **Validate** each record against nine ordered rules. The first rule a record fails becomes its reject reason.
3. **Collect** the valid records as `ValidFine` dataclasses and aggregate them per zone.
4. **Write** the zone summary, the rejects and a run summary, with logging throughout.

## Validation rules

| # | Rule | Reject reason |
|---|---|---|
| 1 | `pcn_id` missing, null or blank | `missing pcn_id` |
| 2 | `pcn_id` already seen earlier in the file | `duplicate pcn_id` |
| 3 | `issued` missing or not `YYYY-MM-DD` | `invalid issued date` |
| 4 | `issued` outside the reporting month | `outside reporting month` |
| 5 | `zone` missing, null or blank | `missing zone` |
| 6 | `zone` (normalised) not a known zone | `unknown zone` |
| 7 | charge amount missing, non-numeric or not an allowed tariff | `invalid charge` |
| 8 | payment amount missing, non-numeric, ≤ 0 or above the charge | `invalid payment amount` |
| 9 | payment date missing, invalid or before the issue date | `invalid payment date` |

A `null` payment means the fine is unpaid. These records are valid and count towards fines issued and total charged.

## Outputs

| File | Contents |
|---|---|
| `output/zone_summary.csv` | One row per zone: `fines_issued`, `fines_paid`, `total_charged`, `total_collected`, `collection_rate_pct`, sorted by amount collected |
| `output/rejected_pcns.csv` | Every rejected record with its reason, in file order |
| `output/run_summary.json` | Records read, valid and rejected, plus overall totals charged and collected |

## Results (November 2026 feed)

- **26** records read, **11** valid, **15** rejected
- **£690.00** charged and **£320.00** collected across four zones
- Station had the highest collection rate (**70.6%**) and Hospital the lowest (**20.8%**)

## Design decisions

- **Decimal for money.** The feed sends amounts as strings, which are parsed with `Decimal` to avoid floating-point rounding errors.
- **Single-purpose validators.** Each helper checks one field, returns its clean value or raises `ValueError` with the reason, so the rule order is visible in one place.
- **Input never mutated.** Validators read from the raw record and return new values, so the source data stays unchanged.
- **Explicit handling of missing data.** A missing key, a `null` value and a blank string are each handled before parsing, including `None` in nested objects.
- **Configuration as constants.** Allowed zones, allowed tariffs and the reporting window live at the top of `validation.py`, separate from the logic.

## Project structure

```
parking-fines/
├── data/pcns_november.json
├── parking_fines/
│   ├── __init__.py
│   ├── pipeline.py       # read, aggregate, write, logging
│   └── validation.py     # validation rules and ValidFine dataclass
├── tests/test_validation.py
├── output/
└── pyproject.toml
```

## Setup and run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest ruff
python -m parking_fines.pipeline
```

## Testing and quality

```bash
pytest          # validation tests: valid unpaid fine, payment before issue date, missing charge amount
ruff check .
ruff format --check .
```

## Limitations and future improvements

- The reporting month is fixed in constants. It could be passed as a command-line argument or a config file.
- Rejected records keep only the ID and reason. Writing the full raw record would make supplier follow-up easier.
- Add a Parquet output of the zone summary for downstream analytics.
- Add tests for every validation rule, plus an end-to-end test of the output files.
