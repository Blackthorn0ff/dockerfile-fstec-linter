# dockerfile-fstec-linter

**Статический анализ безопасности `Dockerfile` для отечественных ОС с учётом требований ФСТЭК России**  
*Static Analysis Framework, Specialized Semgrep Rules, False-Positive Filter for `apt-rpm` (ALT Linux), and Replication Package*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![FSTEC Order 118](https://img.shields.io/badge/ФСТЭК-Приказ%20№%20118-2ea44f.svg)](https://fstec.ru)

---

## О проекте

Открытые статические анализаторы `Dockerfile` (**hadolint**, **Checkov**, **Trivy**, **Semgrep**) ориентированы преимущественно на зарубежные базовые образы экосистемы Debian/Ubuntu (`apt-dpkg`) и Alpine (`apk`). При проверке сборочных файлов на базе отечественного дистрибутива **ALT Linux** (гибридный пакетный менеджер `apt-rpm`) штатные правила порождают систематические ложные срабатывания (до **62,0 %** у `hadolint` и **35,8 %** у `Trivy`), буквальное исправление которых нарушает сборку образа, и одновременно пропускают ряд критических дефектов из модели требований ФСТЭК России.

Репозиторий объединяет **практический инструментарий анализа для конвейеров CI/CD** и **полный воспроизводимый пакет экспериментального исследования**:

1. **Набор из 10 специализированных правил Semgrep** (`rules/custom.yml`), закрывающих пробелы штатных линтеров по проверке подписи репозиториев `apt-rpm` (ALT Linux), `apt` (Astra Linux / Debian) и `rpm`/`dnf` (РЕД ОС), закреплению образов по `@sha256`, блокировке `curl | sh`, `chmod 777`, отключения TLS и утечки секретов в слои образа.
2. **Фильтр неприменимых правил** (`rules/suppress.csv`), устраняющий ложные срабатывания `apt-dpkg`-специфичных проверок (`DL3015`, `DL3008`, `DS-0029`) на образах ALT Linux без потери истинных срабатываний (`FPR: 0,620 → 0,000` и `0,358 → 0,000`, снято `TP = 0`).
3. **Модель из 16 проверяемых требований безопасности `R01–R16`** (`data/requirements.csv`, `data/coverage_matrix.csv`), гармонизированную с приказом ФСТЭК России от 04.07.2022 № 118, ГОСТ Р 56939–2024, CIS Docker Benchmark v1.7.0 и Банком данных угроз (БДУ) ФСТЭК России.
4. **Единый CLI-анализатор `fstec_lint.py`**, автоматически определяющий семейство базовой ОС, агрегирующий установленные линтеры, применяющий фильтр `apt-rpm` и формирующий отчёт с привязкой к требованиям `R01–R16` в форматах `table`, `json` и `csv`.
5. **Корпус и скрипты воспроизведения экспериментов**: 72 реальных `Dockerfile` (ALT Linux и Debian), 51 эталонный `seed`-файл, 969 мутантов и скрипты расчёта интервалов Уилсона, точного критерия Фишера, ЦЛП, решётки формальных понятий (FCA), бутстреп-интервалов и критерия Мак-Немара.

---

## Основные результаты исследования

| Показатель | Штатная конфигурация (`STD`) | Расширенная конфигурация (`EXT`) | Статистическая значимость |
| :--- | :---: | :---: | :---: |
| **FPR на ALT Linux (`hadolint`)** | `0,620` `[0,531; 0,701]` | **`0,000`** `[0,000; 0,077]` | $p = 3{,}97 \cdot 10^{-25}$ (Фишер) |
| **FPR на ALT Linux (`Trivy`)** | `0,358` `[0,274; 0,451]` | **`0,000`** `[0,000; 0,052]` | $p = 6{,}43 \cdot 10^{-13}$ (Фишер) |
| **Охват требований ФСТЭК (`R01–R16`)** | `11 / 16` | **`14 / 16`** | — |
| **Взвешенное покрытие $\mathrm{Cov}(L)$** | `0,654` | **`0,885`** | ЦЛП оптимум: 14 правил |
| **Полнота обнаружения дефектов $R$** | `0,562` `[0,531; 0,594]` | **`0,996`** `[0,992; 0,999]` | $p \approx 6{,}64 \cdot 10^{-93}$ (Мак-Немар) |
| **Мера $F_1$ (при $P = 1{,}000$)** | `0,720` `[0,693; 0,745]` | **`0,998`** `[0,996; 0,999]` | $\chi^2 = 418{,}0$ ($b=0, c=420$) |

---

## Быстрый старт

### 1. Установка зависимостей

Для воспроизведения всех статистических таблиц и графиков достаточно Python 3.10+ и научных библиотек:

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Для запуска статического анализа новых `Dockerfile` установите используемые анализаторы (минимум `semgrep` для специализированных правил; для полного контура `EXT` — все четыре):

```bash
pip install semgrep checkov
# macOS (Homebrew): brew install hadolint trivy
# Linux / Windows: бинарные пакеты hadolint и trivy с официальных страниц релизов GitHub
```

### 2. Проверка Dockerfile через единый CLI (`fstec_lint.py`)

Проверка одного сборочного файла или целого каталога с автоматическим определением базового образа (`alt`, `astra`, `redos`, `debian`), фильтрацией ложных срабатываний `apt-rpm` и маппингом на требования `R01–R16`:

```bash
# Табличный отчёт в терминале
python fstec_lint.py dockerfiles/alt/001_actions_alt_linux.Dockerfile

# Проверка каталога с выгрузкой в JSON и ненулевым кодом возврата для блокировки в CI/CD
python fstec_lint.py dockerfiles/alt --format json --strict
```

Использование только набора из 10 специализированных правил напрямую через `semgrep`:

```bash
semgrep --config rules/custom.yml --metrics=off path/to/Dockerfile
```

### 3. Пример интеграции в CI/CD (GitLab CI / GitHub Actions)

```yaml
dockerfile-security-gate:
  stage: test
  image: python:3.12-slim
  before_script:
    - pip install --no-cache-dir semgrep checkov pyyaml
  script:
    - python fstec_lint.py Dockerfile --strict
```

---

## Воспроизведение результатов статьи

Все первичные результаты сканирования корпуса (`results/findings.csv`) и 969 мутантов (`results/mut_findings.csv`) включены в репозиторий, поэтому полный пересчёт таблиц 1–6 и построение графиков выполняются за несколько секунд одной командой на любой ОС (Linux, macOS, Windows):

```bash
python reproduce.py
```

Либо по отдельным этапам исследования:

```bash
# 1. Доля ложных срабатываний (FPR), 95% ДИ Уилсона, точный критерий Фишера и фильтр (Табл. 2)
python scripts/pilot_stats.py labels/labels_final.csv --ref debian

# 2. Взвешенное покрытие требований ФСТЭК, ЦЛП и решётка формальных понятий FCA (Табл. 1, 3, 4)
python scripts/coverage.py data/requirements.csv data/coverage_matrix.csv

# 3. Мутационный эксперимент STD vs EXT, бутстреп-интервалы и критерий Мак-Немара (Табл. 5, 6)
python scripts/experiment.py mutants results/mut_findings.csv data/coverage_matrix.csv

# 4. Построение графиков журнального качества 300 dpi (figures/*.png)
python scripts/plots.py
```

Для полного повторного сканирования корпуса и мутантов установленными бинарными линтерами:

```bash
python scripts/run_linters.py dockerfiles results/findings.csv
python scripts/autolabel.py results/findings.csv rules/label_rules.csv --outdir labels
python scripts/mutate.py data/seeds mutants
python scripts/run_linters.py mutants results/mut_findings.csv
```

---

## Структура репозитория

```text
dockerfile-fstec-linter/
├── fstec_lint.py                # Единый CLI-анализатор Dockerfile для разработчиков и CI/CD
├── reproduce.py                 # Скрипт полного воспроизведения расчётов и графиков статьи
├── rules/
│   ├── custom.yml               # 10 специализированных правил Semgrep (R02, R04, R06–R08, R11, R12)
│   ├── suppress.csv             # Фильтр неприменимых apt-dpkg правил для ALT Linux (apt-rpm)
│   └── label_rules.csv          # Верифицированные критерии разметки срабатываний (TP / FP / SKIP)
├── data/
│   ├── requirements.csv         # Модель из 16 требований R01–R16 (ФСТЭК № 118, ГОСТ Р 56939, CIS, БДУ)
│   ├── coverage_matrix.csv      # Матрица соответствия правил линтеров требованиям безопасности
│   ├── mutations.csv            # Шаблоны вносимых дефектов для мутационного тестирования
│   └── seeds/                   # 51 очищенный эталонный Dockerfile (25 ALT Linux, 26 Debian)
├── dockerfiles/                 # Корпус из 72 реальных Dockerfile (36 ALT Linux, 36 Debian)
├── mutants/                     # 969 сгенерированных мутантов, 51 CLEAN-файл и ground_truth.csv
├── labels/                      # Размеченные срабатывания корпуса (labels_all.csv, labels_final.csv)
├── evidence/                    # Протоколы верификации поведения apt-rpm внутри контейнера alt:p10
├── results/                     # Итоговые таблицы метрик, решётка FCA (.dot) и сводки прогонов
├── figures/                     # Графики исследования (PNG, 300 dpi, цвет + штриховка для ч/б печати)
├── test/                        # Контрольные микронаборы Dockerfile (probe/, multi/, clean/)
└── scripts/                     # Модули статистической обработки, ЦЛП, FCA и генерации мутантов
```

---

## Специализированные правила Semgrep (`rules/custom.yml`)

| Идентификатор правила | Треб. | Назначение |
| :--- | :---: | :--- |
| `ru-curl-pipe-shell` | `R08` | Выявление загрузки и запуска сетевых скриптов без проверки целостности (`curl \| sh`, `wget \| bash`) |
| `ru-chmod-777` | `R11` | Обнаружение выдачи избыточных прав доступа (`chmod 777`, `a+rwx`, `ugo+rwx`) |
| `ru-apt-repo-trusted` | `R06` | Отключение проверки подписи репозиториев Debian / Astra Linux (`[trusted=yes]`, `--allow-insecure-repositories`) |
| `alt-repo-without-key` | `R06` | Подключение репозитория `apt-rpm` в ALT Linux без указания ключа подписи ветки (`rpm http://...` вместо `rpm [p10] ...`) |
| `rpm-family-nogpgcheck` | `R06` | Отключение проверки GPG-подписи пакетов в RPM-дистрибутивах РЕД ОС / ALT Linux (`--nogpgcheck`, `gpgcheck=0`, `--nosignature`) |
| `ru-tls-verify-disabled` | `R07` | Отключение проверки TLS-сертификатов (`curl -k`, `wget --no-check-certificate`, `--trusted-host`, `GIT_SSL_NO_VERIFY`, `NODE_TLS_REJECT_UNAUTHORIZED=0`) |
| `ru-secret-in-env-arg` | `R02` | Жёстко заданные пароли, токены и ключи в инструкциях `ENV` и `ARG` |
| `ru-copy-secret-file` | `R02` | Копирование приватных ключей и файлов учётных данных (`id_rsa`, `.pem`, `.key`, `.env`, `.netrc`) в слои образа |
| `ru-from-without-digest` | `R04` | Отсутствие криптографической фиксации базового образа по SHA-256 дайджесту (`@sha256:...`) |
| `ru-ssh-in-image` | `R12` | Открытие порта 22 (`EXPOSE 22`) или установка `openssh-server` внутри контейнерного образа |

---

## English Summary

**`dockerfile-fstec-linter`** is an open-source static security analysis toolkit and replication package for Dockerfiles targeting Russian Linux distributions (specifically **ALT Linux** with the `apt-rpm` package manager, **Astra Linux**, and **RED OS**) under **FSTEC of Russia** container security regulations (Order No. 118, GOST R 56939–2024, and FSTEC Threat Database). It provides 10 specialized Semgrep rules, an `apt-rpm` false-positive suppression filter, a unified CLI wrapper (`fstec_lint.py`), and the complete dataset (72 real-world Dockerfiles and 969 mutants) to reproduce all statistical findings reported in our paper.

---

## Цитирование

При использовании материалов репозитория в научных публикациях просим ссылаться на работу:

> Баймашкин Т. И., Высоцкий В. М., Карасев П. И. Статический анализ Dockerfile с учётом российской специфики: ложные срабатывания, полнота покрытия требований ФСТЭК и специализированные правила. — ФГБОУ ВО «МИРЭА – Российский технологический университет», 2026.

## Лицензия

Проект распространяется на условиях лицензии [MIT](LICENSE).
