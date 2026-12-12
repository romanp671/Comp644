from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

total_crashes_2026 = 266546
injury_fatal = 113058
unknown_outcome = 51545
no_injury = total_crashes_2026 - injury_fatal - unknown_outcome  # 101943

collision_types = {
    "Rear End": 80172,
    "Side Swipe": 61132,
    "Hit Object": 46003,
    "Broadside": 45901,
    "Head-On": 11134
}

output_dir = Path("slide_visuals")
output_dir.mkdir(parents=True, exist_ok=True)

bg = "#0F172A"
panel = "#111827"
white = "#F8FAFC"
muted = "#CBD5E1"
blue_main = "#2563EB"
blue_mid = "#3B82F6"
blue_light = "#60A5FA"

labels1 = ["Injury or Fatality", "No Injury", "Unknown Outcome"]
values1 = [injury_fatal, no_injury, unknown_outcome]
colors1 = [blue_main, blue_mid, blue_light]

fig, ax = plt.subplots(figsize=(11, 5.5), dpi=200)
fig.patch.set_facecolor(bg)
ax.set_facecolor(bg)

bars = ax.barh(labels1, values1, color=colors1, height=0.6)

ax.set_title(
    "2026 Collision Injury Outcomes",
    fontsize=20, fontweight="bold", color=white, pad=18
)
ax.set_xlabel("Number of Collisions", color=white, fontsize=12)
ax.tick_params(axis="x", colors=white)
ax.tick_params(axis="y", colors=white, labelsize=12)
ax.grid(axis="x", color="white", alpha=0.12)
ax.set_axisbelow(True)

for spine in ax.spines.values():
    spine.set_visible(False)

for bar, value in zip(bars, values1):
    ax.text(
        value + 2500,
        bar.get_y() + bar.get_height() / 2,
        f"{value:,}",
        va="center",
        ha="left",
        fontsize=11,
        fontweight="bold",
        color=white
    )

ax.invert_yaxis()

fig.text(
    0.11, 0.02,
    "Interpretation: Injury/fatal crashes were the largest known outcome group in the 2026 dataset.",
    color=muted, fontsize=9.5
)

plt.tight_layout(rect=[0, 0.05, 1, 1])
plt.savefig(output_dir / "2026_injury_outcomes_sideways.png", facecolor=fig.get_facecolor())
plt.close()

labels2 = list(collision_types.keys())[::-1]
values2 = list(collision_types.values())[::-1]
colors2 = [blue_light, "#4F8EF7", "#3B82F6", "#2F6FEF", "#1D4ED8"]

fig, ax = plt.subplots(figsize=(11, 6), dpi=200)
fig.patch.set_facecolor(bg)
ax.set_facecolor(bg)

bars = ax.barh(labels2, values2, color=colors2, height=0.62)

ax.set_title(
    "Top Collision Types in 2026",
    fontsize=20, fontweight="bold", color=white, pad=18
)
ax.set_xlabel("Number of Collisions", color=white, fontsize=12)
ax.tick_params(axis="x", colors=white)
ax.tick_params(axis="y", colors=white, labelsize=12)
ax.grid(axis="x", color="white", alpha=0.12)
ax.set_axisbelow(True)

for spine in ax.spines.values():
    spine.set_visible(False)

for bar, value in zip(bars, values2):
    ax.text(
        value + 1800,
        bar.get_y() + bar.get_height() / 2,
        f"{value:,}",
        va="center",
        ha="left",
        fontsize=11,
        fontweight="bold",
        color=white
    )

fig.text(
    0.11, 0.02,
    "Interpretation: Rear-end collisions were the most common reported collision type in the 2026 data.",
    color=muted, fontsize=9.5
)

plt.tight_layout(rect=[0, 0.05, 1, 1])
plt.savefig(output_dir / "2026_collision_types_sideways.png", facecolor=fig.get_facecolor())
plt.close()

print("Created:")
print(output_dir / "2026_injury_outcomes_sideways.png")
print(output_dir / "2026_collision_types_sideways.png")