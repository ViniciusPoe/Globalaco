# -*- coding: utf-8 -*-
"""Cliente mínimo para Places API (New) — Text Search."""

from __future__ import annotations

import logging

import requests

from empresa_busca.dedup import chave_dedup_global

log = logging.getLogger(__name__)

_PLACES_URL = "https://places.googleapis.com/v1/places:searchText"
_FIELD_MASK = (
    "places.name,places.displayName,places.formattedAddress,"
    "places.addressComponents,"
    "places.nationalPhoneNumber,places.internationalPhoneNumber,"
    "places.websiteUri"
)


def _cidade_de_address_components(components: list | None) -> str:
    if not components:
        return ""
    for prefer in (
        "locality",
        "administrative_area_level_2",
        "sublocality_level_1",
    ):
        for c in components:
            if not isinstance(c, dict):
                continue
            types = c.get("types") or []
            if prefer in types:
                txt = (c.get("longText") or c.get("shortText") or "").strip()
                if txt:
                    return txt
    return ""


class PlacesApiError(Exception):
    """Erro retornado pela API ou rede."""


def _chave_unica_local(place: dict) -> str:
    """Chave estável para deduplicar resultados na mesma solicitação."""
    rid = (place.get("name") or place.get("id") or "").strip()
    if rid:
        return f"id:{rid}"
    dn = place.get("displayName") or {}
    nome = (dn.get("text", "") if isinstance(dn, dict) else str(dn)).strip().lower()
    tel_raw = (
        place.get("nationalPhoneNumber")
        or place.get("internationalPhoneNumber")
        or ""
    )
    tel_d = "".join(c for c in str(tel_raw) if c.isdigit())
    endereco = (place.get("formattedAddress") or "").strip().lower()
    return f"fb:{nome}|{tel_d}|{endereco}"


def _place_to_row(place: dict) -> dict:
    dn = place.get("displayName") or {}
    nome = dn.get("text", "") if isinstance(dn, dict) else str(dn)
    tel = (
        place.get("nationalPhoneNumber")
        or place.get("internationalPhoneNumber")
        or ""
    )
    if isinstance(tel, str):
        tel = tel.strip()
    site = (place.get("websiteUri") or "").strip()
    endereco = (place.get("formattedAddress") or "").strip()
    cidade = _cidade_de_address_components(place.get("addressComponents"))
    return {
        "nome": nome,
        "cnpj": "",
        "telefone": tel,
        "site": site,
        "endereco": endereco,
        "cidade": cidade,
        "place_resource": (place.get("name") or "").strip(),
    }


def _post_places_search_text(
    api_key: str,
    text_query: str,
    max_result_count: int,
    page_token: str | None,
    *,
    language_code: str,
    region_code: str,
) -> dict:
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": _FIELD_MASK,
    }
    if page_token is None:
        body: dict = {
            "textQuery": text_query.strip(),
            "languageCode": language_code,
            "regionCode": region_code,
            "maxResultCount": max_result_count,
        }
    else:
        body = {
            "textQuery": text_query.strip(),
            "pageToken": page_token,
            "languageCode": language_code,
            "regionCode": region_code,
            "maxResultCount": max_result_count,
        }
    try:
        resp = requests.post(
            _PLACES_URL,
            headers=headers,
            json=body,
            timeout=30,
        )
    except requests.RequestException as e:
        log.warning("Places API rede: %s", e)
        raise PlacesApiError(f"Falha de rede: {e}") from e

    if resp.status_code != 200:
        try:
            err = resp.json().get("error", {})
            msg = err.get("message", resp.text[:200])
        except Exception:
            msg = resp.text[:200]
        log.info("Places API HTTP %s: %s", resp.status_code, msg)
        raise PlacesApiError(f"API retornou erro ({resp.status_code}): {msg}")
    return resp.json()


def buscar_texto(
    api_key: str,
    text_query: str,
    max_results: int,
    *,
    language_code: str = "pt-BR",
    region_code: str = "BR",
) -> list[dict]:
    if not api_key:
        raise PlacesApiError("Chave da API ausente.")
    if not text_query.strip():
        raise PlacesApiError("Informe um termo de busca.")

    resultados: list[dict] = []
    vistos: set[str] = set()
    page_token: str | None = None

    while len(resultados) < max_results:
        need = max_results - len(resultados)
        max_count = min(20, need)
        payload = _post_places_search_text(
            api_key,
            text_query,
            max_count,
            page_token,
            language_code=language_code,
            region_code=region_code,
        )
        places = payload.get("places") or []
        for p in places:
            if len(resultados) >= max_results:
                break
            chave = _chave_unica_local(p)
            if chave in vistos:
                continue
            vistos.add(chave)
            resultados.append(_place_to_row(p))

        page_token = payload.get("nextPageToken")
        if not page_token or not places:
            break

    return resultados


def buscar_texto_novas_para_cadastro(
    api_key: str,
    text_query: str,
    n_desejadas: int,
    chaves_ja_cadastradas: set[str],
    *,
    max_paginas: int,
    language_code: str = "pt-BR",
    region_code: str = "BR",
) -> tuple[list[dict], int]:
    """
    Pagina a Text Search até juntar ``n_desejadas`` empresas cuja chave dedup
    ainda não está em ``chaves_ja_cadastradas`` (cópia interna é atualizada).

    Retorna (lista de linhas novas, quantidade de requisições HTTP feitas).
    Para antes se atingir ``max_paginas`` ou a API não tiver mais páginas.
    """
    if not api_key:
        raise PlacesApiError("Chave da API ausente.")
    if not text_query.strip():
        raise PlacesApiError("Informe um termo de busca.")
    if n_desejadas < 1:
        return [], 0

    bloqueio = set(chaves_ja_cadastradas)
    vistos_api: set[str] = set()
    aceitas: list[dict] = []
    page_token: str | None = None
    requisicoes = 0

    for _ in range(max_paginas):
        if len(aceitas) >= n_desejadas:
            break
        falta = n_desejadas - len(aceitas)
        # Pedir até 20 por página; se faltam muitas, sempre 20 para reduzir
        # requisições quando há duplicatas no meio dos resultados.
        max_count = min(20, max(falta, 12))

        payload = _post_places_search_text(
            api_key,
            text_query,
            max_count,
            page_token,
            language_code=language_code,
            region_code=region_code,
        )
        requisicoes += 1
        places = payload.get("places") or []

        for p in places:
            if len(aceitas) >= n_desejadas:
                break
            lk = _chave_unica_local(p)
            if lk in vistos_api:
                continue
            vistos_api.add(lk)
            row = _place_to_row(p)
            dk = chave_dedup_global(row)
            if dk in bloqueio:
                continue
            bloqueio.add(dk)
            aceitas.append(row)

        page_token = payload.get("nextPageToken")
        if not page_token or not places:
            break

    return aceitas, requisicoes


def buscar_multiplas_queries_novas(
    api_key: str,
    queries: list[str],
    n_desejadas: int,
    chaves_ja_cadastradas: set[str],
    *,
    max_paginas_por_query: int = 3,
    language_code: str = "pt-BR",
    region_code: str = "BR",
) -> tuple[list[dict], int]:
    """
    Itera por varias queries (ex: mesmo termo em cidades diferentes),
    acumulando empresas novas ate atingir ``n_desejadas``.

    Cada query e paginada ate ``max_paginas_por_query`` (padrao 3, que e o
    maximo util da Places API ~60 resultados).  Deduplicacao e mantida
    entre todas as queries.

    Retorna (lista de linhas novas, total de requisicoes HTTP).
    """
    if not api_key:
        raise PlacesApiError("Chave da API ausente.")
    if n_desejadas < 1:
        return [], 0

    bloqueio = set(chaves_ja_cadastradas)
    vistos_api: set[str] = set()
    aceitas: list[dict] = []
    requisicoes_total = 0

    for query in queries:
        if len(aceitas) >= n_desejadas:
            break
        if not query.strip():
            continue

        page_token: str | None = None
        for _ in range(max_paginas_por_query):
            if len(aceitas) >= n_desejadas:
                break
            falta = n_desejadas - len(aceitas)
            max_count = min(20, max(falta, 12))

            payload = _post_places_search_text(
                api_key,
                query,
                max_count,
                page_token,
                language_code=language_code,
                region_code=region_code,
            )
            requisicoes_total += 1
            places = payload.get("places") or []

            for p in places:
                if len(aceitas) >= n_desejadas:
                    break
                lk = _chave_unica_local(p)
                if lk in vistos_api:
                    continue
                vistos_api.add(lk)
                row = _place_to_row(p)
                dk = chave_dedup_global(row)
                if dk in bloqueio:
                    continue
                bloqueio.add(dk)
                aceitas.append(row)

            page_token = payload.get("nextPageToken")
            if not page_token or not places:
                break

    return aceitas, requisicoes_total
