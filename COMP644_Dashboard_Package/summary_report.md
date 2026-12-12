# California Collision Analytics — summary report

Roman Pama | COMP 644

## Dataset and schema

Six CCRS CSV files (2024–2026), 1.008 GiB, 1,086,337 crash and 2,120,639 party rows. Crash grain: one row per (year, CollisionId). Aggregate party rows before joining; partition Parquet by year. Injury counts are nullable integers, categorical features are text, and unknown outcomes are excluded from model training.

## Distributed processing

PySpark unions, grouped party counts, left join and window ranking; validate count after join and Parquet read-back. Previous documented crash count: 1,086,337.

## Historical findings

Rear-end collisions: about 30% in each year. Unknown outcome share: 0.09%, 4.73%, 19.34% for 2024–2026. These are historical summaries, not recalculated by the dashboard.

## Historical model results

| Model | Accuracy | Precision | Recall | F1 |

|---|---:|---:|---:|---:|

| Logistic Regression | 66.19% | 66.36% | 41.16% | 50.80% |

| Decision Tree | 66.09% | 67.45% | 38.75% | 49.22% |

## Spark MLlib

Implemented in runner; no verified execution results yet.

## Structured Streaming

Implemented as historical file replay; no verified execution results yet.

## Limitations

Incomplete 2026 reporting, missing injury outcomes, low historical recall, local Spark execution. Historical and new ML results may use different labeling/splits.

## Source

California Crash Reporting System; saved project summaries and model_comparison.csv. See dashboard.html for charts.
