"""Jamendo: música independente em Creative Commons. Exige JAMENDO_CLIENT_ID (gratuito, devportal.jamendo.com)."""
from .base import Asset, Provider, Candidate, ProviderError, cc_rights
from .http import download, get_json


class Jamendo(Provider):
    name = "jamendo"

    def unavailable(self):
        return None if self.env.get("JAMENDO_CLIENT_ID") else "falta JAMENDO_CLIENT_ID no .env"

    def search(self, q):
        p = {"client_id": self.env["JAMENDO_CLIENT_ID"], "format": "json", "limit": 20, "namesearch": q.title, "audiodlformat": "mp32"}
        if q.artist:
            p["artist_name"] = q.artist
        d = get_json(self.config.get("api", "https://api.jamendo.com/v3.0") + "/tracks/", p)
        if d.get("headers", {}).get("status") != "success":
            raise ProviderError(d.get("headers", {}).get("error_message") or "erro na API")
        return [
            Candidate(self.name, str(r["id"]), r["name"], r["artist_name"], cc_rights(r.get("license_ccurl", ""), "", r["name"], r["artist_name"], r.get("shareurl", "")),
                      float(r.get("duration") or 0) or None, r.get("shareurl", ""), {"url": r["audiodownload"]})
            for r in d.get("results", []) if r.get("audiodownload_allowed") and r.get("audiodownload")
        ]

    def fetch(self, c, dest):
        return Asset(download(c.ref["url"], dest / "origem.mp3"))
