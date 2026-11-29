from pathlib import Path

from pyspark.sql import SparkSession


project_root = Path(__file__).resolve().parents[1]
events_path = project_root / "data" / "raw" / "events.csv"

spark = (
    SparkSession.builder
    .appName("LearnSpark")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

try:
    df = spark.read.csv(
        str(events_path),
        header=True,
        inferSchema=False,
    )

    print(f"Rows: {df.count()}")
    print(f"Columns: {df.columns}")
    df.printSchema()

    print("Event counts:")
    (
        df.groupBy("event")
        .count()
        .orderBy("count", ascending=False)
        .show(truncate=False)
    )

finally:
    spark.stop()