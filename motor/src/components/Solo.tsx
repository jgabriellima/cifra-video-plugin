import type { Brand, Solo, SoloNote } from "../types";
import { Neck, cellAt, sy } from "./Neck";

// trastes mais juntos que os da cifra: a 5ª casa precisa caber na tela
const FRET = [875, 690, 515, 350, 194, 47, -92];
const NAMES = ["Mi grave", "Lá", "Ré", "Sol", "Si", "Mi agudo"];
const FINGERS = ["", "indicador", "médio", "anelar", "mínimo"];
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => { const c = clamp(x); return c * c * (3 - 2 * c); };

const tone = (st: number) => (st === 1 ? "½ tom" : st === 2 ? "1 tom" : `${st / 2} tom`.replace(".", ","));
const howTo = (n: SoloNote): [string, string] => {
  const fg = [...new Set(n.fg.filter(Boolean))].map((k) => `${k} (${FINGERS[k]})`).join(" e ");
  const w = n.fg.filter(Boolean).length > 1 && new Set(n.fg).size > 1 ? "dedos" : "dedo";
  const both = n.s.length > 1;
  const vib = n.vib ? " e balance a corda" : "";
  if (n.kind === "slide" && both) return ["SLIDE EM DUAS CORDAS", `Deslize as duas juntas, duas casas ${n.f[0] > n.from![0] ? "para cima" : "de volta"}`];
  if (n.kind === "slide") return ["SLIDE", `Toque na casa ${n.from![0]} e deslize até a ${n.f[0]} sem soltar`];
  if (n.kind === "bend" && !n.bend![1]) return ["BEND E SOLTE", "Palhete com a corda já empurrada e deixe voltar"];
  if (n.kind === "bend") return [`BEND DE ${tone(n.bend![1]).toUpperCase()}`, `Empurre a corda para cima com o ${w} ${fg}${vib}`];
  if (n.kind === "release") return ["RELEASE", "Volte a corda ao lugar, sem palhetar"];
  if (n.kind === "hammer") return ["HAMMER-ON", `Martele a casa ${n.f[0]} com o ${w} ${fg}, sem palhetar`];
  if (n.kind === "pull") return ["PULL-OFF", n.f[0] ? `Puxe o dedo e deixe soar a casa ${n.f[0]}` : "Puxe o dedo e deixe soar a corda solta"];
  if (n.f.every((f) => f === 0)) return [both ? "CORDAS SOLTAS" : "CORDA SOLTA", `Palhete ${both ? "as cordas" : "a corda"} ${n.s.map((s) => NAMES[s]).join(" e ")}`];
  if (n.vib) return ["VIBRATO", `Segure com o ${w} ${fg} e balance a corda`];
  return [both ? "DUAS CORDAS JUNTAS" : "PALHETE", `Casa ${n.f[0]}, ${w} ${fg}`];
};

const SPEED = 270; // px por segundo de música na tablatura
const HEAD = 300; // x da nota atual
const Y = (s: number) => 1160 + (5 - s) * 46; // tablatura: Mi agudo em cima

const Tab = ({ notes, now, cur, brand }: { notes: SoloNote[]; now: number; cur: number; brand: Brand }) => {
  const X = (t: number) => HEAD + (t - now) * SPEED;
  const c = brand.colors;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute" }} fontFamily="Montserrat" fontWeight={800}>
      <defs>
        <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stopColor="#000" /><stop offset=".1" stopColor="#fff" /><stop offset=".9" stopColor="#fff" /><stop offset="1" stopColor="#000" /></linearGradient>
        <mask id="fade"><rect x={70} y={1060} width={1010} height={380} fill="url(#edge)" /></mask>
      </defs>
      <rect x={30} y={1090} width={1020} height={345} rx={18} fill="rgba(2,8,10,.86)" stroke={c.neon} strokeWidth={2} strokeOpacity={.55} />
      {[0, 1, 2, 3, 4, 5].map((s) => (
        <g key={s}>
          <line x1={84} x2={1036} y1={Y(s)} y2={Y(s)} stroke="#fff" strokeOpacity={.38} strokeWidth={2} />
          <text x={58} y={Y(s) + 8} textAnchor="middle" fontSize={22} fill={c.accent}>{["E", "A", "D", "G", "B", "e"][s]}</text>
        </g>
      ))}
      <rect x={HEAD - 27} y={1134} width={54} height={282} rx={14} fill={c.accent} opacity={.2} />
      <g mask="url(#fade)">
        {notes.map((n, i) => {
          const x = X(n.t);
          if (x < -200 || x > 1250) return null;
          const on = i === cur, col = on ? c.accent : i < cur ? "rgba(255,255,255,.42)" : "#fff";
          const top = Math.min(...n.s.map(Y));
          const prev = notes[i - 1];
          // o arco começa depois do símbolo da nota anterior (seta do bend, texto do slide)
          const px = prev && X(prev.t) + (prev.kind === "slide" ? 36 : prev.bend && !prev.bend[1] ? 44 : 0);
          return (
            <g key={i}>
              {(n.kind === "hammer" || n.kind === "pull" || n.kind === "release") && prev && (
                <g>
                  <path d={`M${px + 8} ${top - 21}Q${(px + x) / 2} ${top - 42} ${x - 8} ${top - 21}`} fill="none" stroke={col} strokeWidth={3} />
                  <text x={(px + x) / 2} y={top - 36} textAnchor="middle" fontSize={18} fill={col}>{n.kind === "hammer" ? "H" : n.kind === "pull" ? "P" : "R"}</text>
                </g>
              )}
              {n.kind === "bend" && (
                <g stroke={col} fill="none" strokeWidth={3}>
                  {n.bend![1] ? (
                    <>
                      <path d={`M${x + 18} ${top - 4}Q${x + 38} ${top - 6} ${x + 38} ${top - 34}`} />
                      <path d={`M${x + 30} ${top - 30}L${x + 38} ${top - 44}L${x + 46} ${top - 30}Z`} fill={col} stroke="none" />
                    </>
                  ) : (
                    <>
                      <path d={`M${x} ${top - 20}V${top - 42}Q${x + 38} ${top - 46} ${x + 38} ${top - 18}`} />
                      <path d={`M${x + 30} ${top - 20}L${x + 38} ${top - 6}L${x + 46} ${top - 20}Z`} fill={col} stroke="none" />
                    </>
                  )}
                  <text x={x + 38} y={top - 49} textAnchor="middle" fontSize={20} fill={col} stroke="none">{Math.max(...n.bend!) === 1 ? "½" : Math.max(...n.bend!) / 2}</text>
                </g>
              )}
              {n.vib && <path d={`M${x + (n.kind === "bend" ? 54 : 20)} ${top - 24}q6 -10 12 0t12 0t12 0t12 0`} fill="none" stroke={col} strokeWidth={3.5} />}
              {n.s.map((s, k) => {
                const from = n.kind === "slide" ? n.from![k] : null;
                const txt = n.kind === "release" ? `(${n.f[k]})` : from === null ? `${n.f[k]}` : `${from}${n.f[k] > from ? "/" : "\\"}${n.f[k]}`;
                const w = 14 + txt.length * 16;
                return (
                  <g key={s}>
                    <rect x={x - 15} y={Y(s) - 18} width={w} height={36} rx={9} fill={on ? c.accent : "#071013"} />
                    <text x={x - 15 + w / 2} y={Y(s) + 11} textAnchor="middle" fontWeight={900} fontSize={30} fill={on ? "#04090a" : col}>{txt}</text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </g>
    </svg>
  );
};

/** Vídeo de solo: nota atual, braço com a próxima posição, tablatura rolando e como tocar. */
export const SoloView = ({ solo, time, progress, brand }: { solo: Solo; time: number; progress: number; brand: Brand }) => {
  const { notes, sections } = solo;
  const sec = [...sections].reverse().find((x) => x.t <= time) ?? sections[0];
  const now = (time - sec.t) * sec.rate; // tempo dentro da música
  let cur = -1;
  notes.forEach((n, i) => { if (n.t <= now + 0.017 * sec.rate) cur = i; });
  const n = notes[cur], next = notes[cur + 1];
  const dt = n ? now - n.t : 0;
  const sounding = !!n && dt < n.d + 0.05;
  const mv = n ? ease(dt / (n.move ?? 0.12)) : 0;
  const c = brand.colors;

  // bend: a corda sobe na direção das graves; vibrato: oscila em torno da posição
  let push = 0;
  if (n && sounding) {
    if (n.bend) push = n.bend[0] + (n.bend[1] - n.bend[0]) * mv;
    if (n.vib && dt > 0.18) push += 0.35 * Math.sin((time - n.t) * 34);
  }
  const fx = (n: SoloNote, k: number) => {
    const at = (f: number) => cellAt(FRET, f - 1);
    return n.kind === "slide" ? at(n.from![k]) + (at(n.f[k]) - at(n.from![k])) * mv : at(n.f[k]);
  };
  const dy = -push * 21;
  const bent = n && push ? n.s.map((s, k) => ({ s, k })).filter(({ k }) => n.f[k] > 0).map(({ s, k }) => ({ s, x: fx(n, k), dy })) : [];
  const plucks = notes.filter((x) => x.t <= now && now - x.t < 1.2).map((x) => ({ t: time - (now - x.t) / sec.rate, s: x.s, v: 1 }));
  const [title, tip] = n && sounding ? howTo(n) : next ? ["PREPARE", `Próxima: corda ${next.s.map((s) => NAMES[s]).join(" e ")}, casa ${(next.from ?? next.f)[0]}`] : ["", ""];
  const cell = (label: string, value: string, x: number, size = 92) => (
    <div style={{ position: "absolute", left: x, top: 24, width: 165, textAlign: "center", fontFamily: "Oswald", lineHeight: 1 }}>
      <div style={{ fontWeight: 500, fontSize: 24, letterSpacing: 2, color: "#8d8f90" }}>{label}</div>
      <div style={{ height: 112, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: size, color: "#fff", whiteSpace: "nowrap", textShadow: `0 0 14px ${c.neon}b0` }}>{value}</div>
    </div>
  );
  const uniq = (a: (string | number)[]) => [...new Set(a)].join("·");

  return (
    <>
      <div style={{ position: "absolute", left: 52, top: 250, width: 620, height: 190, boxSizing: "border-box", borderRadius: 18, border: `2px solid ${c.neon}`, background: "rgba(2,8,10,.93)", boxShadow: `0 0 16px ${c.neon}40` }}>
        {cell("CORDA", n ? uniq(n.s.map((s) => "EADGBe"[s])) : "–", 30)}
        {cell("CASA", n ? uniq(n.f) : "–", 225)}
        {cell("DEDO", n ? (n.fg.some(Boolean) ? uniq(n.fg.filter(Boolean)) : "solta") : "–", 420, n && !n.fg.some(Boolean) ? 54 : 92)}
      </div>
      <div style={{ position: "absolute", left: 720, width: 320, top: 276, textAlign: "center", lineHeight: 1 }}>
        <div style={{ fontFamily: "Montserrat", fontWeight: 800, fontSize: 22, letterSpacing: 2.6, color: c.accent }}>VELOCIDADE</div>
        <div style={{ fontFamily: "Oswald", fontWeight: 700, fontSize: 72, color: sec.rate < 1 ? c.capo : "#fff", marginTop: 16, textShadow: "0 3px 10px rgba(0,0,0,.65)" }}>{sec.label}</div>
      </div>
      <Neck since={99} until={Infinity} plucks={plucks} time={time} progress={progress} brand={brand} fret={FRET} bent={bent}>
        {[1, 2, 3, 4, 5].map((f) => <text key={`c${f}`} x={cellAt(FRET, f - 1)} y={732} textAnchor="middle" fontWeight={800} fontSize={26} fill="rgba(255,255,255,.65)">{f}ª</text>)}
        {next && next.s.map((s, k) => {
          const f = (next.from ?? next.f)[k];
          const x = f > 0 ? cellAt(FRET, f - 1) : 954;
          return (
            <g key={`n${s}`} transform={`translate(${x} ${sy(s, x)})`} opacity={.75}>
              <circle r={f > 0 ? 29 : 17} fill="rgba(4,9,10,.45)" stroke="#fff" strokeWidth={4} strokeDasharray="9 7" />
              {f > 0 && <text y={7} textAnchor="middle" fontWeight={900} fontSize={20} fill="#fff">{next.fg[k]}</text>}
            </g>
          );
        })}
        {n && sounding && n.s.map((s, k) => {
          const f = n.f[k];
          if (f === 0) return <circle key={s} cx={954} cy={sy(s, 954)} r={20} fill="none" stroke={c.dot} strokeWidth={8} />;
          const x = fx(n, k), pop = 1 + 0.29 * Math.pow(1 - clamp(dt / 0.16), 2);
          return (
            <g key={s} transform={`translate(${x} ${sy(s, x) + dy}) scale(${pop})`}>
              <circle r={33} fill={c.dot} />
              <text y={9} textAnchor="middle" fontWeight={900} fontSize={27} fill="#04090a">{n.fg[k]}</text>
            </g>
          );
        })}
      </Neck>
      <Tab notes={notes} now={now} cur={cur} brand={brand} />
      <div style={{ position: "absolute", top: 1468, left: 40, width: 1000, textAlign: "center", fontFamily: "Montserrat", textShadow: "0 3px 10px rgba(0,0,0,.75)" }}>
        <div style={{ fontFamily: "Oswald", fontWeight: 700, fontSize: 56, lineHeight: 1.15, color: c.accent }}>{title}</div>
        <div style={{ fontWeight: 800, fontSize: 32, lineHeight: 1.3, color: "#fff" }}>{tip}</div>
      </div>
      <div style={{ position: "absolute", top: 1640, left: 0, width: 1080, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 22, color: "rgba(255,255,255,.6)" }}>
        1 indicador · 2 médio · 3 anelar · 4 mínimo
      </div>
    </>
  );
};
