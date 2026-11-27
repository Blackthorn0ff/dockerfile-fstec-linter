#!/usr/bin/env python3
"""
Генератор мутантов Dockerfile для оценки полноты и точности обнаружения дефектов (гипотеза H3).

Запуск:
    python scripts/mutate.py data/seeds mutants
    python scripts/mutate.py data/seeds mutants --variants data/mutations.csv

Вход:
  - data/seeds/<база>/<имя>.Dockerfile — эталонно очищенные файлы без целевых дефектов;
  - data/mutations.csv — шаблоны вносимых дефектов (столбцы cls, req, base, line).

Выход:
  - mutants/<база>/<имя>__<КЛАСС>_<N>.Dockerfile — мутанты с одиночным дефектом в итоговом этапе сборки;
  - mutants/<база>/<имя>__CLEAN.Dockerfile — контрольные копии исходных очищенных файлов;
  - mutants/ground_truth.csv — эталонная разметка (file, base, cls, req, line).
"""
import argparse
import csv
import re
from pathlib import Path

FROM_RE = re.compile(r"^\s*FROM\s", re.I)
USER_RE = re.compile(r"^\s*USER\s", re.I)


def last_from(lines):
    idx = [i for i, l in enumerate(lines) if FROM_RE.match(l)]
    return idx[-1] if idx else 0


def insert_after_from(lines, text):
    i = last_from(lines) + 1
    return lines[:i] + [text] + lines[i:], i + 1


def op_root(lines):
    return lines + ["USER root"], len(lines) + 1


def op_nouser(lines):
    lf = last_from(lines)
    users = [i for i, l in enumerate(lines) if USER_RE.match(l) and i > lf]
    if not users:
        return None, None
    return [l for i, l in enumerate(lines) if i not in users], users[-1] + 1


def op_latest(lines):
    i = last_from(lines)
    m = re.match(r"^(\s*FROM\s+(?:--platform=\S+\s+)?)(\S+)(.*)$", lines[i], re.I)
    if not m:
        return None, None
    img = re.sub(r"@sha256:[0-9a-f]+", "", m.group(2))
    name = img.rsplit(":", 1)[0] if ":" in img.split("/")[-1] else img
    new = lines[:]
    new[i] = f"{m.group(1)}{name}:latest{m.group(3)}"
    return new, i + 1


def op_notag(lines):
    new, line = op_latest(lines)
    if new is None:
        return None, None
    new[line - 1] = new[line - 1].replace(":latest", "", 1)
    return new, line


STRUCT_OPS = [
    ("ROOT", "R01", op_root),
    ("NOUSER", "R01", op_nouser),
    ("LATEST", "R03", op_latest),
    ("NOTAG", "R03", op_notag),
]


def main():
    ap = argparse.ArgumentParser(description="Генерация мутационного набора Dockerfile.")
    ap.add_argument("seeds", help="каталог очищенных файлов (data/seeds)")
    ap.add_argument("out", help="выходной каталог для мутантов (mutants)")
    ap.add_argument("--variants", default="data/mutations.csv", help="таблица шаблонов дефектов")
    a = ap.parse_args()

    with open(a.variants, encoding="utf-8") as fh:
        variants = list(csv.DictReader(fh))

    seeds, out = Path(a.seeds), Path(a.out)
    gt = []
    seed_files = sorted(seeds.rglob("*.Dockerfile"))
    for seed in seed_files:
        base = seed.relative_to(seeds).parts[0]
        lines = seed.read_text(encoding="utf-8").splitlines()
        (out / base).mkdir(parents=True, exist_ok=True)

        def save(name, new_lines, cls=None, req=None, line=None):
            p = out / base / f"{seed.stem}__{name}.Dockerfile"
            p.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
            if cls:
                gt.append(dict(file=p.relative_to(out).as_posix(), base=base, cls=cls, req=req, line=line))

        save("CLEAN", lines)
        for cls, req, fn in STRUCT_OPS:
            new, line = fn(lines)
            if new is not None:
                save(cls, new, cls, req, line)
        counter = {}
        for v in variants:
            if v["base"].strip() not in ("*", base):
                continue
            cls = v["cls"].strip()
            counter[cls] = counter.get(cls, 0) + 1
            new, line = insert_after_from(lines, v["line"])
            save(f"{cls}_{counter[cls]}", new, cls, v["req"].strip(), line)

    with open(out / "ground_truth.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "base", "cls", "req", "line"])
        w.writeheader()
        w.writerows(gt)
    print(f"Исходных seeds: {len(seed_files)}; сгенерировано мутантов: {len(gt)}; эталон: {out / 'ground_truth.csv'}")


if __name__ == "__main__":
    main()
