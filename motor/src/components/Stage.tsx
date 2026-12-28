import { memo } from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";

const BEAMS = [[380, 0.35], [760, 1], [980, 0.8]] as const;
// varais de luzes desfocadas: [x, y, brilho]
const BOKEH = [
  [30, 285, .4], [90, 262, .3], [450, 232, .35], [520, 236, .45], [600, 238, .6], [680, 232, .8], [752, 224, .8], [822, 212, .8], [895, 200, .6], [1030, 168, .7],
  [610, 352, .4], [682, 352, .6], [752, 348, .6], [820, 336, .5], [893, 326, .5], [960, 304, 1], [1028, 288, .9],
] as const;

/** Palco: cortina, três refletores, varal de luzes e chão escuro. Tudo estático, como no original. */
export const Stage = memo(({ image }: { image: string | null }) => {
  if (image) return <Img src={staticFile(image)} style={{ position: "absolute", width: 1080, height: 1920, objectFit: "cover" }} />;
  return (
    <AbsoluteFill>
      <svg width={1080} height={1920}>
        <defs>
          <linearGradient id="wall" x1="0" x2="1" y1="0" y2="0">
            <stop offset="0" stopColor="#0c0407" /><stop offset=".45" stopColor="#1e0a11" /><stop offset=".75" stopColor="#2c1510" /><stop offset="1" stopColor="#190a08" />
          </linearGradient>
          <pattern id="folds" width="74" height="10" patternUnits="userSpaceOnUse">
            <rect x="0" width="22" height="10" fill="#000" opacity=".2" /><rect x="34" width="14" height="10" fill="#7a2a35" opacity=".07" /><rect x="58" width="8" height="10" fill="#000" opacity=".12" />
          </pattern>
          <linearGradient id="beam" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor="#8f6238" stopOpacity=".5" /><stop offset=".6" stopColor="#7a4a24" stopOpacity=".42" /><stop offset="1" stopColor="#6b3f1f" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="floor" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor="#120a06" stopOpacity="0" /><stop offset=".12" stopColor="#120b07" stopOpacity=".85" /><stop offset=".6" stopColor="#050302" stopOpacity=".97" /><stop offset="1" stopColor="#000" />
          </linearGradient>
          <radialGradient id="pool"><stop offset="0" stopColor="#5a3517" stopOpacity=".4" /><stop offset="1" stopColor="#5a3517" stopOpacity="0" /></radialGradient>
          <filter id="b8" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="12 2" /></filter>
          <filter id="b24" x="-50%" y="-20%" width="200%" height="140%"><feGaussianBlur stdDeviation="22" /></filter>
          <filter id="b12" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="11" /></filter>
        </defs>
        <rect width="1080" height="1920" fill="url(#wall)" />
        <rect x="-40" width="1160" height="1400" fill="url(#folds)" filter="url(#b8)" />
        <g filter="url(#b24)">
          {BEAMS.map(([x, o]) => (
            <polygon key={x} opacity={o} points={`${x - 26},20 ${x + 26},20 ${x + 150},1420 ${x - 130},1420`} fill="url(#beam)" />
          ))}
        </g>
        <g filter="url(#b12)">
          {BEAMS.map(([x, o]) => <circle key={x} cx={x} cy={36} r={27} fill="#b3936c" opacity={.35 + o * .3} />)}
          {BOKEH.map(([x, y, o]) => <circle key={`${x}-${y}`} cx={x} cy={y} r={17} fill="#b98e50" opacity={o * .55} />)}
        </g>
        <ellipse cx="590" cy="1215" rx="110" ry="118" fill="#070304" opacity=".82" filter="url(#b12)" />
        <rect y="1310" width="1080" height="610" fill="url(#floor)" />
        <ellipse cx="850" cy="1490" rx="330" ry="150" fill="url(#pool)" />
      </svg>
    </AbsoluteFill>
  );
});
