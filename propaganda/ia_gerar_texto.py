# -*- coding: utf-8 -*-
"""
Gera assunto e textos de propaganda com I.A. (texto puro).

Backends suportados:
- ollama (padrão): Ollama em http://127.0.0.1:11434 — modelos open source locais.
- openai: endpoint compatível com OpenAI (LM Studio, Groq, etc.) — opcional.
"""

from __future__ import annotations

import json
import logging
import os
import re
import urllib.error
import urllib.request
from typing import Any

log = logging.getLogger(__name__)

_SYS_PT = """Você é um redator de marketing B2B criativo e expressivo da Global Aço \
(materiais de construção, tubos, conexões, aço, materiais contra incêndio). \
Escreva em português do Brasil. Seja persuasivo, envolvente e use emojis com \
naturalidade para tornar as mensagens mais atrativas.

REGRAS GERAIS:
- SEMPRE INOVE: mesmo que receba o mesmo pedido, crie algo completamente diferente \
a cada vez. Varie estrutura, tom, abordagem, emojis, ordem dos argumentos e estilo.
- Sempre use emojis relevantes (🔥 🏗️ 💪 ⚡ 🔩 📦 ✅ 🚀 💰 📞 🤝 ⭐ 🏆 etc.)
- Seja criativo e varie o estilo — nunca repita a mesma estrutura
- Mantenha credibilidade: não prometa o impossível
- REGRA CRÍTICA: NUNCA remova, altere ou omita os placeholders. Eles DEVEM aparecer \
exatamente como escritos: {empresa}, {contato}, {vendedor}, {produto}, {telefone_vendedor}. \
Se o texto original tem placeholders, o texto gerado DEVE mantê-los.
- Use os placeholders literais onde fizer sentido (o sistema substitui automaticamente):
  {empresa} = nome da empresa do cliente
  {contato} = nome do contato na empresa
  {vendedor} = nome do vendedor responsável
  {produto} = produto mencionado (se houver)
  {telefone_vendedor} = telefone do vendedor

FORMATO DO E-MAIL (corpo_email):
- Saudação personalizada usando {empresa} ou {contato}
- 2 a 5 parágrafos curtos e impactantes
- Use emojis no início de parágrafos ou para destacar benefícios
- Tom profissional mas caloroso — B2B não precisa ser frio
- Finalize com chamada para ação clara (CTA)
- Use \\n para quebras de linha
- Assinatura NÃO é necessária (o sistema adiciona automaticamente)

FORMATO DO WHATSAPP (corpo_whatsapp):
- Máximo 700 caracteres — seja direto e objetivo
- Comece com emojis que chamam atenção
- Quebre em linhas curtas (use \\n), estilo mensagem rápida
- Tom mais informal e próximo que o e-mail
- Emojis em CADA linha ou bloco — WhatsApp é visual
- Termine com CTA curto (ex: "Chama no zap!", "Fala com a gente!")
- NÃO use formatação HTML, apenas texto e emojis

ASSUNTO DO E-MAIL (assunto_email):
- Máximo 120 caracteres
- Comece com 1-2 emojis
- Seja intrigante — o objetivo é fazer abrir o e-mail
- Use {empresa} se couber naturalmente

Responda APENAS com um único objeto JSON válido, sem markdown, sem texto antes \
ou depois. Chaves obrigatórias:
- "assunto_email": string (máx. 120 chars)
- "corpo_email": string (2-5 parágrafos com \\n)
- "corpo_whatsapp": string (máx. 700 chars)

EXEMPLO DE SAÍDA (para referência de estilo, NÃO copie — crie algo novo e criativo):

{
  "assunto_email": "🔩 {empresa}, tubos galvanizados com condição especial pra você!",
  "corpo_email": "Olá, {contato}! 👋\\n\\n🏗️ Aqui é a Global Aço e temos uma novidade que vai interessar a {empresa}!\\n\\nEstamos com condições especiais em tubos galvanizados — qualidade premium, pronta entrega e preço que cabe no seu orçamento. 💰\\n\\n✅ Diversos diâmetros disponíveis\\n✅ Atendemos obras de qualquer porte\\n✅ Entrega rápida na sua região\\n\\nQuer saber mais? Fala com {vendedor}, ele vai te passar todos os detalhes e montar a melhor proposta pra {empresa}! 🤝\\n\\nAguardamos seu contato! 🚀",
  "corpo_whatsapp": "🔩 E aí, tudo bem? Aqui é da Global Aço! 👋\\n\\n🏗️ Temos *tubos galvanizados* com condição especial!\\n\\n✅ Pronta entrega\\n✅ Vários diâmetros\\n💰 Preço competitivo\\n\\nPassa as medidas que a gente monta o orçamento rapidinho! ⚡\\n\\nFala com {vendedor} 📞"
}"""


def _env_backend() -> str:
    return (os.environ.get("PROPAGANDA_IA_BACKEND") or "ollama").strip().lower()


def _ollama_url() -> str:
    return (os.environ.get("PROPAGANDA_OLLAMA_URL") or "http://127.0.0.1:11434").rstrip(
        "/",
    )


def _ollama_model() -> str:
    return (os.environ.get("PROPAGANDA_OLLAMA_MODEL") or "llama3.2").strip()


def _openai_base() -> str:
    return (os.environ.get("PROPAGANDA_OPENAI_URL") or "").rstrip("/")


def _openai_key() -> str:
    return (os.environ.get("PROPAGANDA_OPENAI_KEY") or "").strip()


def _openai_model() -> str:
    return (os.environ.get("PROPAGANDA_OPENAI_MODEL") or "gpt-4o-mini").strip()


def _timeout_sec() -> int:
    raw = os.environ.get("PROPAGANDA_IA_TIMEOUT", "120")
    try:
        return max(30, min(int(raw), 600))
    except ValueError:
        return 120


def extrair_json_da_resposta_ia(texto: str) -> dict[str, Any]:
    """Remove cercas ```json e extrai o primeiro objeto JSON."""
    t = (texto or "").strip()
    if not t:
        raise ValueError("Resposta vazia do modelo.")
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```\s*$", "", t)
    i = t.find("{")
    j = t.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("Nenhum JSON encontrado na resposta.")
    return json.loads(t[i : j + 1])


def _post_json(url: str, payload: dict, headers: dict | None, timeout: int) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    h = {
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": "GlobalAco/1.0",
    }
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _chamar_ollama(prompt_usuario: str, timeout: int, sys_prompt: str = "") -> str:
    url = f"{_ollama_url()}/api/chat"
    payload = {
        "model": _ollama_model(),
        "stream": False,
        "options": {
            "temperature": 0.92,
            "top_p": 0.95,
        },
        "messages": [
            {"role": "system", "content": sys_prompt or _SYS_PT},
            {"role": "user", "content": prompt_usuario.strip()},
        ],
    }
    try:
        out = _post_json(url, payload, None, timeout)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        raise RuntimeError(f"Ollama HTTP {e.code}: {body[:500]}") from e
    except urllib.error.URLError as e:
        motivo = str(getattr(e, "reason", e)).strip()
        raise RuntimeError(
            "Não foi possível conectar ao Ollama em "
            f"{_ollama_url()} usando o modelo `{_ollama_model()}`. "
            f"Detalhe: {motivo}. "
            "Verifique se o Ollama está instalado, rode `ollama serve`, "
            f"baixe o modelo com `ollama pull {_ollama_model()}` e, se necessário, "
            "ajuste PROPAGANDA_OLLAMA_URL/PROPAGANDA_OLLAMA_MODEL no .env.",
        ) from e
    msg = out.get("message") or {}
    content = (msg.get("content") or "").strip()
    if not content:
        raise RuntimeError("Resposta vazia do Ollama.")
    return content


def _chamar_openai_compat(prompt_usuario: str, timeout: int, sys_prompt: str = "") -> str:
    base = _openai_base()
    key = _openai_key()
    if not base or not key:
        raise RuntimeError(
            "Configure PROPAGANDA_OPENAI_URL e PROPAGANDA_OPENAI_KEY no .env.",
        )
    # Aceita URL com ou sem /v1 no final (ex: Groq já inclui /v1)
    if base.endswith("/v1"):
        url = f"{base}/chat/completions"
    else:
        url = f"{base}/v1/chat/completions"
    payload = {
        "model": _openai_model(),
        "messages": [
            {"role": "system", "content": sys_prompt or _SYS_PT},
            {"role": "user", "content": prompt_usuario.strip()},
        ],
        "temperature": 0.85,
    }
    headers = {"Authorization": f"Bearer {key}"}
    try:
        out = _post_json(url, payload, headers, timeout)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        body_safe = re.sub(r'"(key|token|secret|authorization)":\s*"[^"]*"', '***', body, flags=re.IGNORECASE)
        raise RuntimeError(f"API I.A. HTTP {e.code}: {body_safe[:500]}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Falha de rede na API I.A.: {e}") from e
    choices = out.get("choices") or []
    if not choices:
        raise RuntimeError("Resposta sem choices da API.")
    content = (choices[0].get("message") or {}).get("content") or ""
    content = content.strip()
    if not content:
        raise RuntimeError("Conteúdo vazio na resposta da API.")
    return content


def _carregar_exemplos_treinamento() -> str:
    """Carrega exemplos de treinamento do banco para injetar no prompt."""
    try:
        from database import Database
        db = Database()
        exemplos = db.listar_treinamento_ia()
    except Exception:
        return ""
    if not exemplos:
        return ""
    partes = [
        "\n\nEXEMPLOS DE REFERÊNCIA DO USUÁRIO (aprenda com estes estilos, "
        "mas NUNCA copie — use como inspiração para criar algo NOVO e DIFERENTE):"
    ]
    for ex in exemplos:
        tipo = ex.get("tipo", "")
        titulo = ex.get("titulo", "")
        texto = ex.get("texto", "")
        label = "E-mail" if tipo == "email" else "WhatsApp"
        header = f"\n--- {label}"
        if titulo:
            header += f": {titulo}"
        header += " ---"
        partes.append(header)
        partes.append(texto)
    return "\n".join(partes)


def gerar_textos_propaganda_ia(
    prompt_usuario: str,
) -> tuple[str | None, str | None, str | None, str]:
    """
    Retorna (assunto_email, corpo_email, corpo_whatsapp, erro).
    Se erro for string vazia, a geração foi ok.
    """
    p = (prompt_usuario or "").strip()
    if not p:
        return (None, None, None, "Digite o que deseja comunicar aos clientes.")

    # Injetar exemplos de treinamento no system prompt
    exemplos = _carregar_exemplos_treinamento()
    sys_prompt = _SYS_PT + exemplos

    backend = _env_backend()
    timeout = _timeout_sec()
    try:
        if backend in ("ollama", "local", ""):
            texto = _chamar_ollama(p, timeout, sys_prompt)
        elif backend in ("openai", "openai_compat", "groq", "lmstudio"):
            texto = _chamar_openai_compat(p, timeout, sys_prompt)
        else:
            return (
                None,
                None,
                None,
                f"PROPAGANDA_IA_BACKEND desconhecido: {backend}. "
                "Use ollama ou openai.",
            )
        obj = extrair_json_da_resposta_ia(texto)
        assunto = str(obj.get("assunto_email") or "").strip()[:120]
        corpo_em = str(obj.get("corpo_email") or "").strip()
        corpo_wa = str(obj.get("corpo_whatsapp") or "").strip()[:700]
        if not assunto or not corpo_em:
            return (
                None,
                None,
                None,
                "O modelo não retornou assunto ou corpo de e-mail válidos.",
            )
        if not corpo_wa:
            corpo_wa = corpo_em[:700]
        return (assunto, corpo_em, corpo_wa, "")
    except json.JSONDecodeError as e:
        log.debug("JSON I.A. inválido", exc_info=True)
        return (None, None, None, f"JSON inválido na resposta: {e}")
    except RuntimeError as e:
        return (None, None, None, str(e))
    except Exception as e:
        log.exception("Erro ao gerar texto com I.A.")
        return (None, None, None, str(e))
