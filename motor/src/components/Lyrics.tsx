import { measureText } from "@remotion/layout-utils";
import { interpolate } from "remotion";
import type { Block, Brand, Line } from "../types";

const SIZE = 48, CHORD = 34, FONT = { fontFamily: "Montserrat", fontWeight: 800 } as const;

const Row = ({ line, size, active, brand }: { line: Line; size: number; active: number; brand: Brand }) => {
  const chords = [...line.chords].sort((a, b) => a.at - b.at);
  const tag = (c: Line["chords"][number]) => {
    const on = c.i === active;
    return { color: on ? brand.colors.accent : "rgba(255,255,255,.4)", textShadow: on ? `0 0 12px ${brand.colors.accent}` : "none", fontSize: size * CHORD / SIZE, fontWeight: 800 } as const;
  };
  if (!line.text.trim()) {
    return <div style={{ height: 102, display: "flex", gap: 60, justifyContent: "center", alignItems: "center" }}>{chords.map((c) => <span key={c.i} style={tag(c)}>{c.name}</span>)}</div>;
  }
  const cuts = [0, ...chords.map((c) => Math.min(c.at, line.text.length)), line.text.length];
  return (
    <div style={{ height: 102, position: "relative", whiteSpace: "pre", textAlign: "center", fontSize: size, lineHeight: "60px", paddingTop: 42, boxSizing: "border-box" }}>
      <span>{line.text.slice(0, cuts[1])}</span>
      {chords.map((c, k) => (
        <span key={c.i} style={{ position: "relative" }}>
          <span style={{ position: "absolute", left: 0, bottom: "106%", lineHeight: 1, ...tag(c) }}>{c.name}</span>
          {line.text.slice(cuts[k + 1], cuts[k + 2])}
        </span>
      ))}
    </div>
  );
};

/** Duas linhas de cifra + letra. O bloco novo entra em 7 quadros, um pouco antes do 1º acorde. */
export const Lyrics = ({ blocks, active, frame, fps, brand }: { blocks: Block[]; active: number; frame: number; fps: number; brand: Brand }) => {
  let b = -1;
  blocks.forEach((x, i) => { if (Math.round(x.t * fps) <= frame) b = i; });
  if (b < 0) return null;
  const block = blocks[b];
  const start = Math.round(block.t * fps);
  const p = start <= 0 ? 1 : interpolate(frame - start, [0, 7], [0, 1], { extrapolateRight: "clamp" });
  const widest = Math.max(1, ...block.lines.map((l) => measureText({ text: l.text || " ", fontSize: SIZE, ...FONT }).width));
  const size = Math.min(SIZE, (SIZE * 980) / widest);
  return (
    <div style={{ position: "absolute", top: 1109, left: 0, width: 1080, ...FONT, color: "#fff", opacity: p, transform: `translateY(${(1 - p) * 20}px)`, textShadow: "0 3px 10px rgba(0,0,0,.75)" }}>
      {block.lines.map((l, i) => <Row key={i} line={l} size={size} active={active} brand={brand} />)}
    </div>
  );
};
