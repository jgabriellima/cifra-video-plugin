// quadros <slug> 2 8 14.5  -> out/<slug>.quadros.png: os instantes pedidos (em segundos), lado a lado, sem renderizar o vídeo
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
const [slug, ...ts] = process.argv.slice(2);
if (!slug || !ts.length || ts.length > 6 || !ts.every((t) => Number(t) >= 0)) { console.error("Uso: quadros <slug> <segundos> [...], até 6"); process.exit(1); }
if (!existsSync(`public/songs/${slug}/song.json`)) { console.error(`Não achei public/songs/${slug}/song.json`); process.exit(1); }
const dir = mkdtempSync(join(tmpdir(), "quadros-"));
const run = (c, a) => { const r = spawnSync(c, a, { encoding: "utf8" }); if (r.status) { console.error((r.stderr || r.stdout || String(r.error)).slice(-1500)); rmSync(dir, { recursive: true }); process.exit(1); } };
const props = join(dir, "props.json"), out = `out/${slug}.quadros.png`;
writeFileSync(props, JSON.stringify({ slug, song: null }));
run("npx", ["remotion", "bundle", "src/index.ts", "--out-dir", join(dir, "b")]);
const pngs = ts.map((t, i) => { const f = join(dir, `${i}.png`); run("npx", ["remotion", "still", join(dir, "b"), "CifraVideo", f, `--frame=${Math.round(t * 30)}`, "--scale=0.4", `--props=${props}`]); return f; });
run("ffmpeg", ["-v", "error", "-y", ...pngs.flatMap((f) => ["-i", f]), ...(pngs.length > 1 ? ["-filter_complex", `hstack=${pngs.length}`] : []), "-update", "1", "-frames:v", "1", out]);
rmSync(dir, { recursive: true });
console.log(out);
