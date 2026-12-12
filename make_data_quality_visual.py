from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

years = ["2024", "2025", "2026"]
totals = [417173, 402618, 266546]
unknown = [356, 19025, 51545]
percentages = [100 * n / t for n, t in zip(unknown, totals)]

output = Path("slide_visuals/slide4_unknown_injury_outcomes.png")
output.parent.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(11, 4.5), dpi=200)
fig.patch.set_facecolor("#15263D")
ax.set_facecolor("#15263D")

bars = ax.barh(
    years, percentages,
    color=["#8CCAF1", "#459FE0", "#1675BD"],
    height=0.52
)

ax.invert_yaxis()
ax.set_xlim(0, 23)

for bar, value in zip(bars, percentages):
    ax.text(
        value + 0.45,
        bar.get_y() + bar.get_height() / 2,
        f"{value:.2f}%",
        va="center", fontsize=15,
        fontweight="bold", color="white"
    )

ax.set_title(
    "Unknown Injury Outcomes by Year",
    fontsize=21, fontweight="bold",
    color="white", pad=22
)
ax.set_xlabel("Percentage of crash records (%)", color="#C8D8E8")
ax.tick_params(colors="white", labelsize=12, length=0)
ax.grid(axis="x", alpha=0.15, color="white")
ax.set_axisbelow(True)

for spine in ax.spines.values():
    spine.set_visible(False)

fig.subplots_adjust(left=0.12, right=0.93, top=0.81, bottom=0.22)
plt.savefig(output, facecolor=fig.get_facecolor())
plt.close()

print("Created:", output)
