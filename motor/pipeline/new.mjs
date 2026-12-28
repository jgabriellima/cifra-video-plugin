// npm run new -- --audio musica.mp3 --title "..." --artist "..." [--cifra cifras/x.txt] [--start 30 --end 60] [--capo 1] [--render]
import { spawnSync } from "node:child_process";
const args = process.argv.slice(2);
const render = args.includes("--render");
const rest = args.filter((a) => a !== "--render");
const val = (k) => { const i = rest.indexOf(k); return i < 0 ? null : rest[i + 1]; };
if (!val("--audio") || !val("--title") || !val("--artist")) {
  console.error('Uso: npm run new -- --audio musica.mp3 --title "Título" --artist "Artista" [--cifra cifra.txt] [--start 0 --end 30] [--capo N] [--strum "D U U D"] [--render]');
  process.exit(1);
}
let slug = val("--slug");
if (!slug) {
  slug = val("--title").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  rest.push("--slug", slug);
}
const run = (c, a) => { const r = spawnSync(c, a, { stdio: "inherit" }); if (r.status) process.exit(r.status); };
run(".venv/bin/python", ["pipeline/analyze.py", ...rest]);
if (render) run("node", ["pipeline/render.mjs", slug]);
else console.log(`\nConfira public/songs/${slug}/song.json e depois: npm run render -- ${slug}`);
