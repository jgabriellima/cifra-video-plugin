export type Shape = {
  /** 6 cordas, do Mi grave ao mi agudo: -1 = abafada, 0 = solta */
  frets: number[];
  fingers: number[];
};
export type Chord = { t: number; name: string };
/** at = posição do caractere da letra sobre o qual o acorde fica; i = índice em chords */
export type LineChord = { at: number; name: string; i: number };
export type Line = { text: string; chords: LineChord[] };
export type Block = { t: number; lines: Line[] };
export type Pluck = { t: number; s: number[]; v: number };
export type Brand = {
  logo: [string, string];
  cta: { line1: string; line2: string; pricePrefix: string; price: string; button: string } | null;
  colors: { accent: string; neon: string; dot: string; capo: string; mute: string };
  /** imagem em public/ para trocar o palco; null = palco desenhado em código */
  background: string | null;
};
/** Uma nota (ou notas juntas) do solo. Tempos em segundos do áudio na velocidade normal. */
export type SoloNote = {
  t: number;
  d: number;
  /** cordas (0 = Mi grave), casas e dedos, na mesma ordem */
  s: number[];
  f: number[];
  fg: number[];
  kind: "pick" | "slide" | "hammer" | "pull" | "bend" | "release";
  /** slide: casa de partida de cada corda */
  from?: number[];
  /** bend e release: semitons no início e no fim do movimento */
  bend?: [number, number];
  /** duração do movimento (slide, bend, release) */
  move?: number;
  vib?: boolean;
};
/** O mesmo solo tocado mais de uma vez: `t` no vídeo, `rate` = velocidade. */
export type SoloSection = { t: number; rate: number; label: string };
export type Solo = { notes: SoloNote[]; sections: SoloSection[] };
export type Song = {
  title: string;
  artist: string;
  audio: string;
  duration: number;
  capo: number;
  strum: ("D" | "U")[];
  chords: Chord[];
  shapes: Record<string, Shape>;
  blocks: Block[];
  plucks: Pluck[];
  /** presente = vídeo de solo (tablatura) em vez de cifra */
  solo?: Solo;
  brand?: Partial<Brand>;
};
