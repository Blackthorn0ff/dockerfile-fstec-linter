#!/usr/bin/env python3
"""
Генератор синтетических эталонных Dockerfile для различных отечественных и зарубежных базовых ОС
(ALT Linux, Debian, РЕД ОС, Astra Linux).

Запуск:
    python scripts/make_seeds.py data/seeds_synthetic --n 4
"""
import argparse
from pathlib import Path

APT = "apt-get update && apt-get install -y {pkgs} && rm -rf /var/lib/apt/lists/*"
DNF = "dnf install -y {pkgs} && dnf clean all"

BASES = {
    "alt": {"img": "alt", "tags": ["p10", "p11", "sisyphus", "p10"], "pm": APT},
    "debian": {"img": "debian", "tags": ["12", "bookworm-slim", "11", "12"], "pm": APT},
    "redos": {"img": "redos", "tags": ["7.3", "7.3", "8.0", "7.3"], "pm": DNF},
    "astra": {"img": "astra", "tags": ["1.7", "1.7", "1.8", "1.7"], "pm": APT},
}

PKGSETS = [
    "ca-certificates tzdata",
    "ca-certificates curl",
    "ca-certificates jq",
    "ca-certificates tar gzip",
    "ca-certificates python3",
    "ca-certificates git",
]
APPS = ["svc", "api", "worker", "agent", "proc", "daemon"]


def seed_text(base_key, i):
    b = BASES[base_key]
    tag = b["tags"][i % len(b["tags"])]
    pkgs = PKGSETS[i % len(PKGSETS)]
    app = APPS[i % len(APPS)]
    uid = 10001 + i
    pm = b["pm"].format(pkgs=pkgs)
    return "\n".join([
        f"FROM {b['img']}:{tag}",
        f'LABEL maintainer="security@example.org" version="1.0" vendor="{base_key}"',
        f"RUN {pm}",
        f"RUN useradd -m -u {uid} {app}user || adduser -D -u {uid} {app}user",
        f"WORKDIR /opt/{app}",
        f"COPY . /opt/{app}",
        f"USER {app}user",
        'HEALTHCHECK CMD ["true"]',
        f'CMD ["/opt/{app}/run.sh"]',
    ]) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Генерация синтетических чистых Dockerfile.")
    ap.add_argument("seeds_dir", help="каталог для сохранения файлов")
    ap.add_argument("--n", type=int, default=4, help="число файлов на каждую базовую ОС")
    ap.add_argument("--bases", nargs="+", default=list(BASES), help="список базовых ОС")
    a = ap.parse_args()

    root = Path(a.seeds_dir)
    total = 0
    for base in a.bases:
        if base not in BASES:
            print(f"Пропущена неизвестная база: {base}")
            continue
        d = root / base
        d.mkdir(parents=True, exist_ok=True)
        for i in range(a.n):
            (d / f"seed_{i+1:02d}.Dockerfile").write_text(seed_text(base, i), encoding="utf-8")
            total += 1
    print(f"Сгенерировано синтетических seed-файлов: {total}")


if __name__ == "__main__":
    main()
