import csv
import json
import logging
from decimal import Decimal
from pathlib import Path

from parking_fines.validation import validation

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s, %(levelname)s, %(message)s"
)

logger = logging.getLogger(__name__)


def summary(validated_rows):
    counts = {}

    for row in validated_rows:
        zone = row.zone

        if zone not in counts:
            counts[zone] = {
                "fines_issued": 0,
                "fines_paid": 0,
                "total_charged": Decimal("0.00"),
                "total_collected": Decimal("0.00"),
            }

        counts[zone]["fines_issued"] += 1
        counts[zone]["total_charged"] += row.charge

        if row.paid_amount is not None:
            counts[zone]["fines_paid"] += 1
            counts[zone]["total_collected"] += row.paid_amount

    for zone, value in counts.items():
        collection_rate = round(
            value["total_collected"] / value["total_charged"] * 100, 1
        )
        value["collection_rate_pct"] = collection_rate

    counts = sorted(
        counts.items(), key=lambda pair: pair[1]["total_collected"], reverse=True
    )

    return counts


def read_file(path, seen):
    rows_in = 0
    rows_rejected = 0
    rows_cleaned = 0
    cleaned = []
    rejects = []

    with open(path, encoding="utf-8") as f:
        records = json.load(f)

        for row in records:
            rows_in += 1

            try:
                record = validation(row, seen)

            except ValueError as e:
                reason = str(e)
                pcn_id = (row.get("pcn_id") or "").strip()
                rejects.append({"pcn_id": pcn_id, "reason": reason})
                rows_rejected += 1
                logger.info("Rejected PCN %s: %s", pcn_id, reason)

            else:
                cleaned.append(record)
                rows_cleaned += 1

    assert rows_in == rows_rejected + rows_cleaned, (
        f"Assertion failed: rows do not match: "
        f"rows_in: {rows_in}, rejected: {rows_rejected}, "
        f"cleaned: {rows_cleaned}"
    )

    return cleaned, rejects, rows_in, rows_rejected, rows_cleaned


def write_run_summary(path, rows_in, rows_cleaned, rows_rejected, counts):
    run_summary = {}

    run_summary["records_read"] = rows_in
    run_summary["valid"] = rows_cleaned
    run_summary["rejected"] = rows_rejected
    run_summary["total_charged"] = str(
        sum(values["total_charged"] for zone, values in counts)
    )
    run_summary["total_collected"] = str(
        sum(values["total_collected"] for zone, values in counts)
    )

    with open(path, "w", encoding="utf-8") as f:
        json.dump(run_summary, f, indent=4)


def write_rejected(path, rejects):
    with open(path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["pcn_id", "reason"]
        reject_writer = csv.DictWriter(f, fieldnames=fieldnames)
        reject_writer.writeheader()
        reject_writer.writerows(rejects)

    return len(rejects)


def write_zone_summary(path, counts):
    with open(path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "zone",
            "fines_issued",
            "fines_paid",
            "total_charged",
            "total_collected",
            "collection_rate_pct",
        ]
        clean_writer = csv.DictWriter(f, fieldnames=fieldnames)
        clean_writer.writeheader()
        clean_writer.writerows({"zone": zone, **values} for zone, values in counts)


def main():
    logger.info("run started")

    Path("output").mkdir(parents=True, exist_ok=True)

    seen = set()

    cleaned, rejects, rows_in, rows_rejected, rows_cleaned = read_file(
        "data/pcns_november.json", seen
    )
    logger.info(
        "read %s rows, cleaned %s rows, rejected %s rows",
        rows_in,
        rows_cleaned,
        rows_rejected,
    )

    counts = summary(cleaned)
    logger.info("Preparing fine summary")

    write_run_summary(
        "output/run_summary.json", rows_in, rows_cleaned, rows_rejected, counts
    )
    logger.info("wrote fine summary to output/run_summary.json")

    write_rejected("output/rejected_pcns.csv", rejects)
    logger.info("wrote %s rows to output/rejected_pcns.csv", len(rejects))

    write_zone_summary("output/zone_summary.csv", counts)
    logger.info("Wrote %s zones to output/zone_summary.csv", len(counts))

    logger.info("run finished")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("run failed")
        raise
