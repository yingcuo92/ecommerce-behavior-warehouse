import csv
from datetime import datetime,timedelta,timezone
from pathlib import Path
project_root = Path(__file__).resolve().parents[1]
events_path = project_root / "data" / "raw" / "events.csv"
china_timezone = timezone(timedelta(hours=8))
with open(events_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    print(reader.fieldnames)
    events_counts = {}
    row_count = 0
    min_timestamp = None
    max_timestamp = None
    visitor_ids = set()
    item_ids = set()
    missing_counts = {
        "timestamp": 0,
        "visitorid": 0,
        "event": 0,
        "itemid": 0,
        "transactionid": 0,
    }
    for row in reader:
        row_count += 1
        event = row["event"]
        if event not in events_counts:
            events_counts[event] = 0
        events_counts[event] += 1
        timestamp = int(row["timestamp"])
        if min_timestamp is None or timestamp < min_timestamp:
            min_timestamp = timestamp
        if max_timestamp is None or timestamp > max_timestamp:
            max_timestamp = timestamp
        visitor_ids.add(int(row["visitorid"]))
        item_ids.add(int(row["itemid"]))
        for column in missing_counts:
            if row[column] == "":
                missing_counts[column] += 1
    min_time = datetime.fromtimestamp(
        min_timestamp / 1000,
        china_timezone,
    )
    max_time = datetime.fromtimestamp(
        max_timestamp / 1000,
        china_timezone,
    )
    print(row_count)
    print(events_counts)
    print(min_timestamp)
    print(max_timestamp)
    print(len(visitor_ids))
    print(len(item_ids))
    print(missing_counts)
    print(min_time)
    print(max_time)