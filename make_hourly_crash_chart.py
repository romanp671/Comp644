import csv
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

source = Path("crashes_2026.csv")
output = Path("slide_visuals/crashes_by_hour.png")

def get_hour(value):
    s = str(value).strip()
    if not s:
        return None

    for fmt in ("%H:%M:%S", "%H:%M",
                "%I:%M %p", "%I:%M:%S %p"):
        try:
            return datetime.strptime(s, fmt).hour
        except ValueError:
            pass

    if s.isdigit() and len(s) <= 4:
        s = s.zfill(4)
        hour, minute = int(s[:2]), int(s[2:])
        if hour < 24 and minute < 60:
            return hour

    match = re.search(r"(\d{1,2}):(\d{2})", s)
    if match:
        hour, minute = map(int, match.groups())
        if hour < 24 and minute < 60:
            return hour
    return None

with source.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames or []

    def normalize(x):
        return re.sub(r"[^a-z0-9]", "", x.lower())

    candidates = [
        c for c in columns
        if normalize(c) in (
            "collisiontime", "crashtime",
            "accidenttime", "time"
        )
    ]

    if not candidates:
        raise SystemExit(
            "Could not identify the crash-time column.\n"
            f"Available columns: {columns}"
        )

    time_column = candidates[0]
    counts = Counter()
    valid = 0

    for row in reader:
        hour = get_hour(row[time_column])
        if hour is not None:
            counts[hour] += 1
            valid += 1

if valid == 0:
    raise SystemExit("No valid crash times found.")

hours = list(range(24))
values = [counts[h] for h in hours]
peak = max(hours, key=lambda h: counts[h])

fig, ax = plt.subplots(figsize=(12, 5), dpi=200)
fig.patch.set_facecolor("#10243E")
ax.set_facecolor("#10243E")

ax.plot(hours, values, color="#60A5FA",
        linewidth=3, marker="o", markersize=4)
ax.fill_between(hours, values,
                color="#60A5FA", alpha=0.15)

ax.scatter([peak], [counts[peak]],
           color="#BFDBFE", s=90, zorder=5)

ax.annotate(
    f"Highest count: {peak:02d}:00\n{counts[peak]:,} crashes",
    (peak, counts[peak]),
    xytext=(12, 15),
    textcoords="offset points",
    color="white", fontsize=10,
    fontweight="bold"
)

ax.set_title("Traffic Collisions by Hour of Day — 2026",
             fontsize=19, fontweight="bold",
             color="white", pad=20)

ax.set_xlabel("Hour of Day", color="white")
ax.set_ylabel("Number of Collisions", color="white")
ax.set_xticks(range(0, 24, 2))
ax.set_xticklabels([f"{h:02d}:00" for h in range(0,24,2)])
ax.tick_params(colors="white")
ax.grid(alpha=0.15, color="white")
ax.set_axisbelow(True)

for spine in ax.spines.values():
    spine.set_visible(False)

output.parent.mkdir(parents=True, exist_ok=True)
plt.tight_layout()
plt.savefig(output, facecolor=fig.get_facecolor())
plt.close()

print("Time column:", time_column)
print("Records with valid times:", valid)
print("Peak hour:", peak)
print("Created:", output)
