"""Medições na gravação, para quando a análise automática não basta.

  baixar "Título" --artist "Artista"       guarda o áudio e a origem em trabalho/<slug>/
  mapa ARQ --de 40 --ate 120 --lang en     letra com tempos + baixo e notas fortes a cada 2 batidas
  grade ARQ --acordes "D A Bm G" --capo 1 --de 54.5 --ate 57   acha o 1º tempo e o tamanho do compasso
  alinhar SLUG --tempos "0 2.8 5.47"       grava os tempos dos acordes no song.json (--fade 0.6 suaviza o fim)
  conferir SLUG                            compara cada acorde (ou nota do solo) com o áudio
  solo ARQ --de 57 --ate 92 --canal L      ataques e altura da guitarra solo; mostra em que canal ela está
"""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from chords import NOTES, OPEN
from chords import tones as _tones

ROOT = Path(__file__).resolve().parent.parent
SR, HOP = 22050, 256
NAMES = [f"{n}{o}" for o in range(9) for n in NOTES]  # MIDI 12 = C0
tones = lambda name, capo: _tones(name, capo)[0]
midi = lambda m: NAMES[int(round(m)) - 12]


def load(path, a=0.0, b=None, ch="M"):
    """Áudio em mono: M = meio, L/R = um canal, S = diferença (tira o que está no centro)."""
    mix = {"M": "pan=mono|c0=.5*c0+.5*c1", "L": "pan=mono|c0=c0", "R": "pan=mono|c0=c1", "S": "pan=mono|c0=.5*c0-.5*c1"}[ch]
    cmd = ["ffmpeg", "-v", "error", "-ss", str(a)] + (["-to", str(b)] if b else []) + ["-i", str(path), "-vn", "-af", "aformat=channel_layouts=stereo," + mix, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.float32).copy()


def chroma(y, octaves=5):
    import librosa
    c = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=512, fmin=librosa.note_to_hz("E1"), n_octaves=octaves)
    return c, librosa.times_like(c, sr=SR, hop_length=512)


def onsets(y):
    import librosa
    e = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
    return e, librosa.times_like(e, sr=SR, hop_length=HOP)


def template_score(c, T, pcs, a, b):
    m = (T >= a) & (T < b)
    return float(c[list(pcs)][:, m].mean() / (c[:, m].mean() + 1e-9)) if m.any() else 0.0


def baixar(o):
    import providers as P
    from providers.base import Query, norm
    d = ROOT / "trabalho" / (o.slug or norm(o.titulo).replace(" ", "-"))
    d.mkdir(parents=True, exist_ok=True)
    if (d / "fonte.json").exists() and not o.refazer:
        f = json.loads((d / "fonte.json").read_text(encoding="utf-8"))
        return print(f"já baixado: {d / f['arquivo']}  ({f['title']} / {f['artist']}). Use --refazer para trocar.")
    with tempfile.TemporaryDirectory() as tmp:
        r = P.resolve(Query(o.titulo, o.artist), P.load(ROOT, o.source), Path(tmp))
        print("\n".join("  " + x for x in r.log))
        if not r.asset:
            for s, c in r.near:
                print(f"  parecida ({s:.0%}): {c.title} / {c.artist} [{c.provider}]")
            raise SystemExit("nenhuma fonte entregou a música")
        c, dst = r.candidate, d / f"audio{r.asset.audio.suffix}"
        shutil.copy(r.asset.audio, dst)
    rg = c.rights
    (d / "fonte.json").write_text(json.dumps({"arquivo": dst.name, "provider": c.provider, "id": c.id, "title": c.title, "artist": c.artist, "page": c.page,
        "license": rg.license, "license_url": rg.url, "credit": rg.credit, "noncommercial": rg.noncommercial}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{dst}\ndireitos: {rg.license}")


def mapa(o):
    import librosa
    from analyze import transcribe
    if not o.sem_letra:
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp) / "t.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(o.de)] + (["-to", str(o.ate)] if o.ate else []) + ["-i", o.audio, "-vn", "-ac", "1", "-ar", "16000", "-fflags", "+bitexact", str(w)], check=True)
            seg = None
            print("LETRA (tempo:palavra; pode ter erros)", end="")
            for h in transcribe(w, o.whisper, o.lang):
                print("" if h["seg"] == seg else "\n", f"{h['t'] + o.de:.2f}:{h['w']}", end="", sep=" " if h["seg"] == seg else "")
                seg = h["seg"]
            print()
    y = load(o.audio, o.de, o.ate)
    bpm, b = librosa.beat.beat_track(y=y, sr=SR, units="time")
    lo, T = chroma(y, 2); hi, _ = chroma(y, 5)
    r = librosa.feature.rms(y=y, hop_length=512)[0]
    print(f"HARMONIA ({float(np.atleast_1d(bpm)[0]):.0f} bpm, pode ser o dobro ou a metade): tempo baixo notas-fortes volume")
    row = []
    for i in range(0, len(b) - 2, 2):
        m = (T >= b[i]) & (T < b[i + 2]); h = hi[:, m].mean(1)
        row.append(f"{b[i] + o.de:.2f} {NOTES[lo[:, m].mean(1).argmax()]:<2} {'/'.join(NOTES[k] for k in np.argsort(-h)[:3]):<9} {r[:len(m)][m[:len(r)]].mean():.2f}")
    for i in range(0, len(row), 4):
        print(" | ".join(row[i:i + 4]))


def parse_seq(s):
    """"D A Bm:0.5 G:2" -> [(nome, compassos)]"""
    return [(t.partition(":")[0], float(t.partition(":")[2] or 1)) for t in s.replace("|", " ").split()]


def fit_grid(y, seq, capo, a, b, bars):
    """Melhor (1º tempo, compasso) para a sequência, por harmonia e ataques. Tempos relativos a y."""
    c, T = chroma(y); e, E = onsets(y); e = e / (e.max() or 1)
    names = sorted({n for n, _ in seq})
    # somas acumuladas: cada trecho custa O(1)
    cum = {n: np.r_[0, np.cumsum(c[list(tones(n, capo))].mean(0))] for n in names}
    tot, starts = np.r_[0, np.cumsum(c.mean(0))], np.cumsum([0] + [d for _, d in seq])
    peak = np.array([e[max(0, i - 3):i + 4].max() for i in range(len(e))])
    best = []
    for bar in np.arange(bars[0], bars[1] + 1e-6, 0.005):
        beats = np.arange(int(starts[-1] * 4)) * bar / 4
        for t0 in np.arange(a, b, 0.02):
            k = np.searchsorted(T, t0 + starts * bar)
            if t0 + starts[-1] * bar > T[-1] + 0.3:
                continue
            h = np.mean([(cum[n][k[i + 1]] - cum[n][k[i]]) / (tot[k[i + 1]] - tot[k[i]] + 1e-9) for i, (n, _) in enumerate(seq)])
            best.append((h + 0.6 * peak[np.clip(np.searchsorted(E, t0 + beats), 0, len(peak) - 1)].mean(), t0, bar))
    if not best:
        raise SystemExit("a sequência não cabe no áudio: revise --de, --compasso ou os acordes")
    _, t0, bar = max(best)
    return float(t0), float(bar), [float(t0 + s * bar) for s in starts]


def grade(o):
    seq = parse_seq(o.acordes); lo, hi = (float(x) for x in o.compasso.split("-"))
    need = sum(d for _, d in seq) * hi + 1
    y = load(o.audio, o.de, o.ate + need)
    t0, bar, ts = fit_grid(y, seq, o.capo, 0, o.ate - o.de, (lo, hi))
    print(f"1º tempo {t0 + o.de:.2f}s, compasso {bar:.3f}s ({240 / bar:.1f} bpm em 4/4)")
    c, T = chroma(y); names = {n for n, _ in seq}; bad = 0
    for (n, _), a, b in zip(seq, ts, ts[1:]):
        r = sorted(names, key=lambda k: -template_score(c, T, tones(k, o.capo), a, b)); bad += r[0] != n
        print(f"  {a + o.de:8.2f}  {n:<6} {'ok' if r[0] == n else 'parece ' + r[0]}")
    print(f"fim da sequência: {ts[-1] + o.de:.2f}s")
    if t0 < 0.03 or t0 > o.ate - o.de - 0.05 or bar < lo + 0.006 or bar > hi - 0.006:
        print("ATENÇÃO: resultado na borda da busca; amplie --de/--ate ou --compasso")
    if bad:
        print(f"ATENÇÃO: {bad} acorde(s) não batem; revise a sequência, o capo ou o início")


def song_of(slug):
    p = ROOT / "public/songs" / slug / "song.json"
    if not p.exists():
        raise SystemExit(f"não achei {p}")
    return p, json.loads(p.read_text(encoding="utf-8"))


def alinhar(o):
    import analyze as A
    p, s = song_of(o.slug); audio = p.parent / s["audio"]
    ts = [float(x) for x in o.tempos.replace(",", " ").split()]
    if len(ts) != len(s["chords"]):
        raise SystemExit(f"são {len(s['chords'])} acordes ({' '.join(c['name'] for c in s['chords'])}) e vieram {len(ts)} tempos")
    if any(b <= a for a, b in zip(ts, ts[1:])) or ts[0] < 0 or ts[-1] >= s["duration"]:
        raise SystemExit("os tempos precisam crescer e caber na duração (são relativos ao início do trecho)")
    shutil.copy(p, p.with_name("song.bak.json"))
    ts[0] = 0.0 if ts[0] < 1 else ts[0]  # o vídeo já abre com o 1º acorde
    for c, t in zip(s["chords"], ts):
        print(f"  {c['name']:<6} {c['t']:7.2f} -> {t:.2f}"); c["t"] = round(t, 3)
    for b in s["blocks"]:
        cs = [c for l in b["lines"] for c in l["chords"]]
        if cs:
            b["t"] = max(0, round(ts[min(c["i"] for c in cs)] - A.LEAD, 3))
    s["plucks"] = A.plucks(A.pcm(audio, A.SR), s["chords"], s["shapes"], s["capo"])
    if o.fade:
        tmp = audio.with_name("fade.m4a")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-af", f"afade=t=out:st={s['duration'] - o.fade}:d={o.fade}", "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
        tmp.replace(audio)
    p.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def conferir(o):
    p, s = song_of(o.slug); audio = p.parent / s["audio"]
    if s.get("solo"):
        return conferir_solo(s["solo"], audio)
    c, T = chroma(load(audio)); names = {x["name"] for x in s["chords"]}; bad = 0
    for i, x in enumerate(s["chords"]):
        end = s["chords"][i + 1]["t"] if i + 1 < len(s["chords"]) else s["duration"]
        r = sorted(names, key=lambda k: -template_score(c, T, tones(k, s["capo"]), x["t"], end)); bad += r[0] != x["name"]
        print(f"  {x['t']:7.2f}  {x['name']:<6} {'ok' if r[0] == x['name'] else 'parece ' + r[0]}")
    print(f"{len(s['chords']) - bad} de {len(s['chords'])} acordes batem com o áudio")
    return bad


def conferir_solo(solo, audio):
    """Cada nota precisa aparecer com força no canal em que a guitarra solo está mais limpa."""
    import librosa
    best = None
    for ch in "MLR":
        y = load(audio, ch=ch)
        if np.abs(y).max() < 1e-3:
            continue
        C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.midi_to_hz(40) * 2 ** (librosa.estimate_tuning(y=y, sr=SR) / 12), n_bins=45, filter_scale=.6)); bad = []
        for sec in solo["sections"]:
            for n in solo["notes"]:
                r = sec["rate"]; mv = n.get("move", .05) if n["kind"] == "slide" else .05
                a = (sec["t"] + n["t"] / r + mv / r) * SR / HOP; b = (sec["t"] + (n["t"] + max(n["d"], mv + .08)) / r) * SR / HOP
                m = C[:, int(a):max(int(a) + 1, int(b))].mean(1)
                for st, f in zip(n["s"], n["f"]):
                    k = OPEN[st] + f - 40; hi = max(n["bend"]) if n.get("bend") else 0
                    if m[k:k + hi + 1].max() < .3 * m.max():
                        bad.append(f"  {sec['label']:<7} nota em {n['t']:.2f}s: corda {st}, casa {f} ({midi(OPEN[st] + f)}) quase não soa")
        if best is None or len(bad) < len(best[1]):
            best = ch, bad
    if best is None:
        raise SystemExit("áudio em silêncio")
    print("\n".join(best[1])); total = len(solo["notes"]) * len(solo["sections"])
    print(f"canal {best[0]}: {total - len(best[1])} de {total} notas batem com o áudio")
    return len(best[1])


def solo(o):
    import librosa
    print("volume a cada 2 s (procure o canal em que só a guitarra solo aparece)")
    for ch in "LRMS":
        y = load(o.audio, o.de, o.ate, ch); n = 2 * SR
        print(f"  {ch}", " ".join(f"{np.sqrt((y[i:i + n] ** 2).mean()):.3f}" for i in range(0, len(y), n)))
    y = load(o.audio, o.de, o.ate, o.canal)
    f0, _, _ = librosa.pyin(y, fmin=librosa.note_to_hz("E2"), fmax=librosa.note_to_hz("E6"), sr=SR, frame_length=2048, hop_length=HOP, resolution=.1)
    tune = librosa.estimate_tuning(y=y, sr=SR); z = librosa.hz_to_midi(f0) - tune; T = librosa.times_like(f0, sr=SR, hop_length=HOP)
    C = np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=librosa.midi_to_hz(40) * 2 ** (tune / 12), n_bins=49, filter_scale=.6))
    e, _ = onsets(y); on = librosa.onset.onset_detect(onset_envelope=e, sr=SR, hop_length=HOP, delta=.03)
    print(f"canal {o.canal}, afinação {tune:+.2f} semitom\ntempo  ataque  notas-fortes  altura ao longo da nota (MIDI; sobe = bend ou slide)")
    for i, k in enumerate(on):
        a = k * HOP / SR; b = on[i + 1] * HOP / SR if i + 1 < len(on) else T[-1]
        v = z[(T >= a + .02) & (T < b - .01)]; v = v[~np.isnan(v)]
        pts = " ".join(f"{x:.1f}" for x in v[np.linspace(0, len(v) - 1, min(6, len(v))).astype(int)]) if len(v) else "-"
        sp = C[:, k + 3:k + 14]
        if sp.size:
            print(f"{a + o.de:7.2f} {e[k]:5.1f}  {'/'.join(midi(40 + q) for q in np.argsort(-sp.mean(1))[:3]):<13} {pts}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("baixar"); b.add_argument("titulo"); b.add_argument("--artist", default=""); b.add_argument("--source"); b.add_argument("--slug"); b.add_argument("--refazer", action="store_true")
    m = sub.add_parser("mapa"); m.add_argument("audio"); m.add_argument("--de", type=float, default=0); m.add_argument("--ate", type=float); m.add_argument("--lang", default="auto"); m.add_argument("--whisper", default="small"); m.add_argument("--sem-letra", action="store_true")
    g = sub.add_parser("grade"); g.add_argument("audio"); g.add_argument("--acordes", required=True, help='um por compasso; "C:0.5" = meio compasso'); g.add_argument("--capo", type=int, default=0)
    g.add_argument("--de", type=float, required=True, help="início da busca do 1º tempo"); g.add_argument("--ate", type=float, required=True, help="fim da busca do 1º tempo"); g.add_argument("--compasso", default="1.6-3.6", help="faixa de duração do compasso, em segundos")
    l = sub.add_parser("alinhar"); l.add_argument("slug"); l.add_argument("--tempos", required=True); l.add_argument("--fade", type=float, default=0)
    c = sub.add_parser("conferir"); c.add_argument("slug")
    s = sub.add_parser("solo"); s.add_argument("audio"); s.add_argument("--de", type=float, default=0); s.add_argument("--ate", type=float); s.add_argument("--canal", default="M", choices=list("LRMS"))
    o = p.parse_args(); globals()[o.cmd](o)


if __name__ == "__main__":
    main()
