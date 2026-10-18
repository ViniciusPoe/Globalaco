"""Módulo para consulta de CNPJ via API pública."""

import logging

from cnpj_util import formatar_cnpj, normalizar_cnpj, validar_cnpj

__all__ = ["buscar_cnpj", "formatar_cnpj", "validar_cnpj"]

log = logging.getLogger(__name__)


def _parse_brasil_api(data: dict) -> dict:
    """Extrai campos padronizados da resposta da BrasilAPI."""
    numero = data.get("numero", "")
    complemento = data.get("complemento", "")
    logradouro = data.get("descricao_tipo_de_logradouro", "")
    logr_nome = data.get("logradouro", "")
    endereco = f"{logradouro} {logr_nome}, {numero}".strip()
    if complemento:
        endereco += f" - {complemento}"

    telefone = data.get("ddd_telefone_1", "")
    if telefone and len(telefone) > 2:
        telefone = f"({telefone[:2]}) {telefone[2:]}"

    return {
        "cnpj": data.get("cnpj", ""),
        "razao_social": data.get("razao_social", ""),
        "nome_fantasia": data.get("nome_fantasia", ""),
        "endereco": endereco,
        "bairro": data.get("bairro", ""),
        "cidade": data.get("municipio", ""),
        "uf": data.get("uf", ""),
        "cep": data.get("cep", ""),
        "inscricao_estadual": "",
        "telefone": telefone,
    }


def _parse_receita_ws(data: dict) -> dict | None:
    """Extrai campos padronizados da resposta da ReceitaWS."""
    if data.get("status") == "ERROR":
        return None

    endereco = f"{data.get('logradouro', '')}, {data.get('numero', '')}"
    complemento = data.get("complemento", "")
    if complemento:
        endereco += f" - {complemento}"

    return {
        "cnpj": data.get("cnpj", ""),
        "razao_social": data.get("nome", ""),
        "nome_fantasia": data.get("fantasia", ""),
        "endereco": endereco,
        "bairro": data.get("bairro", ""),
        "cidade": data.get("municipio", ""),
        "uf": data.get("uf", ""),
        "cep": data.get("cep", ""),
        "inscricao_estadual": "",
        "telefone": data.get("telefone", ""),
    }


def buscar_cnpj(cnpj: str) -> dict | None:
    """
    Busca dados de um CNPJ via API.
    Tenta BrasilAPI primeiro, depois ReceitaWS como fallback.
    Retorna dict com dados ou None em caso de erro.
    """
    cnpj = normalizar_cnpj(cnpj)
    if len(cnpj) != 14:
        return None

    import requests

    # Tentar BrasilAPI
    try:
        resp = requests.get(
            f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}",
            timeout=(5, 30),
        )
        if resp.status_code == 200:
            return _parse_brasil_api(resp.json())
        log.info("BrasilAPI retornou status %d para CNPJ %s", resp.status_code, cnpj)
    except requests.RequestException as e:
        log.warning("BrasilAPI falhou para CNPJ %s: %s", cnpj, e)

    # Fallback: ReceitaWS
    try:
        resp = requests.get(
            f"https://receitaws.com.br/v1/cnpj/{cnpj}",
            timeout=(5, 30),
            headers={"Accept": "application/json"},
        )
        if resp.status_code == 200:
            return _parse_receita_ws(resp.json())
        log.info("ReceitaWS retornou status %d para CNPJ %s", resp.status_code, cnpj)
    except requests.RequestException as e:
        log.warning("ReceitaWS falhou para CNPJ %s: %s", cnpj, e)

    return None
