# PulseMiner

**Documents, English · Português · Français:** [Project brief](pulseminer-dec-2026.pdf) · [User manual](docs/pulseminer-manual-dec-2026.pdf) · [Quick guide](docs/pulseminer-quick-guide-dec-2026.pdf)

**Audit a CSV or JSONL file, mask personal data and catch dataset drift on your own machine. Python standard library only.**

[![CI](https://github.com/lucianodias-eng-suncode/pulseminer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/lucianodias-eng-suncode/pulseminer/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **MVP kit:** [download the zip](https://github.com/lucianodias-eng-suncode/pulseminer/releases/latest/download/pulseminer.zip) · **[User guide](docs/USER-GUIDE.md)**

## Overview

- **Problem:** Data files reach dashboards and models with empty columns, changed types or personal data, and nobody notices until something breaks.
- **Solution:** One command profiles the file and fails the pipeline when a quality gate is broken; other commands replace personal data with keyed tokens and compare two versions of a dataset.
- **Evidence:** Unit tests cover the gate, drift, checksum-validated identifiers, hostile inputs and HTML escaping, on three operating systems.

## Architecture

```mermaid
flowchart LR
  F[CSV or JSONL] --> L[loader]
  L --> P[profile] --> G{quality gate} -->|exit 0 or 2| CI[CI pipeline]
  P --> R[JSON and HTML report]
  L --> D[drift against a baseline]
  F --> S[scrub with salt] --> C[tokenized copy]
```

## Quick start

Requires Python 3.11 or newer.

```bash
python3 -m pulseminer audit samples/customers.csv
```

## Languages

Messages in English (default) and French, picked from the operating system language; `--lang en|fr` overrides. The French text has not been reviewed by a native speaker.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

## Limits

- Detection is pattern based (email, CPF, CNPJ, card numbers, Brazilian mobile phones); it does not find names or addresses and is not a compliance guarantee under LGPD (ANPD) or GDPR.
- Pseudonymized data is still personal data while the salt exists.
- CSV and JSONL only, up to 200 MB, loaded into memory. Parquet is not supported.

## Verify the download

```bash
gh attestation verify pulseminer.zip --repo lucianodias-eng-suncode/pulseminer
```

## About

SUN CODE .dev Solutions. A free, technological and educational project, open to dialogue: contact@digitalprojects.dev. Provided as is, under the MIT license.
