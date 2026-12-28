"""Solo com tablatura -> public/songs/<slug>. Ex.: .venv/bin/python pipeline/solo.py --audio musica.m4a --solo solos/x.json --slug x-solo

O JSON traz o trecho (start, end), as velocidades (rates) e as notas com tempos da gravação.
O áudio sai com o trecho repetido uma vez por velocidade, sem mudar a afinação. Render: npm run render -- <slug>"""
import argparse, json, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FADE = 0.8


def check(d):
    """Falha cedo e com o motivo, em vez de um vídeo errado."""
    prev = None
    for i, n in enumerate(d["notes"]):
        w = f"nota {i + 1} (t={n['t']})"
        if not len(n["s"]) == len(n["f"]) == len(n["fg"]) or not n["s"]:
            raise SystemExit(f"{w}: s, f e fg precisam ter o mesmo tamanho")
        if not all(0 <= s <= 5 for s in n["s"]) or not all(0 <= f <= 5 for f in n["f"] + n.get("from", [])):
            raise SystemExit(f"{w}: cordas de 0 a 5 e casas de 0 a 5 (o braço do vídeo vai até a 5ª)")
        if n["kind"] not in ("pick", "slide", "hammer", "pull", "bend", "release"):
            raise SystemExit(f"{w}: kind desconhecido: {n['kind']}")
        if n["kind"] == "slide" and len(n.get("from", [])) != len(n["f"]):
            raise SystemExit(f"{w}: slide precisa de from")
        if n["kind"] in ("bend", "release") and len(n.get("bend", [])) != 2:
            raise SystemExit(f"{w}: {n['kind']} precisa de bend: [semitons no início, no fim]")
        if not d["start"] <= n["t"] < d["end"] or (prev is not None and n["t"] <= prev):
            raise SystemExit(f"{w}: tempos precisam crescer e ficar entre start e end")
        prev = n["t"]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--audio", required=True); a.add_argument("--solo", required=True); a.add_argument("--slug", required=True)
    a.add_argument("--rates", help='velocidades, ex.: "1" ou "1,0.5" (padrão: as do JSON)')
    o = a.parse_args()
    d = json.loads(Path(o.solo).read_text(encoding="utf-8"))
    if o.rates:
        d["rates"] = [float(x) for x in o.rates.split(",")]
    check(d)
    size, out = d["end"] - d["start"], ROOT / "public/songs" / o.slug
    out.mkdir(parents=True, exist_ok=True)
    parts, sections, t = [], [], 0.0
    for i, r in enumerate(d["rates"]):
        tempo = "" if r == 1 else f",atempo={r}"
        parts.append(f"[0:a]atrim={d['start']}:{d['end']},asetpts=PTS-STARTPTS{tempo},apad,atrim=0:{size / r},afade=t=in:d=0.05,afade=t=out:st={size / r - FADE}:d={FADE}[a{i}]")
        sections.append({"t": round(t, 3), "rate": r, "label": "NORMAL" if r == 1 else f"{r:.0%}"})
        t += size / r
    graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o.audio, "-filter_complex", graph, "-map", "[o]", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", str(out / "audio.m4a")], check=True)
    notes = [{**n, "t": round(n["t"] - d["start"], 3)} for n in d["notes"]]
    song = {"title": d["title"], "artist": d["artist"], "audio": "audio.m4a", "duration": round(t, 3), "capo": 0, "strum": [], "chords": [], "shapes": {}, "blocks": [], "plucks": [], "solo": {"notes": notes, "sections": sections}}
    (out / "song.json").write_text(json.dumps(song, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    src = Path(o.audio).with_name("fonte.json")
    if src.exists():
        shutil.copy(src, out / "source.json")
    print(f"{o.slug}: {len(notes)} notas, {t:.1f}s")


if __name__ == "__main__":
    main()
