# -*- coding: utf-8 -*-
"""Logos no cabecalho da planilha."""
import logging
import os
import tempfile

from export.paths import ASSETS_DIR, BASE_DIR

log = logging.getLogger(__name__)


def _find_logo_file(name):
    """Procura arquivo de logo por nome (sem extensão) no diretório de assets."""
    for ext in (".jpg", ".png", ".jpeg", ".bmp"):
        candidate = os.path.join(ASSETS_DIR, name + ext)
        if os.path.exists(candidate):
            return candidate
    return None


def _convert_to_bmp(logo_file, bmp_path):
    """Converte imagem para BMP usando PIL, com context manager."""
    from PIL import Image
    with Image.open(logo_file) as img:
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.save(bmp_path, "BMP")


def _inserir_logo(ws, template_path):
    """Insere o logo apropriado no worksheet com base no nome do template.

    Retorna o tpl_basename (nome do template em maiúsculas, sem extensão).
    """
    TEMPLATE_LOGOS = {
        "GLOBAL ACO":    {"file": "logo_global_aco",    "row": 0, "col": 0, "scale_x": 0.45, "scale_y": 0.45},
        "UNITUBOS":      {"file": "logo_unitubos",      "row": 0, "col": 0, "scale_x": 0.40, "scale_y": 0.40},
        "PRIME TUBOS":   {"file": "logo_prime_tubos",   "row": 0, "col": 0, "scale_x": 0.55, "scale_y": 0.55},
        "TOTAL TUBOS":   {"file": "logo_total_tubos",   "row": 0, "col": 0, "scale_x": 1.00, "scale_y": 1.00, "x": 20, "y": 2},
        # GANGES tem múltiplos logos — tratado em seção própria abaixo
        "ACOS IGUATEMI": {"file": "logo_acos_iguatemi", "row": 0, "col": 0, "scale_x": 1.00, "scale_y": 1.00, "x": 15, "y": 10},
    }
    tpl_basename = os.path.splitext(os.path.basename(template_path))[0].upper()
    logo_cfg = TEMPLATE_LOGOS.get(tpl_basename)
    if logo_cfg:
        logo_file = _find_logo_file(logo_cfg["file"])
        if logo_file:
            fd, bmp_path = tempfile.mkstemp(suffix=".bmp", prefix="logo_")
            os.close(fd)
            try:
                _convert_to_bmp(logo_file, bmp_path)
                ws.insert_bitmap(
                    bmp_path,
                    logo_cfg["row"], logo_cfg["col"],
                    x=logo_cfg.get("x", 0), y=logo_cfg.get("y", 0),
                    scale_x=logo_cfg["scale_x"],
                    scale_y=logo_cfg["scale_y"],
                )
            except (OSError, IOError, ValueError) as e:
                log.warning("Falha ao inserir logo principal de '%s': %s", tpl_basename, e)
            finally:
                try:
                    if os.path.exists(bmp_path):
                        os.remove(bmp_path)
                except OSError:
                    log.debug("Falha ao remover BMP temporário do logo", exc_info=True)
    return tpl_basename

def _inserir_logos_multiplos(ws, logos_config):
    """Insere múltiplos logos (usado por GANGES e ACOS IGUATEMI)."""
    for _lcfg in logos_config:
        logo_file = _find_logo_file(_lcfg["file"])
        if not logo_file:
            continue
        fd, bmp_tmp = tempfile.mkstemp(suffix=".bmp", prefix="logo_")
        os.close(fd)
        try:
            _convert_to_bmp(logo_file, bmp_tmp)
            ws.insert_bitmap(
                bmp_tmp, _lcfg["row"], _lcfg["col"],
                x=_lcfg.get("x", 0), y=_lcfg.get("y", 0),
                scale_x=_lcfg["scale_x"], scale_y=_lcfg["scale_y"],
            )
        except (OSError, IOError, ValueError) as e:
            log.warning("Falha ao inserir logo '%s' em (%d, %d): %s",
                        _lcfg["file"], _lcfg["row"], _lcfg["col"], e)
        finally:
            try:
                if os.path.exists(bmp_tmp):
                    os.remove(bmp_tmp)
            except OSError:
                log.debug("Falha ao remover BMP temporário", exc_info=True)
