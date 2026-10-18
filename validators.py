# -*- coding: utf-8 -*-
"""Funções de validação de entrada."""

import re

from cnpj_util import (
    formatar_cnpj,
    formatar_cnpj_cpf,
    formatar_cpf,
    validar_cnpj,
    validar_cnpj_cpf_opcional,
    validar_cnpj_opcional,
    validar_cpf,
    validar_cpf_opcional,
)

__all__ = [
    "formatar_cnpj",
    "formatar_cnpj_cpf",
    "formatar_cpf",
    "formatar_telefone",
    "validar_cnpj",
    "validar_cnpj_cpf_opcional",
    "validar_cnpj_opcional",
    "validar_cpf",
    "validar_cpf_opcional",
    "validar_email",
    "validar_telefone",
]


def validar_email(email: str) -> bool:
    """Valida formato básico de e-mail."""
    if not email or not email.strip():
        return True  # campo opcional
    pat = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pat, email.strip()))


_DDDS_VALIDOS = {
    11, 12, 13, 14, 15, 16, 17, 18, 19,  # SP
    21, 22, 24,                            # RJ
    27, 28,                                # ES
    31, 32, 33, 34, 35, 37, 38,            # MG
    41, 42, 43, 44, 45, 46,                # PR
    47, 48, 49,                            # SC
    51, 53, 54, 55,                        # RS
    61,                                    # DF / GO (parte)
    62, 64,                                # GO
    63,                                    # TO
    65, 66,                                # MT
    67,                                    # MS
    68,                                    # AC
    69,                                    # RO
    71, 73, 74, 75, 77,                    # BA
    79,                                    # SE
    81, 87,                                # PE
    82,                                    # AL
    83,                                    # PB
    84,                                    # RN
    85, 88,                                # CE
    86, 89,                                # PI
    91, 93, 94,                            # PA
    92, 97,                                # AM
    95,                                    # RR
    96,                                    # AP
    98, 99,                                # MA
}


def validar_telefone(telefone: str) -> bool:
    """Valida telefone brasileiro: DDD real + 8 dígitos (fixo) ou 9 dígitos (celular)."""
    if not telefone or not telefone.strip():
        return True  # campo opcional
    digits = re.sub(r'\D', '', telefone.strip())
    if len(digits) not in (10, 11):
        return False
    ddd = int(digits[:2])
    if ddd not in _DDDS_VALIDOS:
        return False
    # Celular: 9 dígitos locais e começa com 9
    if len(digits) == 11 and digits[2] != '9':
        return False
    return True


def formatar_telefone(telefone: str) -> str:
    """Formata telefone para (XX) XXXXX-XXXX ou (XX) XXXX-XXXX."""
    digits = re.sub(r'\D', '', telefone.strip())
    if len(digits) == 11:
        return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
    elif len(digits) == 10:
        return f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"
    return telefone  # retorna original se não conseguir formatar
