#!/usr/bin/env python3
"""
Оценка конфигураций STD и EXT на мутационном наборе (гипотеза H3, табл. 5 и 6 статьи).

Конфигурации:
  - STD : штатные правила hadolint, Checkov, Trivy и Semgrep (p/dockerfile);
  - EXT : STD с фильтром неприменимых правил (rules/suppress.csv, active=1) + 10 специализированных правил Semgrep.

Единица оценки — пара (файл f, требование r) по всем проверяемым требованиям эталона.

Вычисляет (нумерация формул соответствует статье):
  (10) точность P, полноту R и меру F1 с 95 %-ми бутстреп-интервалами (10 000 выборок по файлам);
  (11) долю обнаруженных мутантов MS по каждому классу дефектов и структурному оператору;
  (12) парный критерий Мак-Немара с поправкой на непрерывность для сравнения STD и EXT.

Запуск:
    python scripts/experiment.py mutants results/mut_findings.csv data/coverage_matrix.csv
"""
import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, chi2

TOOL_ALIAS = {"semgrep_std": "semgrep", "semgrep_custom": "custom"}
STD_TOOLS = {"hadolint", "checkov", "trivy", "semgrep"}


def norm_rule(tool, rule):
    """Нормализует идентификаторы правил Trivy (DS002 / DS-0002 / AVD-DS-0002 -> DS002)."""
    if tool == "trivy":
        m = re.match(r"^(?:AVD-)?([A-Z]+)-?0*(\d+)$", rule.strip())
        if m:
            return f"{m.group(1)}{int(m.group(2)):03d}"
    return rule.strip()


def norm_path(p: str) -> str:
    return p.strip().replace("\\", "/")


def read(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def bootstrap_ci(per_file, B, rng):
    """Процентильный 95 %-й бутстреп-интервал по файлам."""
    n = len(per_file)
    stats = np.empty((B, 3))
    for b in range(B):
        s = per_file[rng.integers(0, n, n)].sum(axis=0)
        stats[b] = prf(*s)
    return np.percentile(stats, [2.5, 97.5], axis=0)


def main():
    ap = argparse.ArgumentParser(description="Расчёт метрик мутационного эксперимента (STD против EXT).")
    ap.add_argument("mutants_dir", help="каталог мутантов с ground_truth.csv")
    ap.add_argument("findings", help="результаты прогона линтеров (results/mut_findings.csv)")
    ap.add_argument("matrix", help="матрица покрытия (data/coverage_matrix.csv)")
    ap.add_argument("--suppress", default="rules/suppress.csv", help="фильтр неприменимых правил")
    ap.add_argument("--boot", type=int, default=10000, help="число выборок бутстрепа")
    ap.add_argument("--seed", type=int, default=42, help="зерно ГПСЧ для воспроизводимости")
    a = ap.parse_args()

    root = Path(a.mutants_dir)
    gt = read(root / "ground_truth.csv")
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.Dockerfile"))
    base_of = {f: f.split("/")[0] for f in files}
    reqs = sorted({g["req"] for g in gt})
    truth = {(norm_path(g["file"]), g["req"]) for g in gt}
    op_of = {norm_path(g["file"]): (g["cls"], g["req"]) for g in gt}

    rule2req = defaultdict(set)
    for r in read(a.matrix):
        t = TOOL_ALIAS.get(r["tool"].strip(), r["tool"].strip())
        rule2req[(t, norm_rule(t, r["rule"]))].add(r["req_id"].strip())

    sup = set()
    if Path(a.suppress).exists():
        sup = {
            (r["base"], TOOL_ALIAS.get(r["tool"], r["tool"]), norm_rule(r["tool"], r["rule"]))
            for r in read(a.suppress)
            if r.get("active", "1").strip() == "1"
        }

    pred = {"STD": set(), "EXT": set()}
    unmapped = defaultdict(int)
    for x in read(a.findings):
        tool = TOOL_ALIAS.get(x["tool"], x["tool"])
        rule = norm_rule(tool, x["rule"])
        f = norm_path(x["file"])
        if f not in base_of:
            continue
        rs = rule2req.get((tool, rule), set())
        if not rs:
            unmapped[(tool, rule)] += 1
        for r in rs & set(reqs):
            if tool in STD_TOOLS:
                pred["STD"].add((f, r))
                if (base_of[f], tool, rule) not in sup:
                    pred["EXT"].add((f, r))
            elif tool == "custom":
                pred["EXT"].add((f, r))

    rng = np.random.default_rng(a.seed)
    out = []
    print(f"Файлов: {len(files)}; мутантов: {len(gt)}; требований в эксперименте: {', '.join(reqs)}")
    print("\n=== Точность P, полнота R, F1 (формула 10), 95 % ДИ бутстрепом по файлам ===")
    for scope in ["ВСЕ"] + sorted(set(base_of.values())):
        fs = [f for f in files if scope == "ВСЕ" or base_of[f] == scope]
        print(f"\n[{scope}] файлов: {len(fs)}")
        for cfg in ("STD", "EXT"):
            per_file = np.array([
                [
                    sum(((f, r) in truth) and ((f, r) in pred[cfg]) for r in reqs),
                    sum(((f, r) not in truth) and ((f, r) in pred[cfg]) for r in reqs),
                    sum(((f, r) in truth) and ((f, r) not in pred[cfg]) for r in reqs),
                ]
                for f in fs
            ])
            tp, fp, fn = per_file.sum(axis=0)
            p, r, f1 = prf(tp, fp, fn)
            ci = bootstrap_ci(per_file, a.boot, rng)
            print(
                f"  {cfg}: TP={tp} FP={fp} FN={fn} | P={p:.3f} [{ci[0][0]:.3f}; {ci[1][0]:.3f}]  "
                f"R={r:.3f} [{ci[0][1]:.3f}; {ci[1][1]:.3f}]  F1={f1:.3f} [{ci[0][2]:.3f}; {ci[1][2]:.3f}]"
            )
            out.append(dict(
                scope=scope, config=cfg, tp=tp, fp=fp, fn=fn,
                precision=round(p, 4), recall=round(r, 4), f1=round(f1, 4),
                f1_ci_low=round(ci[0][2], 4), f1_ci_high=round(ci[1][2], 4),
                p_ci_low=round(ci[0][0], 4), p_ci_high=round(ci[1][0], 4),
                r_ci_low=round(ci[0][1], 4), r_ci_high=round(ci[1][1], 4),
            ))

    print("\n=== Доля обнаруженных мутантов MS по классам и операторам (формула 11) ===")
    ops = defaultdict(lambda: {"n": 0, "STD": 0, "EXT": 0})
    for f, (cls, req) in op_of.items():
        key = (cls, base_of[f])
        ops[key]["n"] += 1
        for cfg in ("STD", "EXT"):
            ops[key][cfg] += (f, req) in pred[cfg]
    per_op = []
    print(f"{'оператор':<15}{'база':<9}{'n':>4}{'MS_STD':>9}{'MS_EXT':>9}")
    for (cls, base), v in sorted(ops.items()):
        s, e = v["STD"] / v["n"], v["EXT"] / v["n"]
        print(f"{cls:<15}{base:<9}{v['n']:>4}{s:>9.2f}{e:>9.2f}")
        per_op.append(dict(operator=cls, base=base, n=v["n"], ms_std=round(s, 4), ms_ext=round(e, 4)))
    n_all = len(op_of)
    for cfg in ("STD", "EXT"):
        ms = sum((f, req) in pred[cfg] for f, (cls, req) in op_of.items()) / n_all
        print(f"MS итого {cfg}: {ms:.3f}")

    print("\n=== Парный критерий Мак-Немара (формула 12): STD против EXT ===")
    b = c = 0
    for f in files:
        for r in reqs:
            t = (f, r) in truth
            ok_s = ((f, r) in pred["STD"]) == t
            ok_e = ((f, r) in pred["EXT"]) == t
            b += ok_s and not ok_e
            c += ok_e and not ok_s
    if b + c == 0:
        print("b = c = 0: конфигурации не различаются")
    elif b + c < 25:
        p = binomtest(min(b, c), b + c, 0.5).pvalue
        print(f"b = {b} (верно только STD), c = {c} (верно только EXT); точный биномиальный тест: p = {p:.4g}")
    else:
        stat = (abs(b - c) - 1) ** 2 / (b + c)
        p = chi2.sf(stat, 1)
        print(f"b = {b} (верно только STD), c = {c} (верно только EXT); chi2 = {stat:.3f}, p = {p:.4g}")

    Path("results").mkdir(exist_ok=True)
    for name, rows in (("experiment_metrics.csv", out), ("per_operator.csv", per_op)):
        with open(Path("results") / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print("\nСохранено: results/experiment_metrics.csv, results/per_operator.csv")


if __name__ == "__main__":
    main()
