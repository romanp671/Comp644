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

{
  "framework": "Spark MLlib",
  "model": "Logistic Regression",
  "train_rows": 172078,
  "test_rows": 42923,
  "accuracy": 0.6301516669384712,
  "precision": 0.6351170568561872,
  "recall": 0.6800662518465463,
  "f1": 0.6568235370414405,
  "roc_auc": 0.6797209407760819,
  "fit_seconds": 10.94510162000006,
  "tn": 11856,
  "fp": 8728,
  "fn": 7147,
  "tp": 15192,
  "features": [
    "collision_type",
    "weather",
    "road_condition",
    "lighting"
  ],
  "scope": "2026 known labels; hash 80/20 split"
}

## Structured Streaming

{
  "expected": 1000,
  "processed": 1000,
  "batches": [
    {
      "batch_id": 0,
      "input_rows": 250
    },
    {
      "batch_id": 1,
      "input_rows": 250
    },
    {
      "batch_id": 2,
      "input_rows": 250
    },
    {
      "batch_id": 3,
      "input_rows": 250
    }
  ],
  "counts": [
    {
      "collision_type": "HIT OBJECT",
      "count": 391
    },
    {
      "collision_type": "REAR END",
      "count": 241
    },
    {
      "collision_type": "SIDE SWIPE",
      "count": 169
    },
    {
      "collision_type": "BROADSIDE",
      "count": 95
    },
    {
      "collision_type": "HEAD-ON",
      "count": 38
    },
    {
      "collision_type": "OVERTURNED",
      "count": 29
    },
    {
      "collision_type": "OTHER",
      "count": 22
    },
    {
      "collision_type": "VEHICLE/PEDESTRAIN",
      "count": 15
    }
  ],
  "method": "Historical 2026 file replay; maxFilesPerTrigger=1; availableNow"
}

## Limitations

Incomplete 2026 reporting, missing injury outcomes, low historical recall, local Spark execution. Historical and new ML results may use different labeling/splits.

## Source

California Crash Reporting System; saved project summaries and model_comparison.csv. See dashboard.html for charts.
