"""Acordes: nomes, notas e desenhos no violão (cordas do Mi grave ao mi agudo)."""
import re

NOTES = "C C# D D# E F F# G G# A A# B".split()
FLATS = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#", "Cb": "B", "Fb": "E", "E#": "F", "B#": "C"}
OPEN = [40, 45, 50, 55, 59, 64]  # MIDI das cordas soltas

QUAL = {
    "": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "7M": (0, 4, 7, 11),
    "4": (0, 5, 7), "2": (0, 2, 7), "9": (0, 2, 4, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9),
    "7/4": (0, 5, 7, 10), "°": (0, 3, 6), "m7/5-": (0, 3, 6, 10), "5": (0, 7), "aug": (0, 4, 8),
}
ALIAS = {
    "M": "", "maj": "", "min": "m", "-": "m", "maj7": "7M", "M7": "7M", "7+": "7M", "min7": "m7", "-7": "m7",
    "sus4": "4", "sus": "4", "sus2": "2", "add9": "9", "(9)": "9", "add2": "9", "7sus4": "7/4", "4/7": "7/4", "7(4)": "7/4",
    "dim": "°", "dim7": "°", "º": "°", "°7": "°", "m7b5": "m7/5-", "m7(b5)": "m7/5-", "ø": "m7/5-", "+": "aug", "5+": "aug",
    "m9": "m7", "m7(9)": "m7", "7M(9)": "7M", "7(9)": "7", "7/9": "7", "m(9)": "m",
}
RX = re.compile(r"^([A-G][#b]?)([^/\s]*(?:/(?:\d[^/\s]*))*)(?:/([A-G][#b]?))?$")

# desenhos abertos: casas | dedos
S = {
    "C": "x32010 032010", "Cm": "x35543 013421", "C7": "x32310 032410", "C7M": "x32000 032000", "C9": "x32030 021030",
    "D": "xx0232 000132", "Dm": "xx0231 000231", "D7": "xx0212 000213", "Dm7": "xx0211 000211", "D7M": "xx0222 000123", "D4": "xx0233 000134", "D2": "xx0230 000130", "D9": "xx0230 000130",
    "E": "022100 023100", "Em": "022000 023000", "E7": "020100 020100", "Em7": "022030 023040", "E4": "022200 023400",
    "F": "133211 134211", "Fm": "133111 134111", "F7M": "xx3210 003210",
    "G": "320033 210034", "G7": "320001 320001", "G7M": "320002 320001", "G4": "330013 230014",
    "A": "x02220 001230", "Am": "x02210 002310", "A7": "x02020 002030", "Am7": "x02010 002010", "A7M": "x02120 002130", "A4": "x02230 001240", "A2": "x02200 001200", "A9": "x02200 001200",
    "B7": "x21202 021304", "Bm": "x24432 013421", "B": "x24442 012341",
    "D/F#": "200232 100243", "G/B": "x20033 010034", "C/G": "332010 342010", "C/E": "032010 032010", "A/C#": "x42220 041230", "A/E": "002220 001230",
    "Am/G": "302210 402310", "Em/D": "xx0000 000000", "E/G#": "422100 423100", "D/A": "x00232 000132", "F/C": "x33211 034211", "F/A": "x03211 003211",
}
# formas móveis relativas à pestana, na 6ª (raiz E) e na 5ª corda (raiz A)
E_FORM = {"": "022100 134211", "m": "022000 134111", "7": "020100 131211", "m7": "020000 131111", "7M": "0x110x 103420", "4": "022200 123411", "7/4": "020200 131411"}
A_FORM = {"": "x02220 012341", "m": "x02210 013421", "7": "x02020 013141", "m7": "x02010 013121", "7M": "x02120 013241", "4": "x02230 012341", "2": "x02200 013411", "9": "x02200 013411",
          "m7/5-": "x0101x 010203"}


def _shape(s):
    a, b = s.split()
    return [-1 if c == "x" else int(c) for c in a], [int(c) for c in b]


def parse(name):
    """-> (raiz 0-11, qualidade canônica, baixo 0-11) ou None"""
    m = RX.match(name.strip())
    if not m:
        return None
    root, q, bass = m.groups()
    pc = lambda n: NOTES.index(FLATS.get(n, n))
    q = ALIAS.get(q, q)
    if q not in QUAL:
        if not re.match(r"^(m|M|maj|min|dim|aug|sus|add|°|º|ø|[0-9(+\-b#)/])*$", q):
            return None
        q = "m7" if q.startswith("m") and "7" in q else "m" if q.startswith("m") and not q.startswith("maj") else "7" if "7" in q else ""
    return pc(root), q, pc(bass) if bass else pc(root)


def tones(name, capo=0):
    r, q, b = parse(name)
    return sorted({(r + i + capo) % 12 for i in QUAL[q]}), (b + capo) % 12


def shape(name):
    """Desenho do acorde; None se não houver."""
    r, q, b = parse(name)
    base = NOTES[r] + q
    for key in (f"{base}/{NOTES[b]}" if b != r else base, base):
        if key in S:
            f, d = _shape(S[key])
            return {"frets": f, "fingers": d}
    opts = []
    for form, root in ((E_FORM, 4), (A_FORM, 9)):
        if q in form:
            n = (r - root) % 12 or 12
            f, d = _shape(form[q])
            opts.append((n, {"frets": [x if x < 0 else x + n for x in f], "fingers": d}))
    if opts:
        return min(opts, key=lambda o: o[0])[1]
    simple = {"°": "m", "m6": "m", "aug": "", "6": "", "5": "", "2": "", "9": ""}.get(q)
    if simple is None:
        simple = "m" if q.startswith("m") else ""
    print(f"  aviso: sem desenho para {name}; usando {NOTES[r] + simple}. Ajuste em shapes no song.json")
    return shape(NOTES[r] + simple)


def is_open(name):
    r, q, _ = parse(name)
    s = S.get(NOTES[r] + q)
    return bool(s) and "0" in s.split()[0]
