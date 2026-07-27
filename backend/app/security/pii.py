"""PII masking utilities."""

from __future__ import annotations

import re


CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])([A-Za-z0-9._%+-]*)(@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}\b")
ACCOUNT_RE = re.compile(r"\b\d{10,18}\b")


def mask_card_number(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "*" * len(digits)
    return ("*" * (len(digits) - 4)) + digits[-4:]


def mask_email(email: str) -> str:
    match = EMAIL_RE.fullmatch(email.strip())
    if not match:
        return email
    first, rest, domain = match.groups()
    return f"{first}***{domain}"


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 4:
        return "*" * len(digits)
    return ("*" * (len(digits) - 4)) + digits[-4:]


def mask_account_number(account: str) -> str:
    digits = re.sub(r"\D", "", account)
    if len(digits) < 4:
        return "*" * len(digits)
    return ("*" * (len(digits) - 4)) + digits[-4:]


def mask_pii(text: str) -> str:
    """Mask cards, emails, phones, and long numeric account-like strings."""

    def _card(m: re.Match[str]) -> str:
        return mask_card_number(m.group(0))

    def _email(m: re.Match[str]) -> str:
        return mask_email(m.group(0))

    def _phone(m: re.Match[str]) -> str:
        return mask_phone(m.group(0))

    result = CARD_RE.sub(_card, text)
    result = EMAIL_RE.sub(_email, result)
    result = PHONE_RE.sub(_phone, result)
    return result


def mask_dict(data: dict) -> dict:
    """Recursively mask string values in a dictionary."""
    masked: dict = {}
    for key, value in data.items():
        key_l = str(key).lower()
        if isinstance(value, dict):
            masked[key] = mask_dict(value)
        elif isinstance(value, list):
            masked[key] = [mask_dict(v) if isinstance(v, dict) else (mask_pii(str(v)) if isinstance(v, str) else v) for v in value]
        elif isinstance(value, str):
            if "email" in key_l:
                masked[key] = mask_email(value)
            elif "card" in key_l or "pan" in key_l:
                masked[key] = mask_card_number(value)
            elif "phone" in key_l or "mobile" in key_l:
                masked[key] = mask_phone(value)
            elif "account" in key_l:
                masked[key] = mask_account_number(value)
            else:
                masked[key] = mask_pii(value)
        else:
            masked[key] = value
    return masked
