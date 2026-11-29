"""Load RetailRocket events into a date-partitioned ODS Parquet dataset."""

import os
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_unixtime, to_date


project_root = Path(__file__).resolve().parents[1]
events_path = project_root / "data" / "raw" / "events.csv"
ods_path = project_root / "data" / "processed" / "ods" / "events"
hadoop_home = project_root / ".tools" / "hadoop-3.3.6"

# 让 Windows Spark 找到 Hadoop 目录权限工具
os.environ["HADOOP_HOME"] = str(hadoop_home)
os.environ["hadoop.home.dir"] = str(hadoop_home)
os.environ["PATH"] = (
    str(hadoop_home / "bin")
    + os.pathsep
    + os.environ.get("PATH", "")
)

spark = (
    SparkSession.builder
    .appName("LoadEventsOds")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")
spark.conf.set("spark.sql.session.timeZone", "Asia/Shanghai")

# 1. 读取原始 CSV
df = spark.read.csv(
    str(events_path),
    header=True,
    inferSchema=False,
)

print(f"Spark version: {spark.version}", flush=True)
print(f"Columns: {df.columns}", flush=True)
print(f"Rows: {df.count()}", flush=True)

df.show(5, truncate=False)

# 2. 查看交易记录样本
transactions = df.filter(df["event"] == "transaction")
print("Transaction sample:", flush=True)
transactions.show(5, truncate=False)

# 3. 按行为类型统计
event_counts = df.groupBy("event").count()
print("Event counts:", flush=True)
event_counts.show()

# 4. 将时间戳转换为 UTC+8 日期分区字段
timestamp_df = df.withColumn(
    "timestamp",
    col("timestamp").cast("long"),
)

dated_df = timestamp_df.withColumn(
    "dt",
    to_date(from_unixtime(col("timestamp") / 1000)),
)

print("ODS source sample:", flush=True)
dated_df.show(5, truncate=False)

# 5. 按 dt 重分区并写入 ODS Parquet
(
    dated_df
    .repartition(4, "dt")
    .write
    .mode("overwrite")
    .partitionBy("dt")
    .parquet(str(ods_path))
)

# 6. 重新读取 ODS，验证写入结果
ods_df = spark.read.parquet(str(ods_path))

ods_row_count = ods_df.count()
print(f"ODS rows: {ods_row_count}", flush=True)
print(f"ODS columns: {ods_df.columns}", flush=True)

(
    ods_df
    .orderBy("dt", "timestamp")
    .show(5, truncate=False)
)

if ods_row_count != 2_756_101:
    raise RuntimeError(
        f"ODS row count mismatch: expected 2756101, got {ods_row_count}"
    )

spark.stop()
print("Spark stopped", flush=True)