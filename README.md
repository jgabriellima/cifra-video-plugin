# cifra-video

Plugin do [Claude Code](https://code.claude.com/docs) que cria vídeos verticais (1080×1920) de aula de violão. Você pede em português; o Claude busca o áudio, mede a gravação, monta a cifra ou a tablatura e gera o MP4.

![Cifra, à esquerda, e solo com tablatura, à direita](docs/exemplo.jpg)

| | O que mostra |
|---|---|
| **Cifra** | acorde atual e próximo, levada, diagrama, braço animado e letra sincronizada |
| **Solo** | tablatura rolando, dedos no braço, bends e slides animados e como tocar cada nota, em velocidade normal e lenta |

## Passo a passo

### 1. Tenha o Claude Code

Se ainda não tem, instale e entre na sua conta:

```bash
curl -fsSL https://claude.ai/install.sh | bash
claude
```

Você precisa de macOS ou Linux (no Windows, use o WSL), 4 GB livres e internet. **Não** precisa ter Node, Python nem ffmpeg.

### 2. Instale o plugin

No terminal:

```bash
claude plugin marketplace add jgabriellima/cifra-video-plugin
claude plugin install cifra-video@jambu-musica
```

Se preferir, faça dentro do Claude Code:

```
/plugin marketplace add jgabriellima/cifra-video-plugin
/plugin install cifra-video@jambu-musica
```

Feche e abra o Claude Code para carregar o plugin.

### 3. Prepare o ambiente (só na primeira vez)

Abra o Claude Code e peça:

> Instale o cifra-video

Ele cria a pasta `~/cifra-video` e baixa para dentro dela o que faltar no seu computador. São cerca de 480 MB de download (menos, se você já tiver Node e ffmpeg) e 2 GB de espaço depois de instalado. Não pede senha de administrador. No fim, ele roda um teste e mostra uma imagem de exemplo.

Quer outra pasta? Diga no pedido: *"Instale o cifra-video em ~/Videos/violao"*.

### 4. Faça o primeiro vídeo

> Faça um vídeo do refrão de Demons, do Imagine Dragons

No primeiro vídeo com letra, ele baixa também o modelo que transcreve a voz (cerca de 490 MB, uma vez só). Vídeos de solo não precisam dele.

O Claude avisa o trecho, os acordes e o capotraste que usou. O vídeo fica em `~/cifra-video/out/`. A geração leva cerca de 2 minutos para cada 30 segundos de vídeo.

### 5. Confira antes de publicar

O Claude mede o áudio, mas **não ouve o resultado**. Assista e confira a letra, a levada (é sugestão, nunca é detectada) e, nos solos, a digitação dos dedos. Para corrigir, é só pedir: *"no segundo verso a letra é..."*.

## O que você pode pedir

- "Faça o vídeo de Sirens, do Pearl Jam, com o refrão inteiro"
- "Use só de 1:05 a 1:32"
- "Refaça com capotraste na 3ª casa"
- "A levada certa é baixo, baixo, cima, cima, baixo, cima"
- "Faça o solo de introdução de Wish You Were Here com tablatura"
- "Faça só a versão lenta do solo"
- "Tenho o MP3 aqui, use este arquivo"

## Deixe com a sua cara

Peça ao Claude ou edite em `~/cifra-video`:

| Arquivo | Para quê |
|---|---|
| `brand.json` | logo em duas linhas, cores, imagem de fundo e chamada de venda |
| `providers.json` | ordem das fontes de áudio e canal do YouTube |
| `acervo/` | suas gravações, com nome `Artista - Título.mp3` |

### De onde vem o áudio

| Fonte | O que é |
|---|---|
| `acervo` | seus próprios arquivos |
| `youtube` | `"canal": "*"` busca em qualquer canal (padrão); `"canal": "@seucanal"` só no seu |
| `jamendo` | música independente em Creative Commons (precisa de `JAMENDO_CLIENT_ID` no `.env`) |
| `openverse` | gravações abertas do Wikimedia Commons e do Freesound |
| `violao` | violão sintetizado a partir dos acordes, sem voz |

## Problemas comuns

| Sintoma | Solução |
|---|---|
| Erro 403 do YouTube | peça "atualize o yt-dlp" ou rode `./cv atualizar` na pasta do projeto |
| A instalação parou no meio | peça para instalar de novo; ela continua de onde parou |
| Linux: faltam bibliotecas do navegador | rode o comando `sudo apt-get install ...` que o instalador mostrar |
| O Claude não reconhece o plugin | feche e abra o Claude Code; confira com `claude plugin list` |
| Acordes ou letra fora do tempo | diga em que segundo está errado; ele mede de novo aquele ponto |
| Solo não cabe | por enquanto o braço vai até a 5ª casa |

## Atualizar e remover

```bash
claude plugin marketplace update jambu-musica
claude plugin update cifra-video@jambu-musica
```

Depois peça "atualize o cifra-video". Suas músicas e configurações são mantidas.

Para remover, rode `claude plugin uninstall cifra-video@jambu-musica` e, se quiser, apague a pasta `~/cifra-video` (seus vídeos estão nela).

## Usar sem o Claude

```bash
git clone https://github.com/jgabriellima/cifra-video-plugin
bash cifra-video-plugin/scripts/instalar.sh
cd ~/cifra-video && ./cv ajuda
```

## Como está organizado

```
.claude-plugin/   manifesto do plugin e do marketplace
skills/           o que o Claude segue: instalar, cifra-video, solo-video
scripts/          instalador
motor/            código do vídeo (Remotion) e da análise de áudio (Python)
```

## Direitos autorais

Este repositório não contém músicas, letras nem gravações. Áudio de terceiros, inclusive do YouTube, sai marcado como "licença não verificada": você é responsável por ter autorização para baixar e publicar, e o uso sem ela pode gerar bloqueio ou reivindicação.

As fontes tipográficas são livres (SIL OFL 1.1 e Apache 2.0; licenças em `motor/public/fonts`). O [Remotion](https://remotion.dev/license) tem licença própria, que pode ser paga para empresas.
