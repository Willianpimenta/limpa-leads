"""Funções puras de normalização de campos de leads."""

from __future__ import annotations

import re
import unicodedata

# Partículas que ficam minúsculas em nomes brasileiros ("Maria da Silva").
_PARTICLES = {"da", "de", "do", "das", "dos", "e", "di", "du"}

# Erros de digitação comuns em domínios de e-mail.
_DOMAIN_FIXES = {
    "gmial.com": "gmail.com",
    "gmai.com": "gmail.com",
    "gmail.co": "gmail.com",
    "gmail.com.br": "gmail.com",
    "gamil.com": "gmail.com",
    "gnail.com": "gmail.com",
    "hotmal.com": "hotmail.com",
    "hotmial.com": "hotmail.com",
    "hotmail.co": "hotmail.com",
    "hotmai.com": "hotmail.com",
    "outlok.com": "outlook.com",
    "outllok.com": "outlook.com",
    "yahoo.com.b": "yahoo.com.br",
    "yaho.com.br": "yahoo.com.br",
}

_EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$")

# DDDs válidos no Brasil.
VALID_DDDS = {
    11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28, 31, 32, 33, 34, 35, 37, 38,
    41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68,
    69, 71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92, 93, 94, 95,
    96, 97, 98, 99,
}


def _collapse_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def normalize_name(value: str | None) -> str:
    """'  MARIA  DA silva ' -> 'Maria da Silva'."""
    if not value:
        return ""
    value = _collapse_spaces(str(value))
    words = []
    for i, word in enumerate(value.split(" ")):
        lower = word.lower()
        if i > 0 and lower in _PARTICLES:
            words.append(lower)
        else:
            # Mantém hífens e apóstrofos: "ana-clara" -> "Ana-Clara", "d'avila" -> "D'Avila"
            words.append(re.sub(r"(^|[-'])(\w)", lambda m: m.group(1) + m.group(2).upper(), lower))
    return " ".join(words)


def normalize_email(value: str | None) -> tuple[str, str | None]:
    """Retorna (email_normalizado, erro). Erro é None quando o e-mail é válido."""
    if not value:
        return "", "e-mail vazio"
    email = str(value).strip().lower().replace(" ", "")
    email = email.removeprefix("mailto:")
    if email.count("@") != 1:
        return email, "e-mail inválido"
    user, domain = email.split("@")
    domain = _DOMAIN_FIXES.get(domain, domain)
    email = f"{user}@{domain}"
    if not _EMAIL_RE.match(email):
        return email, "e-mail inválido"
    return email, None


def normalize_phone(value: str | None, default_ddd: int | None = None) -> tuple[str, str | None]:
    """Normaliza telefone brasileiro para E.164 (+55DDNNNNNNNNN).

    Aceita formatos como '(85) 99999-1234', '085 9999-1234', '+55 85 99999 1234',
    '5585999991234' e números sem DDD (quando `default_ddd` é informado).
    Celulares antigos com 8 dígitos ganham o 9 na frente.
    Retorna (telefone, erro). Erro é None quando o telefone é válido.
    """
    if value is None or str(value).strip() == "":
        return "", "telefone vazio"
    raw = str(value)
    # Planilhas às vezes trazem números como float: 85999991234.0
    if re.fullmatch(r"\d+\.0", raw.strip()):
        raw = raw.strip()[:-2]
    digits = re.sub(r"\D", "", raw)

    if digits.startswith("0055"):
        digits = digits[4:]
    elif digits.startswith("55") and len(digits) in (12, 13):
        digits = digits[2:]
    digits = digits.lstrip("0")  # prefixo de operadora/longa distância: 085...

    if len(digits) in (8, 9):
        if default_ddd is None:
            return digits, "telefone sem DDD"
        digits = f"{default_ddd}{digits}"

    if len(digits) not in (10, 11):
        return digits, "telefone com tamanho inválido"

    ddd, number = int(digits[:2]), digits[2:]
    if ddd not in VALID_DDDS:
        return digits, "DDD inválido"

    if len(number) == 8 and number[0] in "6789":
        number = "9" + number  # celular sem o nono dígito
    if len(number) == 9 and number[0] != "9":
        return digits, "celular deve começar com 9"
    if len(set(number)) == 1:
        return digits, "telefone falso (dígitos repetidos)"

    return f"+55{ddd}{number}", None


def strip_accents(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn")


def normalize_header(value: str) -> str:
    """'E-mail ' -> 'email', 'Telefone/WhatsApp' -> 'telefonewhatsapp'."""
    return re.sub(r"[^a-z0-9]", "", strip_accents(str(value)).lower())
