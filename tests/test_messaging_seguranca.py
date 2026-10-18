# -*- coding: utf-8 -*-
from unittest import mock

from export import messaging


def test_limpar_cabecalho_remove_quebras_de_linha():
    assert messaging._limpar_cabecalho("Oi\r\nBcc: x@evil.com") == "Oi Bcc: x@evil.com"
    assert messaging._limpar_cabecalho(None) == ""


def test_enviar_email_usa_tls_verificado_e_sem_header_injection():
    with mock.patch("smtplib.SMTP") as smtp:
        server = smtp.return_value.__enter__.return_value
        messaging.enviar_email(
            "eu@exemplo.com", "senha", "alvo@exemplo.com\r\nBcc: x@evil.com",
            "Assunto\nBcc: y@evil.com", "corpo",
        )
    ctx = server.starttls.call_args.kwargs["context"]
    assert ctx.verify_mode.name == "CERT_REQUIRED" and ctx.check_hostname
    msg = server.send_message.call_args.args[0]
    assert "\n" not in msg["To"] and "\n" not in msg["Subject"]
    assert msg["Bcc"] is None
