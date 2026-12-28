"""Nome da música -> vídeo. Ex.: npm run song -- "Zombie" --artist "The Cranberries" --section refrao

Nenhuma etapa depende de qual fonte entregou o áudio."""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import providers as P
from providers.base import Query, norm

ROOT = Path(__file__).resolve().parent.parent
MIN_CONF, MIN_FIT = 0.7, 0.8  # medido: análises certas tiram 0,93+; uma errada tirou 0,72


def section_of(s, audio, lang, model):
    """refrao | inteira | 1:05-1:32 -> (início, fim, confiança, motivo)"""
    import analyze as A
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)-(?:(\d+):)?(\d+(?:\.\d+)?)", s)
    if m:
        a, b = int(m[1] or 0) * 60 + float(m[2]), int(m[3] or 0) * 60 + float(m[4])
        if b <= a:
            raise SystemExit("--section: o fim precisa vir depois do início")
        return a, b, 1.0, "trecho definido por você"
    y = A.pcm(audio, A.SR)
    if s == "inteira":
        return 0.0, len(y) / A.SR, 1.0, "música inteira"
    if s != "refrao":
        raise SystemExit("--section aceita refrao, inteira ou 1:05-1:32")
    import chorus
    return chorus.find(y, A.transcribe(audio, model, lang) if len(y) / A.SR > 45 else [])


def local(o):
    """Arquivo já em mãos; a origem vem do fonte.json que `medir baixar` deixa ao lado."""
    f = Path(o.audio)
    if not f.is_file():
        raise SystemExit(f"não achei {f}")
    j = f.with_name("fonte.json"); d = json.loads(j.read_text(encoding="utf-8")) if j.exists() else {}
    if d.get("arquivo") != f.name:
        d = {}
    rg = P.Rights(d.get("license", "não informada: confira a autorização antes de publicar"), True, d.get("license_url", ""), d.get("credit", ""), d.get("noncommercial", False))
    c = P.Candidate(d.get("provider", "arquivo"), d.get("id", f.name), d.get("title", o.title), d.get("artist", o.artist), rg, page=d.get("page", ""))
    return P.Resolution(c, P.Asset(f), [f"arquivo {f}"], [])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("title", nargs="?"); a.add_argument("--artist", default=""); a.add_argument("--section", default="refrao")
    a.add_argument("--source", "--provider", dest="source", help="fonte(s), em ordem: acervo ou acervo,openverse. Padrão: providers.json")
    a.add_argument("--audio", help="usa este arquivo em vez de buscar (ex.: o de `medir baixar`)")
    a.add_argument("--list-sources", action="store_true", help="mostra as fontes e se estão prontas"); a.add_argument("--cifra"); a.add_argument("--capo"); a.add_argument("--strum")
    a.add_argument("--lang", default="auto"); a.add_argument("--whisper", default="small"); a.add_argument("--slug")
    a.add_argument("--refresh", action="store_true", help="refaz tudo, ignorando o resultado salvo")
    a.add_argument("--yes", action="store_true", help="renderiza mesmo com confiança baixa"); a.add_argument("--no-render", action="store_true")
    o = a.parse_args()
    if o.list_sources:
        for p in P.load(ROOT, o.source):
            print(f"{p.name:<12}{p.unavailable() or 'pronta'}")
        return
    if not o.title:
        a.error("informe o nome da música")
    slug = re.sub(r"[^a-z0-9-]+", "-", o.slug.lower()).strip("-") if o.slug else norm(o.title).replace(" ", "-") + ("" if o.section == "refrao" else "-" + re.sub(r"\W+", "-", o.section))
    out = ROOT / "public/songs" / slug
    render = lambda: subprocess.run(["node", "pipeline/render.mjs", slug], cwd=ROOT, check=True)

    if (out / "song.json").exists() and not o.refresh:
        print(f"Já existe {slug} (resultado salvo). Use --refresh para refazer.")
        return None if o.no_render else render()

    with tempfile.TemporaryDirectory() as tmp:
        print("▸ fonte")
        r = local(o) if o.audio else P.resolve(Query(o.title, o.artist), P.load(ROOT, o.source), Path(tmp))
        print("\n".join("  " + l for l in r.log))
        if not r.asset:
            for s, c in r.near:
                print(f"  parecida ({s:.0%}): {c.title} / {c.artist} [{c.provider}, {c.rights.license}]")
            raise SystemExit(f'Nenhuma fonte tem "{o.title}". Coloque o arquivo em acervo/ como "Artista - Título.mp3".')
        c, asset = r.candidate, r.asset
        out.mkdir(parents=True, exist_ok=True)
        doubts, sec = [], None
        sha = hashlib.sha256(asset.audio.read_bytes()).hexdigest()
        if asset.song:  # a fonte já conhece os tempos
            shutil.copy(asset.audio, out / asset.song["audio"])
            (out / "song.json").write_text(json.dumps(asset.song, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        else:
            print("▸ trecho")
            s, e, conf, why = section_of(o.section, asset.audio, o.lang, o.whisper)
            sec = {"start": s, "end": e, "confidence": conf, "why": why}
            print(f"  {int(s // 60)}:{s % 60:04.1f} a {int(e // 60)}:{e % 60:04.1f}, confiança {conf:.0%} ({why})")
            if conf < MIN_CONF:
                doubts.append(f"o trecho pode não ser o refrão ({why})")
            print("▸ análise")
            cmd = [sys.executable, str(ROOT / "pipeline/analyze.py"), "--audio", str(asset.audio), "--slug", slug, "--title", o.title, "--artist", o.artist or re.split(r"[,(;]", c.artist)[0].strip()[:40],
                   "--start", str(s), "--end", str(e), "--lang", o.lang, "--whisper", o.whisper, "--force"]
            for k in ("cifra", "capo", "strum"):
                if getattr(o, k):
                    cmd += ["--" + k, getattr(o, k)]
            subprocess.run(cmd, check=True)
            q = json.loads((out / "song.json").read_text()).get("quality", {})
            if q.get("chord_fit", 1) < MIN_FIT:
                doubts.append(f"acordes incertos (nota {q['chord_fit']})")
            if q.get("lyrics", 1) < 0.5:
                doubts.append("a cifra enviada bate pouco com o que é cantado")
        rg = c.rights
        (out / "source.json").write_text(json.dumps({"provider": c.provider, "id": c.id, "title": c.title, "artist": c.artist, "page": c.page, "sha256": sha,
            "license": rg.license, "license_url": rg.url, "credit": rg.credit, "noncommercial": rg.noncommercial, "section": sec}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"▸ direitos: {rg.license}" + (" — só uso não comercial" if rg.noncommercial else ""))
    if rg.credit:
        print(f"  crédito obrigatório: {rg.credit}")
        (ROOT / "out").mkdir(exist_ok=True)
        (ROOT / "out" / f"{slug}.credito.txt").write_text(rg.credit + "\n", encoding="utf-8")
    if doubts and not o.yes:
        print("▸ parei para revisão:\n  - " + "\n  - ".join(doubts) + f"\n  Confira public/songs/{slug}/song.json e rode: npm run render -- {slug}")
        return
    if not o.no_render:
        print("▸ render"); render()


if __name__ == "__main__":
    main()
