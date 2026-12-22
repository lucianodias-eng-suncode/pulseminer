"""Detect and pseudonymize personal data with keyed, deterministic tokens (HMAC-SHA256)."""
import hashlib
import hmac
import re

EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){0,8}\.[A-Za-z]{2,24}")
CPF = re.compile(r"(?<![\w.-])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\w-])")
CNPJ = re.compile(r"(?<![\w.-])[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}(?![\w-])")
CARD = re.compile(r"(?<![\w.-])(?:\d[ -]?){12,18}\d(?![\w-])")
PHONE = re.compile(r"(?<![\w+])(?:\+55[ -]?)?\(?[1-9]{2}\)?[ -]?9\d{4}[ -]?\d{4}(?!\w)")


def _digit(total):
    rest = total % 11
    return 0 if rest < 2 else 11 - rest


def valid_cpf(text):
    digits = [int(c) for c in re.sub(r"\D", "", text)]
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    return all(_digit(sum(d * (n + 1 - i) for i, d in enumerate(digits[:n]))) == digits[n] for n in (9, 10))


def valid_cnpj(text):
    raw = re.sub(r"[./-]", "", text)
    if len(raw) != 14 or len(set(raw)) == 1:
        return False
    values = [ord(c) - 48 for c in raw]
    weights = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return all(_digit(sum(v * w for v, w in zip(values[:n], weights[13 - n:]))) == values[n] for n in (12, 13))


def valid_card(text):
    digits = [int(c) for c in re.sub(r"\D", "", text)]
    if not 13 <= len(digits) <= 19 or len(set(digits)) == 1:
        return False
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2) for i, d in enumerate(reversed(digits)))
    return total % 10 == 0


RULES = (("email", EMAIL, None), ("cnpj", CNPJ, valid_cnpj), ("card", CARD, valid_card),
         ("cpf", CPF, valid_cpf), ("phone", PHONE, None))


def token(kind, value, salt):
    normalized = value.lower() if kind == "email" else re.sub(r"[^0-9A-Za-z]", "", value)
    digest = hmac.new(salt.encode(), f"{kind}:{normalized}".encode(), hashlib.sha256).hexdigest()
    return f"<{kind}:{digest[:16]}>"


def scrub(text, salt):
    """Return (clean_text, number_of_values_replaced)."""
    count = 0
    for kind, pattern, check in RULES:
        def replace(match, kind=kind, check=check):
            nonlocal count
            if check and not check(match.group(0)):
                return match.group(0)
            count += 1
            return token(kind, match.group(0), salt)
        text = pattern.sub(replace, text)
    return text, count
