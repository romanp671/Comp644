
from pathlib import Path
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "results" / "spark_pipeline"
OUTPUT.mkdir(parents=True, exist_ok=True)

spark = (
    SparkSession.builder
    .master("local[2]")
    .appName("COMP644_Collision_Pipeline")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")


def load_file(filename, year):
    path = BASE / filename

    if not path.exists():
        raise FileNotFoundError(path)

    df = spark.read.option("header", True).csv(str(path))

    # Standardize column names
    names = [c.strip().lstrip("\ufeff") for c in df.columns]
    df = df.toDF(*names)

    if "Collision Id" in df.columns:
        df = df.withColumnRenamed("Collision Id", "CollisionId")

    return (
        df.withColumn("year", F.lit(year))
          .withColumn("CollisionId", F.trim(F.col("CollisionId")))
    )


try:
    crash_files = []
    party_files = []

    for year in [2024, 2025, 2026]:
        crashes = load_file(f"crashes_{year}.csv", year)
        parties = load_file(f"parties_{year}.csv", year)

        crash_files.append(
            crashes.select(
                "year",
                "CollisionId",
                F.col("Collision Type Description").alias("collision_type"),
                "NumberInjured",
                "NumberKilled"
            )
        )

        party_files.append(
            parties.select("year", "CollisionId", "PartyId")
        )

    all_crashes = crash_files[0]
    all_parties = party_files[0]

    for df in crash_files[1:]:
        all_crashes = all_crashes.unionByName(df)

    for df in party_files[1:]:
        all_parties = all_parties.unionByName(df)

    party_summary = all_parties.groupBy(
        "year", "CollisionId"
    ).agg(
        F.count("*").alias("party_count"),
        F.countDistinct("PartyId").alias("unique_party_ids")
    )

    combined = all_crashes.join(
        party_summary,
        on=["year", "CollisionId"],
        how="left"
    )

    original_count = all_crashes.count()
    joined_count = combined.count()

    print("Original crashes:", original_count)
    print("Crashes after join:", joined_count)

    if original_count != joined_count:
        raise ValueError("Join changed the crash record count!")

    print("JOIN VALIDATION PASSED")

    type_counts = combined.groupBy(
        "year", "collision_type"
    ).agg(
        F.count("*").alias("crash_count")
    )

    window = Window.partitionBy("year").orderBy(
        F.desc("crash_count"),
        F.asc_nulls_last("collision_type")
    )

    ranked = type_counts.withColumn(
        "rank", F.row_number().over(window)
    )

    top_types = ranked.filter(F.col("rank") <= 5)

    print("\nTOP COLLISION TYPES BY YEAR")
    top_types.orderBy("year", "rank").show(15, truncate=False)

    top_types.coalesce(1).write.mode("overwrite") \
        .option("header", True) \
        .csv(str(OUTPUT / "top_collision_types"))

    parquet_path = OUTPUT / "collision_party_parquet"

    print("\nWriting Parquet...")
    combined.write.mode("overwrite") \
        .partitionBy("year") \
        .parquet(str(parquet_path))

    verified_count = spark.read.parquet(
        str(parquet_path)
    ).count()

    print("Parquet records:", verified_count)

    if verified_count != original_count:
        raise ValueError("Parquet record count does not match!")

    print("\nPIPELINE COMPLETED SUCCESSFULLY")

finally:
    spark.stop()
