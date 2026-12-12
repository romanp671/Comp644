# COMP 644 — California Collision Analytics

Add this folder to your existing COMP644_Crash_Project. Do not replace existing files.

## Quick start (PowerShell, from existing project root)

```powershell
Start-Process .\COMP644_Dashboard_Package\dashboard.html
py .\COMP644_Dashboard_Package\generate_presentation_charts.py
py .\COMP644_Dashboard_Package\run_pipeline.py --project .
```

The HTML is self-contained and opens offline. The dashboard initially displays previously documented statistics and saved scikit-learn results. The runner creates a new timestamped folder under `final_pipeline_results`, with a new dashboard and summary populated from the actual run. It does not replace old outputs. Python, PySpark and a compatible Java installation are required; if the Windows Hadoop export problem recurs, run with `python3` in the existing configured WSL environment from the project directory.

## Required assignment components

1. Ingestion: six CCRS CSV files (2024–2026). Verify source sizes, standardize keys, write Parquet partitioned by year. The schema uses crash grain (year, CollisionId); numeric injury counts are nullable integers; categorical fields are normalized text. Party rows are grouped before joining to preserve crash grain.
2. Distributed processing: PySpark union, grouped party counts, left join and window ranking. The runner checks duplicate and invalid crash keys and verifies row counts before and after joins/storage.
3. Streaming: replay a 2026 subset via Spark Structured Streaming file micro-batches; one input file per trigger. Validate cumulative counts. This is a simulation, not live traffic.
4. MLlib: fit Logistic Regression on known 2026 labels, using an approximately 80/20 deterministic hash split. Report accuracy, precision, recall, F1, ROC-AUC, training time and confusion matrix counts. Exclude unknown labels; do not compare directly with previous scikit-learn metrics as if the split/label rules were identical.
5. Reporting: HTML dashboard and Markdown summary. Existing graphs are embedded. New results are included only after execution.

## Verification limits

The HTML was generated and the Python files syntax-checked. No full-data Spark or streaming run was possible in the authoring environment; execute locally to obtain real metrics and verify compatibility with the actual CSV headers. This package does not guarantee any particular grade.

## GitHub

Keep existing code and charts. Commit this folder (source, historical aggregate CSVs, graphs, dashboard, summary), a selected verified `results.json`, metrics CSV and updated summary/dashboard. Do not commit 1 GB source CSVs, Parquet folders, saved models, checkpoints, temporary replay input or credentials. Document the public CCRS source and download instructions. Review the actual Git status before committing.
