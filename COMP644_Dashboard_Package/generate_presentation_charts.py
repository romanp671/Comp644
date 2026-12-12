"""Redraw the presentation charts from documented aggregate CSVs.
These are previously recorded summaries, not a new analysis of raw CCRS files.
The exact original slide PNGs are in figures/; regenerated PNGs go elsewhere.
Model percentages were confirmed against the saved model_comparison.csv on Dec. 8.
"""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import numpy as np

ROOT = Path(__file__).resolve().parent
BLUE, LIGHT, ORANGE = '#346887', '#88A6BA', '#B86C45'
TEXT, TICK = '#202C38', '#526171'
plt.rcParams.update({'font.size': 14, 'text.color': TEXT, 'axes.labelcolor': TEXT,
                     'xtick.color': TICK, 'ytick.color': TICK,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#C6CFD8', 'axes.axisbelow': True})

def read(name):
    with (ROOT / 'chart_data' / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def save(fig, out, name):
    fig.tight_layout(pad=1.1)
    fig.savefig(out / name, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)

def grouped(labels, a, b, legends, ylabel, upper, fmt):
    fig, ax = plt.subplots(figsize=(8.0, 4.5))
    x = np.arange(len(labels)); w = .34
    for shift, vals, color, legend in [(-w/2, a, BLUE, legends[0]), (w/2, b, ORANGE, legends[1])]:
        bars = ax.bar(x + shift, vals, width=w, color=color, label=legend)
        ax.bar_label(bars, labels=[fmt(v) for v in vals], padding=4, fontsize=12)
    ax.set_xticks(x, labels); ax.set_ylabel(ylabel); ax.set_ylim(0, upper)
    ax.grid(axis='y', alpha=.18); ax.legend(loc='upper center', ncol=2, frameon=False)
    return fig

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'regenerated_figures')
    out = parser.parse_args().output; out.mkdir(parents=True, exist_ok=True)
    rows = read('collision_types_2026.csv')
    names = [r['collision_type'] for r in rows]; counts = [int(r['count']) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.7))
    bars = ax.barh(names, counts, color=[BLUE] + [LIGHT]*(len(names)-1))
    ax.invert_yaxis(); ax.set_xlabel('Reported crashes'); ax.set_xlim(0, max(counts)*1.21)
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}')); ax.grid(axis='x', alpha=.18)
    ax.bar_label(bars, labels=[f'{v:,}' for v in counts], padding=7, fontsize=13)
    save(fig, out, '01_collision_types_2026.png')
    rows = read('collision_share_by_year.csv')
    fig = grouped([r['year'] for r in rows], [float(r['rear_end_pct']) for r in rows],
                  [float(r['sideswipe_pct']) for r in rows], ['Rear-end', 'Sideswipe'],
                  'Share of reported crashes (%)', 40, lambda v: f'{v:.1f}%')
    save(fig, out, '02_collision_share_by_year.png')
    rows = read('unknown_outcomes.csv'); vals = [float(r['unknown_pct']) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.5)); bars = ax.bar([r['year'] for r in rows], vals, color=[LIGHT, BLUE, ORANGE], width=.58)
    ax.bar_label(bars, labels=[f'{v:.2f}%' for v in vals], padding=5)
    ax.set_ylim(0, 23); ax.set_ylabel('Unknown outcome (%)'); ax.grid(axis='y', alpha=.18)
    save(fig, out, '03_unknown_outcomes.png')
    rows = read('preliminary_sklearn_metrics.csv')
    fig = grouped([r['metric'] for r in rows], [float(r['logistic_regression_pct']) for r in rows],
                  [float(r['decision_tree_pct']) for r in rows], ['Logistic regression', 'Decision tree'],
                  'Score (%)', 85, lambda v: f'{v:.1f}')
    save(fig, out, '04_preliminary_sklearn_metrics.png')
    print(f'Four charts saved to {out.resolve()}')
    print('NOTE: charts reproduce documented historical summaries; no new model training is performed.')

if __name__ == '__main__':
    main()
