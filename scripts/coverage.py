#!/usr/bin/env python3
"""
Анализ полноты покрытия модели требований безопасности ФСТЭК России (гипотеза H2, табл. 1, 3, 4 статьи).

Вычисляет (нумерация формул соответствует статье):
  (1) веса требований w_j = alpha_K * k_j + alpha_I * i_j + alpha_A * a_j;
  (5) взвешенное покрытие Cov(L) для каждого инструмента, объединения штатных линтеров и расширенного набора;
  (6) минимальное покрывающее множество правил методом целочисленного линейного программирования (ЦЛП, HiGHS);
  (7) сопоставление с жадным алгоритмом и теоретической границей Хватала H(n);
  (8) кривую максимального взвешенного покрытия Cov*(k) при бюджете k правил;
  (9) решётку формальных понятий (FCA) на контексте «требования × линтеры» -> results/fca_lattice.dot.

Запуск:
    python scripts/coverage.py data/requirements.csv data/coverage_matrix.csv
    python scripts/coverage.py data/requirements.csv data/coverage_matrix.csv --alpha 0.5 0.3 0.2
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def read_csv(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def weights(reqs, alpha):
    aK, aI, aA = alpha
    w = {}
    for r in reqs:
        if r.get("weight", "").strip():
            w[r["req_id"]] = float(r["weight"])
        else:
            w[r["req_id"]] = aK * int(r["k"]) + aI * int(r["i"]) + aA * int(r["a"])
    return w


def cov(covered, w):
    total = sum(w.values())
    return sum(w[j] for j in covered) / total if total else 0.0


def set_cover_ilp(R, P, A):
    """Задача о минимальном покрытии (формула 6): min sum x_r при A x >= 1, x_r in {0,1}."""
    n = len(P)
    res = milp(
        c=np.ones(n),
        constraints=LinearConstraint(A, lb=np.ones(len(R)), ub=np.inf),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
    )
    return [P[i] for i in range(n) if res.x[i] > 0.5]


def budget_max_cover(R, P, A, w, k):
    """Задача максимального взвешенного покрытия при бюджете k правил (формула 8)."""
    m, n = len(R), len(P)
    c = np.concatenate([np.zeros(n), -np.array([w[j] for j in R])])
    rows = [np.concatenate([-A[j], np.eye(m)[j]]) for j in range(m)]
    rows.append(np.concatenate([np.ones(n), np.zeros(m)]))
    ub = np.concatenate([np.zeros(m), [k]])
    res = milp(
        c=c,
        constraints=LinearConstraint(np.array(rows), lb=-np.inf, ub=ub),
        integrality=np.ones(n + m),
        bounds=Bounds(0, 1),
    )
    chosen = [P[i] for i in range(n) if res.x[i] > 0.5]
    return chosen, -res.fun


def greedy_cover(R, P, A):
    left, chosen = set(range(len(R))), []
    while left:
        best = max(range(len(P)), key=lambda i: sum(A[j][i] for j in left))
        gain = {j for j in left if A[j][best]}
        if not gain:
            break
        chosen.append(P[best])
        left -= gain
    return chosen


def fca(objects, attrs, rel):
    """Построение решётки формальных понятий контекста (G, M, I) по операторам Галуа (формула 9)."""
    def ext(B):
        return frozenset(g for g in objects if all((g, m) in rel for m in B))

    def intent(A):
        return frozenset(m for m in attrs if all((g, m) in rel for g in A))

    extents = {frozenset(objects)}
    for m in attrs:
        em = ext({m})
        extents |= {e & em for e in extents} | {em}
    concepts = sorted({(e, intent(e)) for e in extents}, key=lambda c: (-len(c[0]), sorted(c[1])))
    return concepts


def hasse_dot(concepts, path):
    idx = {c: i for i, c in enumerate(concepts)}
    lines = ["digraph FCA {", '  rankdir=BT; node [shape=box, fontname="Helvetica", fontsize=10];']
    for c, i in idx.items():
        e, b = c
        lab = "{" + ", ".join(sorted(b)) + "}\\n|A| = " + str(len(e))
        lines.append(f'  c{i} [label="{lab}"];')
    for c1 in concepts:
        for c2 in concepts:
            if c1[0] < c2[0] and not any(c1[0] < c3[0] < c2[0] for c3 in concepts):
                lines.append(f"  c{idx[c1]} -> c{idx[c2]};")
    lines.append("}")
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Расчёт взвешенного покрытия требований, ЦЛП и решётки понятий FCA.")
    ap.add_argument("requirements", help="путь к data/requirements.csv")
    ap.add_argument("matrix", help="путь к data/coverage_matrix.csv")
    ap.add_argument("--alpha", nargs=3, type=float, default=[1 / 3, 1 / 3, 1 / 3],
                    help="коэффициенты значимости alpha_K alpha_I alpha_A (по умолчанию 1/3 1/3 1/3)")
    a = ap.parse_args()

    Path("results").mkdir(exist_ok=True)
    reqs = read_csv(a.requirements)
    mat = read_csv(a.matrix)
    w = weights(reqs, a.alpha)
    R_all = [r["req_id"] for r in reqs]

    by_tool = defaultdict(set)
    rule_cov = defaultdict(set)
    for row in mat:
        if row["req_id"] not in w:
            print(f"ВНИМАНИЕ: требование {row['req_id']} отсутствует в {a.requirements}")
            continue
        by_tool[row["tool"]].add(row["req_id"])
        rule_cov[f'{row["tool"]}:{row["rule"]}'].add(row["req_id"])

    std_tools = [t for t in by_tool if t != "custom"]
    print("=== Взвешенное покрытие Cov(L), формула (5) ===")
    print(f"{'конфигурация':<28}{'покрыто':>9}{'Cov':>8}{'без весов':>11}")
    results = []
    for t in sorted(std_tools):
        c = by_tool[t]
        print(f"{t:<28}{len(c):>5}/{len(R_all):<3}{cov(c, w):>8.3f}{len(c)/len(R_all):>11.3f}")
        results.append((t, cov(c, w)))
    std_union = set().union(*(by_tool[t] for t in std_tools)) if std_tools else set()
    full_union = std_union | by_tool.get("custom", set())
    print(f"{'все стандартные вместе':<28}{len(std_union):>5}/{len(R_all):<3}{cov(std_union, w):>8.3f}{len(std_union)/len(R_all):>11.3f}")
    print(f"{'стандартные + спец.':<28}{len(full_union):>5}/{len(R_all):<3}{cov(full_union, w):>8.3f}{len(full_union)/len(R_all):>11.3f}")

    gaps = [j for j in R_all if j not in std_union]
    print(f"\nНе покрыто стандартными линтерами ({len(gaps)}): {', '.join(gaps) or '—'}")
    still = [j for j in R_all if j not in full_union]
    print(f"Не покрыто в расширенной конфигурации ({len(still)}): {', '.join(still) or '—'}")

    for label, rules in (
        ("стандартные правила", [p for p in rule_cov if not p.startswith("custom:")]),
        ("стандартные + специализированные", list(rule_cov)),
    ):
        R = sorted({j for p in rules for j in rule_cov[p]})
        if not R:
            continue
        P = sorted(rules)
        A = np.array([[1 if j in rule_cov[p] else 0 for p in P] for j in R])
        opt = set_cover_ilp(R, P, A)
        gr = greedy_cover(R, P, A)
        max_per_rule = max(len(rule_cov[p]) for p in P)
        h_n = sum(1.0 / k for k in range(1, max_per_rule + 1))
        print(f"\n=== Минимальное покрытие, формула (6): {label} ===")
        print(f"Покрываемых требований: {len(R)}; правил-кандидатов: {len(P)}")
        print(f"Оптимум (ЦЛП): {len(opt)} правил: {', '.join(opt)}")
        print(f"Жадный алгоритм (формула 7): {len(gr)} правил; отношение = {len(gr)/len(opt):.2f} "
              f"(n = {max_per_rule}, H(n) = {h_n:.2f})")

        print(f"--- Бюджет k правил, формула (8): {label} ---")
        curve = []
        for k in range(1, len(opt) + 1):
            chosen, val = budget_max_cover(R, P, A, w, k)
            curve.append((k, val / sum(w.values())))
            print(f"k = {k:>2}: Cov*(k) = {val / sum(w.values()):.3f}  [{', '.join(chosen)}]")
        tag = "std" if label.startswith("стандартные правила") else "full"
        with open(f"results/budget_curve_{tag}.csv", "w", newline="", encoding="utf-8") as fh:
            wr = csv.writer(fh)
            wr.writerow(["k", "cov"])
            wr.writerows(curve)

    print("\n=== Формальные понятия, формула (9): контекст «требования × линтеры» ===")
    tools = sorted(by_tool)
    rel = {(j, t) for t in tools for j in by_tool[t]}
    concepts = fca(R_all, tools, rel)
    for e, b in concepts:
        print(f"  линтеры {{{', '.join(sorted(b)) or '∅'}}}  <->  требования {{{', '.join(sorted(e)) or '∅'}}}")
    hasse_dot(concepts, "results/fca_lattice.dot")
    print(f"Понятий: {len(concepts)}. Диаграмма Хассе сохранена: results/fca_lattice.dot")

    with open("results/coverage_summary.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["config", "cov_weighted"])
        wr.writerows(results + [("all_standard", cov(std_union, w)), ("standard_plus_custom", cov(full_union, w))])


if __name__ == "__main__":
    main()
