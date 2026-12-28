"""YouTube: acha o vídeo pelo nome e baixa o áudio. Só enxerga o canal definido em providers.json; com "*", busca em todos."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .base import Asset, Candidate, Provider, ProviderError, Rights


class YouTube(Provider):
    name = "youtube"

    def _any(self):
        return self.config.get("canal", "").strip() == "*"

    def _url(self):
        c = self.config.get("canal", "").strip()
        c = re.sub(r"^https?://(www\.)?youtube\.com/", "", c).strip("/").removesuffix("/videos")
        if re.fullmatch(r"@[\w.\-]+", c):
            return f"https://www.youtube.com/{c}/videos"
        if m := re.fullmatch(r"(?:channel/)?(UC[\w\-]{22})", c):
            return f"https://www.youtube.com/channel/{m[1]}/videos"
        return None

    def _bin(self):
        # o do próprio ambiente vem primeiro: é o que `cv atualizar` mantém em dia
        own = Path(sys.executable).parent / "yt-dlp"
        return shutil.which(self.config.get("bin") or (str(own) if own.exists() else "yt-dlp"))

    def unavailable(self):
        if not self._bin():
            return "falta o yt-dlp (rode ./cv atualizar)"
        if not self._any() and not self._url():
            return 'falta o seu canal em providers.json > config > youtube > canal (ex.: "@seucanal", ou "*" para qualquer canal)'
        return None

    def _run(self, *args, timeout):
        try:
            js = [] if shutil.which("deno") or not shutil.which("node") else ["--js-runtimes", "node"]
            r = subprocess.run([self._bin(), "--no-warnings", "--ignore-config", *js, *args], capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise ProviderError("o YouTube demorou demais") from None
        if r.returncode:
            err = (r.stderr.strip().splitlines() or ["erro no yt-dlp"])[-1][:200]
            raise ProviderError(err + (" — yt-dlp desatualizado? rode: ./cv atualizar" if "403" in err else ""))
        return r.stdout

    def _search_any(self, q):
        d = json.loads(self._run("--flat-playlist", "-J", f"ytsearch15:{q.title} {q.artist}".strip(), timeout=90))
        out = []
        for i, v in enumerate(d.get("entries") or []):
            if not v.get("duration"):  # sem duração: transmissão ao vivo
                continue
            owner = v.get("channel") or v.get("uploader") or ""
            a, sep, t = (v.get("title") or "").partition(" - ")
            # sem "Artista - Título", vale o nome do canal: o artista pedido não pode ser presumido
            title, artist = (t, a) if sep else (v.get("title") or "", owner.removesuffix(" - Topic"))
            out.append(Candidate(self.name, v["id"], title.strip(), artist.strip(), Rights(f"não verificada (YouTube, canal {owner}): confira a autorização antes de publicar", True),
                                 v["duration"], f"https://www.youtube.com/watch?v={v['id']}", rank=i))
        return out

    def search(self, q):
        if self._any():
            return self._search_any(q)
        d = json.loads(self._run("--flat-playlist", "-J", self._url(), timeout=90))
        cid, owner = d.get("channel_id"), d.get("channel") or d.get("uploader") or ""
        if not cid:
            raise ProviderError("não consegui identificar o canal")
        out = []
        for v in d.get("entries") or []:
            a, sep, t = (v.get("title") or "").partition(" - ")
            # sem "Artista - Título" no nome do vídeo, vale o artista pedido: o canal é seu
            title, artist = (t, a) if sep else (v.get("title") or "", q.artist or owner)
            page = f"https://www.youtube.com/watch?v={v['id']}"
            out.append(Candidate(self.name, v["id"], title.strip(), artist.strip(), Rights(f"conteúdo próprio, canal {owner} (declarado por você)", True), v.get("duration"), page, {"channel": cid}))
        return out

    def fetch(self, c, dest):
        only = [] if self._any() else ["--match-filters", f"channel_id={c.ref['channel']}"]
        self._run("-f", "bestaudio[ext=m4a]/bestaudio", "--no-playlist", "--max-filesize", "80M", *only,
                  "-o", str(dest / "origem.%(ext)s"), "--", c.page, timeout=300)
        f = next((p for p in dest.glob("origem.*") if p.suffix != ".part"), None)
        if not f:
            raise ProviderError("o vídeo passa de 80 MB" if self._any() else "o vídeo não é do seu canal ou passa de 80 MB")
        return Asset(f)
