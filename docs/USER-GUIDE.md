# PulseMiner: user guide

For anyone who receives spreadsheets or exports and needs to check them before using or sharing them. Nothing leaves your computer.

## Get the kit

1. Download [pulseminer.zip](https://github.com/lucianodias-eng-suncode/pulseminer/releases/latest/download/pulseminer.zip) and unzip it.
2. You need Python 3.11 or newer.

## Check a file

Open a terminal inside the unzipped folder and run:
```bash
python3 -m pulseminer audit samples/customers.csv --html report.html
```
Open `report.html` in any browser. `PASSED` means no column is more than 25% empty. On Windows, type `py` instead of `python3`.

## Mask personal data

Choose a secret of 16 characters or more and keep it private.
```bash
export PULSEMINER_SALT='replace-with-your-own-long-secret'
python3 -m pulseminer scrub samples/customers.csv clean.csv
```
In PowerShell: `$env:PULSEMINER_SALT='...'`. Review the output before sharing it.

## Compare two versions

```bash
python3 -m pulseminer diff samples/customers.csv samples/customers-next.csv
```
It lists added or removed columns, type changes and large shifts, and exits with code 2 when it finds any.

## Help

Open an issue at https://github.com/lucianodias-eng-suncode/pulseminer/issues or write to contact@digitalprojects.dev. Do not send personal data.
