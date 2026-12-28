---
name: cifra-video
description: Cria vídeo vertical de aula de violão (acorde atual e próximo, levada, diagrama, braço animado, letra com cifra) a partir do nome de uma música. Use quando pedirem um vídeo de cifra, o refrão ou um trecho de uma música para tocar no violão, um vídeo no padrão "Só as melhores", ou uma nova fonte de áudio. Para solo com tablatura use solo-video.
---

# Cifra em vídeo

**Antes de tudo:** `bash "${CLAUDE_PLUGIN_ROOT}/scripts/instalar.sh" --onde` imprime a pasta do projeto. Se falhar, siga a skill `instalar`. Rode os comandos abaixo nessa pasta. Tudo passa por `./cv` (`./cv ajuda` lista).

O modo totalmente automático (`./cv song "Título" --section refrao`) erra com frequência: já começou no pré-refrão com 98% de confiança e embolou acordes. Use o caminho medido.

## Caminho medido

1. **Baixar uma vez:** `./cv medir baixar "Título" --artist "Artista"`. Guarda em `trabalho/<slug>/` o áudio e a origem (`fonte.json`). Sempre passe o artista. Confira se é a gravação certa (não ao vivo ou cover, se não foi pedido).
2. **Achar o trecho:** `./cv medir mapa trabalho/<slug>/audio.m4a --lang en --de 30 --ate 130`. Mostra a letra com tempos e o baixo a cada 2 batidas. O refrão costuma ter letra repetida e volume maior. Música longa: rode janelas de uns 60 s em paralelo. **No primeiro uso** ele baixa o modelo de voz (cerca de 490 MB): avise o usuário, rode uma janela só, em segundo plano, e espere. `--sem-letra` mostra só a harmonia, sem o modelo.
3. **Definir acordes:** leia a sequência no mapa (nota do baixo + notas fortes) e confirme com uma cifra publicada na web. Se divergirem, vale a gravação. Escolha o capotraste que deixa os desenhos abertos: `desenho = som - capo` (Eb Bb Cm Ab com capo 1 = D A Bm G). O mapa mostra o som real; a cifra leva os desenhos.
4. **Achar a grade:** `./cv medir grade trabalho/<slug>/audio.m4a --acordes "D A Bm G D A Bm G" --capo 1 --de 54.6 --ate 57.2`. Um acorde por compasso; `C:0.5` = meio compasso. `--de/--ate` é a janela onde o 1º tempo pode cair (no máximo um compasso, senão ele pode achar o ciclo vizinho). Todos precisam dar `ok`, sem `ATENÇÃO`. Se a música não segue compassos regulares, use os tempos do mapa.
5. **Escrever a cifra** em `cifras/<slug>.txt`, só com o trecho: `[D]When you ...`, uma frase por linha, até 26 caracteres, na ordem dos acordes da grade. Linha só com acordes também vale. A letra sai da transcrição corrigida; o que ficar incerto, diga ao usuário.
6. **Montar:** `./cv song "Título" --artist "Artista" --slug <slug> --audio trabalho/<slug>/audio.m4a --section 56-77.45 --lang en --cifra cifras/<slug>.txt --capo 1 --strum "D D U U D U" --refresh --no-render`. Comece o trecho 0,1 a 0,3 s antes do 1º tempo (mais, se a voz entrar antes) e termine antes do verso seguinte. "Parei para revisão" aqui é normal.
7. **Alinhar:** `./cv medir alinhar <slug> --tempos "0 2.8 5.47 ..." --fade 0.6`, com os tempos da grade **menos o início do trecho**. O alinhador automático erra em sequências repetidas; a grade manda.
8. **Conferir:** `./cv medir conferir <slug>` (todos os acordes devem bater) e `./cv quadros <slug> 2 8 14` (abra a imagem: letra na linha certa, nada cortado).
9. **Gerar:** `./cv render <slug>`, em segundo plano: leva cerca de 2 minutos para cada 30 s de vídeo. Abra um quadro do resultado (`ffmpeg -ss 5 -i out/<slug>.mp4 -frames:v 1 ...`) e entregue `out/<slug>.mp4` ao usuário (envie o arquivo, se houver ferramenta para isso).

`--refresh` refaz o `song.json` e perde o alinhamento: depois dele, repita os passos 7 e 8. Ajuste fino: `public/songs/<slug>/song.json`.

## Ao entregar, diga

- Trecho usado, acordes, capo e de onde veio o áudio.
- **Direitos:** o que consta em `source.json`. "Não verificada" significa gravação de terceiros: publicar sem autorização pode gerar bloqueio ou reivindicação. Se houver `out/<slug>.credito.txt`, o crédito é obrigatório na publicação.
- **Levada:** nunca é detectada. Diga se veio de uma fonte ou se é sugestão.
- Você não ouve o resultado. Aponte os versos e tempos que o usuário deve conferir.

## Quando a música não aparece

- Erro 403 no YouTube: `./cv atualizar` e tente de novo.
- O usuário pode pôr o arquivo em `acervo/` como `Artista - Título.mp3`.
- Sem gravação: crie `cifras/<nome>.json` (modelo: `cifras/exemplo.json`) e use `--source violao`; o violão é sintetizado, sem voz. Diga que não é a gravação.

## Fontes de áudio

`./cv fontes` mostra quais estão prontas; ordem e canal em `providers.json`. Fonte nova: classe que herda `Provider` (contrato em `pipeline/providers/base.py`: `unavailable`, `search`, `fetch`), registrada em `externos` (`"nome": "modulo:Classe"`) e em `ordem`. Inclua em `Contract.all` nos testes e rode `./cv testar`. Ela precisa informar a licença real ou "não verificada", nunca presumir.
