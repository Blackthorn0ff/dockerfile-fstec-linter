#!/usr/bin/env python3
"""
reproduce.py — Полное воспроизведение статистических расчётов, таблиц и графиков статьи
по сохранённым экспериментальным данным репозитория (не требует пересканирования Docker-контейнеров).

Запуск из корня репозитория:
    python reproduce.py

Выполняет последовательно:
  1) оценку доли ложных срабатываний FPR, 95 % ДИ Уилсона, точный критерий Фишера и эффект фильтра (табл. 2);
  2) расчёт взвешенного покрытия модели R01–R16, ЦЛП и решётки формальных понятий FCA (табл. 1, 3, 4);
  3) расчёт точности P, полноты R, меры F1 (бутстреп) и критерия Мак-Немара на 969 мутантах (табл. 5, 6);
  4) генерацию иллюстраций 300 dpi в каталоге figures/.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    (
        "Гипотеза H1: оценка FPR, ДИ Уилсона, критерий Фишера и фильтр правил (табл. 2)",
        [sys.executable, "scripts/pilot_stats.py", "labels/labels_final.csv", "--ref", "debian"],
        ROOT / "results" / "pilot_output.txt",
    ),
    (
        "Гипотеза H2: полнота покрытия требований ФСТЭК, ЦЛП и решётка понятий FCA (табл. 1, 3, 4)",
        [sys.executable, "scripts/coverage.py", "data/requirements.csv", "data/coverage_matrix.csv"],
        ROOT / "results" / "coverage_output.txt",
    ),
    (
        "Гипотеза H3: мутационный эксперимент STD vs EXT, бутстреп и Мак-Немар (табл. 5, 6)",
        [sys.executable, "scripts/experiment.py", "mutants", "results/mut_findings.csv", "data/coverage_matrix.csv"],
        ROOT / "results" / "experiment_output.txt",
    ),
    (
        "Построение графиков (figures/*.png, 300 dpi)",
        [sys.executable, "scripts/plots.py"],
        None,
    ),
]


def main():
    for title, cmd, log_file in STEPS:
        print("=" * 78)
        print(f">>> {title}")
        print("=" * 78)
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            print(proc.stdout)
            print(proc.stderr, file=sys.stderr)
            sys.exit(proc.returncode)
        print(proc.stdout)
        if log_file is not None:
            log_file.write_text(proc.stdout, encoding="utf-8")

    print("=" * 78)
    print("Воспроизведение всех таблиц и графиков успешно завершено.")
    print("=" * 78)


if __name__ == "__main__":
    main()
