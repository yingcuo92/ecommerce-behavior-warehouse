#!/usr/bin/env python3
"""Create a reproducible date-window sample from events.csv."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


CHINA_TIMEZONE = timezone(timedelta(hours=8), name="Asia/Shanghai")


def parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "Date must use YYYY-MM-DD format"
        ) from error


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=project_root / "data" / "raw",
        help="Directory containing raw CSV files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "data" / "sample",
        help="Directory for the generated sample.",
    )
    parser.add_argument(
        "--start-date",
        type=parse_date,
        default=date(2015, 5, 3),
        help="First UTC+8 date in the sample, formatted YYYY-MM-DD.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of consecutive UTC+8 dates in the sample.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=project_root / "data" / "interim" / "sample_profile.json",
        help="Optional sample metadata output.",
    )
    parser.add_argument(
        "--skip-category-tree",
        action="store_true",
        help="Do not copy category_tree.csv into the sample directory.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.days <= 0:
        raise ValueError("--days must be greater than zero")

    raw_dir = args.raw_dir.resolve()
    output_dir = args.output_dir.resolve()
    events_path = raw_dir / "events.csv"
    category_path = raw_dir / "category_tree.csv"
    if not events_path.exists():
        raise FileNotFoundError(events_path)

    end_date_exclusive = args.start_date + timedelta(days=args.days)
    sample_name = (
        f"events_sample_{args.start_date.isoformat()}_{args.days}d.csv"
    )
    sample_path = output_dir / sample_name
    temporary_path = output_dir / f".{sample_name}.tmp"
    output_dir.mkdir(parents=True, exist_ok=True)

    event_counts: Counter[str] = Counter()
    visitor_ids: set[int] = set()
    item_ids: set[int] = set()
    transaction_ids: set[int] = set()
    total_rows = 0
    invalid_rows = 0

    try:
        with events_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames is None:
                raise ValueError("events.csv has no header")

            expected_columns = [
                "timestamp",
                "visitorid",
                "event",
                "itemid",
                "transactionid",
            ]
            if reader.fieldnames != expected_columns:
                raise ValueError(
                    "Unexpected events.csv header: "
                    + ", ".join(reader.fieldnames)
                )

            with temporary_path.open("w", encoding="utf-8", newline="") as target:
                writer = csv.DictWriter(target, fieldnames=expected_columns)
                writer.writeheader()

                for row in reader:
                    try:
                        timestamp_ms = int(row["timestamp"])
                        event_date = datetime.fromtimestamp(
                            timestamp_ms / 1000,
                            CHINA_TIMEZONE,
                        ).date()
                    except (TypeError, ValueError):
                        invalid_rows += 1
                        continue

                    if not (args.start_date <= event_date < end_date_exclusive):
                        continue

                    writer.writerow(row)
                    total_rows += 1
                    event_counts[row["event"]] += 1
                    visitor_ids.add(int(row["visitorid"]))
                    item_ids.add(int(row["itemid"]))
                    if row["transactionid"]:
                        transaction_ids.add(int(row["transactionid"]))
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    required_events = {"view", "addtocart", "transaction"}
    missing_events = required_events - set(event_counts)
    if missing_events:
        temporary_path.unlink(missing_ok=True)
        raise ValueError(
            "The selected window is missing event types: "
            + ", ".join(sorted(missing_events))
        )

    temporary_path.replace(sample_path)
    if not args.skip_category_tree and category_path.exists():
        shutil.copy2(category_path, output_dir / "category_tree.csv")

    metadata = {
        "source": str(events_path),
        "sample": str(sample_path),
        "sample_size_bytes": sample_path.stat().st_size,
        "start_date_utc8": args.start_date.isoformat(),
        "end_date_exclusive_utc8": end_date_exclusive.isoformat(),
        "days": args.days,
        "rows": total_rows,
        "invalid_source_rows": invalid_rows,
        "event_counts": dict(event_counts.most_common()),
        "distinct_visitors": len(visitor_ids),
        "distinct_items": len(item_ids),
        "distinct_transactions": len(transaction_ids),
    }
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Sample: {sample_path}")
    print(f"Rows: {total_rows:,}")
    print(
        "Events: "
        + ", ".join(
            f"{event}={count:,}" for event, count in event_counts.most_common()
        )
    )
    print(f"Distinct visitors: {len(visitor_ids):,}")
    print(f"Distinct items: {len(item_ids):,}")
    print(f"Metadata: {args.json_output.resolve()}")


if __name__ == "__main__":
    main()
