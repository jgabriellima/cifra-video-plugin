"""Seu acervo: pastas locais (inclusive as sincronizadas pelo Drive ou iCloud)."""
import json
import shutil
import subprocess
from pathlib import Path

from .base import Asset, Candidate, Provider, ProviderError, Rights

EXT = {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg", ".opus", ".aif", ".aiff", ".mp4"}


class Acervo(Provider):
    name = "acervo"

    def _dirs(self):
        ds = [Path(p).expanduser() for p in self.config.get("pastas", ["acervo"])]
        return [d if d.is_absolute() else self.root / d for d in ds]

    def unavailable(self):
        return None if any(d.is_dir() for d in self._dirs()) else "nenhuma pasta do acervo existe"

    def search(self, q):
        out = []
        for d in self._dirs():
            for f in sorted(p for p in d.rglob("*") if p.suffix.lower() in EXT and not p.name.startswith(".")) if d.is_dir() else []:
                title, artist, dur = self._tags(f)
                own = Rights("acervo próprio (autorização declarada por você)", True)
                out.append(Candidate(self.name, str(f), title, artist, own, dur, ref={"path": str(f)}))
        return out

    def _tags(self, f):
        """Nome do arquivo "Artista - Título" manda; sem isso, as tags."""
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=title,artist", "-of", "json", str(f)], capture_output=True, text=True)
        fmt = json.loads(r.stdout or "{}").get("format", {})
        tags = {k.lower(): v for k, v in fmt.get("tags", {}).items()}
        a, sep, t = f.stem.partition(" - ")
        title, artist = (t, a) if sep else (tags.get("title") or f.stem, tags.get("artist", ""))
        return title.strip(), artist.strip(), float(fmt["duration"]) if "duration" in fmt else None

    def fetch(self, c, dest):
        src = Path(c.ref["path"])
        if not src.is_file():
            raise ProviderError(f"o arquivo sumiu: {src}")
        return Asset(Path(shutil.copy(src, dest / f"origem{src.suffix.lower()}")))
