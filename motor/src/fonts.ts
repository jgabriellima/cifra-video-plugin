import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";
const f = (family: string, file: string, weight: string) =>
  loadFont({ family, url: staticFile(`fonts/${file}-latin-${weight}-normal.woff2`), weight });
export const fontsReady = Promise.all([
  f("Oswald", "oswald", "500"), f("Oswald", "oswald", "600"), f("Oswald", "oswald", "700"),
  f("Montserrat", "montserrat", "700"), f("Montserrat", "montserrat", "800"), f("Montserrat", "montserrat", "900"),
  f("Bebas Neue", "bebas-neue", "400"), f("Permanent Marker", "permanent-marker", "400"),
]);
