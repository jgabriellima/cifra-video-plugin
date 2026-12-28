import { Composition, staticFile } from "remotion";
import { CifraVideo } from "./CifraVideo";
import type { Song } from "./types";

export const FPS = 30;
export type Props = { slug: string; song: Song | null };

export const Root = () => (
  <Composition
    id="CifraVideo"
    component={CifraVideo}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={300}
    defaultProps={{ slug: "exemplo", song: null } as Props}
    calculateMetadata={async ({ props }) => {
      const r = await fetch(staticFile(`songs/${props.slug}/song.json`), { cache: "no-store" });
      if (!r.ok) throw new Error(`public/songs/${props.slug}/song.json não encontrado`);
      const song = (await r.json()) as Song;
      return {
        props: { ...props, song },
        durationInFrames: Math.max(1, Math.round(song.duration * FPS)),
        defaultOutName: props.slug,
      };
    }}
  />
);
