#!/usr/bin/env python3
"""
Автоматизированная разметка срабатываний корпуса по верифицированному своду правил.

Каждая уникальная тройка (линтер, правило, базовая ОС) размечается согласно
таблице критериев rules/label_rules.csv:
  - TP   : истинное срабатывание, относящееся к модели требований R01–R16;
  - FP   : ложное срабатывание (правило неприменимо к пакетному менеджеру базовой ОС);
  - SKIP : стилевое или эксплуатационное замечание вне модели R01–R16.

Запуск:
    python scripts/autolabel.py results/findings.csv rules/label_rules.csv --outdir labels
"""
import argparse
import collections
import csv
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Автоматизированная разметка срабатываний по rules/label_rules.csv.")
    ap.add_argument("findings_csv", help="входной CSV срабатываний (results/findings.csv)")
    ap.add_argument("rules_csv", help="таблица критериев разметки (rules/label_rules.csv)")
    ap.add_argument("--outdir", default="labels", help="каталог для сохранения размеченных таблиц")
    a = ap.parse_args()

    rb = {}
    with open(a.rules_csv, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rb[(r["tool"], r["rule"], r["base"])] = (r["verdict"], r.get("reason", ""))

    with open(a.findings_csv, encoding="utf-8") as fh:
        raw_rows = list(csv.DictReader(fh))

    rows = []
    cnt = collections.Counter()
    unmatched = collections.Counter()
    for idx, r in enumerate(raw_rows, start=1):
        m = rb.get((r["tool"], r["rule"], r["base"])) or rb.get((r["tool"], r["rule"], "*"))
        verdict, comment = m if m else ("", "UNMAPPED")
        if m:
            cnt[verdict] += 1
        else:
            unmatched[(r["tool"], r["rule"], r["base"])] += 1
        rows.append({
            "id": idx,
            "file": r["file"],
            "base": r["base"],
            "tool": r["tool"],
            "rule": r["rule"],
            "line": r.get("line", ""),
            "message": r.get("message", ""),
            "verdict": verdict,
            "comment": comment,
        })

    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    fields = ["id", "file", "base", "tool", "rule", "line", "message", "verdict", "comment"]

    all_path = outdir / "labels_all.csv"
    with open(all_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    final_rows = [r for r in rows if r["verdict"] in ("TP", "FP")]
    final_path = outdir / "labels_final.csv"
    with open(final_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(final_rows)

    print(f"Размечено срабатываний: всего={len(rows)} | TP={cnt['TP']} | FP={cnt['FP']} | SKIP={cnt['SKIP']}")
    print(f"Сохранено: {all_path} (все), {final_path} (TP/FP: {len(final_rows)} строк)")
    if unmatched:
        print("\nНеразмеченные комбинации (добавьте в rules/label_rules.csv):")
        for (t, ru, b), n in unmatched.most_common():
            print(f"  {t},{ru},{b},<TP|FP|SKIP>,<обоснование> ({n})")


if __name__ == "__main__":
    main()
