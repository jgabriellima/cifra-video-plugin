"""Openverse: gravações abertas do Wikimedia Commons e do Freesound. Não exige chave."""
from .base import Asset, Candidate, Provider, cc_rights
from .http import download, get_json


class Openverse(Provider):
    name = "openverse"

    def search(self, q):
        # faixas do Jamendo ficam com a fonte própria, que confere se o artista permite download
        p = {"q": f"{q.title} {q.artist}".strip(), "excluded_source": "jamendo", "license_type": "modification", "page_size": 20}
        d = get_json(self.config.get("api", "https://api.openverse.org/v1") + "/audio/", p)
        out = []
        for r in d.get("results", []):
            if r.get("source") == "jamendo" or not r.get("url"):
                continue
            t, a, page = r.get("title") or "", r.get("creator") or "", r.get("foreign_landing_url") or ""
            lic = r.get("license") or ""
            out.append(Candidate(self.name, r["id"], t, a, cc_rights(lic, r.get("license_version") or "", t, a, page), (r.get("duration") or 0) / 1000 or None, page,
                                 {"url": r["url"], "ext": (r.get("filetype") or "bin")[:5]}))
        return out

    def fetch(self, c, dest):
        ext = "".join(ch for ch in c.ref["ext"] if ch.isalnum()) or "bin"
        return Asset(download(c.ref["url"], dest / f"origem.{ext}"))
