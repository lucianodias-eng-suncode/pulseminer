# ADR 0001: key architecture decisions

Status: accepted (December 2026)

## Context

Data files reach dashboards and models with empty columns, changed types or personal data, and nobody notices until something breaks.

## Decisions

- **Standard library only.** Fewer supply chain risks and no install step beyond Python.
- **Keyed tokens.** The same value maps to the same token, so joins still work; without the salt the value cannot be recomputed.
- **Exit codes.** 0 passed, 2 gate failed, 1 error, so any CI can use it.

## Consequences

- Detection is pattern based (email, CPF, CNPJ, card numbers, Brazilian mobile phones); it does not find names or addresses and is not a compliance guarantee under LGPD (ANPD) or GDPR.
- Pseudonymized data is still personal data while the salt exists.
- CSV and JSONL only, up to 200 MB, loaded into memory. Parquet is not supported.
