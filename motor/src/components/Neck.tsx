import { memo, type ReactNode } from "react";
import { baseFret } from "../shape";
import type { Brand, Pluck, Shape } from "../types";

// Geometria medida no quadro 150 do original (perspectiva: mais aberto à esquerda).
const LEFT = [766, 814, 862, 910, 959, 1008]; // y de cada corda em x=20
const RIGHT = [777, 821, 865, 909, 953, 997]; // y em x=860
export const sy = (s: number, x: number) => LEFT[s] + ((RIGHT[s] - LEFT[s]) * (x - 20)) / 840;
const FRET = [875, 652, 443.5, 246, 60, -125]; // x da pestana e dos trastes 1..5
const HEAD = ([[916, 776, 1080, 768], [916, 821, 1080, 794], [916, 860, 1080, 786], [916, 917, 1080, 990], [916, 957, 1080, 983], [916, 1000, 1080, 1011]])
  // prolonga além da borda: a deriva da câmera puxa o braço para a esquerda
  .map(([x1, y1, x2, y2]) => [x1, y1, 1160, y1 + ((y2 - y1) * (1160 - x1)) / (x2 - x1)]);
const WIDTH = [7, 6.4, 6, 5.4, 4.4, 3.8];
const COLOR = ["#c2b58e", "#cabd98", "#ddd3bd", "#e6decd", "#e9e9ec", "#e9e9ec"];
const INLAYS = [3, 5, 7, 9, 12, 15];
export const cellAt = (fret: number[], c: number) => fret[c + 1] + 0.42 * (fret[c] - fret[c + 1]);
const cellX = (c: number) => cellAt(FRET, c);

const Wood = memo(({ open, base, fret }: { open: boolean; base: number; fret: number[] }) => {
  const end = open ? 876 : 1080;
  const y = (a: number, b: number, x: number) => a + ((b - a) * x) / 876;
  const band = (a0: number, b0: number, a1: number, b1: number) =>
    `-80,${y(a0, b0, -80)} ${end},${y(a0, b0, end)} ${end},${y(a1, b1, end)} -80,${y(a1, b1, -80)}`;
  return (
    <>
      <defs>
        <linearGradient id="board" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor="#522a29" /><stop offset=".45" stopColor="#6f3634" /><stop offset="1" stopColor="#602e2d" /></linearGradient>
        <linearGradient id="fret" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor="#6f7280" /><stop offset=".35" stopColor="#a9adb9" /><stop offset=".55" stopColor="#f2f3f7" /><stop offset=".75" stopColor="#85889a" /><stop offset="1" stopColor="#3d3038" /></linearGradient>
        <linearGradient id="head" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#5b4a47" /><stop offset="1" stopColor="#3e3334" /></linearGradient>
        <filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004 .22" numOctaves="3" seed="7" /><feColorMatrix values="0 0 0 0 .13  0 0 0 0 .05  0 0 0 0 .05  3.2 0 0 0 -1.35" /></filter>
        <clipPath id="boardClip"><polygon points={band(747, 763, 1031, 1019)} /></clipPath>
      </defs>
      {open && (
        <>
          <path d="M872 1041 884 1034 902 1048 1100 1076V1094L1000 1078 905 1061 892 1061Z" fill="#1d181f" stroke="#1d181f" strokeWidth={4} strokeLinejoin="round" />
          <path d="M876 757Q960 728 1100 711V1078Q1000 1064 930 1052 L884 1036Z" fill="url(#head)" />
          <path d="M876 757Q960 728 1100 711V719Q965 736 890 759Z" fill="#7d6b68" />
        </>
      )}
      <polygon points={band(1036, 1026, 1059, 1041)} fill="#43322c" />
      <polygon points={band(1036, 1025, 1047, 1032)} fill="#93674a" />
      <polygon points={band(747, 763, 1034, 1021)} fill="url(#board)" />
      <g clipPath="url(#boardClip)"><rect x={-80} y={740} width={1160} height={300} filter="url(#grain)" opacity={.75} /></g>
      <polygon points={band(743, 759, 744.5, 760.5)} fill="#b07a55" />
      <polygon points={band(744, 760, 750, 765)} fill="#eee6e2" />
      <polygon points={band(1031, 1019, 1037, 1026)} fill="#c9c6cc" />
      {fret.slice(1).map((x, i) => <rect key={i} x={x - 5.5} y={sy(0, x) - 12} width={11} height={sy(5, x) - sy(0, x) + 30} fill="url(#fret)" />)}
      {!open && <rect x={FRET[0] - 5.5} y={766} width={11} height={250} fill="url(#fret)" />}
      {fret.slice(2).map((_, c) => c).filter((c) => INLAYS.includes(base + c)).map((c) => <circle key={c} cx={cellAt(fret, c) + 9} cy={891} r={19.5} fill="#e9e2dd" />)}
    </>
  );
});

type P = { shape?: Shape; since: number; until: number; plucks: Pluck[]; time: number; progress: number; brand: Brand;
  /** solo: trastes próprios, corda entortada pelo bend e marcadores por cima */
  fret?: number[]; bent?: { s: number; x: number; dy: number }[]; children?: ReactNode };

export const Neck = ({ shape, since, until, plucks, time, progress, brand, fret = FRET, bent = [], children }: P) => {
  const base = shape ? baseFret(shape) : 1;
  const open = base === 1;
  const end = open ? 876 : 1080;
  // deriva lenta de câmera: 25 px do início ao fim, qualquer que seja a duração
  const p = progress - 0.17;
  const sx = 1 + 0.037 * p, syy = 1 + 0.025 * p;
  // cada nota tocada acende a corda e apaga em ~0,3 s
  const glow = [0, 0, 0, 0, 0, 0];
  for (const k of plucks) {
    const dt = time - k.t;
    if (dt < -0.001 || dt > 1.2) continue;
    for (const s of k.s) glow[s] = Math.max(glow[s], k.v * Math.exp(-dt / 0.28));
  }
  const pop = 1 + 0.29 * Math.pow(Math.max(0, 1 - since / 5), 2);
  const vis = until <= 1 ? 0 : until === 2 ? 0.45 : 1;
  const barre = shape ? barreOf(shape) : null;

  return (
    <svg width={1080} height={1920} style={{ position: "absolute", overflow: "hidden" }} fontFamily="Montserrat">
      <defs><filter id="glow" x="-5%" y="-600%" width="110%" height="1300%" filterUnits="objectBoundingBox"><feGaussianBlur stdDeviation="4" /></filter></defs>
      <g transform={`translate(${-57.5 * p} ${-25.2 * p}) scale(${sx} ${syy})`} >
        <g style={{ filter: "drop-shadow(0 14px 18px rgba(0,0,0,.45))" }}><Wood open={open} base={base} fret={fret} /></g>
        {[0, 1, 2, 3, 4, 5].map((s) => {
          const w = WIDTH[s], g = glow[s];
          const b = bent.find((k) => k.s === s);
          const seg = [...(b ? [[-80, sy(s, -80), b.x, sy(s, b.x) + b.dy], [b.x, sy(s, b.x) + b.dy, end, sy(s, end)]] : [[-80, sy(s, -80), end, sy(s, end)]]), ...(open ? [HEAD[s]] : [])];
          return seg.map(([x1, y1, x2, y2], i) => (
            <g key={`${s}-${i}`} strokeWidth={w}>
              <polygon points={`${x1},${y1 + w * .3} ${x2},${y2 + w * .3} ${x2},${y2 + w * 1.1} ${x1},${y1 + w * 1.1}`} fill="#1a0b0c" opacity={.55} />
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={COLOR[s]} />
              <line x1={x1} y1={y1 - w * .12} x2={x2} y2={y2 - w * .12} stroke="#fff" strokeWidth={w * .4} opacity={.5} />
              {g > 0.02 && i <= (b ? 1 : 0) && (
                <>
                  <polygon points={`${x1},${y1 - w} ${x2},${y2 - w} ${x2},${y2 + w} ${x1},${y1 + w}`} fill="#fff4dc" opacity={g * .28} />
                  <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#fff" strokeWidth={w * (1 + .35 * g)} opacity={g} />
                </>
              )}
            </g>
          ));
        })}
        {open && (
          <>
            <polygon points="906,772 912,776 914,1030 876,1030 876,1019 911,1019" fill="#a87350" />
            <polygon points="873,757 878,755 906,755 911,1018 876,1019" fill="#e6e2df" />
            <polygon points="873,757 878,755 881,1019 876,1019" fill="#f6f3f1" />
          </>
        )}
        {!open && <text x={FRET[1] + 111} y={736} textAnchor="middle" fontWeight={900} fontSize={30} fill={brand.colors.capo}>{base}ª casa</text>}
        {shape && (
          <>
            <g opacity={vis}>
              {barre && (
                <line x1={cellX(barre.fret - base)} x2={cellX(barre.fret - base)} y1={sy(barre.from, cellX(barre.fret - base))} y2={sy(barre.to, cellX(barre.fret - base))}
                  stroke={brand.colors.dot} strokeWidth={40 * pop} strokeLinecap="round" opacity={.6} />
              )}
              {shape.frets.map((f, s) => {
                if (f <= 0) return null;
                const x = cellX(f - base), y = sy(s, x);
                return (
                  <g key={s} transform={`translate(${x} ${y}) scale(${pop})`}>
                    <circle r={31} fill={brand.colors.dot} opacity={.96} />
                    <circle r={23.5} fill="#2b9fa3" opacity={since < 5 ? 0.42 * since / 5 : .42} />
                    <line x1={-23} x2={23} strokeWidth={6} stroke="#fff" opacity={.16} />
                    {shape.fingers[s] > 0 && <text y={5} textAnchor="middle" fontWeight={900} fontSize={20} fill="#04090a">{shape.fingers[s]}</text>}
                  </g>
                );
              })}
            </g>
            {shape.frets.map((f, s) => f > 0 ? null : (
              <text key={s} x={open ? 954 : 1046} y={sy(s, 930) + (f < 0 ? 9 : 9)} textAnchor="middle" fontWeight={900} fontSize={f < 0 ? 30 : 34}
                fill={f < 0 ? brand.colors.mute : brand.colors.accent} style={{ filter: "drop-shadow(0 2px 3px rgba(0,0,0,.6))" }}>{f < 0 ? "x" : "o"}</text>
            ))}
          </>
        )}
        {children}
      </g>
    </svg>
  );
};

/** Pestana: o dedo 1 em mais de uma corda na mesma casa. */
const barreOf = ({ frets, fingers }: Shape) => {
  const on = frets.map((f, s) => ({ f, s })).filter(({ f, s }) => f > 0 && fingers[s] === 1);
  if (on.length < 2 || on.some((o) => o.f !== on[0].f)) return null;
  return { fret: on[0].f, from: on[0].s, to: on[on.length - 1].s };
};
