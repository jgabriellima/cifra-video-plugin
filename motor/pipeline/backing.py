"""Sintetiza um violão tocando os acordes dados (usado pela fonte "violao").

chart: "Em C G D/F# | Em C G D/F# Em"   strum: "D . D U . U D U"
Um acorde por compasso 4/4; "|" separa as linhas na tela; na levada cada item é uma colcheia e "." é pausa.
O último acorde fica soando."""
import subprocess, wave

import numpy as np
from scipy.signal import butter, lfilter, resample_poly, sosfilt

from chords import OPEN, shape

SR, OS = 44100, 2


def string(midi, dur, vel, rng):
    """Corda dedilhada (Karplus-Strong)."""
    sr = SR * OS
    n = int(round(sr / (440 * 2 ** ((midi - 69) / 12)) - 0.5))
    x = np.zeros(int(dur * sr))
    burst = lfilter([0.35 + 0.3 * vel], [1, -(0.65 - 0.3 * vel)], rng.uniform(-1, 1, n))
    x[:n] = burst - np.roll(burst, n // 6)  # posição da palheta
    g = 0.5 * 10 ** (-3 * n / sr / (4.2 - (midi - 40) * 0.07))  # T60 menor nas agudas
    for j in range(n, len(x), n):  # um período por vez: y[i] = g * (y[i-n] + y[i-n-1])
        e = min(j + n, len(x)); m = e - j
        prev = x[j - n - 1:j - n - 1 + m] if j > n else np.r_[0.0, x[:m - 1]]
        x[j:e] = g * (x[j - n:j - n + m] + prev)
    return resample_poly(x, 1, OS) * vel


def build(out, title, artist, bpm, chart, strum, capo=0):
    """Grava out/audio.m4a e devolve o song.json com os tempos exatos."""
    rows = [r.split() for r in chart.split("|")]
    names = [n for r in rows for n in r]
    pat = strum.upper().split()
    bar = 240 / bpm; step = bar / len(pat)
    shapes = {n: shape(n) for n in dict.fromkeys(names)}
    dur = bar * len(names) + 0.4
    rng = np.random.default_rng(7)
    # uma faixa por corda: a nota nova corta a anterior
    tracks = np.zeros((6, int(dur * SR) + 1)); plucks = []
    for i, n in enumerate(names):
        fr = shapes[n]["frets"]; last = i == len(names) - 1
        for k, d in enumerate(pat[:1] if last else pat):
            if d == ".":
                continue
            t = i * bar + k * step
            ss = [s for s in range(6) if fr[s] >= 0]
            if d == "U":
                ss = ss[::-1][:4]
            vel = 1.0 if k == 0 else 0.8 if d == "D" else 0.62
            for j, s in enumerate(ss):
                p = int((t + j * (0.011 if d == "D" else 0.008) + rng.uniform(0, 0.003)) * SR)
                note = string(OPEN[s] + fr[s] + capo, min(dur - p / SR, 2 * bar), vel * rng.uniform(0.9, 1), rng)
                f = min(p, 220)
                if f:
                    tracks[s, p - f:p] *= np.linspace(1, 0, f)
                tracks[s, p:] = 0
                m = min(len(note), tracks.shape[1] - p); tracks[s, p:p + m] = note[:m]
            plucks.append({"t": round(t, 3), "s": sorted(ss), "v": round(vel, 2)})
    def body(y):  # ressonâncias do corpo
        z = y + 0.0
        for f, w, g in ((105, 40, 0.9), (210, 70, 0.6), (420, 120, 0.3)):
            z += g * sosfilt(butter(2, [f - w / 2, f + w / 2], "band", fs=SR, output="sos"), y)
        return sosfilt(butter(2, [70, 9000], "band", fs=SR, output="sos"), z)
    pan = np.linspace(0.38, 0.62, 6)
    st = np.stack([body((tracks * np.sqrt(w)[:, None]).sum(0)) for w in (1 - pan, pan)], 1)
    for ms, g in ((23, .16), (41, .12), (67, .09), (97, .06)):  # sala
        d = int(ms * SR / 1000); st[d:] += g * st[:-d, ::-1]
    st = np.tanh(st / np.percentile(np.abs(st), 99.7) * 0.8)
    f = int(0.4 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
    out.mkdir(parents=True, exist_ok=True); tmp = out / "tmp.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", "")); w.writeframes((st * 0.89 * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", str(SR), "-c:a", "aac", "-b:a", "192k", str(out / "audio.m4a")], check=True)
    tmp.unlink()
    chords = [{"t": round(i * bar, 3), "name": n} for i, n in enumerate(names)]
    lines, i = [], 0
    for r in rows:
        lines.append({"text": "", "chords": [{"at": 0, "name": n, "i": i + k} for k, n in enumerate(r)]}); i += len(r)
    blocks = [{"t": 0 if b == 0 else round(chords[lines[b]["chords"][0]["i"]]["t"] - 11 / 30, 3), "lines": lines[b:b + 2]} for b in range(0, len(lines), 2)]
    return {"title": title, "artist": artist, "audio": "audio.m4a", "duration": round(dur, 3), "capo": capo,
            "strum": [d for d in pat if d != "."], "chords": chords, "shapes": shapes, "blocks": blocks, "plucks": plucks}
