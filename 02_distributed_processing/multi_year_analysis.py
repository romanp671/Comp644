
from pathlib import Path
import csv

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Project folder and output location
BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results"
RESULTS.mkdir(exist_ok=True)

spark = (
    SparkSession.builder
    .appName("COMP644_Traffic_Crash_Analysis")
    .master("local[2]")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")


def load_csv(filename):
    path = BASE / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    df = spark.read.option("header", True).csv(str(path))

    # Remove unnecessary spaces from column names
    for column in df.columns:
        cleaned = column.strip().lstrip("\ufeff")
        if column != cleaned:
            df = df.withColumnRenamed(column, cleaned)

    return df


summary = []

try:
    for year in [2024, 2025, 2026]:
        print(f"\nProcessing {year}...")

        crashes = load_csv(f"crashes_{year}.csv")
        parties = load_csv(f"parties_{year}.csv")

        # Standardize the collision identifier
        if "Collision Id" in crashes.columns:
            crashes = crashes.withColumnRenamed(
                "Collision Id", "CollisionId"
            )

        required = [
            "CollisionId",
            "NumberInjured",
            "NumberKilled"
        ]

        missing = [c for c in required if c not in crashes.columns]
        if missing:
            raise ValueError(f"{year}: Missing columns {missing}")

        # Safely convert injury and fatality counts to numbers
        crashes = (
            crashes
            .withColumn(
                "injured_n",
                F.expr("try_cast(trim(NumberInjured) as int)")
            )
            .withColumn(
                "killed_n",
                F.expr("try_cast(trim(NumberKilled) as int)")
            )
        )

        # Classify known outcomes
        crashes = crashes.withColumn(
            "injury_fatal",
            F.when(
                (F.col("injured_n") > 0) |
                (F.col("killed_n") > 0), 1
            )
            .when(
                F.col("injured_n").isNotNull() &
                F.col("killed_n").isNotNull(), 0
            )
            .otherwise(F.lit(None).cast("int"))
        )

        # Check why some crash outcomes are unknown
        missing_check = crashes.agg(
            F.sum(
                F.col("injured_n").isNull().cast("int")
            ).alias("missing_injured"),

            F.sum(
                F.col("killed_n").isNull().cast("int")
            ).alias("missing_killed"),

            F.sum(
                (
                    F.col("injured_n").isNull() &
                    F.col("killed_n").isNull()
                ).cast("int")
            ).alias("both_missing")
        )

        print("Missing injury/fatality data:")
        missing_check.show(truncate=False)

        stats = crashes.agg(
            F.count("*").alias("crashes"),
            F.countDistinct("CollisionId").alias("unique_ids"),
            F.sum(
                F.when(F.col("injury_fatal") == 1, 1)
                .otherwise(0)
            ).alias("injury_fatal_crashes"),
            F.sum(
                F.when(F.col("injury_fatal").isNull(), 1)
                .otherwise(0)
            ).alias("unknown_outcomes")
        ).first().asDict()

        party_count = parties.count()

        known = stats["crashes"] - stats["unknown_outcomes"]
        rate = (
            round(100 * stats["injury_fatal_crashes"] / known, 2)
            if known else None
        )

        summary.append({
            "year": year,
            "crashes": stats["crashes"],
            "unique_collision_ids": stats["unique_ids"],
            "parties": party_count,
            "injury_fatal_crashes": stats["injury_fatal_crashes"],
            "unknown_outcomes": stats["unknown_outcomes"],
            "injury_fatal_rate_pct": rate
        })

        print(
            f"Crashes: {stats['crashes']:,} | "
            f"Parties: {party_count:,} | "
            f"Injury/fatal rate: {rate}%"
        )

    # Save results for the presentation
    output = RESULTS / "data_summary.csv"

    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)

    print("\nANALYSIS COMPLETED")
    print(f"Results saved to: {output}")

finally:
    spark.stop()
