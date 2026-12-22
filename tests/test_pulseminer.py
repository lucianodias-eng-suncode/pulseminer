import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pulseminer import audit, privacy
from pulseminer.cli import main
from pulseminer.i18n import MESSAGES, detect_language

ROOT = Path(__file__).resolve().parent.parent
SALT = "unit-test-salt-0123456789"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(["--lang", "en", *argv])
    return code, out.getvalue(), err.getvalue()


class PrivacyTests(unittest.TestCase):
    def test_replaces_valid_identifiers_only(self):
        text = "a@example.com 529.982.247-25 111.111.111-11 4111 1111 1111 1111 (11) 99999-9999"
        clean, count = privacy.scrub(text, SALT)
        self.assertEqual(count, 4)
        self.assertIn("111.111.111-11", clean)
        for secret in ("a@example.com", "529.982.247-25", "4111 1111", "99999-9999"):
            self.assertNotIn(secret, clean)

    def test_cnpj_numeric_and_alphanumeric(self):
        self.assertTrue(privacy.valid_cnpj("11.222.333/0001-81"))
        self.assertTrue(privacy.valid_cnpj("12.ABC.345/01DE-35"))
        self.assertFalse(privacy.valid_cnpj("11.222.333/0001-80"))

    def test_tokens_are_stable_and_keyed(self):
        self.assertEqual(privacy.token("email", "A@Example.com", SALT), privacy.token("email", "a@example.com", SALT))
        self.assertNotEqual(privacy.token("email", "a@example.com", SALT), privacy.token("email", "a@example.com", "x" * 16))

    def test_huge_hostile_line_finishes(self):
        privacy.scrub("a" * 200_000 + "@" + "1 " * 100_000, SALT)


class AuditTests(unittest.TestCase):
    def test_profile_and_gate(self):
        report = audit.profile(*audit.load(ROOT / "samples" / "customers.csv"))
        columns = {c["name"]: c for c in report["columns"]}
        self.assertEqual(report["rows"], 5)
        self.assertEqual(columns["city"]["null_ratio"], 0.2)
        self.assertEqual(columns["amount"]["outliers"], 1)
        self.assertEqual(run("audit", str(ROOT / "samples" / "customers.csv"))[0], 0)
        self.assertEqual(run("audit", str(ROOT / "samples" / "customers.csv"), "--max-null-ratio", "0.1")[0], 2)

    def test_drift(self):
        code, out, _ = run("diff", str(ROOT / "samples" / "customers.csv"), str(ROOT / "samples" / "customers-next.csv"))
        self.assertEqual(code, 2)
        for text in ("Column removed: city", "Column added: channel", "Type changed: amount"):
            self.assertIn(text, out)

    def test_bad_inputs_are_errors_not_crashes(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, body in {"a.jsonl": "[1]\n", "b.jsonl": "{bad\n", "c.csv": "", "d.csv": "a,a\n1,2\n",
                               "e.csv": "a\n1,2\n", "f.jsonl": "[" * 100_000}.items():
                path = Path(folder, name)
                path.write_text(body, encoding="utf-8")
                self.assertEqual(run("audit", str(path))[0], 1, name)

    def test_html_report_escapes_content(self):
        with tempfile.TemporaryDirectory() as folder:
            data, page = Path(folder, "x.csv"), Path(folder, "x.html")
            data.write_text("<script>alert(1)</script>\n1\n", encoding="utf-8")
            run("audit", str(data), "--html", str(page))
            self.assertNotIn("<script>alert", page.read_text(encoding="utf-8"))

    def test_scrub_needs_salt_and_never_overwrites_input(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"PULSEMINER_SALT": "short"}):
            source = Path(folder, "in.txt")
            source.write_text("a@example.com", encoding="utf-8")
            self.assertEqual(run("scrub", str(source), str(Path(folder, "out.txt")))[0], 1)
            os.environ["PULSEMINER_SALT"] = SALT
            self.assertEqual(run("scrub", str(source), str(source))[0], 1)
            self.assertEqual(run("scrub", str(source), str(Path(folder, "out.txt")))[0], 0)
            self.assertNotIn("@example.com", Path(folder, "out.txt").read_text(encoding="utf-8"))


class LanguageTests(unittest.TestCase):
    def test_follows_operating_system_language(self):
        for value, expected in (("fr_FR.UTF-8", "fr"), ("pt_BR", "en"), ("de_DE", "en"), ("C", "en")):
            self.assertEqual(detect_language(env={"LANG": value}), expected)

    def test_every_language_has_every_message(self):
        for table in MESSAGES.values():
            self.assertEqual(table.keys(), MESSAGES["en"].keys())


if __name__ == "__main__":
    unittest.main()


class HugeNumbersTest(unittest.TestCase):
    def test_numbers_too_large_are_reported_not_crashed(self):
        from pulseminer.audit import DataError, profile
        with self.assertRaises(DataError):
            profile(["a"], [["1e308"], ["1e308"], ["1e308"], ["1e308"]])
