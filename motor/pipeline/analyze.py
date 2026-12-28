"""Música -> public/songs/<slug>/song.json (acordes, capo, letra, cordas tocadas)."""
import argparse, difflib, hashlib, json, re, shutil, subprocess, unicodedata
from pathlib import Path

import librosa
import numpy as np

from chords import NOTES, OPEN, is_open, parse, shape, tones

ROOT = Path(__file__).resolve().parent.parent
SR, HOP = 22050, 1024
FIT = {}  # confiança da análise, gravada em song.json > quality
LEAD = 11 / 30  # o bloco de letra entra 11 quadros antes do 1º acorde (medido no original)


# frases que o Whisper inventa quando não há voz
GHOST = re.compile(r"inscreva|legendas? (por|pela)|amara\.org|obrigad[oa] por assistir", re.I)


def pcm(path, sr):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


# ---------- cifra ----------
def read_cifra(path):
    """Aceita ChordPro ("[Em]Pai...") e o formato de site (linha de acordes em cima da letra)."""
    out, pend = [], None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.expandtabs(4).rstrip()
        if re.match(r"^\s*\{.*\}\s*$", line) or re.match(r"^\s*[EADGBe]\s*\|", line):
            continue
        # rótulo de seção ("[Refrão]") pode vir seguido de acordes ("[Intro] Em C")
        m = re.match(r"^\s*\[([^\]]+)\]", line)
        if m and not parse(m[1]):
            line = " " * m.end() + line[m.end():]
        if not line.strip():
            if pend:
                out.append(("", pend)); pend = None
            continue
        if re.search(r"\[[A-G][^\]]*\]", line):
            text, ch = "", []
            for part in re.split(r"(\[[^\]]+\])", line):
                if part.startswith("[") and parse(part[1:-1]):
                    ch.append((len(text), part[1:-1]))
                else:
                    text += part
            out.append(_strip(text, ch)); continue
        toks = [(m.start(), m.group().strip("()|")) for m in re.finditer(r"\S+", line)]
        toks = [t for t in toks if t[1]]
        if toks and all(parse(t[1]) for t in toks):
            if pend:
                out.append(("", pend))
            pend = toks
            continue
        out.append(_strip(line, pend or [])); pend = None
    if pend:
        out.append(("", pend))
    return out


def _strip(text, ch):
    lead = len(text) - len(text.lstrip())
    t = text.strip()
    return t, [(min(max(0, a - lead), max(0, len(t) - 1)), n) for a, n in ch]


# ---------- letra ----------
def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def transcribe(audio, model, lang):
    key = hashlib.sha1(Path(audio).read_bytes() + f"{model}{lang}2".encode()).hexdigest()[:16]
    cache = ROOT / "out/.cache" / f"{key}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    from faster_whisper import WhisperModel, download_model
    try:
        download_model(model, local_files_only=True)
    except Exception:  # ainda não está neste computador
        print(f"baixando o modelo de voz \"{model}\" (small: cerca de 490 MB, só na primeira vez)…", flush=True)
        try:
            download_model(model)
        except Exception as e:
            raise SystemExit(f"não consegui baixar o modelo de voz: {str(e).splitlines()[0][:200]}\nRode de novo para tentar outra vez.") from None
    # passa o áudio já decodificado: evita incompatibilidade do PyAV
    m = WhisperModel(model, compute_type="int8", cpu_threads=4)
    # com banda tocando, no_speech_prob passa de 0,6 mesmo em letra bem reconhecida: só descarta se o texto também for incerto
    segs, _ = m.transcribe(pcm(audio, 16000), language=None if lang == "auto" else lang, word_timestamps=True, beam_size=5, vad_filter=False)
    heard = [{"w": w.word.strip(), "t": float(w.start), "e": float(w.end), "seg": i} for i, s in enumerate(segs) for w in s.words or [] if (s.no_speech_prob < 0.6 or s.avg_logprob > -0.8) and not GHOST.search(s.text)]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(heard))
    return heard


def word_times(lines, heard, dur):
    """Tempo de cada palavra da cifra, casando com o que o Whisper ouviu; o resto é interpolado."""
    words = [(li, m.start(), norm(m.group())) for li, (t, _) in enumerate(lines) for m in re.finditer(r"\S+", t)]
    words = [w for w in words if w[2]]
    if not words or not heard:
        return words, np.array([]), 0.0
    t = np.full(len(words), np.nan)
    sm = difflib.SequenceMatcher(None, [w[2] for w in words], [norm(h["w"]) for h in heard], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            t[a + k] = heard[b + k]["t"]
    ok = np.where(~np.isnan(t))[0]
    if len(ok) < 2:
        return words, np.array([]), 0.0
    i = np.arange(len(t))
    step = max(0.2, (t[ok[-1]] - t[ok[0]]) / max(1, ok[-1] - ok[0]))
    r = np.interp(i, ok, t[ok])
    r[: ok[0]] = t[ok[0]] - step * (ok[0] - i[: ok[0]])
    r[ok[-1] + 1:] = t[ok[-1]] + step * (i[ok[-1] + 1:] - ok[-1])
    return words, np.clip(r, 0, dur), len(ok) / len(words)


# ---------- acordes ----------
def features(y):
    h = librosa.effects.harmonic(y, margin=2)
    c = librosa.feature.chroma_cqt(y=h, sr=SR, hop_length=HOP, bins_per_octave=36)
    b = librosa.feature.chroma_cqt(y=h, sr=SR, hop_length=HOP, bins_per_octave=36, fmin=librosa.note_to_hz("E2"), n_octaves=2)
    T = min(c.shape[1], b.shape[1])  # podem diferir em 1 quadro
    c, b = c[:, :T], b[:, :T]
    k = 9
    sm = lambda m: np.apply_along_axis(lambda r: np.convolve(r, np.ones(k) / k, "same"), 1, m)
    z = lambda m: (m - m.mean(0)) / (m.std(0) + 1e-6)
    return z(sm(c)), z(sm(b))


def emission(chroma, bass, tn, b):
    v = np.zeros(12); v[tn] = 1; v[b] += 0.15
    w = np.zeros(12); w[b] = 1; w[tn] += 0.4
    f = lambda t, m: ((t - t.mean()) / t.std()) @ m / 12
    return f(v, chroma) + 0.35 * f(w, bass)


def viterbi_free(E, penalty):
    n, T = E.shape
    d, back = E[:, 0].copy(), np.zeros((n, T), int)
    for t in range(1, T):
        j = int(d.argmax()); jump = d[j] - penalty
        stay = d >= jump
        back[:, t] = np.where(stay, np.arange(n), j)
        d = np.where(stay, d, jump) + E[:, t]
    p = [int(d.argmax())]
    for t in range(T - 1, 0, -1):
        p.append(int(back[p[-1], t]))
    return p[::-1]


def viterbi_seq(E, mind, bar=None):
    """Alinha uma sequência conhecida de acordes: só avança, cada um dura ao menos `mind` quadros.
    Com `bar`, prefere durações iguais ao compasso (ou metade/múltiplos, com leve custo)."""
    n, T = E.shape
    mind = max(1, min(mind, T // (n + 1)))
    C = np.concatenate([np.zeros((n, 1)), np.cumsum(E, 1)], 1)
    D = np.full((n + 1, T + 1), -np.inf); D[0, 0] = 0
    B = np.zeros((n + 1, T + 1), int)
    if bar:
        q = np.arange(T + 1) / bar
        cost = np.min([np.abs(q - k) / max(1, k) + (0.12 if k != 1 else 0) for k in (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4)], 0) * bar * 0.9
        for i in range(n):
            last = i == n - 1  # o trecho pode terminar no meio do compasso
            for t in range(mind, T + 1):
                s = np.arange(0 if last else max(0, t - int(8 * bar)), t - mind + 1)
                v = D[i, s] - C[i, s] - (0 if last else cost[t - s])
                k = int(v.argmax())
                D[i + 1, t] = v[k] + C[i, t]; B[i + 1, t] = k
        return _cuts(B, n, T), float(D[n, T]) / T
    for i in range(n):
        best, arg = -np.inf, 0
        for t in range(mind, T + 1):
            s = t - mind
            v = D[i, s] - C[i, s]
            if v > best:
                best, arg = v, s
            D[i + 1, t] = best + C[i, t]; B[i + 1, t] = arg
    return _cuts(B, n, T), float(D[n, T]) / T


def _cuts(B, n, T):
    cuts, t = [], T
    for i in range(n, 0, -1):
        t = B[i, t]; cuts.append(t)
    return [int(c) for c in cuts[::-1]]


def regular(E, cuts):
    """2ª passada: usa a duração típica dos acordes para corrigir trocas ambíguas."""
    n, T = E.shape
    if n < 4 or n * T > 60000:  # trecho longo demais para a 2ª passada
        return cuts
    bar = float(np.median(np.diff(cuts)))
    new, s = viterbi_seq(E, max(1, int(bar * 0.2)), bar)
    return new if np.isfinite(s) else cuts


def snap(t, onsets, win=0.32):
    """Encosta a troca no ataque mais forte por perto (a batida do acorde novo)."""
    times, force = onsets
    k = np.where(np.abs(times - t) <= win)[0]
    if not len(k):
        return float(t)
    return float(times[k[np.argmax(force[k] - 0.8 * np.abs(times[k] - t))]])


def detect_free(ch, ba, onsets, dur, capo):
    names = [n + q for n in NOTES for q in ("", "m")]
    E = np.stack([emission(ch, ba, *tones(n)) for n in names])
    path = viterbi_free(E, penalty=7.25)
    FIT["chord_fit"] = round(float(E[path, np.arange(len(path))].mean()), 2)
    runs = [[0, path[0]]] + [[i, p] for i, (o, p) in enumerate(zip(path, path[1:]), 1) if p != o]
    if capo is None:
        # capo que deixa mais tempo em acordes abertos; empate -> casa mais baixa
        w = np.bincount(path, minlength=len(names)) / len(path)
        score = lambda c: sum(w[i] * is_open(shift(names[i], -c)) for i in range(len(names))) - 0.02 * c
        capo = max(range(0, 6), key=score)
    out = []
    cuts = regular(E[[p for _, p in runs]], [i for i, _ in runs])
    for i, (_, p) in zip(cuts, runs):
        t = 0.0 if i == 0 else snap(i * HOP / SR, onsets)
        out.append({"t": round(t, 3), "name": shift(names[p], -capo)})
    return out, capo


def shift(name, n):
    r, q, _ = parse(name)
    return NOTES[(r + n) % 12] + q


def detect_seq(ch, ba, names, prior, onsets, capo):
    """prior: tempo esperado de cada acorde pela letra cantada (nan = sem pista)."""
    T = ch.shape[1]; tt = np.arange(T) * HOP / SR
    best = None
    for c in ([capo] if capo is not None else range(0, 8)):
        cache = {n: emission(ch, ba, *tones(n, c)) for n in set(names)}
        E = np.stack([cache[n] for n in names])
        for i, p in enumerate(prior):
            if not np.isnan(p):
                E[i] -= 0.25 * np.clip((p - 1.2 - tt) / 2, 0, 2)
            if i + 1 < len(prior) and not np.isnan(prior[i + 1]):
                E[i] -= 0.25 * np.clip((tt - prior[i + 1] - 1.2) / 2, 0, 2)
        cuts, s = viterbi_seq(E, int(0.35 * SR / HOP))
        if best is None or s > best[0] + 0.005:
            best = (s, c, cuts, E)
    s, c, cuts, E = best
    FIT["chord_fit"] = round(float(s), 2)
    cuts = regular(E, cuts)
    print(f"  alinhamento com a cifra: nota {s:.2f} (acima de ~0.6 é confiável)")
    return [{"t": 0.0 if k == 0 else round(snap(k * HOP / SR, onsets), 3), "name": n} for k, n in zip(cuts, names)], c


# ---------- cordas ----------
def plucks(y, chords, shapes, capo):
    """Em cada ataque, quais cordas do desenho atual ganharam energia."""
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=256)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=256, units="frames", delta=0.05, wait=6)
    Q = np.abs(librosa.cqt(y, sr=SR, hop_length=256, fmin=librosa.midi_to_hz(36), n_bins=60, bins_per_octave=12))
    Q = np.log1p(30 * Q / Q.max())
    top = np.percentile(env[on], 90) if len(on) else 1
    out = []
    for f in on:
        t = f * 256 / SR
        c = [k for k in chords if k["t"] <= t + 0.05][-1:] or chords[:1]
        fr = shapes[c[0]["name"]]["frets"]
        gain = []
        for s in range(6):
            if fr[s] < 0:
                gain.append(-1); continue
            b = OPEN[s] + fr[s] + capo - 36
            gain.append(Q[b, f + 1:f + 9].mean() - Q[b, max(0, f - 7):max(1, f - 1)].mean() if b < 60 else 0)
        g = np.array(gain); m = g.max()
        ss = [int(s) for s in np.where((g > 0.45 * m) & (g > 0.03))[0]] or [int(g.argmax())]
        out.append({"t": round(float(t), 3), "s": ss, "v": round(float(np.clip(0.55 + 0.45 * env[f] / top, 0.55, 1)), 2)})
    return out


# ---------- blocos ----------
def lines_from_whisper(heard, chords, maxlen=26):
    lines, cur = [], []
    for w in heard:
        n = len(" ".join(x["w"] for x in cur + [w]))
        if cur and (w["seg"] != cur[-1]["seg"] or n > maxlen or w["t"] - cur[-1]["e"] > 1.5):
            lines.append(cur); cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    out = [{"text": " ".join(w["w"] for w in l), "chords": [], "t": l[0]["t"], "ws": l} for l in lines]
    for i, c in enumerate(chords):
        # acorde vai para a palavra cantada mais próxima da troca, sem empilhar
        cand = [(abs(w["t"] - c["t"]), li, wi) for li, l in enumerate(out) for wi, w in enumerate(l["ws"])]
        if not cand:
            break
        d, li, wi = min(cand)
        if d > 3:
            continue
        at = len(" ".join(w["w"] for w in out[li]["ws"][:wi])) + (wi > 0)
        if all(k["at"] != at for k in out[li]["chords"]):
            out[li]["chords"].append({"at": at, "name": c["name"], "i": i})
    return [{k: l[k] for k in ("text", "chords", "t")} for l in out]


def to_blocks(lines, chords, per=2):
    blocks = []
    for i in range(0, len(lines), per):
        g = lines[i:i + per]
        ts = [l["t"] for l in g[:1]] + [chords[c["i"]]["t"] for c in g[0]["chords"][:1]]
        t = max(0.0, min(ts) - LEAD)
        if blocks:
            t = max(t, blocks[-1]["t"] + 0.5)
        blocks.append({"t": round(t, 3), "lines": [{"text": l["text"], "chords": l["chords"]} for l in g]})
    if blocks:
        blocks[0]["t"] = 0.0
    return blocks


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--audio", required=True); a.add_argument("--slug", required=True)
    a.add_argument("--title", required=True); a.add_argument("--artist", required=True)
    a.add_argument("--cifra"); a.add_argument("--capo", type=int)
    a.add_argument("--start", type=float, default=0); a.add_argument("--end", type=float)
    a.add_argument("--strum", default="D U U D U D D U"); a.add_argument("--whisper", default="small")
    a.add_argument("--lang", default="pt"); a.add_argument("--force", action="store_true"); a.add_argument("--instrumental", action="store_true")
    o = a.parse_args()
    out = ROOT / "public/songs" / o.slug
    js = out / "song.json"
    if js.exists() and not o.force:
        raise SystemExit(f"{js} já existe (pode ter ajustes seus). Use --force para refazer; a versão atual vira song.bak.json.")
    out.mkdir(parents=True, exist_ok=True)

    print("1/5 áudio")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(o.start)] + (["-to", str(o.end)] if o.end else [])
    subprocess.run(cmd + ["-i", o.audio, "-vn", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", str(out / "audio.m4a")], check=True)
    y = pcm(out / "audio.m4a", SR); dur = len(y) / SR

    print("2/5 letra (Whisper)")
    heard = [] if o.instrumental else transcribe(out / "audio.m4a", o.whisper, o.lang)

    print("3/5 acordes")
    ch, ba = features(y)
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=256)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=256)
    onsets = (on * 256 / SR, np.clip(env[on] / np.percentile(env[on], 90), 0, 1.2) if len(on) else on)
    if o.cifra:
        lines = read_cifra(o.cifra)
        words, wt, rate = word_times(lines, heard, dur)
        FIT["lyrics"] = round(rate, 2)
        print(f"  {rate:.0%} das palavras da cifra reconhecidas no áudio")
        flat = [(li, at, n) for li, (_, cs) in enumerate(lines) for at, n in cs]
        if not flat:
            raise SystemExit("Nenhum acorde encontrado na cifra.")
        def wtime(li, at):
            k = [t for (l, s, _), t in zip(words, wt) if l == li and s <= at]
            return k[-1] if k else np.nan
        prior = [wtime(li, at) if len(wt) else np.nan for li, at, _ in flat]
        chords, capo = detect_seq(ch, ba, [n for *_, n in flat], prior, onsets, o.capo)
        L = []
        for li, (text, _) in enumerate(lines):
            cs = [{"at": at, "name": n, "i": i} for i, (l, at, n) in enumerate(flat) if l == li]
            first = [x for (l, *_), x in zip(words, wt) if l == li]
            t0 = chords[cs[0]["i"]]["t"] if cs else None
            # acorde na 1ª sílaba manda; senão, vale a 1ª palavra ouvida
            t = t0 if cs and (cs[0]["at"] == 0 or not first) else first[0] if first else (L[-1]["t"] + 2 if L else 0)
            L.append({"text": text, "chords": cs, "t": float(t)})
    else:
        chords, capo = detect_free(ch, ba, onsets, dur, o.capo)
        L = lines_from_whisper(heard, chords)
        if not any(l["chords"] for l in L):  # instrumental: 4 acordes por linha
            L = [{"text": "", "t": chords[i]["t"], "chords": [{"at": 0, "name": c["name"], "i": i + k} for k, c in enumerate(chords[i:i + 4])]} for i in range(0, len(chords), 4)]

    print("4/5 cordas tocadas")
    shapes = {n: shape(n) for n in dict.fromkeys(c["name"] for c in chords)}
    pl = plucks(y, chords, shapes, capo)

    print("5/5 song.json")
    song = {"title": o.title, "artist": o.artist, "audio": "audio.m4a", "duration": round(dur, 3), "capo": capo,
            "strum": o.strum.upper().split(), "chords": chords, "shapes": shapes, "blocks": to_blocks(L, chords), "plucks": pl, "quality": FIT}
    if js.exists():
        shutil.copy(js, out / "song.bak.json")
    txt = json.dumps(song, ensure_ascii=False, indent=2)
    txt = re.sub(r"\[\s+((?:-?\d+(?:\.\d+)?,?\s+)+)\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]).strip() + "]", txt)
    txt = re.sub(r"\{\s+(\"(?:t|at)\"[^{}]*?)\s+\}", lambda m: "{ " + re.sub(r"\s*\n\s*", " ", m[1]) + " }", txt)
    js.write_text(txt + "\n", encoding="utf-8")
    print(f"\ncapo {capo} | " + "  ".join(f"{c['name']}@{c['t']:.2f}" for c in chords))
    for b in song["blocks"]:
        print(f"  {b['t']:6.2f}s  " + " / ".join(l["text"] or "(só acordes)" for l in b["lines"]))


if __name__ == "__main__":
    main()
