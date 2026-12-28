# Architecture

The repository combines a Claude Code plugin with a standalone local audio-to-video engine.

```mermaid
flowchart TD
    U[User request] --> S[Claude Code skills]
    S --> I[Installer]
    S --> CLI[cv CLI]
    L[Authorized audio and musical data] --> P[Python pipeline]
    CLI --> P
    P --> J[Song JSON and audio]
    J --> Q[Measurement and still preview]
    Q --> J
    J --> R[Remotion compositions]
    R --> V[MP4 output]
```

## Responsibilities

| Layer | Paths | Responsibilities |
|---|---|---|
| Plugin | `.claude-plugin/`, `skills/` | Registration, installation guidance and lesson orchestration |
| Provisioning | `scripts/instalar.sh` | Local tools, engine copy, dependency setup, checks and example stills |
| CLI | `motor/cv` | Dispatches engine subcommands inside the workspace |
| Analysis | `motor/pipeline/analyze.py`, `chorus.py`, `medir.py` | Chroma, onset and beat analysis; transcription; approximate alignment and verification |
| Audio providers | `motor/pipeline/providers/` | Source resolution, availability, fetching and declared rights |
| Solo data | `motor/pipeline/solo.py` | Validates note events and prepares playback sections |
| Rendering | `motor/src/`, `motor/pipeline/render.mjs` | React/Remotion components and 1080 × 1920, 30 FPS MP4 |
| Tests | `motor/pipeline/tests/` | Provider contracts and resolution, synthetic harmonic alignment, solo data validation |

The timeline is stored as a JSON file and audio asset beneath `public/songs/<slug>/`. It is the boundary between audio analysis and presentation: the renderer reads the structured lesson rather than independently inferring musical content.

## Reliability boundaries

- Automatic chord estimation uses a major/minor vocabulary and heuristic confidence scores, not calibrated probabilities.
- The measured workflow checks a supplied progression and adjusts the timeline against the recording; repeated progressions and unusual meters may need review.
- Strumming is input or suggestion; solo pitches and fingering are not a fully automatic transcription feature.
- Still previews reveal layout issues; they do not establish musical accuracy. Listen to the result.
- Source declarations are not proof of rights. Prefer authorized input.

## Development checks

The CI workflow runs syntax checks, Python tests and TypeScript typechecking, and a synthetic-example render smoke check. It avoids retrieving external music or downloading a voice model. Tests exercise mocked/local providers, not availability of third-party services.
