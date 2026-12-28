---
name: solo-video
description: Cria vídeo vertical que ensina um solo ou riff de violão ou guitarra com tablatura rolando, posição dos dedos no braço, bends, slides e instrução de como tocar cada nota, em velocidade normal e lenta. Use quando pedirem solo, riff, tablatura em vídeo ou "como tocar" o solo de uma música.
---

# Solo com tablatura

**Antes de tudo:** `bash "${CLAUDE_PLUGIN_ROOT}/scripts/instalar.sh" --onde` imprime a pasta do projeto. Se falhar, siga a skill `instalar`. Rode os comandos nessa pasta.

As notas não são detectadas sozinhas: elas vêm de tablaturas publicadas, **conferidas com a gravação**.

**Limite:** o braço do vídeo cobre as casas 0 a 5. Verifique isso antes de prometer. Solo mais agudo exige ampliar `src/components/Solo.tsx` (constante `FRET`) e a validação em `pipeline/solo.py`.

## Passos

1. **Tablaturas:** busque pelo menos duas versões independentes do trecho certo (solo de introdução e solo final são diferentes). Anote onde divergem. Não preencha de memória.
2. **Áudio:** `./cv medir baixar "Título" --artist "Artista"`.
3. **Isolar e medir:** `./cv medir solo trabalho/<slug>/audio.m4a --de 57 --ate 92 --canal L`. O começo mostra o volume por canal: muitas gravações têm a base de um lado e o solo no centro ou do outro. Escolha o canal em que o acompanhamento some (`L`, `R`, `M`, ou `S` = o que não está no centro).
4. **Cruzar:** cada ataque da medição vira uma nota da tablatura. Em MIDI, cordas soltas são E40 A45 D50 G55 B59 e64; casa = altura - corda solta. Altura que sobe dentro da nota é bend (≈1 = ½ tom, ≈2 = 1 tom), slide ou hammer-on; que desce, release, slide ou pull-off. Ataque fraco com troca de altura = nota ligada, sem palheta. Nota que as tablaturas trazem e o áudio não mostra (ou o contrário): decida pelo áudio e conte ao usuário.
5. **Escrever `solos/<slug>.json`** (modelo com todas as técnicas: `solos/exemplo.json`):
   - `start`, `end`: trecho em segundos da gravação, com cerca de 1 s antes da 1ª nota. `rates`: velocidades, ex. `[1, 0.5]`.
   - Cada nota: `t` e `d` em segundos da **gravação**; `s` corda (0 = Mi grave, 5 = Mi agudo); `f` casa; `fg` dedo (0 solta, 1 indicador a 4 mínimo). Listas: duas cordas juntas = dois itens.
   - `kind`: `pick`; `slide` (com `from`); `hammer`; `pull`; `bend` e `release` (com `bend: [semitons no início, no fim]`). `[0,2]` empurra 1 tom; `[2,0]` em `bend` é palhetar já empurrada e soltar. `move`: duração do movimento. `vib: true`: vibrato.
   - Dedos: mantenha a mão em uma posição (ex.: indicador na 3ª, médio na 4ª, anelar na 5ª) e faça bends com o anelar.
6. **Montar:** `./cv solo --audio trabalho/<slug>/audio.m4a --solo solos/<slug>.json --slug <slug>-solo`. `--rates 1` faz só a velocidade normal.
7. **Conferir:** `./cv medir conferir <slug>-solo` (todas as notas devem bater; nota fraca pode ser erro seu ou nota de fato quase muda) e `./cv quadros <slug>-solo 2 8 14` em momentos de slide, bend e corda dupla.
8. **Gerar:** `./cv render <slug>-solo` em segundo plano (cerca de 7 minutos para 100 s) e entregue `out/<slug>-solo.mp4`.

## Ao entregar, diga

- Tablaturas usadas (links), quantas notas bateram e o que ficou em dúvida.
- A digitação é sugestão sua, se as tablaturas não traziam. Vale alguém que toca validar.
- **Direitos:** o que consta em `source.json`; "não verificada" = pode haver bloqueio ou reivindicação ao publicar.
- Você não ouve o resultado: peça para o usuário conferir.
