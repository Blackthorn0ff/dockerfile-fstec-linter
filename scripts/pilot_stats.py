#!/usr/bin/env python3
"""
Статистическая оценка доли ложных срабатываний (гипотеза H1, табл. 2 статьи).

Вычисляет:
  1) долю ложных срабатываний FPR = FP / (TP + FP) по парам (линтер, базовая ОС) — формула (2);
  2) 95 %-й доверительный интервал Уилсона — формула (3);
  3) двусторонний точный критерий Фишера относительно эталонной базы (--ref debian) — формула (4);
  4) распределение ложных срабатываний по правилам;
  5) эффект фильтра неприменимых правил (rules/suppress.csv): FPR и интервалы Уилсона после фильтрации,
     проверка отсутствия потерь истинных срабатываний (снято TP = 0).

Запуск:
    python scripts/pilot_stats.py labels/labels_final.csv --ref debian
"""
import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import fisher_exact


def load(path):
    with open(path, encoding="utf-8") as fh:
        return {int(r["id"]): r for r in csv.DictReader(fh)}


def wilson(k, n, z=1.96):
    """95 %-й доверительный интервал Уилсона для выборочной доли k/n (формула 3)."""
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def main():
    ap = argparse.ArgumentParser(description="Оценка FPR, интервалов Уилсона и точного критерия Фишера (табл. 2).")
    ap.add_argument("labels_csv", help="путь к размеченному файлу labels/labels_final.csv")
    ap.add_argument("labels_b", nargs="?", default=None, help="необязательный второй файл разметки (для совместимости)")
    ap.add_argument("--ref", default="debian", help="эталонная база для сравнения (по умолчанию debian)")
    ap.add_argument("--suppress", default="rules/suppress.csv",
                    help="фильтр неприменимых правил (столбцы base,tool,rule,reason,active)")
    a = ap.parse_args()

    src = load(a.labels_csv)
    final = {i: src[i]["verdict"].strip().upper() for i in src if src[i]["verdict"].strip() in ("TP", "FP")}

    print(f"=== 1. Выборка срабатываний ({a.labels_csv}) ===")
    tp_total = sum(1 for v in final.values() if v == "TP")
    fp_total = sum(1 for v in final.values() if v == "FP")
    print(f"Всего оценено срабатываний (TP + FP): {len(final)} (TP = {tp_total}, FP = {fp_total})")

    print("\n=== 2. Доля ложных срабатываний FPR = FP/(TP+FP) и 95 % ДИ Уилсона (формулы 2, 3) ===")
    cnt = defaultdict(lambda: [0, 0])  # (tool, base) -> [FP, total]
    for i, v in final.items():
        r = src[i]
        key = (r["tool"], r["base"])
        cnt[key][1] += 1
        cnt[key][0] += v == "FP"

    out_rows = []
    print(f"{'линтер':<16}{'база':<10}{'FP':>5}{'всего':>7}{'FPR':>8}   95 % ДИ Уилсона")
    for (tool, base), (fp, n) in sorted(cnt.items()):
        p, lo, hi = wilson(fp, n)
        print(f"{tool:<16}{base:<10}{fp:>5}{n:>7}{p:>8.3f}   [{lo:.3f}; {hi:.3f}]")
        out_rows.append(dict(
            tool=tool, base=base, fp=fp, total=n,
            fpr=round(p, 4), ci_low=round(lo, 4), ci_high=round(hi, 4),
        ))

    print(f"\n=== 3. Точный критерий Фишера: база против {a.ref} (формула 4) ===")
    for tool in sorted({t for t, _ in cnt}):
        if (tool, a.ref) not in cnt:
            continue
        fp_r, n_r = cnt[(tool, a.ref)]
        for (t, base), (fp, n) in sorted(cnt.items()):
            if t != tool or base == a.ref:
                continue
            table = [[fp, n - fp], [fp_r, n_r - fp_r]]
            _, p = fisher_exact(table, alternative="two-sided")
            mark = "ЗНАЧИМО" if p < 0.05 else "не значимо"
            print(f"{tool:<16}{base} vs {a.ref}: таблица {table}, p = {p:.4g}  -> {mark}")

    print("\n=== 4. Правила, формирующие ложные срабатывания ===")
    by_rule = defaultdict(Counter)
    for i, v in final.items():
        if v == "FP":
            r = src[i]
            by_rule[r["base"]][f'{r["tool"]}:{r["rule"]}'] += 1
    for base, c in sorted(by_rule.items()):
        print(f"{base}: " + ", ".join(f"{k} ({n})" for k, n in c.most_common(10)))

    res = Path("results")
    res.mkdir(exist_ok=True)

    if a.suppress and Path(a.suppress).exists():
        print(f"\n=== 5. Эффект фильтра неприменимых правил ({a.suppress}) ===")
        with open(a.suppress, encoding="utf-8") as fh:
            sup = {
                (r["base"], r["tool"], r["rule"])
                for r in csv.DictReader(fh)
                if r.get("active", "1").strip() == "1"
            }
        print(f"Активных правил в фильтре: {len(sup)}")
        agg = defaultdict(lambda: [0, 0, 0, 0])  # (tool, base) -> [FP до, всего до, FP снято, TP снято]
        for i, v in final.items():
            r = src[i]
            key = (r["tool"], r["base"])
            agg[key][0] += v == "FP"
            agg[key][1] += 1
            if (r["base"], r["tool"], r["rule"]) in sup:
                agg[key][2] += v == "FP"
                agg[key][3] += v == "TP"
        filter_rows = []
        for (tool, base), (fp, n, fp_rm, tp_rm) in sorted(agg.items()):
            if fp_rm == 0 and tp_rm == 0:
                continue
            fp2, n2 = fp - fp_rm, n - fp_rm - tp_rm
            p1 = fp / n
            p2, lo2, hi2 = wilson(fp2, n2)
            print(
                f"{tool:<16}{base:<10}FPR {p1:.3f} -> {p2:.3f} ({fp2}/{n2}, 95 % ДИ [{lo2:.3f}; {hi2:.3f}]); "
                f"снято FP: {fp_rm}/{fp}; снято TP: {tp_rm}"
            )
            filter_rows.append(dict(tool=tool, fpr_before=f"{p1:.3f}", fpr_after=f"{p2:.3f}"))
        if filter_rows:
            with open(res / "pilot_filter.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=["tool", "fpr_before", "fpr_after"])
                w.writeheader()
                w.writerows(filter_rows)

    with open(res / "pilot_fpr.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()) if out_rows else ["tool"])
        w.writeheader()
        w.writerows(out_rows)
    print("\nСохранено: results/pilot_fpr.csv")


if __name__ == "__main__":
    main()
