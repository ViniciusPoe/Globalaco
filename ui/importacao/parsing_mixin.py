# -*- coding: utf-8 -*-
"""Parsing e matching da importação."""

import logging
import re
import unicodedata
from tkinter import messagebox

from config import BITOLAS, IMPORT_DEFAULTS, UNIDADES

log = logging.getLogger(__name__)


def _sem_acento(texto: str) -> str:
    """Remove acentos e símbolos: 'redução' → 'reducao', '90°' → '90'."""
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(
        c for c in nfkd
        if not unicodedata.combining(c) and (c.isalnum() or c in " /-.")
    )


class ImportacaoParsingMixin:
    def _normalizar_bitola(self, token):
        if not token or '"' not in token:
            return None
        token_limpo = token.strip().replace(" ", "")
        if not token_limpo.endswith('"'):
            token_limpo += '"'

        for bitola in BITOLAS:
            if bitola.replace(" ", "") == token_limpo or bitola == token_limpo:
                return bitola

        match = re.match(
            r'^(\d+(?:\.\d+)?(?:\/\d+)?)"?$',
            token_limpo.replace('"', "").strip(),
        )
        if not match:
            return None

        numero = match.group(1)
        for bitola in BITOLAS:
            if bitola.rstrip('"') == numero or bitola.replace(" ", "") == numero + '"':
                return bitola
        return None

    def _extrair_bitolas_reducao(self, tokens):
        """
        Detecta padrão de bitola dupla (redução): 2" x 1", 2"x1", etc.
        Retorna a bitola composta como está no banco (ex: '2" x 1"')
        e os índices dos tokens a remover do nome.
        """
        # Encontrar todos os tokens com " (bitola)
        idx_bitolas = []
        for i, t in enumerate(tokens):
            if '"' in t:
                idx_bitolas.append(i)

        # Caso token colado: '2"x1"' — um único token com 2 aspas
        if len(idx_bitolas) == 1:
            tok = tokens[idx_bitolas[0]]
            m = re.match(
                r'^(\d+(?:\.\d+)?(?:/\d+)?)"[xX](\d+(?:\.\d+)?(?:/\d+)?)"?$',
                tok,
            )
            if m:
                b1 = self._normalizar_bitola(m.group(1) + '"')
                b2 = self._normalizar_bitola(m.group(2) + '"')
                if b1 and b2:
                    # Bitola composta como no banco: maior x menor
                    pos1 = BITOLAS.index(b1) if b1 in BITOLAS else -1
                    pos2 = BITOLAS.index(b2) if b2 in BITOLAS else -1
                    if pos1 >= pos2:
                        composta = f'{b1} x {b2}'
                    else:
                        composta = f'{b2} x {b1}'
                    return composta, {idx_bitolas[0]}

        if len(idx_bitolas) < 2:
            return None, []

        i1, i2 = idx_bitolas[0], idx_bitolas[1]
        tem_x = False
        idx_x = None

        # Caso "2" x 1"" — x como token separado entre as bitolas
        if i2 - i1 == 2 and tokens[i1 + 1].lower() == "x":
            tem_x = True
            idx_x = i1 + 1
        # Caso "2"x 1"" ou "2" x1"" — x colado em um dos tokens
        elif i2 - i1 == 1:
            t1 = tokens[i1]
            t2 = tokens[i2]
            if t1.lower().endswith('x') or t2.lower().startswith('x'):
                tem_x = True

        if not tem_x:
            return None, []

        raw1 = tokens[i1].lower().rstrip('x').strip()
        raw2 = tokens[i2].lower().lstrip('x').strip()

        b1 = self._normalizar_bitola(raw1)
        b2 = self._normalizar_bitola(raw2)

        if not b1 or not b2:
            return None, []

        remover = {i1, i2}
        if idx_x is not None:
            remover.add(idx_x)

        # Bitola composta: maior x menor (formato do banco)
        pos1 = BITOLAS.index(b1) if b1 in BITOLAS else -1
        pos2 = BITOLAS.index(b2) if b2 in BITOLAS else -1
        if pos1 >= pos2:
            composta = f'{b1} x {b2}'
        else:
            composta = f'{b2} x {b1}'

        return composta, remover

    def _parse_linha_importacao(self, line):
        line = (line or "").strip()
        if not line:
            return None

        tokens = line.split()
        bitola_token = None
        bitola_tokens_remover: set[int] = set()
        unit_token = None
        quantity_token = None

        # 1) Tentar bitola dupla (redução): 2" x 1"
        bitola_reducao, idx_remover = self._extrair_bitolas_reducao(tokens)
        if bitola_reducao:
            bitola_token = "__reducao__"  # marcador interno
            bitola_tokens_remover = idx_remover
            bitola = bitola_reducao
        else:
            # Bitola simples
            for token in tokens:
                if '"' in token:
                    bitola_token = token
                    break

            if not bitola_token:
                for token in tokens:
                    if re.fullmatch(r'^\d+([.,]\d+)?(\/\d+)?$', token):
                        if self._normalizar_bitola(token + '"'):
                            bitola_token = token + '"'
                            break

            bitola = self._normalizar_bitola(bitola_token) if bitola_token else None

        # Unidade: buscar do final para o início.
        # Tokens curtos (1 char, ex: "M") só aceitar se estiver nas últimas
        # 2 posições para não confundir com abreviações no nome do produto.
        for i in range(len(tokens) - 1, -1, -1):
            tok_upper = tokens[i].upper()
            if tok_upper in UNIDADES:
                if len(tokens[i]) == 1 and i < len(tokens) - 2:
                    continue
                unit_token = tok_upper
                break

        is_num = lambda value: bool(re.fullmatch(r'^\d+([.,]\d+)?$', value))
        if is_num(tokens[0]):
            quantity_token = tokens[0]
        else:
            # Encontrar o índice da bitola simples nos tokens para separar grau de quantidade.
            # Números posicionados ANTES da bitola (entre nome e bitola) tendem a ser grau/ângulo.
            # A quantidade real está no extremo oposto ao nome, ou seja, APÓS a bitola.
            bitola_idx = None
            if bitola_token and bitola_token != "__reducao__":
                for i, t in enumerate(tokens):
                    if t == bitola_token or t == bitola_token.rstrip('"'):
                        bitola_idx = i
                        break

            for i in range(len(tokens) - 1, -1, -1):
                token = tokens[i]
                if token == bitola_token or (unit_token and token.upper() == unit_token):
                    continue
                if not is_num(token):
                    continue
                # Se há bitola e este número está ANTES dela (posição menor),
                # ele é candidato a grau/ângulo — não é a quantidade.
                # Só aceitar como quantidade se não houver número após a bitola.
                if bitola_idx is not None and i < bitola_idx:
                    # Verificar se existe algum número puro APÓS a bitola
                    tem_num_apos_bitola = any(
                        is_num(tokens[j])
                        for j in range(bitola_idx + 1, len(tokens))
                        if tokens[j] != unit_token
                    )
                    if tem_num_apos_bitola:
                        # Este número antes da bitola é grau, não quantidade; continuar
                        continue
                quantity_token = token
                break

        try:
            quantidade = float((quantity_token or "0").replace(",", "."))
        except ValueError:
            quantidade = 0.0

        # Montar nome removendo bitola(s), unidade e quantidade
        if bitola_tokens_remover:
            # Redução: remover por índice
            name_tokens = [
                tokens[i]
                for i in range(len(tokens))
                if i not in bitola_tokens_remover
                and tokens[i] != unit_token
                and tokens[i] != quantity_token
            ]
        else:
            name_tokens = [
                token
                for token in tokens
                if token != bitola_token
                and token != unit_token
                and token != quantity_token
                and (bitola_token is None or token != bitola_token.replace('"', ""))
            ]
        numeric_ord = [
            token
            for token in tokens
            if re.fullmatch(r'^\d+([.,]\d+)?$', token)
            and (not bitola_token or token != bitola_token.replace('"', ""))
        ]
        return {
            "quantidade": quantidade,
            "bitola": bitola,
            "nome_raw": self._normalizar_variantes_texto(
                " ".join(name_tokens).strip()
            ) if name_tokens else "",
            "unidade": unit_token if unit_token else None,
            "numeric_ord": numeric_ord,
        }

    def _aplicar_nomenclaturas(self, texto):
        if not (texto or "").strip():
            return texto or ""
        try:
            nomes = self.db.listar_nomenclaturas()
        except (AttributeError, TypeError):
            return texto
        except Exception as e:
            log.error("Falha ao listar nomenclaturas: %s", e)
            return texto

        resultado = texto
        for item in nomes:
            termo = (item.get("termo") or "").strip()
            reconhecer = (item.get("reconhecer_como") or "").strip()
            if not termo:
                continue
            # Tenta match direto (com acento)
            novo = re.sub(
                r"\b" + re.escape(termo) + r"\b",
                reconhecer,
                resultado,
                flags=re.IGNORECASE,
            )
            if novo != resultado:
                resultado = novo
                continue
            # Tenta match sem acento: normaliza ambos e faz sub no texto normalizado.
            # Aplica o resultado no texto original para evitar divergência de índices
            # causada por caracteres cujo NFKD altera o comprimento da string.
            texto_norm = _sem_acento(resultado)
            termo_norm = _sem_acento(termo)
            novo_norm = re.sub(
                r"\b" + re.escape(termo_norm) + r"\b",
                reconhecer,
                texto_norm,
                count=1,
                flags=re.IGNORECASE,
            )
            if novo_norm != texto_norm:
                # Aplicar a mesma substituição no texto original usando o termo
                # original (sem normalização) para preservar acentos do restante
                resultado_antes = resultado
                resultado = re.sub(
                    r"\b" + re.escape(termo) + r"\b",
                    reconhecer,
                    resultado,
                    count=1,
                    flags=re.IGNORECASE,
                )
                # Se o sub no original não alterou (divergência real de acento),
                # usar o texto normalizado como fallback seguro
                if resultado == resultado_antes:
                    resultado = novo_norm
        return resultado

    @staticmethod
    def _normalizar_variantes_texto(texto):
        """Normaliza abreviações comuns no nome do produto."""
        # mf → m/f (curvas, cotovelos)
        texto = re.sub(r'\bmf\b', 'm/f', texto, flags=re.IGNORECASE)
        return texto

    def _aplicar_defaults_importacao(self, nome, grau):
        nome_lower = _sem_acento(nome.lower().strip())
        chave_encontrada = None
        for chave in sorted(IMPORT_DEFAULTS.keys(), key=len, reverse=True):
            chave_norm = _sem_acento(chave)
            if nome_lower.startswith(chave_norm) or nome_lower == chave_norm:
                chave_encontrada = chave
                break
        if not chave_encontrada:
            return nome, grau

        defaults = IMPORT_DEFAULTS[chave_encontrada]
        chave_norm = _sem_acento(chave_encontrada)
        restante = nome_lower[len(chave_norm):].strip()
        for variante in defaults.get("variantes", ()):
            if _sem_acento(variante) in restante:
                return nome, grau

        if "grau_padrao" in defaults and grau is None and not any(
            char.isdigit() for char in restante
        ):
            grau = defaults["grau_padrao"]

        complemento = defaults.get("complemento_padrao")
        if complemento and (not restante or not any(char.isalpha() for char in restante)):
            nome = f"{nome} {complemento}"

        return nome, grau

    def _match_produto_importacao(self, name_part, bitola, grau=None):
        if not name_part and not bitola:
            return None

        try:
            produtos = self.db.listar_produtos()
        except Exception as e:
            log.error("Falha ao listar produtos para matching: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar produtos:\n{e}")
            return None
        if not produtos:
            return None

        # Normaliza sem acento para comparar "reducao" com "redução"
        name_lower = _sem_acento(name_part.lower().strip())
        # Palavras significativas (ignora preposições curtas)
        _ignorar = {"de", "do", "da", "dos", "das", "em", "no", "na", "e", "a"}
        words = [
            w for w in re.split(r'[\s/]+', name_lower)
            if w not in _ignorar
        ]
        best_score = -1
        candidatos = []
        # Se o nome foi informado, exigir palavras em comum
        # 1-2 palavras → todas; 3+ → permite 1 palavra extra não encontrada
        if name_lower and words:
            n = len(words)
            min_score = n if n <= 2 else (n - 1)
        else:
            min_score = 0

        for produto in produtos:
            produto_bitola = (produto.get("bitola") or "").strip()
            if bitola:
                if produto_bitola != bitola:
                    continue
            elif produto_bitola:
                continue

            nome_orig = (produto.get("nome_produto") or "").lower()
            nome = _sem_acento(nome_orig)
            if grau is not None and str(grau) not in nome and f"{grau}°" not in nome_orig:
                continue

            if not name_lower and bitola and produto_bitola == bitola:
                score = 0
            elif name_lower in nome or nome in name_lower:
                score = 10
            else:
                nome_words = set(re.split(r'[\s/]+', nome))
                score = sum(
                    1 for word in words
                    if word in nome_words or any(word in nw for nw in nome_words if len(word) >= 2)
                )

            if score < min_score:
                continue
            if score > best_score:
                best_score = score
                candidatos = [produto]
            elif score == best_score:
                candidatos.append(produto)

        if not candidatos:
            return None

        if len(candidatos) > 1:
            nomes_cand = ", ".join(
                f"'{p.get('nome_produto', '')} {p.get('bitola', '')}'"
                for p in candidatos
            )
            log.warning(
                "Empate de matching para '%s' bitola='%s': %s — retornando o primeiro.",
                name_part, bitola, nomes_cand,
            )
            # Registrar no atributo de avisos de importação, se disponível
            if hasattr(self, "_importacao_avisos"):
                self._importacao_avisos.append(
                    f"Empate de produto para '{name_part} {bitola or ''}': {nomes_cand}. "
                    f"Selecionado: '{candidatos[0].get('nome_produto', '')} {candidatos[0].get('bitola', '')}'."
                )

        return candidatos[0]
