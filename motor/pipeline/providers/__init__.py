"""Registro e resolvedor: percorre as fontes na ordem de providers.json e devolve a primeira que serve."""
from __future__ import annotations

import importlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .base import Asset, Candidate, Provider, ProviderError, Query, Rights, score

BUILTIN = {"youtube": "providers.youtube:YouTube", "acervo": "providers.acervo:Acervo", "jamendo": "providers.jamendo:Jamendo", "openverse": "providers.openverse:Openverse", "violao": "providers.violao:Violao"}
MIN_SCORE = 0.85


def load_env(root: Path) -> dict:
    env = {}
    f = root / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.strip().startswith("#"):
                env[k.strip()] = v.strip().strip("\"'")
    return {**env, **os.environ}


def load(root: Path, only: str | None = None) -> list[Provider]:
    cfg = json.loads((root / "providers.json").read_text(encoding="utf-8"))
    paths, env = {**BUILTIN, **cfg.get("externos", {})}, load_env(root)
    names = [n.strip() for n in only.split(",") if n.strip()] if only else cfg["ordem"]
    out = []
    for n in names:
        if n not in paths:
            raise SystemExit(f'Fonte "{n}" não existe. Disponíveis: {", ".join(paths)}')
        mod, cls = paths[n].split(":")
        p = getattr(importlib.import_module(mod), cls)(cfg.get("config", {}).get(n, {}), env, root)
        if not isinstance(p, Provider) or p.name != n:
            raise SystemExit(f'"{paths[n]}" não segue o contrato: precisa herdar Provider e ter name = "{n}"')
        out.append(p)
    return out


@dataclass
class Resolution:
    candidate: Candidate | None
    asset: Asset | None
    log: list[str]
    near: list[tuple[float, Candidate]]  # parecidos que não passaram, para o usuário escolher


def playable(a: Asset) -> None:
    """Confere o arquivo recebido, venha de onde vier (há fontes que entregam MIDI ou página de erro)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-t", "5", "-i", str(a.audio), "-map", "0:a:0", "-f", "null", "-"], capture_output=True)
    if r.returncode:
        raise ProviderError("o arquivo não é um áudio que dê para abrir")


def resolve(q: Query, providers: list[Provider], dest: Path, check=playable) -> Resolution:
    log, near = [], []
    for p in providers:
        why = p.unavailable()
        if why:
            log.append(f"{p.name}: pulada ({why})"); continue
        try:
            found = [(score(q, c), c) for c in p.search(q)]
        except ProviderError as e:
            log.append(f"{p.name}: falhou ({e})"); continue
        # ordem estável: nota, relevância da fonte, depois a mais longa (gravação inteira), depois id
        found.sort(key=lambda x: (-round(x[0], 3), x[1].rank, -(x[1].duration or 0), x[1].id))
        good = [(s, c) for s, c in found if s >= MIN_SCORE]
        near += [(s, c) for s, c in found if 0.5 <= s < MIN_SCORE][:3]
        denied = [c for _, c in good if not c.rights.video_ok]
        good = [c for _, c in good if c.rights.video_ok]
        if denied:
            log.append(f"{p.name}: {len(denied)} recusada(s), a licença não permite uso em vídeo")
        if not good and not denied:
            log.append(f"{p.name}: não tem")
        for c in good[:3]:
            try:
                a = p.fetch(c, dest)
                check(a)
                log.append(f"{p.name}: encontrada — {c.title} / {c.artist or '?'}")
                return Resolution(c, a, log, near)
            except ProviderError as e:
                log.append(f"{p.name}: falhou ao obter {c.title} ({e})")
    near.sort(key=lambda x: -x[0])
    return Resolution(None, None, log, near[:5])
