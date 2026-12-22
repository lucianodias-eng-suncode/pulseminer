"""Command line: audit, scrub, diff. Exit 0 passed, 2 quality gate failed, 1 error."""
import argparse
import html
import json
import os
import sys
from pathlib import Path

from .audit import DataError, drift, load, profile
from .i18n import translator
from .privacy import scrub


def render_html(title, report, t):
    head = "".join(f"<th>{html.escape(t(k))}</th>" for k in ("column", "type", "nulls", "distinct", "outliers"))
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in
                         (c["name"], c["type"], f"{c['null_ratio']:.1%}", c["distinct"], c["outliers"])) + "</tr>"
        for c in report["columns"])
    return ("<!doctype html><meta charset=\"utf-8\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            f"<title>{html.escape(title)}</title><style>body{{font:16px system-ui;margin:2rem}}"
            "table{border-collapse:collapse}td,th{border:1px solid #999;padding:.3rem .6rem;text-align:left}</style>"
            f"<h1>{html.escape(title)}</h1><p>{html.escape(t('rows'))}: {report['rows']} · "
            f"{html.escape(t('duplicates'))}: {report['duplicate_rows']}</p><table><tr>{head}</tr>{body}</table>")


def _clean(text):
    return "".join(c if c.isprintable() else "?" for c in str(text))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pulseminer", description="Local data audit, PII scrubbing and drift checks.")
    parser.add_argument("--lang", choices=["en", "fr"], help="default: operating system language")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit", help="profile a CSV or JSONL file")
    audit.add_argument("file")
    audit.add_argument("--max-null-ratio", type=float, default=0.25)
    audit.add_argument("--json", dest="json_out")
    audit.add_argument("--html", dest="html_out")
    clean = commands.add_parser("scrub", help="replace personal data with keyed tokens")
    clean.add_argument("input")
    clean.add_argument("output")
    compare = commands.add_parser("diff", help="compare a baseline file with a current file")
    compare.add_argument("baseline")
    compare.add_argument("current")
    args = parser.parse_args(argv)
    t = translator(args.lang)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        if args.command == "audit":
            report = profile(*load(args.file))
            print(f"{t('rows')}: {report['rows']}  {t('columns')}: {len(report['columns'])}  "
                  f"{t('duplicates')}: {report['duplicate_rows']}")
            for c in report["columns"]:
                print(f"  {_clean(c['name'])[:32]:32} {c['type']:6} {t('nulls')} {c['null_ratio']:7.1%}  "
                      f"{t('distinct')} {c['distinct']}  {t('outliers')} {c['outliers']}")
            if args.json_out:
                Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            if args.html_out:
                Path(args.html_out).write_text(render_html(Path(args.file).name, report, t), encoding="utf-8")
            failed = any(c["null_ratio"] > args.max_null_ratio for c in report["columns"])
            print(t("failed" if failed else "passed"))
            return 2 if failed else 0
        if args.command == "scrub":
            salt = os.environ.get("PULSEMINER_SALT", "")
            if len(salt) < 16:
                print(t("need_salt"), file=sys.stderr)
                return 1
            source, target = Path(args.input), Path(args.output)
            if target.resolve() == source.resolve():
                raise DataError("output must differ from input")
            text, count = scrub(source.read_text(encoding="utf-8-sig"), salt)
            target.write_text(text, encoding="utf-8")
            print(f"{t('redacted')}: {count}. {t('written')}: {_clean(args.output)}")
            return 0
        findings = drift(profile(*load(args.baseline)), profile(*load(args.current)))
        for kind, name, detail in findings:
            print(f"  {t(kind)}: {_clean(name)} {detail}")
        print(t("failed") if findings else t("no_drift"))
        return 2 if findings else 0
    except (OSError, UnicodeDecodeError, DataError) as error:
        print(f"{t('error')}: {_clean(error)}", file=sys.stderr)
        return 1
