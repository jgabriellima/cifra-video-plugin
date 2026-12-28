# Cifra em vídeo (Remotion)

Gera vídeos verticais de violão a partir de qualquer música.

## Nova música

```bash
npm run new -- --audio musica.mp3 --title "Título" --artist "Artista" --cifra cifras/minha.txt --start 42 --end 72
npm run render -- titulo          # out/titulo.mp4
```

- `--cifra` (recomendado): texto com os acordes em cima da letra, ou ChordPro (`[Em]Pai...`). Cole **só o trecho** usado no vídeo.
  A letra e os acordes vêm daí; o áudio define os tempos.
- Sem `--cifra`: acordes (só maiores e menores), capo e letra saem do áudio. Revise a letra.
- `--capo N`: fixa o capotraste. Sem ele, é detectado. Com cifra, os acordes são os desenhos tocados com o capo.
- `--strum "D U U D U D D U"`: a levada **não** é detectada, informe a sua.
- `--instrumental`: não transcreve; mostra só acordes. `--whisper medium`: transcrição melhor, mais lenta.
- `--force`: refaz um `song.json` existente (o anterior vira `song.bak.json`).

## Ajustes

- `public/songs/<slug>/song.json`: tempos (`chords[].t`, em segundos), letra (`blocks`), desenhos (`shapes`). Veja ao vivo com `npm run studio` (troque o `slug` nas props).
- `brand.json`: logo, chamada de venda, preço, cores e `background` (imagem dentro de `public/`). `"cta": null` remove a chamada.

## Comando único

`./cv` usa o Node, o Python e o ffmpeg locais quando existem. `./cv ajuda` lista tudo; `./cv testar` roda os testes; `./cv atualizar` atualiza o yt-dlp (resolve o erro 403 do YouTube).
Quando a análise automática erra, meça na gravação: `./cv medir -h`.

## Pelo nome da música

```bash
npm run song -- "Título" --artist "Artista" --section refrao --lang pt
```

Escolha a fonte com `--source acervo` ou várias, em ordem: `--source acervo,openverse`. Veja quais estão prontas com `npm run song -- --list-sources`.

Sem `--source`, procura nas fontes de `providers.json`, na ordem, e usa a primeira que tiver a música com licença para vídeo:

| Fonte | O que é | Precisa de |
|---|---|---|
| `acervo` | seus arquivos em `acervo/`, com nome `Artista - Título.mp3` | nada (outras pastas em `providers.json`) |
| `youtube` | vídeos do seu canal, ou de qualquer canal com `"canal": "*"` (licença não verificada: confira antes de publicar) | `canal` em `providers.json` (`"@seucanal"` ou `"*"`) e `yt-dlp` |
| `jamendo` | música independente, Creative Commons | `JAMENDO_CLIENT_ID` no `.env` (veja `.env.example`) |
| `openverse` | gravações abertas do Wikimedia Commons e do Freesound | nada |
| `violao` | violão sintetizado a partir de `cifras/<nome>.json`, sem voz | a base com acordes, BPM e levada |

Origem, licença e hash ficam em `public/songs/<slug>/source.json`; o crédito exigido, em `out/<slug>.credito.txt`.
Com confiança baixa no trecho ou nos acordes, o processo para antes do render. Fonte nova: herde `Provider` (`pipeline/providers/base.py`). Testes: `npm test`.

## Solo com tablatura

```bash
./cv solo --audio musica.m4a --solo solos/exemplo.json --slug exemplo-solo
./cv render exemplo-solo
```

O JSON em `solos/` tem o trecho (`start`, `end`), as velocidades (`rates`) e as notas: `t` e `d` em segundos da gravação, corda `s` (0 = Mi grave), casa `f`, dedo `fg` e `kind` (`pick`, `slide`, `hammer`, `pull`, `bend`, `release`). As notas **não** são detectadas: parta de uma tablatura e confira com a gravação. O vídeo cobre as casas 0 a 5.
