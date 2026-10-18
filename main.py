# -*- coding: utf-8 -*-
"""Ponto de entrada do sistema Global Aço."""

import logging
import logging.handlers
import os
import sys

from env_config import load_project_dotenv

# Configura logging com rotação (5 MB por arquivo, mantém 3 backups)
_log_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(__file__)
_log_file = os.path.join(_log_dir, "globalaco.log")

_handler = logging.handlers.RotatingFileHandler(
    _log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8",
)
_handler.setFormatter(logging.Formatter(
    "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
))

logging.basicConfig(level=logging.WARNING, handlers=[_handler])
load_project_dotenv()

from ui import App


def main():
    app = App()
    if getattr(app, "_startup_cancelled", False):
        return
    app.mainloop()


if __name__ == "__main__":
    main()
