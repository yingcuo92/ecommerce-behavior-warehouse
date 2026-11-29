#!/usr/bin/env python3
"""Profile the RetailRocket e-commerce event data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sqlite3
import tempfile
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


REQUIRED_EVENT_COLUMNS = {
    "timestamp",
    "visitorid",
    "event",
    "itemid",
    "transactionid",
}
CHINA_TIMEZONE = timezone(timedelta(hours=8), name="Asia/Shanghai")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_physical_lines(path: Path) -> int:
    """Count newline-delimited records, including the CSV header."""
    count = 0
    last_byte = b""
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8 * 1024 * 1024), b""):
            count += chunk.count(b"\n")
            if chunk:
                last_byte = chunk[-1:]
    if path.stat().st_size > 0 and last_byte != b"\n":
        count += 1
    return count


def format_timestamp(timestamp_ms: int, tz) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=tz).isoformat()


def percent(part: int, total: int) -> str:
    return f"{(part / total * 100):.2f}%" if total else "0.00%"


def profile_events(events_path: Path) -> dict:
    event_counts: Counter[str] = Counter()
    missing_counts: Counter[str] = Counter()
    transaction_missing_by_event: Counter[str] = Counter()
    transaction_present_by_event: Counter[str] = Counter()
    visitor_ids: set[int] = set()
    item_ids: set[int] = set()
    transaction_ids: set[int] = set()

    total_rows = 0
    valid_rows = 0
    malformed_rows = 0
    invalid_timestamp_rows = 0
    invalid_visitor_rows = 0
    invalid_item_rows = 0
    invalid_transaction_rows = 0
    min_timestamp: int | None = None
    max_timestamp: int | None = None

    temp_db_path = Path(tempfile.gettempdir()) / (
        f"retailrocket-event-keys-{os.getpid()}.sqlite3"
    )
    if temp_db_path.exists():
        temp_db_path.unlink()

    connection = sqlite3.connect(temp_db_path)
    connection.execute("PRAGMA journal_mode = OFF")
    connection.execute("PRAGMA synchronous = OFF")
    connection.execute(
        """
        CREATE TABLE event_keys (
            timestamp TEXT NOT NULL,
            visitorid TEXT NOT NULL,
            event TEXT NOT NULL,
            itemid TEXT NOT NULL,
            transactionid TEXT NOT NULL,
            occurrences INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (
                timestamp,
                visitorid,
                event,
                itemid,
                transactionid
            )
        ) WITHOUT ROWID
        """
    )

    batch: list[tuple[str, str, str, str, str]] = []
    batch_size = 20_000

    try:
        with events_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None:
                raise ValueError("events.csv has no header")

            missing_headers = REQUIRED_EVENT_COLUMNS - set(reader.fieldnames)
            if missing_headers:
                missing_text = ", ".join(sorted(missing_headers))
                raise ValueError(f"events.csv is missing columns: {missing_text}")

            for row in reader:
                total_rows += 1
                if any(row.get(column) is None for column in REQUIRED_EVENT_COLUMNS):
                    malformed_rows += 1
                    continue

                for column in REQUIRED_EVENT_COLUMNS:
                    if row[column].strip() == "":
                        missing_counts[column] += 1

                timestamp_raw = row["timestamp"].strip()
                visitor_raw = row["visitorid"].strip()
                event_raw = row["event"].strip()
                item_raw = row["itemid"].strip()
                transaction_raw = row["transactionid"].strip()

                if event_raw:
                    event_counts[event_raw] += 1
                if transaction_raw:
                    transaction_present_by_event[event_raw] += 1
                else:
                    transaction_missing_by_event[event_raw] += 1

                try:
                    timestamp_ms = int(timestamp_raw)
                    if min_timestamp is None or timestamp_ms < min_timestamp:
                        min_timestamp = timestamp_ms
                    if max_timestamp is None or timestamp_ms > max_timestamp:
                        max_timestamp = timestamp_ms
                except ValueError:
                    invalid_timestamp_rows += 1
                    timestamp_ms = None

                try:
                    visitor_id = int(visitor_raw)
                    visitor_ids.add(visitor_id)
                except ValueError:
                    invalid_visitor_rows += 1

                try:
                    item_id = int(item_raw)
                    item_ids.add(item_id)
                except ValueError:
                    invalid_item_rows += 1

                if transaction_raw:
                    try:
                        transaction_ids.add(int(transaction_raw))
                    except ValueError:
                        invalid_transaction_rows += 1

                if timestamp_ms is not None:
                    valid_rows += 1

                batch.append(
                    (
                        timestamp_raw,
                        visitor_raw,
                        event_raw,
                        item_raw,
                        transaction_raw,
                    )
                )
                if len(batch) >= batch_size:
                    connection.executemany(
                        """
                        INSERT INTO event_keys (
                            timestamp,
                            visitorid,
                            event,
                            itemid,
                            transactionid,
                            occurrences
                        )
                        VALUES (?, ?, ?, ?, ?, 1)
                        ON CONFLICT (
                            timestamp,
                            visitorid,
                            event,
                            itemid,
                            transactionid
                        ) DO UPDATE SET
                            occurrences = occurrences + 1
                        """,
                        batch,
                    )
                    batch.clear()

            if batch:
                connection.executemany(
                    """
                    INSERT INTO event_keys (
                        timestamp,
                        visitorid,
                        event,
                        itemid,
                        transactionid,
                        occurrences
                    )
                    VALUES (?, ?, ?, ?, ?, 1)
                    ON CONFLICT (
                        timestamp,
                        visitorid,
                        event,
                        itemid,
                        transactionid
                    ) DO UPDATE SET
                        occurrences = occurrences + 1
                    """,
                    batch,
                )
                batch.clear()

        connection.commit()
        distinct_event_keys = connection.execute(
            "SELECT COUNT(*) FROM event_keys"
        ).fetchone()[0]

        duplicate_rows = total_rows - distinct_event_keys
        duplicate_by_event = dict(
            connection.execute(
                """
                SELECT event, SUM(occurrences - 1) AS duplicate_rows
                FROM event_keys
                WHERE occurrences > 1
                GROUP BY event
                ORDER BY duplicate_rows DESC
                """
            ).fetchall()
        )
        shanghai = CHINA_TIMEZONE

        result = {
            "file": events_path.name,
            "file_size_bytes": events_path.stat().st_size,
            "file_sha256": sha256_file(events_path),
            "total_data_rows": total_rows,
            "valid_timestamp_rows": valid_rows,
            "malformed_rows": malformed_rows,
            "invalid_timestamp_rows": invalid_timestamp_rows,
            "invalid_visitor_rows": invalid_visitor_rows,
            "invalid_item_rows": invalid_item_rows,
            "invalid_transaction_rows": invalid_transaction_rows,
            "distinct_event_keys": distinct_event_keys,
            "duplicate_event_rows": duplicate_rows,
            "duplicate_event_rows_by_event": duplicate_by_event,
            "event_counts": dict(event_counts.most_common()),
            "missing_counts": dict(missing_counts),
            "distinct_visitors": len(visitor_ids),
            "distinct_items": len(item_ids),
            "distinct_transactions": len(transaction_ids),
            "transactionid_present_by_event": dict(
                transaction_present_by_event.most_common()
            ),
            "transactionid_missing_by_event": dict(
                transaction_missing_by_event.most_common()
            ),
            "min_timestamp_ms": min_timestamp,
            "max_timestamp_ms": max_timestamp,
            "min_timestamp_utc": (
                format_timestamp(min_timestamp, timezone.utc)
                if min_timestamp is not None
                else None
            ),
            "max_timestamp_utc": (
                format_timestamp(max_timestamp, timezone.utc)
                if max_timestamp is not None
                else None
            ),
            "min_timestamp_shanghai": (
                format_timestamp(min_timestamp, shanghai)
                if min_timestamp is not None
                else None
            ),
            "max_timestamp_shanghai": (
                format_timestamp(max_timestamp, shanghai)
                if max_timestamp is not None
                else None
            ),
        }
        if min_timestamp is not None and max_timestamp is not None:
            result["time_span_days"] = round(
                (max_timestamp - min_timestamp) / 1000 / 86400,
                2,
            )
        return result
    finally:
        connection.close()
        if temp_db_path.exists():
            temp_db_path.unlink()


def profile_category_tree(category_path: Path) -> dict:
    total_rows = 0
    missing_parent_rows = 0
    malformed_rows = 0
    category_ids: set[int] = set()
    parent_ids: set[int] = set()

    with category_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        expected = {"categoryid", "parentid"}
        if reader.fieldnames is None or not expected.issubset(reader.fieldnames):
            raise ValueError("category_tree.csv has an unexpected header")

        for row in reader:
            total_rows += 1
            category_raw = (row.get("categoryid") or "").strip()
            parent_raw = (row.get("parentid") or "").strip()
            if not category_raw:
                malformed_rows += 1
                continue
            try:
                category_ids.add(int(category_raw))
            except ValueError:
                malformed_rows += 1
            if not parent_raw:
                missing_parent_rows += 1
                continue
            try:
                parent_ids.add(int(parent_raw))
            except ValueError:
                malformed_rows += 1

    return {
        "file": category_path.name,
        "file_size_bytes": category_path.stat().st_size,
        "data_rows": total_rows,
        "distinct_categories": len(category_ids),
        "distinct_parent_ids": len(parent_ids),
        "root_category_rows": missing_parent_rows,
        "malformed_rows": malformed_rows,
        "leaf_categories": len(category_ids - parent_ids),
    }


def supplementary_file_summary(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        header = next(csv.reader(file), [])
    return {
        "file": path.name,
        "file_size_bytes": path.stat().st_size,
        "physical_lines_including_header": count_physical_lines(path),
        "header": header,
    }


def render_markdown(report: dict) -> str:
    events = report["events"]
    categories = report["category_tree"]
    properties = report["item_properties"]
    generated_at = report["generated_at_shanghai"]

    event_rows = "\n".join(
        f"| {event} | {count:,} | {percent(count, events['total_data_rows'])} |"
        for event, count in events["event_counts"].items()
    )
    transaction_rows = "\n".join(
        "| {event} | {rows:,} | {present:,} | {missing:,} |".format(
            event=event,
            rows=count,
            present=events["transactionid_present_by_event"].get(event, 0),
            missing=events["transactionid_missing_by_event"].get(event, 0),
        )
        for event, count in events["event_counts"].items()
    )
    duplicate_event_rows = "\n".join(
        f"| {event} | {count:,} |"
        for event, count in events["duplicate_event_rows_by_event"].items()
    )
    missing_rows = "\n".join(
        f"| {column} | {events['missing_counts'].get(column, 0):,} |"
        for column in sorted(REQUIRED_EVENT_COLUMNS)
    )
    property_rows = "\n".join(
        "| {file} | {size:,} | {physical_lines_including_header:,} | {header} |".format(
            file=item["file"],
            size=item["file_size_bytes"],
            physical_lines_including_header=item[
                "physical_lines_including_header"
            ],
            header=", ".join(item["header"]),
        )
        for item in properties
    )

    return f"""# 电商行为数据画像

生成时间：{generated_at}

本报告由 `scripts/profile_events.py` 自动生成，用于在建模前确认数据规模、业务含义和主要质量问题。

## 数据文件

| 文件 | 大小（字节） | 物理行数（含表头） | 字段 |
|---|---:|---:|---|
| {events['file']} | {events['file_size_bytes']:,} | {events['total_data_rows'] + 1:,} | timestamp, visitorid, event, itemid, transactionid |
| {categories['file']} | {categories['file_size_bytes']:,} | {categories['data_rows'] + 1:,} | categoryid, parentid |
{property_rows}

> 物理行数按换行符统计。`events.csv` 和 `category_tree.csv` 的数据行数经过 CSV 解析确认。

## events.csv 总体情况

- 数据行数：{events['total_data_rows']:,}
- 不同用户数：{events['distinct_visitors']:,}
- 不同商品数：{events['distinct_items']:,}
- 不同交易号数：{events['distinct_transactions']:,}
- 时间范围（北京时间）：{events['min_timestamp_shanghai']} 至 {events['max_timestamp_shanghai']}
- 时间跨度：约 {events.get('time_span_days', 0):,} 天
- 完全相同业务键的重复行：{events['duplicate_event_rows']:,}
- 文件 SHA-256：`{events['file_sha256']}`

业务键暂定为：

```text
timestamp + visitorid + event + itemid + transactionid
```

## 行为分布

| event | 行数 | 占比 |
|---|---:|---:|
{event_rows}

## transactionid 与行为类型

| event | 行数 | 有 transactionid | 无 transactionid |
|---|---:|---:|---:|
{transaction_rows}

## 缺失和格式问题

| 字段 | 空值行数 |
|---|---:|
{missing_rows}

- CSV 字段数量异常：{events['malformed_rows']:,}
- 时间戳无法转换为整数：{events['invalid_timestamp_rows']:,}
- 用户编号无法转换为整数：{events['invalid_visitor_rows']:,}
- 商品编号无法转换为整数：{events['invalid_item_rows']:,}
- 交易号无法转换为整数：{events['invalid_transaction_rows']:,}

`transactionid` 为空不代表数据缺失，普通浏览和加购行为通常没有交易号。需要在行为类型维度下解释该字段。

## 重复记录分布

| event | 重复行数 |
|---|---:|
{duplicate_event_rows}

重复行按完整业务键判断：

```text
timestamp + visitorid + event + itemid + transactionid
```

## 商品类目

- 类目关系行数：{categories['data_rows']:,}
- 不同类目数：{categories['distinct_categories']:,}
- 不同父类目数：{categories['distinct_parent_ids']:,}
- 根类目行数：{categories['root_category_rows']:,}
- 叶子类目数：{categories['leaf_categories']:,}
- 格式异常行数：{categories['malformed_rows']:,}

## 初步结论

1. `events.csv` 可以作为用户行为事实表的来源，但需要进一步确认重复业务键的业务含义。
2. `timestamp` 为毫秒时间戳，后续应转换为日期和小时，用于分区及趋势分析。
3. 用户、商品、行为和交易信息能够支撑 PV、UV、行为漏斗、用户活跃和商品热度分析。
4. `item_properties` 文件较大，本次仅记录文件规模、表头和物理行数，字段解析留到后续数据探查阶段。
5. 完整数据和运行产物保存在本地，不上传公开 GitHub 仓库。

## 复现方式

```text
python scripts/profile_events.py
```
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-dir",
        type=Path,
        help="Directory containing the raw CSV files. Defaults to data/raw.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Markdown output path. Defaults to docs/data-profile.md.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        help="Optional JSON output path. Defaults to data/interim/events_profile.json.",
    )
    return parser.parse_args()


def main() -> None:
    started = time.perf_counter()
    project_root = Path(__file__).resolve().parents[1]
    args = parse_args()
    raw_dir = (args.raw_dir or project_root / "data" / "raw").resolve()
    output_path = (args.output or project_root / "docs" / "data-profile.md").resolve()
    json_output_path = (
        args.json_output
        or project_root / "data" / "interim" / "events_profile.json"
    ).resolve()

    events_path = raw_dir / "events.csv"
    category_path = raw_dir / "category_tree.csv"
    property_paths = sorted(raw_dir.glob("item_properties_part*.csv"))

    required_paths = [events_path, category_path]
    missing_paths = [str(path) for path in required_paths if not path.exists()]
    if missing_paths:
        raise FileNotFoundError(
            "Required data files are missing: " + ", ".join(missing_paths)
        )

    print(f"Profiling {events_path} ...")
    events_report = profile_events(events_path)
    print(f"Profiling {category_path} ...")
    category_report = profile_category_tree(category_path)
    property_report = []
    for path in property_paths:
        print(f"Counting physical lines in {path} ...")
        property_report.append(supplementary_file_summary(path))

    shanghai = CHINA_TIMEZONE
    report = {
        "generated_at_shanghai": datetime.now(shanghai).isoformat(timespec="seconds"),
        "source_directory": str(raw_dir),
        "events": events_report,
        "category_tree": category_report,
        "item_properties": property_report,
        "elapsed_seconds": round(time.perf_counter() - started, 2),
    }

    json_output_path.parent.mkdir(parents=True, exist_ok=True)
    json_output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_markdown(report), encoding="utf-8")

    print("\nProfile summary")
    print(f"  event rows: {events_report['total_data_rows']:,}")
    print(f"  event types: {len(events_report['event_counts'])}")
    print(f"  duplicate event rows: {events_report['duplicate_event_rows']:,}")
    print(f"  time range: {events_report['min_timestamp_shanghai']} -> "
          f"{events_report['max_timestamp_shanghai']}")
    print(f"  report: {output_path}")
    print(f"  JSON: {json_output_path}")
    print(f"  elapsed: {report['elapsed_seconds']} seconds")


if __name__ == "__main__":
    main()
