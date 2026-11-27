#!/usr/bin/env python3
"""
Генерация графиков экспериментального исследования (300 dpi, PNG) из таблиц в results/.

Запуск:
    python scripts/plots.py

Формируемые иллюстрации:
  - figures/fig_pilot_fpr.png      : доля ложных срабатываний по линтерам и базовым ОС;
  - figures/fig_filter.png         : снижение FPR на ALT Linux после применения фильтра правил;
  - figures/fig_coverage.png       : матрица покрытия требований R01–R16 инструментами;
  - figures/fig_budget.png         : кривая взвешенного покрытия Cov*(k) при бюджете k правил;
  - figures/fig_f1.png             : сравнение меры F1 конфигураций STD и EXT с 95 % ДИ;
  - figures/fig_ms_operators.png   : доля обнаруженных мутантов MS по классам и операторам.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
HATCH = ["", "///", "...", "xx"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#d9d8d4", "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": INK2,
    "axes.labelcolor": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "figure.facecolor": SURF,
})
R, F = Path("results"), Path("figures")


def read(name):
    p = R / name
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def grouped_bars(ax, groups, series, values, lo=None, hi=None, horizontal=False):
    n = len(series)
    span = 0.56
    width = span / n
    x = np.arange(len(groups))
    for k, s in enumerate(series):
        v = np.array([values[s].get(g, np.nan) for g in groups], dtype=float)
        pos = x - span / 2 + width * (k + 0.5)
        kw = dict(color=SERIES[k], hatch=HATCH[k], edgecolor=SURF, linewidth=1.5, label=s, zorder=2)
        err = None
        if lo is not None:
            l = np.array([lo[s].get(g, np.nan) for g in groups], dtype=float)
            h = np.array([hi[s].get(g, np.nan) for g in groups], dtype=float)
            err = np.vstack([v - l, h - v])
            err[:, v <= 1e-9] = np.nan
        ekw = dict(ecolor=INK2, elinewidth=1, capsize=3, zorder=3)
        if horizontal:
            ax.barh(pos, v, height=width, xerr=err, error_kw=ekw, **kw)
        else:
            ax.bar(pos, v, width=width, yerr=err, error_kw=ekw, **kw)
    if horizontal:
        ax.set_yticks(x, groups)
        ax.invert_yaxis()
    else:
        ax.set_xticks(x, groups)
    if n >= 2:
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14 if not horizontal else -0.08), ncol=n)


def fig_pilot():
    rows = read("pilot_fpr.csv")
    if not rows:
        return
    tools = sorted({r["tool"] for r in rows})
    bases = sorted({r["base"] for r in rows})
    val, lo, hi = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    for r in rows:
        val[r["base"]][r["tool"]] = float(r["fpr"])
        lo[r["base"]][r["tool"]] = float(r["ci_low"])
        hi[r["base"]][r["tool"]] = float(r["ci_high"])
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    grouped_bars(ax, tools, bases, val, lo, hi)
    disp = {"semgrep_custom": "semgrep\n(спец.)", "semgrep_std": "semgrep\n(станд.)"}
    ax.set_xticklabels([disp.get(t, t) for t in tools])
    ax.set_ylabel("Доля ложных срабатываний (FPR)")
    ax.set_ylim(0, 1)
    fig.savefig(F / "fig_pilot_fpr.png")
    plt.close(fig)
    print("figures/fig_pilot_fpr.png")


def fig_filter():
    rows = read("pilot_filter.csv")
    if not rows:
        return
    tools = [r["tool"] for r in rows]
    val = {
        "до фильтра": {r["tool"]: float(r["fpr_before"]) for r in rows},
        "после фильтра": {r["tool"]: float(r["fpr_after"]) for r in rows},
    }
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    grouped_bars(ax, tools, list(val), val)
    ax.set_ylabel("Доля ложных срабатываний на ALT Linux")
    ax.set_ylim(0, 1)
    fig.savefig(F / "fig_filter.png")
    plt.close(fig)
    print("figures/fig_filter.png")


def fig_coverage():
    p1, p2 = Path("data/coverage_matrix.csv"), Path("data/requirements.csv")
    if not (p1.exists() and p2.exists()):
        return
    with open(p2, encoding="utf-8") as fh:
        reqs = [r["req_id"] for r in csv.DictReader(fh)]
    cov = defaultdict(set)
    with open(p1, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            cov[r["tool"]].add(r["req_id"])
    tools = [t for t in ["hadolint", "checkov", "trivy", "semgrep_std", "custom"] if t in cov]
    labels = [("спец. правила" if t == "custom" else "semgrep" if t == "semgrep_std" else t) for t in tools]
    M = np.array([[1 if q in cov[t] else 0 for t in tools] for q in reqs])
    fig, ax = plt.subplots(figsize=(1.0 + 1.1 * len(tools), 0.32 * len(reqs) + 1.0))
    ax.grid(False)
    for i in range(len(reqs)):
        for j in range(len(tools)):
            if M[i, j]:
                ax.add_patch(plt.Rectangle((j - 0.45, i - 0.4), 0.9, 0.8, color=SERIES[0], zorder=2))
                ax.text(j, i, "+", ha="center", va="center", color=SURF, fontsize=11, fontweight="bold", zorder=3)
    ax.set_xlim(-0.5, len(tools) - 0.5)
    ax.set_ylim(len(reqs) - 0.5, -0.5)
    ax.set_xticks(range(len(tools)), labels, rotation=30, ha="right")
    ax.set_yticks(range(len(reqs)), reqs)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    fig.savefig(F / "fig_coverage.png")
    plt.close(fig)
    print("figures/fig_coverage.png")


def fig_budget():
    curves = []
    for tag, name in (("std", "стандартные правила"), ("full", "стандартные + спец.")):
        rows = read(f"budget_curve_{tag}.csv")
        if rows:
            curves.append((name, [int(r["k"]) for r in rows], [float(r["cov"]) for r in rows]))
    if not curves:
        return
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    markers = ["o", "s"]
    for k, (name, x, y) in enumerate(curves):
        ax.plot(
            x, y, color=SERIES[k], linewidth=2, marker=markers[k], markersize=6,
            label=name, zorder=3, markeredgecolor=SURF, markeredgewidth=1.5,
        )
    ax.set_xlabel("Число правил k")
    ax.set_ylabel("Взвешенное покрытие Cov*(k)")
    ax.set_ylim(0, 1.02)
    ax.grid(True, axis="both")
    if len(curves) >= 2:
        ax.legend(loc="lower right")
    fig.savefig(F / "fig_budget.png")
    plt.close(fig)
    print("figures/fig_budget.png")


def fig_f1():
    rows = read("experiment_metrics.csv")
    if not rows:
        return
    scopes = list(dict.fromkeys(r["scope"] for r in rows))
    names = {"STD": "стандартные правила", "EXT": "стандартные + спец."}
    val, lo, hi = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    for r in rows:
        s = names[r["config"]]
        val[s][r["scope"]] = float(r["f1"])
        lo[s][r["scope"]] = float(r["f1_ci_low"])
        hi[s][r["scope"]] = float(r["f1_ci_high"])
    fig, ax = plt.subplots(figsize=(6, 3.6))
    grouped_bars(ax, scopes, list(names.values()), val, lo, hi)
    ax.set_ylabel("F1")
    ax.set_ylim(0, 1.05)
    fig.savefig(F / "fig_f1.png")
    plt.close(fig)
    print("figures/fig_f1.png")


def fig_ms():
    rows = read("per_operator.csv")
    if not rows:
        return
    agg = defaultdict(lambda: [0, 0.0, 0.0])
    for r in rows:
        n = int(r["n"])
        a = agg[r["operator"]]
        a[0] += n
        a[1] += float(r["ms_std"]) * n
        a[2] += float(r["ms_ext"]) * n
    ops = sorted(agg)
    val = {
        "стандартные правила": {o: agg[o][1] / agg[o][0] for o in ops},
        "стандартные + спец.": {o: agg[o][2] / agg[o][0] for o in ops},
    }
    fig, ax = plt.subplots(figsize=(6, 0.42 * len(ops) + 1.2))
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    grouped_bars(ax, ops, list(val), val, horizontal=True)
    ax.set_xlabel("Доля обнаруженных мутантов MS")
    ax.set_xlim(0, 1.05)
    fig.savefig(F / "fig_ms_operators.png")
    plt.close(fig)
    print("figures/fig_ms_operators.png")


if __name__ == "__main__":
    F.mkdir(exist_ok=True)
    for fn in (fig_pilot, fig_filter, fig_coverage, fig_budget, fig_f1, fig_ms):
        fn()
