// npm run render -- <slug>   (sem slug: renderiza todas as músicas)
import { existsSync, readdirSync, writeFileSync, mkdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
const [slug, ...extra] = process.argv.slice(2);
const all = readdirSync("public/songs").filter((s) => existsSync(`public/songs/${s}/song.json`));
if (slug && !all.includes(slug)) { console.error(`Não achei "${slug}". Músicas: ${all.join(", ")}`); process.exit(1); }
mkdirSync("out", { recursive: true });
for (const s of slug ? [slug] : all) {
  const props = `out/.${s}.props.json`;
  writeFileSync(props, JSON.stringify({ slug: s, song: null }));
  const r = spawnSync("npx", ["remotion", "render", "src/index.ts", "CifraVideo", `out/${s}.mp4`, `--props=${props}`, "--crf=18", "--concurrency=6", ...extra], { stdio: "inherit" });
  if (r.status) process.exit(r.status);
}
