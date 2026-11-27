#!/usr/bin/env python3
"""
Фильтрация кандидатов в эталонные файлы (seeds) по фактическим срабатываниям линтеров.

Исключает seed-файлы, на которых сработало хотя бы одно правило из матрицы покрытия
по целевым требованиям мутационного эксперимента (R01–R03, R06–R12).

Запуск:
    python scripts/filter_seeds.py data/seeds results/seeds_findings.csv data/coverage_matrix.csv
"""
import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

INJECTED = {"R01", "R02", "R03", "R06", "R07", "R08", "R09", "R10", "R11", "R12"}
TOOL_ALIAS = {"semgrep_std": "semgrep", "semgrep_custom": "custom"}


def norm_rule(tool, rule):
    if tool == "trivy":
        m = re.match(r"^(?:AVD-)?([A-Z]+)-?0*(\d+)$", rule.strip())
        if m:
            return f"{m.group(1)}{int(m.group(2)):03d}"
    return rule.strip()


def read(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser(description="Верификация отсутствия фоновых дефектов в seed-файлах.")
    ap.add_argument("seeds_dir", help="каталог seeds (data/seeds)")
    ap.add_argument("findings_csv", help="срабатывания на seeds (results/seeds_findings.csv)")
    ap.add_argument("matrix_csv", help="матрица покрытия (data/coverage_matrix.csv)")
    a = ap.parse_args()

    rule2req = defaultdict(set)
    for r in read(a.matrix_csv):
        t = TOOL_ALIAS.get(r["tool"].strip(), r["tool"].strip())
        rule2req[(t, norm_rule(t, r["rule"]))].add(r["req_id"].strip())

    dirty = defaultdict(set)
    for x in read(a.findings_csv):
        tool = TOOL_ALIAS.get(x["tool"], x["tool"])
        reqs = rule2req.get((tool, norm_rule(tool, x["rule"])), set()) & INJECTED
        if reqs:
            dirty[x["file"].replace("\\", "/")] |= reqs

    removed = 0
    for rel, reqs in sorted(dirty.items()):
        p = Path(a.seeds_dir) / Path(rel)
        if p.exists():
            p.unlink()
            removed += 1
            print(f"  исключён {rel} (обнаружен фоновый дефект: {', '.join(sorted(reqs))})")

    kept = len(list(Path(a.seeds_dir).rglob("*.Dockerfile")))
    print(f"Исключено файлов: {removed}; осталось чистых эталонов: {kept}")


if __name__ == "__main__":
    main()
