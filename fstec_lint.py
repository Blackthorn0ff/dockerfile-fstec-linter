#!/usr/bin/env python3
"""
fstec_lint.py — Единый CLI-анализатор безопасности Dockerfile с учётом российской специфики
(ALT Linux / apt-rpm, Astra Linux, РЕД ОС) и требований ФСТЭК России (приказ № 118, БДУ ФСТЭК).

Возможности:
  - Автоматическое распознавание базового дистрибутива (alt, astra, redos, debian) по инструкции FROM;
  - Агрегация доступных анализаторов (hadolint, checkov, trivy, semgrep p/dockerfile)
    и 10 специализированных правил Semgrep (rules/custom.yml);
  - Подавление ложных срабатываний пакетного менеджера apt-rpm на ALT Linux по фильтру rules/suppress.csv;
  - Привязка каждого срабатывания к модели требований безопасности R01–R16 и весам критичности ФСТЭК;
  - Поддержка форматов вывода table, json, csv и режима строгой блокировки в конвейерах CI/CD (--strict).

Примеры использования:
    python fstec_lint.py Dockerfile
    python fstec_lint.py dockerfiles/alt --format table
    python fstec_lint.py path/to/Dockerfile --format json --strict
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
FROM_RE = re.compile(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", re.I | re.M)
TOOL_NORM = {"semgrep_std": "semgrep_std", "semgrep_custom": "custom"}


def norm_rule(tool: str, rule: str) -> str:
    if tool == "trivy":
        m = re.match(r"^(?:AVD-)?([A-Z]+)-?0*(\d+)$", rule.strip())
        if m:
            return f"{m.group(1)}{int(m.group(2)):03d}"
    return rule.strip()


def detect_base(dockerfile_path: Path) -> str:
    """Определяет семейство базового образа по финальному внешнему образу FROM и характерным командам."""
    text = dockerfile_path.read_text(encoding="utf-8", errors="replace")
    images = [m.group(1).lower() for m in FROM_RE.finditer(text)]
    joined = " ".join(images)
    if any(k in joined for k in ("alt:", "/alt:", "altlinux", "sisyphus")) or "apt-repo" in text.lower():
        return "alt"
    if "astra" in joined or "alse" in joined:
        return "astra"
    if "redos" in joined or "redsoft" in joined:
        return "redos"
    if any(k in joined for k in ("debian", "ubuntu")):
        return "debian"
    return "generic"


def collect_targets(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files = sorted(
        p for p in target.rglob("*")
        if p.is_file() and (
            p.name == "Dockerfile"
            or p.name.startswith("Dockerfile.")
            or p.suffix.lower() == ".dockerfile"
        )
    )
    return files


def run_cmd(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.stdout


def load_metadata(reqs_csv: Path, matrix_csv: Path, suppress_csv: Path):
    reqs = {}
    if reqs_csv.exists():
        with open(reqs_csv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                w = round((int(r["k"]) + int(r["i"]) + int(r["a"])) / 3.0, 3)
                reqs[r["req_id"]] = {"text": r["text"], "source": r["source"], "weight": w}

    rule_map: dict[tuple[str, str], list[str]] = {}
    if matrix_csv.exists():
        with open(matrix_csv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                key = (r["tool"].strip(), norm_rule(r["tool"].strip(), r["rule"]))
                rule_map.setdefault(key, []).append(r["req_id"].strip())

    suppress = set()
    if suppress_csv.exists():
        with open(suppress_csv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("active", "1").strip() == "1":
                    suppress.add((r["base"].strip(), r["tool"].strip(), norm_rule(r["tool"].strip(), r["rule"])))

    return reqs, rule_map, suppress


def scan_file(path: Path, base: str, tools: list[str], custom_rules: Path) -> list[dict]:
    findings = []
    rel_name = path.as_posix()

    if "hadolint" in tools and shutil.which("hadolint"):
        out = run_cmd(["hadolint", "-f", "json", "--no-fail", str(path)])
        for x in json.loads(out or "[]"):
            findings.append({
                "file": rel_name, "base": base, "tool": "hadolint",
                "rule": x["code"], "line": x.get("line", ""),
                "severity": str(x.get("level", "")).upper(), "message": x.get("message", ""),
            })

    with tempfile.TemporaryDirectory() as td:
        tmp_df = Path(td) / "Dockerfile"
        shutil.copy(path, tmp_df)

        if "checkov" in tools and shutil.which("checkov"):
            out = run_cmd(["checkov", "-f", str(tmp_df), "--framework", "dockerfile", "-o", "json", "--quiet", "--compact"])
            if out.strip():
                data = json.loads(out)
                blocks = data if isinstance(data, list) else [data]
                for blk in blocks:
                    for x in blk.get("results", {}).get("failed_checks", []):
                        line = (x.get("file_line_range") or [""])[0]
                        findings.append({
                            "file": rel_name, "base": base, "tool": "checkov",
                            "rule": x["check_id"], "line": line,
                            "severity": str(x.get("severity") or "MEDIUM").upper(),
                            "message": x.get("check_name", ""),
                        })

        if "trivy" in tools and shutil.which("trivy"):
            out = run_cmd(["trivy", "config", "--format", "json", "--quiet", td])
            if out.strip():
                data = json.loads(out)
                for res in data.get("Results") or []:
                    for m in res.get("Misconfigurations") or []:
                        if m.get("Status", "FAIL") != "FAIL":
                            continue
                        cm = m.get("CauseMetadata") or {}
                        findings.append({
                            "file": rel_name, "base": base, "tool": "trivy",
                            "rule": m.get("ID") or m.get("AVDID", ""),
                            "line": cm.get("StartLine", ""),
                            "severity": str(m.get("Severity", "")).upper(),
                            "message": m.get("Title", ""),
                        })

        if shutil.which("semgrep"):
            if "semgrep_std" in tools:
                out = run_cmd(["semgrep", "--config", "p/dockerfile", "--json", "--quiet", "--metrics=off", str(tmp_df)])
                if out.strip():
                    for r in json.loads(out).get("results", []):
                        findings.append({
                            "file": rel_name, "base": base, "tool": "semgrep_std",
                            "rule": r["check_id"].split(".")[-1],
                            "line": r["start"]["line"],
                            "severity": str(r["extra"].get("severity", "")).upper(),
                            "message": r["extra"].get("message", ""),
                        })
            if "semgrep_custom" in tools and custom_rules.exists():
                out = run_cmd(["semgrep", "--config", str(custom_rules), "--json", "--quiet", "--metrics=off", str(tmp_df)])
                if out.strip():
                    for r in json.loads(out).get("results", []):
                        findings.append({
                            "file": rel_name, "base": base, "tool": "semgrep_custom",
                            "rule": r["check_id"].split(".")[-1],
                            "line": r["start"]["line"],
                            "severity": str(r["extra"].get("severity", "")).upper(),
                            "message": r["extra"].get("message", ""),
                        })

    return findings


def main():
    ap = argparse.ArgumentParser(
        description="Статический анализатор безопасности Dockerfile с учётом требований ФСТЭК России и специфики apt-rpm."
    )
    ap.add_argument("target", help="путь к Dockerfile или каталогу с Dockerfile")
    ap.add_argument("--base", choices=["auto", "alt", "debian", "astra", "redos", "generic"], default="auto",
                    help="семейство базовой ОС (по умолчанию auto — автоопределение по FROM)")
    ap.add_argument("--tools", default="hadolint,checkov,trivy,semgrep_std,semgrep_custom",
                    help="перечень запускаемых анализаторов через запятую")
    ap.add_argument("--custom-rules", default=str(ROOT_DIR / "rules" / "custom.yml"),
                    help="путь к набору специализированных правил Semgrep")
    ap.add_argument("--suppress", default=str(ROOT_DIR / "rules" / "suppress.csv"),
                    help="путь к фильтру неприменимых правил")
    ap.add_argument("--no-suppress", action="store_true",
                    help="отключить фильтрацию неприменимых правил (для сравнения с базовым режимом)")
    ap.add_argument("--include-unmapped", action="store_true",
                    help="включать стилевые замечания линтеров вне модели требований R01–R16")
    ap.add_argument("--format", choices=["table", "json", "csv"], default="table",
                    help="формат отчёта (table, json, csv)")
    ap.add_argument("--strict", action="store_true",
                    help="завершать процесс с кодом 1 при обнаружении нарушений R01–R16 (для CI/CD)")
    a = ap.parse_args()

    target = Path(a.target)
    if not target.exists():
        print(f"Ошибка: путь '{target}' не найден.", file=sys.stderr)
        sys.exit(2)

    files = collect_targets(target)
    if not files:
        print(f"Dockerfile не найдены в '{target}'.", file=sys.stderr)
        sys.exit(0)

    tools = [t.strip() for t in a.tools.split(",") if t.strip()]
    available = [
        t for t in tools
        if shutil.which("semgrep" if t.startswith("semgrep") else t) is not None
    ]
    if not available:
        print(
            "ВНИМАНИЕ: в системном PATH не найден ни один из анализаторов (hadolint, checkov, trivy, semgrep).\n"
            "Установите хотя бы semgrep (`pip install semgrep`) для запуска специализированных правил rules/custom.yml.",
            file=sys.stderr,
        )
        sys.exit(2)

    reqs, rule_map, suppress = load_metadata(
        ROOT_DIR / "data" / "requirements.csv",
        ROOT_DIR / "data" / "coverage_matrix.csv",
        Path(a.suppress),
    )

    enriched = []
    suppressed_count = 0
    for f in files:
        base = detect_base(f) if a.base == "auto" else a.base
        raw = scan_file(f, base, available, Path(a.custom_rules))
        for item in raw:
            n_rule = norm_rule(item["tool"], item["rule"])
            if not a.no_suppress and (base, item["tool"], n_rule) in suppress:
                suppressed_count += 1
                continue
            m_tool = TOOL_NORM.get(item["tool"], item["tool"])
            req_ids = rule_map.get((m_tool, n_rule), [])
            if not req_ids and not a.include_unmapped:
                continue
            req_str = ",".join(req_ids) if req_ids else "STYLE"
            sources = "; ".join(reqs[r]["source"] for r in req_ids if r in reqs)
            enriched.append({
                **item,
                "req_id": req_str,
                "normative_source": sources,
            })

    if a.format == "json":
        print(json.dumps({
            "scanned_files": len(files),
            "active_tools": available,
            "suppressed_false_positives": suppressed_count,
            "violations_count": len(enriched),
            "violations": enriched,
        }, ensure_ascii=False, indent=2))
    elif a.format == "csv":
        w = csv.DictWriter(
            sys.stdout,
            fieldnames=["file", "base", "req_id", "tool", "rule", "line", "severity", "message", "normative_source"],
        )
        w.writeheader()
        w.writerows(enriched)
    else:
        print(f"Проверено файлов: {len(files)} | Активные анализаторы: {', '.join(available)}")
        print(f"Отфильтровано ложных срабатываний (apt-rpm): {suppressed_count} | Найдено нарушений: {len(enriched)}")
        if enriched:
            print("-" * 108)
            print(f"{'Файл':<34} {'База':<7} {'Треб.':<7} {'Инструмент:Правило':<28} {'Стр.':<5} {'Описание'}")
            print("-" * 108)
            for v in enriched:
                fname = Path(v["file"]).name[:33]
                tr = f"{v['tool']}:{v['rule']}"[:27]
                print(f"{fname:<34} {v['base']:<7} {v['req_id']:<7} {tr:<28} {str(v['line']):<5} {v['message']}")

    if a.strict and any(v["req_id"] != "STYLE" for v in enriched):
        sys.exit(1)


if __name__ == "__main__":
    main()
