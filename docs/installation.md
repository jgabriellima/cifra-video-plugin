# Installation and operations

Guitar Lesson Studio retains the existing `cifra-video@jambu-musica` plugin identifier and local workspace paths for compatibility.

## Requirements

- Claude Code, for the plugin workflow; an authenticated Claude Code account is needed.
- macOS (Apple Silicon or Intel), Linux (x86-64 or ARM64), or Windows via WSL.
- Internet access, Bash and curl; 4 GB free disk space is checked by the installer.
- The installer estimates ~530 MB downloads and ~2 GB installed. The first lyrics-based lesson may add ~490 MB for the default voice model. Actual usage depends on existing tools and caches.

Node.js 20+ is reused when available; otherwise the installer provisions Node.js 22. Python 3.12 is managed with uv. FFmpeg and the Remotion rendering browser are also provisioned as needed. The installer does not run sudo, but on Linux missing browser system libraries may require an administrator.

## Claude Code setup

```bash
claude plugin marketplace add jgabriellima/cifra-video-plugin
claude plugin install cifra-video@jambu-musica
```

Restart Claude Code and ask "Install cifra-video" (or "Instale o cifra-video"). To choose a different location, include the directory in the request.

The installer creates the workspace at `~/cifra-video` by default, runs Python tests and TypeScript checks, and produces `out/exemplo.quadros.png`. It registers the installed location under `${XDG_CONFIG_HOME:-$HOME/.config}/cifra-video/pasta`.

## Standalone engine

Claude Code is optional for the local CLI:

```bash
git clone https://github.com/jgabriellima/cifra-video-plugin.git
bash cifra-video-plugin/scripts/instalar.sh
cd ~/cifra-video
./cv ajuda
```

The installer prepares a synthetic example and renders stills as a setup check. To render that existing example:

```bash
./cv render exemplo
```

See the [engine reference](../motor/README.md) for local audio and structured inputs.

## Update

```bash
claude plugin marketplace update jambu-musica
claude plugin update cifra-video@jambu-musica
```

Restart Claude Code and ask "Update cifra-video." The installer preserves user recordings, charts, videos, branding and source configuration. It replaces engine source directories and saves changed source in `.anterior/`; keep your own custom engine changes in version control.

## Remove

```bash
claude plugin uninstall cifra-video@jambu-musica
```

This removes the plugin, not the workspace. Back up any generated videos or user files before manually removing the workspace and its registration file.

## Troubleshooting

| Symptom | Action |
|---|---|
| Setup interrupted | Run setup again; existing downloads/dependencies can be reused. |
| Linux browser libraries missing | Review the system package command shown by the installer; install only with administrator approval. |
| Plugin not recognized | Restart Claude Code and inspect `claude plugin list`. |
| Wrong recording or timing | Supply the correct authorized local audio, select the exact time range and review the measured timeline. |
| Lyrics or strumming differ | Supply corrections; suggested strumming is not detected automatically. |
| Solo outside the displayed range | The current solo renderer supports frets 0–5. |
| Source unavailable | Use `./cv fontes` to inspect availability and prefer authorized local audio. |
