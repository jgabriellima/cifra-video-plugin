![Guitar Lesson Studio — Animated guitar lessons from audio to vertical video](https://raw.githubusercontent.com/jgabriellima/cifra-video-plugin/main/docs/assets/guitar-lesson-studio-cover.jpg)

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#see-it-in-action">Examples</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="docs/configuration.md">Configuration</a>
</p>

**Guitar Lesson Studio** is a Claude Code plugin and local rendering engine for creating vertical guitar tutorials. Tell Claude the song, artist and section you want to teach. The plugin turns the request into an animated 1080 × 1920 guitar lesson video using authorized musical material.

You do not need to prepare a chord chart or tablature before making a request. Claude coordinates source selection, audio analysis, musical alignment, preview and rendering on your machine. If a suitable authorized source is unavailable or more musical information is needed, provide your own recording or chart.

## See it in action

These are real outputs from the plugin, not mockups. Every animation below is a four-second silent excerpt from a supplied video.

| Chord lesson | Chord lesson | Chord lesson | Solo & tablature |
|:--:|:--:|:--:|:--:|
| <img src="docs/examples/demons.gif" width="200" alt="Demons chord lesson preview"> | <img src="docs/examples/sirens.gif" width="200" alt="Sirens chord lesson preview"> | <img src="docs/examples/zombie.gif" width="200" alt="Zombie chord lesson preview"> | <img src="docs/examples/wish-you-were-here-solo.gif" width="200" alt="Wish You Were Here solo preview"> |
| **Demons**<br>Imagine Dragons | **Sirens**<br>Pearl Jam | **Zombie**<br>The Cranberries | **Wish You Were Here**<br>Pink Floyd |

[View stills and example details](docs/examples/README.md). No original audio or complete recordings are included in these previews; lyric text is omitted from the chord excerpts.

## Install

Requires [Claude Code](https://code.claude.com/docs), macOS or Linux (Windows via WSL), internet access, and at least 4 GB of free disk space. Node.js, Python and FFmpeg do not need to be preinstalled.

Run these two commands from your terminal:

```bash
claude plugin marketplace add jgabriellima/cifra-video-plugin
claude plugin install cifra-video@jambu-musica
```

The plugin package remains `cifra-video@jambu-musica` for compatibility with existing installations.

Restart Claude Code, then ask:

> Install cifra-video.

The setup provisions the local engine, runs checks and generates an example preview. The initial installer estimates around 480 MB of downloads and 2 GB on disk; the first lesson with lyrics may download an additional ~490 MB voice model. On Linux, system browser libraries may require administrator installation.

[Installation details, updates, removal and standalone CLI](docs/installation.md).

## Create a lesson

Open Claude Code and tell it the song, artist and section. That is the normal entry point — no CLI commands or upfront chart preparation are required to start.

> Create a guitar lesson video for the chorus of [song title] by [artist].

Other examples of requests:

| Request | Output |
|---|---|
| “Create a video of the chorus of [song] by [artist].” | Chord diagrams, animated fretboard and synchronized lesson |
| “Use the section from 1:05 to 1:32.” | A lesson limited to the chosen time range |
| “Create a video for the intro solo of [song] by [artist].” | Scrolling tablature and fingering cues, with normal and slow playback |
| “Make the solo half speed.” | A slower practice video |
| “Use capo on the third fret.” | An arrangement with the requested capo setting |

The plugin coordinates the necessary analysis and rendering using authorized source material. If you already have a recording, chord chart or tablature, you can provide it instead. Musical details may need clarification or review.

Portuguese requests work naturally too: “Faça um vídeo do refrão de [música], de [artista].”

By default, videos are saved in `~/cifra-video/out/`. Review the musical content before publishing.

## What it supports

| Chord lessons | Solo lessons |
|---|---|
| Current and upcoming chords | Scrolling tablature |
| Chord diagrams and animated fretboard | String, fret and finger indicators |
| Capo and suggested strumming pattern | Slides, bends, releases, hammer-ons and pull-offs |
| Audio-aligned lyric blocks | Normal and reduced playback speeds |
| Audio-assisted chord alignment and optional supplied charts | Structured note data with audio-assisted verification |

Both modes share a configurable visual template (colors, logo, background and optional call to action). Rendering is local through Remotion, with 1080 × 1920 output at 30 FPS.

## How it works

```mermaid
flowchart LR
    A[Song + artist + section] --> B[Plugin skills]
    B --> L[Authorized source and musical inputs]
    L --> C[Python analysis]
    C --> D[Editable lesson data]
    D --> E[Musical checks and preview]
    E -->|Adjust| D
    E -->|Render| F[Remotion MP4]
```

The Claude Code skills orchestrate the engine rather than generating video frames directly. Python measures audio and builds a timeline; React and Remotion render that timeline into a video. The same engine can run independently of Claude Code.

**Accuracy and scope:** automatic chord recognition is limited to major/minor triads, and automatic section detection is heuristic. The measured workflow is preferred for difficult recordings. Strumming is supplied or suggested, not detected; solo note data and fingerings require review, and the current solo visualization covers frets 0–5. Audio checks and still previews are not a substitute for listening to the final video.

## Documentation

| Guide | Contents |
|---|---|
| [Installation](docs/installation.md) | Requirements, setup, updates, removal and troubleshooting |
| [Configuration](docs/configuration.md) | Branding, local assets, source configuration and rights |
| [Architecture](docs/architecture.md) | Skills, audio analysis, timeline and rendering |
| [Engine reference](motor/README.md) | CLI commands, local workflows and data formats |
| [Examples](docs/examples/README.md) | Demo provenance and preview gallery |

## Rights and licensing

Use audio, lyrics, chord charts and tablature that you are authorized to use. Source metadata and credit records are not independent rights clearance. No complete third-party recordings are bundled with the demonstration gallery.

The repository does not currently include a project-wide software license. Included fonts carry their own license notices in `motor/public/fonts/`; [Remotion has separate licensing terms](https://remotion.dev/license).

Created by [João Gabriel Lima](https://github.com/jgabriellima).
