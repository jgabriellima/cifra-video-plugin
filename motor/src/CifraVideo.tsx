import { Audio } from "remotion";
import { useEffect, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import brandDefault from "../brand.json";
import { fontsReady } from "./fonts";
import type { Props } from "./Root";
import type { Brand } from "./types";
import { Stage } from "./components/Stage";
import { ChordCard, Cta, Header, Logo } from "./components/Panels";
import { Diagram, Strum } from "./components/Diagram";
import { Neck } from "./components/Neck";
import { Lyrics } from "./components/Lyrics";
import { SoloView } from "./components/Solo";

export const CifraVideo = ({ slug, song }: Props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const [handle] = useState(() => delayRender("fontes"));
  const [ready, setReady] = useState(false);
  useEffect(() => {
    fontsReady.then(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  if (!song || !ready) return null;

  const brand = { ...(brandDefault as unknown as Brand), ...song.brand };
  if (song.solo) {
    return (
      <AbsoluteFill style={{ backgroundColor: "#050203" }}>
        <Stage image={brand.background} />
        <Header title={song.title} artist={song.artist} brand={brand} />
        <Logo brand={brand} />
        <SoloView solo={song.solo} time={frame / fps} progress={frame / durationInFrames} brand={brand} />
        <Audio src={staticFile(`songs/${slug}/${song.audio}`)} />
      </AbsoluteFill>
    );
  }
  const starts = song.chords.map((c) => Math.round(c.t * fps));
  let idx = 0;
  starts.forEach((s, i) => { if (s <= frame) idx = i; });
  const chord = song.chords[idx];
  const next = song.chords[idx + 1];
  const since = Math.max(0, frame - (starts[idx] ?? 0));
  const until = next ? starts[idx + 1] - frame : Infinity;
  const shape = chord ? song.shapes[chord.name] : undefined;

  return (
    <AbsoluteFill style={{ backgroundColor: "#050203" }}>
      <Stage image={brand.background} />
      <Header title={song.title} artist={song.artist} brand={brand} />
      <Logo brand={brand} />
      <ChordCard name={chord?.name ?? ""} next={next?.name} since={since} brand={brand} />
      <Cta brand={brand} frame={frame} />
      <Strum pattern={song.strum} brand={brand} />
      <Diagram name={chord?.name ?? ""} shape={shape} capo={song.capo} brand={brand} />
      <Neck shape={shape} since={since} until={until} plucks={song.plucks}
        time={frame / fps} progress={frame / durationInFrames} brand={brand} />
      <Lyrics blocks={song.blocks} active={idx} frame={frame} fps={fps} brand={brand} />
      <Audio src={staticFile(`songs/${slug}/${song.audio}`)} />
    </AbsoluteFill>
  );
};
