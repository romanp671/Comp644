
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, avg, round as spark_round
)

spark = (
    SparkSession.builder
    .appName("CaliforniaCrashAnalysis")
    .master("local[*]")
    .getOrCreate()
)

data_file = (
    Path(__file__).resolve().parent
    / "crashes_2026_cleaned.csv"
)

df = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv(str(data_file))
)

print("\n===== DATASET SUMMARY =====")
print("Total crashes:", df.count())
print("Total columns:", len(df.columns))
df.printSchema()


print("\n===== CRASH OUTCOMES =====")
df.groupBy("Crash Outcome").count().show()


print("\n===== INJURY RATE BY WEATHER =====")

weather = (
    df.groupBy("Weather 1")
    .agg(
        count("*").alias("TotalCrashes"),
        spark_round(
            avg(col("Injury or Fatal")) * 100, 2
        ).alias("InjuryFatalRate")
    )
    .orderBy(col("TotalCrashes").desc())
)

weather.show(15, truncate=False)


print("\n===== INJURY RATE BY LIGHTING =====")

lighting = (
    df.groupBy("LightingDescription")
    .agg(
        count("*").alias("TotalCrashes"),
        spark_round(
            avg(col("Injury or Fatal")) * 100, 2
        ).alias("InjuryFatalRate")
    )
    .orderBy(col("TotalCrashes").desc())
)

lighting.show(15, truncate=False)

df.createOrReplaceTempView("crashes")

print("\n===== SPARK SQL RESULTS =====")

spark.sql("""
    SELECT
        `Time Of Day`,
        COUNT(*) AS TotalCrashes,
        ROUND(
            AVG(`Injury or Fatal`) * 100, 2
        ) AS InjuryFatalRate
    FROM crashes
    GROUP BY `Time Of Day`
    ORDER BY TotalCrashes DESC
""").show()

print("\n===== PYSPARK ANALYSIS COMPLETE =====")

from pathlib import Path

output_dir = (
    Path(__file__).resolve().parent
    / "spark_parquet"
)

df.write.mode("overwrite").parquet(str(output_dir))

print("\nParquet files saved successfully!")


parquet_df = spark.read.parquet(str(output_dir))

print("Records loaded from Parquet:", parquet_df.count())
print("Columns:", len(parquet_df.columns))

parquet_df.printSchema()

spark.stop()