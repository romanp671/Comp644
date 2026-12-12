from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# Output folder
OUTPUT = Path(__file__).resolve().parent / "slide_visuals"
OUTPUT.mkdir(exist_ok=True)

NAVY = "#14263D"
BLUE = "#2675BA"
LIGHT = "#EAF3FB"

def setup_slide(title):
    fig, ax = plt.subplots(figsize=(13.33, 7.5))
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 13.33)
    ax.set_ylim(0, 7.5)
    ax.axis("off")

    ax.text(
        0.7, 6.8, title,
        fontsize=24,
        fontweight="bold",
        color=NAVY
    )
    return fig, ax

def box(ax, x, y, w, h, title):
    shape = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.12,rounding_size=0.18",
        linewidth=1.8,
        edgecolor="#D3E1ED",
        facecolor=LIGHT
    )
    ax.add_patch(shape)

    ax.text(
        x + w/2, y + h/2,
        title,
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
        color=NAVY
    )

def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(
        start, end,
        arrowstyle="-|>",
        mutation_scale=18,
        linewidth=2.2,
        color=BLUE
    ))

fig, ax = setup_slide("Big Data Processing Pipeline")

steps = [
    "CSV Dataset",
    "Pandas",
    "PySpark / SQL",
    "scikit-learn",
    "Matplotlib"
]

width = 2.1
gap = 0.42
start_x = 0.65
y = 3.1

for i, title in enumerate(steps):
    x = start_x + i * (width + gap)
    box(ax, x, y, width, 1.35, title)

    if i < len(steps) - 1:
        arrow(
            ax,
            (x + width + 0.08, y + 0.67),
            (x + width + gap - 0.08, y + 0.67)
        )

fig.savefig(
    OUTPUT / "slide3_pipeline_simple.png",
    dpi=220,
    bbox_inches="tight"
)
plt.close(fig)

fig, ax = setup_slide("Next Steps Toward Project Completion")

steps = [
    "Improve Models",
    "Refine Data",
    "Expand Analysis",
    "Finalize Project"
]

width = 2.55
gap = 0.35
start_x = 0.75
y = 3.0

for i, title in enumerate(steps):
    x = start_x + i * (width + gap)
    box(ax, x, y, width, 1.45, title)

    if i < len(steps) - 1:
        arrow(
            ax,
            (x + width + 0.08, y + 0.72),
            (x + width + gap - 0.08, y + 0.72)
        )

fig.savefig(
    OUTPUT / "slide5_roadmap_simple.png",
    dpi=220,
    bbox_inches="tight"
)
plt.close(fig)

print("Simple visuals created successfully!")
print("Saved to:", OUTPUT)