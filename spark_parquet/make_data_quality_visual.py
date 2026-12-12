"""Create a Slide 4 data-quality figure from previously verified COMP 644 results.

Run from the COMP644_Crash_Project folder:
    py -m pip install matplotlib
    py make_data_quality_visual.py

Saves slide_visuals/slide4_unknown_injury_outcomes.png
"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# Unknown means the available injury/fatality fields cannot establish a binary outcome.
# These figures were calculated from the 2024–2026 CCRS crash files.
DATA = [
    ("2024", 417173, 356),
    ("2025", 402618, 19025),
    ("2026", 266546, 51545),
]

OUT = Path(__file__).resolve().parent / "slide_visuals" / "slide4_unknown_injury_outcomes.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

BACKGROUND = "#1E293B"          # slate/navy panel to suit dark PowerPoint slides
PANEL = "#29364B"
TRACK = "#39485E"
WHITE = "#F8FAFC"
MUTED = "#B9C9DC"
BLUE = ["#76B9E9", "#4D9ED9", "#1F7FBE"]

fig, ax = plt.subplots(figsize=(12.8, 4.5), dpi=180)
fig.patch.set_facecolor(BACKGROUND)
ax.set_facecolor(BACKGROUND)
fig.subplots_adjust(left=0.055, right=0.98, top=0.95, bottom=0.085)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

ax.text(1.0, 94, "Missing outcome information", fontsize=22, fontweight="bold",
        color=WHITE, ha="left", va="top")
ax.text(1.0, 82, "Share of crash records with unknown injury/fatality outcome",
        fontsize=11.8, color=MUTED, ha="left", va="top")

# Percentage bars occupy only the left 65% of the card; right side gives context.
START, END = 15.0, 73.0
MAX_PCT = 22.0
for i, (year, total, unknown) in enumerate(DATA):
    pct = 100 * unknown / total
    y = 66 - i * 20
    ax.text(1.2, y, year, color=WHITE, fontsize=15, fontweight="bold", va="center")
    ax.add_patch(FancyBboxPatch((START, y-3.1), END-START, 6.2,
                               boxstyle="round,pad=0.1,rounding_size=2.0",
                               linewidth=0, facecolor=TRACK))
    bar_w = max(0.6, (END-START) * pct / MAX_PCT)
    ax.add_patch(FancyBboxPatch((START, y-3.1), bar_w, 6.2,
                               boxstyle="round,pad=0.1,rounding_size=2.0",
                               linewidth=0, facecolor=BLUE[i]))
    ax.text(76.0, y, f"{pct:.2f}%", color=WHITE, fontsize=16, fontweight="bold", va="center")

ax.plot([84, 84], [23, 74], color="#4D6782", lw=1.1)
ax.text(87, 67, "KEY POINT", fontsize=10, fontweight="bold", color="#8CC8F4")
ax.text(87, 55, "Missingness", fontsize=11.5, color=WHITE)
ax.text(87, 46, "varies by", fontsize=11.5, color=WHITE)
ax.text(87, 37, "reporting year", fontsize=11.5, color=WHITE)

ax.plot([1, 99], [12, 12], color="#455971", lw=1.0)
ax.text(1.0, 5.5,
        "Interpretation: unknown outcomes are not counted as no-injury crashes; 2026 data is incomplete.",
        color=MUTED, fontsize=10.4, va="center")

fig.savefig(OUT, dpi=180, facecolor=BACKGROUND, bbox_inches="tight", pad_inches=0.12)
plt.close(fig)
print(f"Created: {OUT}")
for year, total, unknown in DATA:
    print(f"{year}: {unknown:,} / {total:,} unknown outcomes ({100*unknown/total:.2f}%)")
