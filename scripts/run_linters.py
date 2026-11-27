#!/usr/bin/env python3
"""
Пакетный запуск статических анализаторов Dockerfile и сведение результатов в единую таблицу CSV.

Примеры запуска (из корня репозитория):
    python scripts/run_linters.py dockerfiles results/findings.csv
    python scripts/run_linters.py dockerfiles results/findings.csv --tools hadolint,checkov
    python scripts/run_linters.py mutants results/mut_findings.csv --custom-rules rules/custom.yml

Файлы ищутся рекурсивно по маске *.Dockerfile.
Базовый дистрибутив (alt / debian / astra / redos) определяется по каталогу первого уровня:
    dockerfiles/alt/001_project.Dockerfile -> base = alt

Формат выходного CSV:
    file, base, tool, rule, line, severity, message
"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ALL_TOOLS = ["hadolint", "checkov", "trivy", "semgrep_std", "semgrep_custom"]


def run(cmd):
    """Выполняет внешнюю команду и возвращает stdout независимо от кода возврата линтера."""
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.stdout


def have(binary):
    return shutil.which(binary) is not None


def find_dockerfiles(root: Path):
    return sorted(p for p in root.rglob("*.Dockerfile") if p.is_file())


def base_of(path: Path, root: Path) -> str:
    rel = path.relative_to(root)
    return rel.parts[0] if len(rel.parts) > 1 else "unknown"


def lint_hadolint(files, root):
    rows = []
    for f in files:
        out = run(["hadolint", "-f", "json", "--no-fail", str(f)])
        try:
            data = json.loads(out or "[]")
        except json.JSONDecodeError:
            print(f"[hadolint] ошибка разбора JSON для {f}", file=sys.stderr)
            continue
        for x in data:
            rows.append(dict(
                file=f.relative_to(root).as_posix(),
                base=base_of(f, root),
                tool="hadolint",
                rule=x["code"],
                line=x.get("line", ""),
                severity=x.get("level", ""),
                message=x.get("message", ""),
            ))
    return rows


def lint_checkov(files, root):
    out = run(["checkov", "-d", str(root), "--framework", "dockerfile",
               "-o", "json", "--quiet", "--compact"])
    if not out.strip():
        return []
    data = json.loads(out)
    blocks = data if isinstance(data, list) else [data]
    rows = []
    for blk in blocks:
        for x in blk.get("results", {}).get("failed_checks", []):
            p = Path(x.get("file_abs_path") or (str(root) + x["file_path"]))
            try:
                rel = p.resolve().relative_to(root.resolve())
            except ValueError:
                continue
            line = (x.get("file_line_range") or [""])[0]
            rows.append(dict(
                file=rel.as_posix(),
                base=rel.parts[0] if len(rel.parts) > 1 else "unknown",
                tool="checkov",
                rule=x["check_id"],
                line=line,
                severity=x.get("severity") or "",
                message=x.get("check_name", ""),
            ))
    return rows


def lint_trivy(files, root):
    rows = []
    for f in files:
        with tempfile.TemporaryDirectory() as td:
            shutil.copy(f, Path(td) / "Dockerfile")
            out = run(["trivy", "config", "--format", "json", "--quiet", td])
        if not out.strip():
            continue
        data = json.loads(out)
        for res in data.get("Results") or []:
            for m in res.get("Misconfigurations") or []:
                if m.get("Status", "FAIL") != "FAIL":
                    continue
                cm = m.get("CauseMetadata") or {}
                rows.append(dict(
                    file=f.relative_to(root).as_posix(),
                    base=base_of(f, root),
                    tool="trivy",
                    rule=m.get("ID") or m.get("AVDID", ""),
                    line=cm.get("StartLine", ""),
                    severity=m.get("Severity", ""),
                    message=m.get("Title", ""),
                ))
    return rows


def lint_semgrep(root, config, tool_name):
    out = run(["semgrep", "--config", config, "--json", "--quiet", "--metrics=off", str(root)])
    if not out.strip():
        print(f"[{tool_name}] пустой вывод (проверьте доступность правил {config})", file=sys.stderr)
        return []
    data = json.loads(out)
    rows = []
    for r in data.get("results", []):
        p = Path(r["path"])
        try:
            rel = p.resolve().relative_to(root.resolve())
        except ValueError:
            rel = p
        rows.append(dict(
            file=rel.as_posix(),
            base=rel.parts[0] if len(rel.parts) > 1 else "unknown",
            tool=tool_name,
            rule=r["check_id"].split(".")[-1],
            line=r["start"]["line"],
            severity=r["extra"].get("severity", ""),
            message=r["extra"].get("message", ""),
        ))
    return rows


def main():
    ap = argparse.ArgumentParser(description="Пакетный прогон линтеров Dockerfile по корпусу.")
    ap.add_argument("input_dir", help="каталог с подкаталогами базовых образов (*.Dockerfile)")
    ap.add_argument("output_csv", help="путь к выходному CSV-файлу срабатываний")
    ap.add_argument("--tools", default=",".join(ALL_TOOLS), help="список инструментов через запятую")
    ap.add_argument("--custom-rules", default="rules/custom.yml", help="путь к YAML со специализированными правилами Semgrep")
    a = ap.parse_args()

    root = Path(a.input_dir)
    files = find_dockerfiles(root)
    print(f"Найдено Dockerfile: {len(files)}")
    tools = [t.strip() for t in a.tools.split(",") if t.strip()]
    rows = []

    if "hadolint" in tools and have("hadolint"):
        rows += lint_hadolint(files, root)
        print("hadolint: завершено")
    if "checkov" in tools and have("checkov"):
        rows += lint_checkov(files, root)
        print("checkov: завершено")
    if "trivy" in tools and have("trivy"):
        rows += lint_trivy(files, root)
        print("trivy: завершено")
    if "semgrep_std" in tools and have("semgrep"):
        rows += lint_semgrep(root, "p/dockerfile", "semgrep_std")
        print("semgrep (p/dockerfile): завершено")
    if "semgrep_custom" in tools and have("semgrep") and Path(a.custom_rules).exists():
        rows += lint_semgrep(root, a.custom_rules, "semgrep_custom")
        print("semgrep (специализированные правила): завершено")

    for t in tools:
        binary = "semgrep" if t.startswith("semgrep") else t
        if not have(binary):
            print(f"ВНИМАНИЕ: анализатор '{binary}' не найден в PATH, пропущен", file=sys.stderr)

    Path(a.output_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.output_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "base", "tool", "rule", "line", "severity", "message"])
        w.writeheader()
        w.writerows(rows)
    print(f"Сохранено срабатываний: {len(rows)} -> {a.output_csv}")


if __name__ == "__main__":
    main()
