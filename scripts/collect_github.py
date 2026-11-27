#!/usr/bin/env python3
"""
Вспомогательный скрипт автоматизированного сбора и дедупликации Dockerfile из открытых репозиториев GitHub
через официальный CLI-клиент `gh`.

Примеры запуска:
    python scripts/collect_github.py alt "FROM alt:" --limit 100
    python scripts/collect_github.py debian "FROM debian:12" --limit 60
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path


def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip()[:300])
    return p.stdout


def main():
    ap = argparse.ArgumentParser(description="Сбор и дедупликация Dockerfile по поисковому запросу GitHub.")
    ap.add_argument("base", help="идентификатор базы (alt / debian / astra / redos)")
    ap.add_argument("query", help="поисковый запрос, например 'FROM alt:'")
    ap.add_argument("--limit", type=int, default=100, help="максимальное число результатов поиска")
    a = ap.parse_args()

    out = Path("dockerfiles") / a.base
    out.mkdir(parents=True, exist_ok=True)
    src_csv = Path("dockerfiles/sources.csv")
    known_hashes = {hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("dockerfiles").rglob("*.Dockerfile")}
    n0 = len(list(out.glob("*.Dockerfile")))

    hits = json.loads(gh("search", "code", a.query, "--filename", "Dockerfile",
                         "--limit", str(a.limit), "--json", "repository,path,url"))
    print(f"Найдено кандидатов: {len(hits)}")

    key = re.escape(a.query.replace("FROM ", "").strip())
    from_re = re.compile(rf"(?im)^\s*FROM\s+(--platform=\S+\s+)?\S*{key}")
    new_rows, saved = [], 0
    for h in hits:
        repo = h["repository"]["nameWithOwner"]
        try:
            text = gh("api", "-H", "Accept: application/vnd.github.raw+json", f"/repos/{repo}/contents/{h['path']}")
        except RuntimeError as e:
            print(f"  пропуск {repo}/{h['path']}: {e}", file=sys.stderr)
            continue
        time.sleep(0.3)
        if not from_re.search(text):
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if digest in known_hashes:
            continue
        known_hashes.add(digest)
        idx = n0 + saved + 1
        name = f"{idx:03d}_{repo.replace('/', '_')}.Dockerfile"
        (out / name).write_text(text, encoding="utf-8")
        new_rows.append([a.base, f"{a.base}/{name}", repo, h["path"], h["url"]])
        saved += 1

    write_header = not src_csv.exists()
    with open(src_csv, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if write_header:
            w.writerow(["base", "file", "repository", "path", "url"])
        w.writerows(new_rows)
    print(f"Сохранено уникальных файлов: {saved} -> {out}/")


if __name__ == "__main__":
    main()
