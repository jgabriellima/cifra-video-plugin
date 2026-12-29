import json, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import providers as P
from providers.acervo import Acervo
from providers.base import Asset, Candidate, Provider, ProviderError, Query, Rights, cc_rights, score
from providers.jamendo import Jamendo
from providers.openverse import Openverse
from providers.violao import Violao
from providers.youtube import YouTube

BY, ND = "http://creativecommons.org/licenses/by/3.0/", "http://creativecommons.org/licenses/by-nd/3.0/"


def tone(path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", str(path)], check=True)


class Api(BaseHTTPRequestHandler):
    audio, base = b"", ""

    def log_message(self, *a): pass

    def do_GET(self):
        if self.path.startswith("/file"):
            body = self.audio
        elif self.path.startswith("/tracks"):
            t = lambda i, n, lic, ok: {"id": i, "name": n, "artist_name": "Banda", "duration": 1, "license_ccurl": lic, "shareurl": "https://x/" + i, "audiodownload": self.base + "/file", "audiodownload_allowed": ok}
            body = json.dumps({"headers": {"status": "success"}, "results": [t("1", "Canção", ND, True), t("2", "Canção", BY, False), t("3", "Canção", BY, True)]}).encode()
        else:
            r = lambda i, s: {"id": i, "source": s, "title": "Canção", "creator": "Banda", "license": "by-sa", "license_version": "4.0", "url": self.base + "/file", "foreign_landing_url": "https://x/" + i, "duration": 1000, "filetype": "wav"}
            body = json.dumps({"results": [r("a", "jamendo"), r("b", "wikimedia_audio")]}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)


class Contract(unittest.TestCase):
    """As mesmas exigências para toda fonte."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.root = Path(cls.tmp.name)
        (cls.root / "acervo").mkdir(); (cls.root / "cifras").mkdir()
        tone(cls.root / "acervo/Banda - Canção.wav")
        Api.audio = (cls.root / "acervo/Banda - Canção.wav").read_bytes()
        (cls.root / "cifras/cancao.json").write_text(json.dumps({"title": "Canção", "artist": "Banda", "bpm": 200, "chords": "Em C", "strum": "D U"}))
        cls.srv = HTTPServer(("127.0.0.1", 0), Api); Api.base = f"http://127.0.0.1:{cls.srv.server_port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cfg = {"api": Api.base}
        # yt-dlp de mentira: lista o canal ou copia o áudio para o destino pedido
        # (o sh evita a linha #! com caminho que tem espaço, que o sistema não aceita)
        stub, code = cls.root / "ytdlp", cls.root / "ytdlp.py"
        stub.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{code}" "$@"\n', encoding="utf-8")
        code.write_text(f"""
import sys, json, shutil
a = sys.argv
if "-J" in a: print(json.dumps(dict(channel_id="UC1", channel="Banda", entries=[dict(id="v1", title="Canção (Clipe Oficial)", duration=1), dict(id="v2", title="Outra")])))
elif "channel_id=UC1" in a: shutil.copy({str(cls.root / "acervo/Banda - Canção.wav")!r}, a[a.index("-o") + 1].replace("%(ext)s", "wav"))
""", encoding="utf-8"); stub.chmod(0o755)
        cls.all = [YouTube({"canal": "@banda", "bin": str(stub)}, {}, cls.root), Acervo({}, {}, cls.root), Jamendo(cfg, {"JAMENDO_CLIENT_ID": "x"}, cls.root), Openverse(cfg, {}, cls.root), Violao({}, {}, cls.root)]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def test_contract(self):
        q = Query("cancao", "banda")
        for p in self.all:
            with self.subTest(p.name), tempfile.TemporaryDirectory() as d:
                self.assertIsNone(p.unavailable())
                c = [c for c in p.search(q) if score(q, c) >= P.MIN_SCORE and c.rights.video_ok]
                self.assertEqual(len(c), 1); c = c[0]
                self.assertEqual(c.provider, p.name); self.assertTrue(c.rights.license)
                a = p.fetch(c, Path(d))
                self.assertTrue(a.audio.is_file() and a.audio.parent == Path(d))
                subprocess.run(["ffprobe", "-v", "error", str(a.audio)], check=True)
                if a.song:
                    self.assertEqual(a.song["audio"], a.audio.name)

    def test_jamendo_without_key(self):
        self.assertIn("JAMENDO_CLIENT_ID", Jamendo({}, {}, self.root).unavailable())

    def test_youtube_needs_channel(self):
        for bad in ("", "--exec=x", "https://www.youtube.com/watch?v=abc"):
            self.assertIn("canal", YouTube({"canal": bad, "bin": sys.executable}, {}, self.root).unavailable())

    def test_youtube_any_channel(self):
        e = lambda i, t, ch, d: dict(id=i, title=t, channel=ch, channel_id="UC" + i, duration=d)
        found = [e("live", "Banda - Canção", "Rádio", None), e("v1", "Canção", "Banda - Topic", 200), e("v2", "Banda - Canção (Ao Vivo)", "Outro", 900), e("v3", "Canção", "Cover", 100)]
        y = YouTube({"canal": "*", "bin": sys.executable}, {}, self.root)
        calls = []
        y._run = lambda *a, timeout: calls.append(a) or json.dumps({"entries": found})
        self.assertIsNone(y.unavailable())
        q = Query("Canção", "Banda"); c = y.search(q)
        self.assertIn("ytsearch15:Canção Banda", calls[0])
        self.assertEqual([x.id for x in c if score(q, x) >= P.MIN_SCORE], ["v1", "v2"])
        self.assertTrue(all("não verificada" in x.rights.license for x in c))
        with tempfile.TemporaryDirectory() as d:
            y._run = lambda *a, timeout: calls.append(a) or (Path(d) / "origem.m4a").touch()
            self.assertTrue(y.fetch(c[0], Path(d)).audio.is_file())
        self.assertNotIn("--match-filters", calls[-1])
        y._run = lambda *a, timeout: json.dumps({"entries": found})
        # a relevância do YouTube vence a duração no desempate
        y.fetch = lambda c, dest: Asset(dest / c.id)
        self.assertEqual(P.resolve(q, [y], self.root, check=lambda a: None).candidate.id, "v1")

    def test_network_down_is_provider_error(self):
        with self.assertRaises(ProviderError):
            Openverse({"api": "http://127.0.0.1:9"}, {}, self.root).search(Query("x"))


class Fake(Provider):
    def __init__(self, name, cands=(), fail=None, off=None):
        super().__init__({}, {}, ROOT); self.name, self.c, self.fail, self.off = name, cands, fail, off
    def unavailable(self): return self.off
    def search(self, q):
        if self.fail == "search": raise ProviderError("fora do ar")
        return list(self.c)
    def fetch(self, c, dest):
        if self.fail == "fetch": raise ProviderError("404")
        return Asset(dest / self.name)


class Resolver(unittest.TestCase):
    def run_(self, *ps, q=Query("Zombie", "The Cranberries")):
        return P.resolve(q, list(ps), Path("/tmp"), check=lambda a: None)

    def c(self, t="Zombie", a="The Cranberries", ok=True):
        return Candidate("f", t + a, t, a, Rights("x", ok))

    def test_order_and_fallthrough(self):
        r = self.run_(Fake("off", off="sem chave"), Fake("down", fail="search"), Fake("broken", [self.c()], "fetch"), Fake("ok", [self.c()]), Fake("later", [self.c()]))
        self.assertEqual(r.asset.audio.name, "ok"); self.assertEqual(len(r.log), 4)

    def test_not_audio_falls_through(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "midi").write_bytes(b"MThd0000")
            tone(Path(d) / "ok.wav")
            r = P.resolve(Query("Zombie"), [Fake("midi", [self.c()]), Fake("ok.wav", [self.c()])], Path(d))
            self.assertEqual(r.asset.audio.name, "ok.wav")

    def test_license_blocks(self):
        self.assertIsNone(self.run_(Fake("nd", [self.c(ok=False)])).asset)

    def test_wrong_song_is_only_suggested(self):
        r = self.run_(Fake("x", [self.c("Zombie", "Fela Kuti"), self.c("Zumbi")]))
        self.assertIsNone(r.asset); self.assertTrue(r.near)

    def test_cc(self):
        self.assertFalse(cc_rights(ND, "", "t", "a", "p").video_ok)
        self.assertFalse(cc_rights("", "", "t", "a", "p").video_ok)
        self.assertFalse(cc_rights("sampling+", "1.0", "t", "a", "p").video_ok)
        nc = cc_rights("by-nc", "4.0", "t", "a", "p"); self.assertTrue(nc.video_ok and nc.noncommercial and nc.credit)


if __name__ == "__main__":
    unittest.main()
