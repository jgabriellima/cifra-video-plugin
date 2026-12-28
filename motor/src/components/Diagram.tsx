import type { Brand, Shape, Song } from "../types";
import { baseFret } from "../shape";

export const Strum = ({ pattern, brand }: { pattern: Song["strum"]; brand: Brand }) => {
  const step = Math.min(38, 266 / Math.max(1, pattern.length - 1));
  const x0 = 865 - (step * (pattern.length - 1)) / 2;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute" }}>
      <text x={864} y={321} textAnchor="middle" fontFamily="Montserrat" fontWeight={800} fontSize={22} letterSpacing={2.6} fill={brand.colors.accent}>LEVADA</text>
      <g style={{ filter: `drop-shadow(0 0 7px ${brand.colors.accent}70)` }}>
        {pattern.map((d, i) => (
          <path key={i} fill="#fff" d="M-4.5-23.5H4.5V7H12L0 23.5-12 7H-4.5Z" transform={`translate(${x0 + i * step} 366) scale(1 ${d === "D" ? 1 : -1})`} />
        ))}
      </g>
    </svg>
  );
};

const X = (cell: number) => 985 - 63 * cell; // linha do traste; pestana à direita
const Y = (s: number) => 464 + 26 * s;

export const Diagram = ({ name, shape, capo, brand }: { name: string; shape?: Shape; capo: number; brand: Brand }) => {
  const base = shape ? baseFret(shape) : 1;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute" }} fontFamily="Montserrat">
      <text x={734} y={446} fontWeight={800} fontSize={26} fill={brand.colors.accent}>{name}</text>
      <g stroke="#fff" strokeWidth={2}>
        {[0, 1, 2, 3, 4, 5].map((s) => <line key={s} x1={733} x2={986} y1={Y(s)} y2={Y(s)} />)}
        {[1, 2, 3, 4].map((c) => <line key={c} x1={X(c) + 1} x2={X(c) + 1} y1={463} y2={595} />)}
        <line x1={986} x2={986} y1={463} y2={595} strokeWidth={base === 1 ? 6 : 2} />
      </g>
      {["E", "A", "D", "G", "B", "e"].map((n, s) => <text key={n} x={1004} y={Y(s) + 7} textAnchor="middle" fontWeight={800} fontSize={19} fill="#fff">{n}</text>)}
      {base > 1 && <text x={954} y={452} textAnchor="middle" fontWeight={800} fontSize={18} fill={brand.colors.capo}>{base}ª</text>}
      {shape?.frets.map((f, s) =>
        f < 0 ? <path key={s} d={`M713 ${Y(s) - 4}l9 8m0-8l-9 8`} stroke="#fff" strokeWidth={3} />
        : f === 0 ? <circle key={s} cx={718} cy={Y(s)} r={7.5} fill="none" stroke="#fff" strokeWidth={2.4} />
        : <circle key={s} cx={X(f - base) - 31.5} cy={Y(s)} r={11} fill={brand.colors.accent} />)}
      {capo > 0 && <text x={860} y={646} textAnchor="middle" fontWeight={800} fontSize={22} letterSpacing={.95} fill={brand.colors.capo}>CAPOTRASTE NA {capo}ª CASA</text>}
    </svg>
  );
};
