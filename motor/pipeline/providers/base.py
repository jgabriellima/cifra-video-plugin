"""Contrato das fontes de áudio.

O processo só conhece este arquivo. Uma fonte nova implementa `Provider` e entra em providers.json;
nada mais muda. Ela responde três perguntas: estou disponível? o que tenho com este nome? me dê o arquivo.
"""
from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path


class ProviderError(Exception):
    """Falha esperada da fonte (rede, chave, arquivo). O resolvedor registra e tenta a próxima."""


@dataclass(frozen=True)
class Query:
    title: str
    artist: str = ""


@dataclass(frozen=True)
class Rights:
    """Toda fonte declara os direitos. `video_ok=False` impede o uso, qualquer que seja a fonte."""
    license: str
    video_ok: bool
    url: str = ""
    credit: str = ""  # texto de crédito exigido pela licença
    noncommercial: bool = False


@dataclass(frozen=True)
class Candidate:
    provider: str
    id: str
    title: str
    artist: str
    rights: Rights
    duration: float | None = None
    page: str = ""
    ref: dict = field(default_factory=dict, compare=False, hash=False)  # uso interno da fonte
    rank: int = 0  # relevância segundo a própria fonte (menor = melhor); desempata notas iguais


@dataclass(frozen=True)
class Asset:
    audio: Path
    # preenchido só por fontes que já sabem os tempos exatos (ex.: violão sintetizado): pula a análise
    song: dict | None = None


class Provider(ABC):
    name: str = ""

    def __init__(self, config: dict, env: dict, root: Path):
        self.config, self.env, self.root = config, env, root

    def unavailable(self) -> str | None:
        """None = pronta para uso; senão, o motivo em uma frase."""
        return None

    @abstractmethod
    def search(self, q: Query) -> list[Candidate]:
        """Candidatos para o nome pedido. Lista vazia se não houver; ProviderError se falhar."""

    @abstractmethod
    def fetch(self, c: Candidate, dest: Path) -> Asset:
        """Grava o áudio dentro de `dest` (pasta existente) e devolve o Asset."""


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def score(q: Query, c: Candidate) -> float:
    """0 a 1: quanto o candidato é a música pedida. Igual para todas as fontes."""
    r = lambda a, b: SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()
    t = r(q.title, c.title)
    if not q.artist:
        return t
    a = r(q.artist, c.artist)
    if norm(q.artist) and norm(q.artist) in norm(c.artist):
        a = 1.0
    return min(t, 0.4 + 0.6 * a)


def cc_rights(url_or_code: str, version: str, title: str, artist: str, page: str) -> Rights:
    """Direitos a partir de uma licença Creative Commons. ND proíbe sincronizar com imagem."""
    m = re.search(r"licenses/([a-z\-+]+)/([\d.]+)", url_or_code)
    code, version = (m[1], m[2]) if m else (url_or_code.lower(), version)
    if "publicdomain" in url_or_code or code in ("cc0", "pdm"):
        return Rights("Domínio público", True, url_or_code if m is None and "://" in url_or_code else "", f"{title} — {artist}")
    known = code in ("by", "by-sa", "by-nc", "by-nc-sa", "by-nd", "by-nc-nd")
    name = f"CC {code.upper()} {version}".strip()
    url = f"https://creativecommons.org/licenses/{code}/{version}/" if known else ""
    return Rights(name, known and "nd" not in code.split("-"), url, f'"{title}" — {artist}, {name} ({url}). Fonte: {page}. Trecho cortado e sincronizado com vídeo.', "nc" in code.split("-"))
