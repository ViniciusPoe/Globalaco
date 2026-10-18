# -*- coding: utf-8 -*-
"""Propaganda: mixin composto (diálogo + envio)."""

from ui.clientes.propaganda_dialog_mixin import ClientesPropagandaDialogMixin
from ui.clientes.propaganda_envio_mixin import ClientesPropagandaEnvioMixin


class ClientesPropagandaMixin(
    ClientesPropagandaDialogMixin,
    ClientesPropagandaEnvioMixin,
):
    """Propaganda de e-mail e WhatsApp para clientes selecionados."""
