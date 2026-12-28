"""HTTP mínimo compartilhado pelas fontes remotas."""
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .base import ProviderError

UA = {"User-Agent": "cifra-video/0.1"}
MAX = 80 * 1024 * 1024


def _open(url, timeout):
    p = urllib.parse.urlsplit(url)
    if p.scheme != "https" and not (p.scheme == "http" and p.hostname == "127.0.0.1"):
        raise ProviderError(f"endereço recusado (só https): {p.scheme}://{p.hostname}")
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
    except urllib.error.HTTPError as e:
        raise ProviderError(f"{p.hostname} respondeu {e.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ProviderError(f"sem resposta de {p.hostname}: {getattr(e, 'reason', e)}") from None


def get_json(base, params):
    with _open(f"{base}?{urllib.parse.urlencode(params)}", 20) as r:
        try:
            return json.loads(r.read(MAX))
        except ValueError:
            raise ProviderError("resposta inválida") from None


def download(url, path: Path):
    with _open(url, 60) as r, open(path, "wb") as f:
        n = 0
        while b := r.read(1 << 16):
            n += len(b)
            if n > MAX:
                raise ProviderError("arquivo grande demais (limite de 80 MB)")
            f.write(b)
    if not n:
        raise ProviderError("arquivo vazio")
    return path
