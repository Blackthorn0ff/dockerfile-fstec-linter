#!/usr/bin/env python3
"""
Подготовка очищенных эталонных файлов (seeds) из реального корпуса Dockerfile.

Отбирает файлы корпуса без целевых вносимых дефектов (R02, R03, R06–R12)
и при отсутствии непривилегированного пользователя в финальном этапе сборки
добавляет инструкцию USER (нормализация по R01).

Запуск:
    python scripts/make_seeds_from_corpus.py dockerfiles data/seeds --max 30
"""
import argparse
import re
from pathlib import Path

FROM_RE = re.compile(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+[Aa][Ss]\s+(\S+))?", re.I)
USER_RE = re.compile(r"^\s*USER\s+(\S+)", re.I)

INJECTED = {
    "R10 sudo": re.compile(r"\bsudo\b", re.I),
    "R08 curl|sh": re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sh|bash|zsh)\b", re.I),
    "R09 ADD url": re.compile(r"^\s*ADD\s+https?://", re.I | re.M),
    "R11 chmod 777": re.compile(r"chmod\s+(?:-\S+\s+)*(?:0?777|a\+rwx|a=rwx|ugo\+rwx)", re.I),
    "R07 TLS off": re.compile(r"(?:curl\b[^\n]*\s-k\b)|(?:--no-check-certificate)|(?:--insecure)", re.I),
    "R12 SSH": re.compile(r"(?:^\s*EXPOSE\s+22\b)|(?:openssh-server)|(?:\bsshd\b)", re.I | re.M),
    "R06 unsigned repo": re.compile(r"(?:trusted=yes)|(?:--nogpgcheck)|(?:--allow-unauthenticated)|(?:--nosignature)", re.I),
    "R02 secret ENV/ARG": re.compile(r"^\s*(?:ENV|ARG)\s+\w*(?:PASS|PASSWORD|TOKEN|SECRET|API[_-]?KEY|PRIVATE[_-]?KEY)\w*\s*[=\s]\s*\S", re.I | re.M),
    "R02 secret COPY": re.compile(r"^\s*COPY\s+[^\n]*(?:id_rsa|\.env\b|\.pem\b|credentials|\.key\b)", re.I | re.M),
}


def final_from(lines):
    idx = [i for i, l in enumerate(lines) if FROM_RE.match(l)]
    if not idx:
        return None, None, set()
    stages = {FROM_RE.match(l).group(2) for l in lines if FROM_RE.match(l) and FROM_RE.match(l).group(2)}
    i = idx[-1]
    img = FROM_RE.match(lines[i]).group(1)
    return i, img, stages


def is_latest_or_untagged(img, stages):
    if img in stages or "@sha256" in img:
        return False
    tail = img.split("/")[-1]
    if ":" not in tail:
        return True
    return tail.rsplit(":", 1)[1].lower() == "latest"


def last_user_ok(lines):
    idx = [i for i, l in enumerate(lines) if FROM_RE.match(l)]
    lf = idx[-1] if idx else -1
    users = [USER_RE.match(l).group(1) for i, l in enumerate(lines) if i > lf and USER_RE.match(l)]
    if not users:
        return False
    return users[-1].lower() not in ("root", "0")


def main():
    ap = argparse.ArgumentParser(description="Формирование очищенных seeds из реального корпуса Dockerfile.")
    ap.add_argument("corpus", help="каталог корпуса (dockerfiles)")
    ap.add_argument("seeds_dir", help="выходной каталог (data/seeds)")
    ap.add_argument("--max", type=int, default=30, help="максимальное число seed на каждую базу")
    a = ap.parse_args()

    corpus, seeds = Path(a.corpus), Path(a.seeds_dir)
    kept = dropped = 0
    by_base = {}
    for f in sorted(corpus.rglob("*.Dockerfile")):
        rel = f.relative_to(corpus)
        if len(rel.parts) < 2:
            continue
        base = rel.parts[0]
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        reasons = [name for name, rx in INJECTED.items() if rx.search(text)]
        _, img, stages = final_from(lines)
        if img is None:
            reasons.append("нет FROM")
        elif is_latest_or_untagged(img, stages):
            reasons.append("R03 latest/без тега")

        if reasons:
            dropped += 1
            continue
        if by_base.get(base, 0) >= a.max:
            continue

        if not last_user_ok(lines):
            add = [
                "RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser",
                "USER seeduser",
            ]
            lf = max([i for i, l in enumerate(lines) if FROM_RE.match(l)], default=-1)
            tail = [i for i, l in enumerate(lines) if i > lf and re.match(r"^\s*(CMD|ENTRYPOINT)\b", l, re.I)]
            pos = tail[0] if tail else len(lines)
            lines = lines[:pos] + add + lines[pos:]

        by_base[base] = by_base.get(base, 0) + 1
        out = seeds / base / f"real_{base}_{by_base[base]:02d}.Dockerfile"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        kept += 1

    print(f"Отобрано seed-файлов: {kept} (" + ", ".join(f"{b}={n}" for b, n in sorted(by_base.items())) + ")")
    print(f"Отбраковано файлов с исходными дефектами: {dropped}")


if __name__ == "__main__":
    main()
