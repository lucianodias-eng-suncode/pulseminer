# Security

## Reporting a vulnerability

Report it privately to contact@digitalprojects.dev. Please include the steps to reproduce, the affected commit and the impact you see. Do not open a public issue first. Reports are answered in good faith. There is no bug bounty program.

## Supported versions

Only the latest commit on `main` is maintained.

## Scope

In scope: The code in `pulseminer/`.

Out of scope (documented limits, not vulnerabilities):

- Detection is pattern based (email, CPF, CNPJ, card numbers, Brazilian mobile phones); it does not find names or addresses and is not a compliance guarantee under LGPD (ANPD) or GDPR.
- Pseudonymized data is still personal data while the salt exists.
- CSV and JSONL only, up to 200 MB, loaded into memory. Parquet is not supported.

## Design

No third-party runtime packages and no network access. Files are read locally; HTML reports are escaped and carry a restrictive Content-Security-Policy. Tokens use HMAC-SHA256 with a secret salt taken from the environment.
