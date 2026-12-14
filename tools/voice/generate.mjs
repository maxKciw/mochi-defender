// Erzeugt alle Sprüche aus app/src/voice.ts mit Gradiums Phonon (läuft lokal, ohne Netz und
// ohne API-Key) und legt sie als .m4a in app/assets/voice ab. Schreibt app/src/voiceClips.ts.
//
// Aufruf:  node --experimental-strip-types tools/voice/generate.mjs <paket-ordner>
// Der Paket-Ordner kommt aus build-pack.sh. Braucht Google Chrome und afconvert (macOS).

import { createServer } from "node:http";
import { spawn, execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createReadStream, existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "../..");
const pack = resolve(process.argv[2] ?? "");
if (!process.argv[2] || !existsSync(join(pack, "model.q8.gguf"))) {
  console.error("Paket-Ordner fehlt oder ist unvollständig (siehe build-pack.sh).");
  process.exit(1);
}
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const { PHRASES } = await import(join(root, "app/src/voice.ts"));
export const clipId = (text) => createHash("sha1").update(text).digest("hex").slice(0, 10);
// So geschrieben spricht die Stimme den Namen richtig aus. Der Text in der App bleibt "Mochi".
const spoken = (text) => text.replaceAll("Mochi", "Motschi");
const phrases = [...new Set(Object.values(PHRASES).flat())].map((text) => ({ id: clipId(text), text, spoken: spoken(text) }));

const outDir = join(root, "app/assets/voice");
const wavDir = mkdtempSync(join(tmpdir(), "mochi-wav-"));
mkdirSync(outDir, { recursive: true });

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json" };
const body = (req) => new Promise((ok) => { const parts = []; req.on("data", (c) => parts.push(c)); req.on("end", () => ok(Buffer.concat(parts))); });

let finish;
const finished = new Promise((ok, fail) => { finish = { ok, fail }; });
const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (req.method === "POST") {
    const data = await body(req);
    if (path.startsWith("/clip/")) writeFileSync(join(wavDir, `${path.slice(6).replace(/[^a-f0-9]/g, "")}.wav`), data);
    else if (path === "/log") console.log(data.toString());
    else if (path === "/done") finish.ok();
    else if (path === "/fail") finish.fail(new Error(data.toString()));
    return res.end("ok");
  }
  if (path === "/phrases.json") return res.end(JSON.stringify(phrases));
  const name = path.slice(1).replace(/[^A-Za-z0-9._-]/g, "");
  const file = name === "gen.html" ? join(here, name) : join(pack, name);
  if (!name || !existsSync(file)) { res.statusCode = 404; return res.end(); }
  res.setHeader("content-type", TYPES[name.slice(name.lastIndexOf("."))] ?? "application/octet-stream");
  if (req.method === "HEAD") return res.end();
  createReadStream(file).pipe(res);
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const { port } = server.address();

const profile = mkdtempSync(join(tmpdir(), "mochi-chrome-"));
const chrome = spawn(CHROME, ["--headless=new", `--user-data-dir=${profile}`, "--no-first-run", "--disable-gpu", `http://127.0.0.1:${port}/gen.html`], { stdio: "ignore" });
const timeout = setTimeout(() => finish.fail(new Error("Zeitüberschreitung nach 10 Minuten")), 600_000);
let failed = null;
try { await finished; } catch (e) { failed = e; }
clearTimeout(timeout);
chrome.kill();
server.close();
if (failed) { console.error(String(failed.message)); process.exit(1); }

for (const { id } of phrases)
  execFileSync("afconvert", ["-f", "m4af", "-d", "aac", "-b", "64000", join(wavDir, `${id}.wav`), join(outDir, `${id}.m4a`)]);
const keep = new Set(phrases.map((p) => `${p.id}.m4a`));
for (const f of readdirSync(outDir)) if (f.endsWith(".m4a") && !keep.has(f)) rmSync(join(outDir, f));
rmSync(wavDir, { recursive: true, force: true });
rmSync(profile, { recursive: true, force: true });

const lines = phrases.map((p) => `  ${JSON.stringify(p.text)}: require("../assets/voice/${p.id}.m4a"),`);
writeFileSync(
  join(root, "app/src/voiceClips.ts"),
  `// Erzeugt von tools/voice/generate.mjs. Nicht von Hand ändern.\n// Stimme: Gradium Phonon (gradium/phonon-40m-de, CC BY-NC 4.0).\n\nexport const CLIPS: Record<string, number> = {\n${lines.join("\n")}\n};\n`,
);
console.log(`${phrases.length} Sprüche in app/assets/voice`);
