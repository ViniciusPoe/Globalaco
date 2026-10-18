# -*- coding: utf-8 -*-
"""E-mail (SMTP) e WhatsApp."""

from __future__ import annotations

import logging
import mimetypes
import os
from datetime import datetime

log = logging.getLogger(__name__)

_IMG_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def _limpar_cabecalho(valor) -> str:
    """Remove quebras de linha de valores usados em cabeçalhos de e-mail (evita header injection)."""
    return " ".join(str(valor or "").split())


def _eh_imagem(filepath: str) -> bool:
    ext = os.path.splitext(filepath)[1].lower()
    return ext in _IMG_EXTENSIONS


def _corpo_para_html(corpo: str, imagens_cid: list[tuple[str, str]]) -> str:
    """Converte corpo texto em HTML simples com imagens inline."""
    import html as html_mod

    linhas = corpo.split("\n")
    paragrafos = []
    for linha in linhas:
        l = linha.strip()
        if not l:
            continue
        paragrafos.append(f"<p>{html_mod.escape(l)}</p>")
    html_body = "\n".join(paragrafos)

    # Imagens inline no final do corpo
    img_tags = ""
    for cid, filename in imagens_cid:
        img_tags += (
            f'<div style="margin:12px 0">'
            f'<img src="cid:{cid}" alt="{html_mod.escape(filename)}" '
            f'style="max-width:600px;height:auto;border-radius:6px">'
            f'</div>\n'
        )

    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
        f'<body style="font-family:Segoe UI,Arial,sans-serif;font-size:14px;'
        f'color:#222;line-height:1.6">\n'
        f'{html_body}\n{img_tags}'
        '</body></html>'
    )


def enviar_email(
    remetente: str,
    senha: str,
    destinatario: str,
    assunto: str,
    corpo: str,
    anexos: list[str] | None = None,
    imagens: list[str] | None = None,
):
    """
    Envia e-mail via Gmail SMTP.

    - ``anexos``: arquivos anexados (PDF, planilha, etc.)
    - ``imagens``: imagens que aparecem inline (embutidas) no corpo do e-mail.
      Se houver imagens, o e-mail é enviado como HTML.
    """
    import smtplib
    from email import encoders
    from email.mime.base import MIMEBase
    from email.mime.image import MIMEImage
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    import ssl

    remetente = _limpar_cabecalho(remetente)
    destinatario = _limpar_cabecalho(destinatario)
    assunto = _limpar_cabecalho(assunto)
    anexos = anexos or []
    imagens = imagens or []

    tem_imagens = any(os.path.exists(p) for p in imagens)

    if tem_imagens:
        # E-mail HTML com imagens inline
        msg = MIMEMultipart("mixed")
        msg["From"] = remetente
        msg["To"] = destinatario
        msg["Subject"] = assunto

        related = MIMEMultipart("related")
        imagens_cid: list[tuple[str, str]] = []
        for idx, img_path in enumerate(imagens):
            if not os.path.exists(img_path):
                continue
            cid = f"img{idx}"
            imagens_cid.append((cid, os.path.basename(img_path)))

        html = _corpo_para_html(corpo, imagens_cid)
        related.attach(MIMEText(html, "html", "utf-8"))

        for idx, img_path in enumerate(imagens):
            if not os.path.exists(img_path):
                continue
            mime_type, _ = mimetypes.guess_type(img_path)
            maintype, subtype = (mime_type or "image/png").split("/", 1)
            with open(img_path, "rb") as f:
                img_part = MIMEImage(f.read(), _subtype=subtype)
            cid = f"img{idx}"
            img_part.add_header("Content-ID", f"<{cid}>")
            img_part.add_header(
                "Content-Disposition", "inline",
                filename=os.path.basename(img_path),
            )
            related.attach(img_part)

        msg.attach(related)
    else:
        # E-mail texto simples
        msg = MIMEMultipart()
        msg["From"] = remetente
        msg["To"] = destinatario
        msg["Subject"] = assunto
        msg.attach(MIMEText(corpo, "plain", "utf-8"))

    # Anexos (arquivos)
    for filepath in anexos:
        if not os.path.exists(filepath):
            continue
        with open(filepath, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        filename = os.path.basename(filepath)
        part.add_header(
            "Content-Disposition", "attachment", filename=filename,
        )
        msg.attach(part)

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(remetente, senha)
        server.send_message(msg)


