import { fitText } from "@remotion/layout-utils";
import { interpolate } from "remotion";
import type { Brand } from "../types";

const fit = (text: string, max: number, size: number, fontFamily: string, fontWeight: number) =>
  Math.min(size, fitText({ text: text || " ", withinWidth: max, fontFamily, fontWeight }).fontSize);

const shadow = "0 3px 10px rgba(0,0,0,.65)";

export const Header = ({ title, artist, brand }: { title: string; artist: string; brand: Brand }) => {
  const t = fit(title, 765, 80, "Oswald", 600);
  const a = fit(artist.toUpperCase(), 780, 44.5, "Oswald", 600);
  return (
    <>
      <div style={{ position: "absolute", left: 56, bottom: 1920 - 184 - t * 0.06, fontFamily: "Oswald", fontWeight: 600, fontSize: t, lineHeight: 1, color: "#fff", whiteSpace: "nowrap", textShadow: shadow }}>{title}</div>
      <div style={{ position: "absolute", left: 57, top: 199, height: 44, display: "flex", alignItems: "center", fontFamily: "Oswald", fontWeight: 600, fontSize: a, lineHeight: 1, letterSpacing: .6, color: brand.colors.accent, whiteSpace: "nowrap", textShadow: shadow }}>{artist.toUpperCase()}</div>
    </>
  );
};

export const Logo = ({ brand }: { brand: Brand }) => {
  const a = fit(brand.logo[0], 122, 60, "Bebas Neue", 400);
  const b = fit(brand.logo[1], 150, 46, "Permanent Marker", 400);
  return (
    <div style={{ position: "absolute", left: 846, width: 178, top: 112, textAlign: "center", lineHeight: 1 }}>
      <div style={{ fontFamily: "Bebas Neue", fontSize: a, color: "#fff" }}>{brand.logo[0]}</div>
      <div style={{ fontFamily: "Permanent Marker", fontSize: b, color: brand.colors.accent, marginTop: -a * 0.27, transform: "rotate(-3deg)" }}>{brand.logo[1]}</div>
    </div>
  );
};

/** Acorde atual (com "pop" de 5 quadros na troca) e o próximo. */
export const ChordCard = ({ name, next, since, brand }: { name: string; next?: string; since: number; brand: Brand }) => {
  const pop = 1 + 0.115 * Math.pow(Math.max(0, 1 - since / 5), 2);
  const size = fit(name, 350, 152, "Oswald", 700);
  const nsize = fit(next ?? "", 150, 64, "Oswald", 700);
  return (
    <div style={{ position: "absolute", left: 52, top: 250, width: 560, height: 190, boxSizing: "border-box", borderRadius: 18, border: `2px solid ${brand.colors.neon}`, background: "rgba(2,8,10,.93)", boxShadow: `0 0 16px ${brand.colors.neon}40` }}>
      <div style={{ position: "absolute", left: 32, top: -6, height: 186, display: "flex", alignItems: "center", fontFamily: "Oswald", fontWeight: 700, fontSize: size, lineHeight: 1, color: "#fff", whiteSpace: "nowrap", transform: `scale(${pop})`, textShadow: `0 0 14px ${brand.colors.neon}b0, 0 0 30px ${brand.colors.neon}60` }}>{name}</div>
      <div style={{ position: "absolute", right: 28, top: 34, fontFamily: "Oswald", fontWeight: 500, fontSize: 24, lineHeight: 1, letterSpacing: 2, marginRight: -2, color: "#8d8f90" }}>PRÓXIMO</div>
      <div style={{ position: "absolute", right: 28, top: 65, height: 64, display: "flex", alignItems: "center", fontFamily: "Oswald", fontWeight: 700, fontSize: nsize, lineHeight: 1, color: brand.colors.accent, whiteSpace: "nowrap" }}>{next ?? ""}</div>
    </div>
  );
};

export const Cta = ({ brand, frame }: { brand: Brand; frame: number }) => {
  if (!brand.cta) return null;
  const c = brand.cta;
  const enter = (i: number) => {
    const p = interpolate(frame, [4 + i * 4, 11 + i * 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return { opacity: p, transform: `translateY(${(1 - p) * 10}px)` };
  };
  // botão "respira" a cada 36 quadros
  const pulse = 1 + 0.016 * (1 - Math.cos((Math.max(0, frame - 26) / 36) * Math.PI * 2));
  const base = { position: "absolute", left: 56, fontFamily: "Oswald", fontWeight: 500, lineHeight: 1, whiteSpace: "nowrap", textShadow: shadow } as const;
  const glow = `0 0 14px ${brand.colors.accent}70`;
  return (
    <>
      <div style={{ ...base, top: 461, fontSize: 31, color: "#fff", ...enter(0) }}>{c.line1}</div>
      <div style={{ ...base, top: 493, fontSize: 35, color: brand.colors.accent, textShadow: glow, ...enter(1) }}>{c.line2}</div>
      <div style={{ ...base, top: 535, fontSize: 25, color: "#fff", ...enter(2) }}>
        {c.pricePrefix} <span style={{ fontSize: 38, color: brand.colors.accent, textShadow: glow }}>{c.price}</span>
      </div>
      <div style={{ position: "absolute", left: 56, top: 586, ...enter(3) }}>
        <div style={{ height: 34, padding: "0 15px 0 14px", borderRadius: 17, background: brand.colors.accent, display: "flex", alignItems: "center", gap: 9, fontFamily: "Montserrat", fontWeight: 900, fontSize: 17.2, color: "#061012", whiteSpace: "nowrap", boxShadow: `0 0 14px ${brand.colors.accent}70`, transform: `scale(${pulse})`, transformOrigin: "left center" }}>
          <svg width="9" height="12"><path d="M0 0 9 6 0 12Z" fill="#061012" /></svg>{c.button}
        </div>
      </div>
    </>
  );
};
