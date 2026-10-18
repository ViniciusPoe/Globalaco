# -*- coding: utf-8 -*-
"""Validação e formatação de CNPJ e CPF (fonte única para o projeto)."""

import re

_PESOS1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
_PESOS2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def normalizar_cpf(text: str) -> str:
    """Retorna apenas os dígitos do CPF."""
    return re.sub(r"\D", "", text or "")


def validar_cpf(text: str) -> bool:
    """Valida dígitos verificadores do CPF. Vazio ou len ≠ 11 → False."""
    digits = normalizar_cpf(text)
    if len(digits) != 11 or digits == digits[0] * 11:
        return False
    s1 = sum(int(digits[i]) * (10 - i) for i in range(9))
    r1 = s1 % 11
    d1 = 0 if r1 < 2 else 11 - r1
    if int(digits[9]) != d1:
        return False
    s2 = sum(int(digits[i]) * (11 - i) for i in range(10))
    r2 = s2 % 11
    d2 = 0 if r2 < 2 else 11 - r2
    return int(digits[10]) == d2


def validar_cpf_opcional(text: str) -> bool:
    """True se o campo estiver vazio; senão, mesma regra que validar_cpf."""
    if not text or not str(text).strip():
        return True
    return validar_cpf(text)


def formatar_cpf(text: str) -> str:
    """XXX.XXX.XXX-XX; com menos de 11 dígitos, devolve o texto (strip)."""
    raw = (text or "").strip()
    digits = normalizar_cpf(raw)
    if len(digits) == 11:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    return raw


def validar_cnpj_cpf_opcional(text: str) -> bool:
    """Vazio → True; 11 dígitos → CPF; 14 dígitos → CNPJ; caso contrário → False."""
    if not text or not str(text).strip():
        return True
    d = re.sub(r"\D", "", text)
    if len(d) == 11:
        return validar_cpf(text)
    if len(d) == 14:
        return validar_cnpj(text)
    return False


def formatar_cnpj_cpf(text: str) -> str:
    """Formata como CPF ou CNPJ conforme a quantidade de dígitos."""
    d = re.sub(r"\D", "", text or "")
    if len(d) == 11:
        return formatar_cpf(d)
    if len(d) == 14:
        return formatar_cnpj(d)
    return (text or "").strip()


def normalizar_cnpj(text: str) -> str:
    """Retorna apenas os dígitos do CNPJ."""
    return re.sub(r"\D", "", text or "")


def _calc_digito(digits: str, weights: list[int]) -> int:
    total = sum(int(d) * w for d, w in zip(digits, weights))
    resto = total % 11
    return 0 if resto < 2 else 11 - resto


def validar_cnpj(text: str) -> bool:
    """Valida dígitos verificadores. Vazio ou len ≠ 14 → False."""
    digits = normalizar_cnpj(text)
    if len(digits) != 14 or digits == digits[0] * 14:
        return False
    d1 = _calc_digito(digits[:12], _PESOS1)
    d2 = _calc_digito(digits[:13], _PESOS2)
    return int(digits[12]) == d1 and int(digits[13]) == d2


def validar_cnpj_opcional(text: str) -> bool:
    """True se o campo estiver vazio; senão, mesma regra que validar_cnpj."""
    if not text or not str(text).strip():
        return True
    return validar_cnpj(text)


def formatar_cnpj(text: str) -> str:
    """XX.XXX.XXX/XXXX-XX; com menos de 14 dígitos, devolve o texto (strip)."""
    raw = (text or "").strip()
    digits = normalizar_cnpj(raw)
    if len(digits) == 14:
        return (
            f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/"
            f"{digits[8:12]}-{digits[12:]}"
        )
    return raw
