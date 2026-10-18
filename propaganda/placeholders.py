# -*- coding: utf-8 -*-
"""Substituições no texto da propaganda."""


def aplicar_placeholders_propaganda(
    texto: str,
    cliente: dict,
    vendedor: dict,
    produto: str = "",
) -> str:
    if not texto:
        return ""
    rep = {
        "{empresa}": (cliente.get("nome_empresa") or "").strip(),
        "{cliente}": (cliente.get("nome_empresa") or "").strip(),
        "{contato}": (cliente.get("contato") or "").strip(),
        "{vendedor}": (vendedor.get("nome") or "").strip(),
        "{produto}": (produto or "").strip(),
        "{telefone_vendedor}": (
            vendedor.get("telefone_exibicao")
            or vendedor.get("telefone")
            or ""
        ).strip(),
    }
    out = texto
    for k, v in rep.items():
        out = out.replace(k, v)
    return out
