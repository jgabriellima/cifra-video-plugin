"""Localiza o refrão: o trecho cuja letra volta em outro ponto da música. Sem letra, usa harmonia repetida + volume."""
from collections import defaultdict

import numpy as np

import analyze as A

MIN, MAX = 8.0, 40.0


def chord_changes(ch, ba):
    names = [n + q for n in A.NOTES for q in ("", "m")]
    E = np.stack([A.emission(ch, ba, *A.tones(n)) for n in names])
    p = A.viterbi_free(E, 7.25)
    return np.array([0] + [i for i in range(1, len(p)) if p[i] != p[i - 1]]) * A.HOP / A.SR


def loudness(y):
    r = np.array([np.sqrt((y[i:i + A.SR] ** 2).mean()) for i in range(0, max(1, len(y) - A.SR), A.SR // 2)])
    return lambda a, b: float((np.median(r) <= r[int(a * 2):max(int(a * 2) + 1, int(b * 2))]).mean())


def lyric_runs(words, k=3, far=8.0):
    """Trechos contínuos de palavras cujas sequências de k palavras reaparecem a mais de `far` segundos."""
    w = [(A.norm(x["w"]), x) for x in words]
    w = [x for x in w if x[0]]
    pos = defaultdict(list)
    for i in range(len(w) - k + 1):
        pos[tuple(x[0] for x in w[i:i + k])].append(i)
    times = np.zeros(len(w), int)
    for ii in pos.values():
        for i in ii:
            n = sum(abs(w[j][1]["t"] - w[i][1]["t"]) > far for j in ii)
            if n:
                times[i:i + k] = np.maximum(times[i:i + k], n)
    runs, cur = [], []
    for i, (_, x) in enumerate(w):
        # tolera até 3 palavras diferentes (erro de transcrição) no meio
        if times[i]:
            if cur and (i - cur[-1] > 4 or x["t"] - w[cur[-1]][1]["e"] > 5):
                runs.append(cur); cur = []
            cur.append(i)
    if cur:
        runs.append(cur)
    return [{"a": w[r[0]][1]["t"], "b": w[r[-1]][1]["e"], "n": len(r), "density": len(r) / (r[-1] - r[0] + 1), "times": float(np.mean(times[r])) + 1} for r in runs]


def find(y, words):
    """-> (início, fim, confiança 0-1, explicação)"""
    dur = len(y) / A.SR
    if dur <= 45:
        return 0.0, dur, 1.0, "áudio curto: usado inteiro"
    ch, ba = A.features(y)
    cuts, loud = chord_changes(ch, ba), loudness(y)
    runs = [r for r in lyric_runs(words) if r["n"] >= 6 and r["b"] - r["a"] >= 3]
    if runs:
        for r in runs:
            r["score"] = min(r["n"], 40) * r["density"] * r["times"] * (0.6 + 0.8 * loud(r["a"], r["b"]))
        best = max(r["score"] for r in runs)
        r = next(r for r in runs if r["score"] >= 0.8 * best)  # a primeira aparição entre as equivalentes
        a, b = r["a"], r["b"]
        conf = round(min(1.0, 0.45 + 0.2 * r["density"] + 0.015 * min(r["n"], 12) + 0.17 * loud(a, b)), 2)
        why = f"{r['n']} palavras que se repetem {r['times']:.0f}x na música"
    else:
        a, b = _by_harmony(ch, loud, dur)
        conf, why = 0.4, "sem letra repetida: escolhido por harmonia e volume"
    before = cuts[(cuts <= a + 0.35) & (cuts >= a - 2.5)]
    a = float(before[-1]) if len(before) else max(0.0, a - 0.3)
    b = min(b, a + MAX)
    after = cuts[(cuts >= b + 0.2) & (cuts <= b + 5)]
    b = float(after[0]) if len(after) else min(dur, b + 0.8)
    if b - a < MIN:
        later = cuts[cuts >= a + MIN]
        b = float(later[0]) if len(later) and later[0] - a < 20 else min(dur, a + 15)
    return round(a, 3), round(min(b, dur), 3), conf, why


def _by_harmony(ch, loud, dur, win=24.0):
    f = max(1, int(A.SR / A.HOP / 2))
    c = np.stack([ch[:, i:i + f].mean(1) for i in range(0, ch.shape[1] - f, f)])
    c /= np.linalg.norm(c, axis=1, keepdims=True) + 1e-9
    n = int(win * 2); T = len(c); best = (-9, 0)
    for s in range(0, T - n, 2):
        sims = [float((c[s:s + n] * c[o:o + n]).sum(1).mean()) for o in range(0, T - n, 2) if abs(o - s) >= n]
        v = (max(sims) if sims else 0) + loud(s / 2, s / 2 + win)
        if v > best[0]:
            best = (v, s / 2)
    return best[1], min(dur, best[1] + win)
