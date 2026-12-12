from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(".")
files = list(root.rglob("*coefficient*.csv"))

if not files:
    raise SystemExit(
        "No coefficient CSV found. Check model_results "
        "or regenerate the coefficients from your trained model."
    )

source = next(
    (p for p in files if "logistic" in p.name.lower()),
    files[0]
)

with source.open(newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames or []

    feature_col = next(
        (x for x in fields
         if "feature" in x.lower() or "variable" in x.lower()),
        None
    )
    coefficient_col = next(
        (x for x in fields
         if "coef" in x.lower() or "weight" in x.lower()),
        None
    )

    if not feature_col or not coefficient_col:
        raise SystemExit(
            f"CSV columns not recognized: {fields}\n"
            "Need a feature column and coefficient column."
        )

    data = []
    for row in reader:
        try:
            data.append((
                row[feature_col],
                float(row[coefficient_col])
            ))
        except (ValueError, TypeError):
            continue

if not data:
    raise SystemExit("No numeric coefficients found.")

# Show the 10 largest absolute coefficients.
data = sorted(
    data, key=lambda x: abs(x[1]), reverse=True
)[:10]
data = sorted(data, key=lambda x: x[1])

features = [x[0] for x in data]
values = [x[1] for x in data]

fig, ax = plt.subplots(figsize=(12, 6.5), dpi=200)
fig.patch.set_facecolor("#F3F7FC")
ax.set_facecolor("#FFFFFF")

colors = [
    "#79B3E7" if v < 0 else "#2563B9"
    for v in values
]

ax.barh(features, values, color=colors, height=0.66)
ax.axvline(0, color="#263D5B", linewidth=1.5)

ax.set_title(
    "Logistic Regression: Injury Outcome Associations",
    fontsize=19, fontweight="bold", color="#17365D",
    pad=20
)
ax.set_xlabel(
    "Model coefficient (log-odds)",
    fontsize=12, color="#334155"
)

ax.grid(axis="x", alpha=0.14)
ax.set_axisbelow(True)
ax.tick_params(axis="both", labelsize=10, colors="#334155")

for spine in ax.spines.values():
    spine.set_visible(False)

maxval = max(abs(v) for v in values) or 1
ax.set_xlim(-maxval * 1.25, maxval * 1.25)

for i, v in enumerate(values):
    offset = maxval * 0.025
    ax.text(
        v + (offset if v >= 0 else -offset),
        i,
        f"{v:+.3f}",
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=9,
        color="#17365D"
    )

fig.text(
    0.14, 0.015,
    "Initial 2026 model. Coefficients are not necessarily standardized.",
    fontsize=9, color="#64748B"
)

output = Path("slide_visuals/logistic_coefficient_chart.png")
output.parent.mkdir(parents=True, exist_ok=True)

plt.tight_layout(rect=[0, 0.06, 1, 1])
plt.savefig(output, facecolor=fig.get_facecolor())
plt.close()

print("Source:", source)
print("Created:", output)
