"""Messages in en-US (default) and fr, chosen from the operating system language."""
import locale
import os
import sys

MESSAGES = {
    "en": {"rows": "Rows", "columns": "Columns", "duplicates": "Duplicate rows", "column": "Column", "type": "Type",
           "nulls": "Empty", "distinct": "Distinct", "outliers": "Outliers", "passed": "PASSED", "failed": "FAILED",
           "written": "Written", "redacted": "Values redacted", "added": "Column added", "removed": "Column removed",
           "type_changed": "Type changed", "null_shift": "Empty share changed", "mean_shift": "Mean shifted",
           "no_drift": "No drift found", "error": "Error", "need_salt": "Set PULSEMINER_SALT (16 characters or more)."},
    "fr": {"rows": "Lignes", "columns": "Colonnes", "duplicates": "Lignes en double", "column": "Colonne", "type": "Type",
           "nulls": "Vides", "distinct": "Distinctes", "outliers": "Valeurs atypiques", "passed": "RÉUSSI", "failed": "ÉCHEC",
           "written": "Écrit", "redacted": "Valeurs masquées", "added": "Colonne ajoutée", "removed": "Colonne supprimée",
           "type_changed": "Type modifié", "null_shift": "Part de vides modifiée", "mean_shift": "Moyenne déplacée",
           "no_drift": "Aucune dérive", "error": "Erreur", "need_salt": "Définissez PULSEMINER_SALT (16 caractères ou plus)."},
}


def detect_language(explicit=None, env=None):
    env = os.environ if env is None else env
    value = explicit or env.get("PULSEMINER_LANG") or env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG")
    if not value and sys.platform == "win32":
        import ctypes
        value = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    code = (value or "en")[:2].lower()
    return code if code in MESSAGES else "en"


def translator(explicit=None):
    table = MESSAGES[detect_language(explicit)]
    return lambda key: table[key]
