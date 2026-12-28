"""Violão sintetizado a partir de uma base em cifras/<nome>.json (acordes, BPM, levada). Sem voz."""
import json

from .base import Asset, Candidate, Provider, ProviderError, Rights


class Violao(Provider):
    name = "violao"

    def _dir(self):
        return self.root / self.config.get("pasta", "cifras")

    def search(self, q):
        out = []
        for f in sorted(self._dir().glob("*.json")):
            try:
                b = json.loads(f.read_text(encoding="utf-8"))
                b["chords"], b["bpm"], b["strum"]
                out.append(Candidate(self.name, f.stem, b["title"], b.get("artist", ""), Rights("áudio sintetizado neste projeto (sem gravação original)", True), ref={"base": b}))
            except (ValueError, KeyError) as e:
                raise ProviderError(f"base inválida em {f.name}: {e}") from None
        return out

    def fetch(self, c, dest):
        import backing
        b = c.ref["base"]
        song = backing.build(dest, b["title"], b.get("artist", ""), b["bpm"], b["chords"], b["strum"], b.get("capo", 0))
        return Asset(dest / song["audio"], song)
