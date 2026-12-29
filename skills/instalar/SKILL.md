---
name: instalar
description: Instala, atualiza, testa ou conserta o ambiente dos vídeos de violão (cifra-video). Use na primeira vez, quando "instalar.sh --onde" falhar, quando faltar Node, Python, ffmpeg ou yt-dlp, ou quando o usuário pedir para instalar ou configurar o plugin.
---

# Instalar o cifra-video

O projeto fica em uma pasta do usuário (padrão `~/cifra-video`). O que faltar no sistema (Node, Python 3.12, ffmpeg) é baixado para dentro dela, sem administrador.

1. Veja se já está pronto: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/instalar.sh" --onde`. Se imprimir uma pasta e sair com 0, está; pare aqui.
2. Avise o usuário antes: baixa cerca de 530 MB (menos, se já houver Node e ffmpeg), ocupa cerca de 2 GB e leva de 2 minutos (internet rápida) a horas (muito lenta). O modelo de voz (cerca de 490 MB) só é baixado no primeiro vídeo com letra. Se ele não disse a pasta, use a padrão.
3. Rode **em segundo plano**, porque passa do limite de tempo de um comando comum:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/instalar.sh"` (ou com a pasta como argumento, entre aspas).
4. No fim aparece `PRONTO: <pasta>`. O próprio instalador roda os testes e gera `out/exemplo.quadros.png`; abra essa imagem e confirme que mostra palco, braço e acorde.
5. Falhou? Leia a mensagem, resolva a causa e rode de novo: ele continua de onde parou. No Linux, ele pode pedir bibliotecas do sistema com `sudo`: mostre o comando ao usuário, não rode por conta própria.

Rodar de novo depois de atualizar o plugin troca só o código. Músicas, cifras, `brand.json` e `providers.json` do usuário ficam; código alterado à mão vai para `.anterior/`.

## Personalizar

- `brand.json`: logo (duas linhas), cores, imagem de fundo e chamada de venda (`cta`, `null` = sem chamada). Vem com a marca "Só as melhores"; pergunte se o usuário quer a dele.
- `providers.json`: ordem das fontes e canal do YouTube. `"canal": "*"` busca em qualquer canal; `"@canal"` limita ao do usuário.
- `.env`: `JAMENDO_CLIENT_ID`, opcional (modelo em `.env.example`).
