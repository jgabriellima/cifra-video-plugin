import type { Shape } from "./types";
/** Primeira casa mostrada: 1 quando tudo cabe nas 4 primeiras casas. */
export const baseFret = ({ frets }: Shape) => {
  const on = frets.filter((f) => f > 0);
  return !on.length || Math.max(...on) <= 4 ? 1 : Math.min(...on);
};
