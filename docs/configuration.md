# Configuration

The installed workspace defaults to `~/cifra-video`. Configuration is preserved across installation updates.

| Path | Purpose |
|---|---|
| `brand.json` | Logo, colors, background and optional call to action |
| `providers.json` | Audio source ordering and configuration |
| `.env` | Optional provider credentials; do not commit it |
| `acervo/` | User-owned or authorized recordings |
| `cifras/` | Chord charts and synthetic backing specifications |
| `solos/` | Structured solo/tablature specifications |
| `public/songs/<slug>/song.json` | Editable lesson timeline |
| `out/` | Rendered videos, stills and credit files |

## Branding

Modify the existing `brand.json` in your workspace, retaining any other settings:

```json
{
  "logo": ["MY", "GUITAR LESSONS"],
  "cta": null,
  "colors": {
    "accent": "#1fbfcb",
    "neon": "#4fe0d0",
    "dot": "#5ee3e0",
    "capo": "#ffb74d",
    "mute": "#ff4757"
  },
  "background": null
}
```

Set `background` to an authorized image within `public/` to use your own background. The default branding is “Só as melhores.”

## Audio sources

The engine accepts explicit local files and implements a configurable provider interface. Use only material authorized for the intended use. `./cv fontes` reports configured provider availability.

| Provider | Role |
|---|---|
| `acervo` | Local recordings, named `Artist - Title.mp3` |
| `youtube` | Existing external-source integration; rights are not independently verified |
| `jamendo` | Independent audio; optional `JAMENDO_CLIENT_ID` |
| `openverse` | Openly licensed audio listings |
| `violao` | Synthetic instrumental backing from a supplied chord specification |

The shipped default ordering is local library, YouTube, Jamendo, Openverse, synthetic backing. For work with your own recordings, prefer an explicit local file or configure only the appropriate authorized sources.

## Rights metadata

The engine stores source identity, a source hash, declared license and credits in `public/songs/<slug>/source.json` for chord workflows when available. It may write a credit file in `out/`. These records describe provenance and declarations, not independent clearance. Third-party material, including lyrics, musical arrangements and recordings, requires appropriate permission for the intended use. Review any restrictions and attribution obligations before publication.
