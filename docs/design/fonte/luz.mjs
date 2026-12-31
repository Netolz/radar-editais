// Tira a foto do meio-disco aceso: node docs/design/fonte/luz.mjs [caminho do Chrome]
// Usa o mesmo desenho da abertura (site/src/lib/luz.ts) e grava site/src/luz.avif.
// A foto tem 2,6 raios de largura, 1,2 acima do horizonte e 0,5 abaixo.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire, stripTypeScriptTypes } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const site = new URL("../../../site/", import.meta.url);
const sharp = createRequire(site)("sharp");
const { distancia } = await import(new URL("src/lib/radar.ts", site));
const chrome = process.argv[2] ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";

const R = 640;
const [w, h] = [2.6 * R, 1.7 * R];
const luz = stripTypeScriptTypes(readFileSync(new URL("src/lib/luz.ts", site), "utf8")).replace("export function", "function");
const pagina = `<!doctype html><style>
  body { margin: 0 } canvas { display: block; width: ${w}px; height: ${h}px }
  i { position: absolute; left: ${w / 2 - 0.17 * R}px; top: ${1.03 * R}px; width: ${0.34 * R}px; height: ${0.17 * R}px;
    border-radius: 99rem 99rem 0 0; background: radial-gradient(120% 120% at 50% 8%, #ffd9e3, #ff9db8 48%, #f27fa0);
    box-shadow: inset 0 1px 1px rgb(255 255 255 / .8) }
</style><canvas></canvas><i></i><script type="module">${luz}
  const desenhar = acender(document.querySelector("canvas"), ${JSON.stringify([180, 90, 30, 7].map(distancia))});
  desenhar({ largura: ${w}, altura: ${h}, nitidez: 1, x: ${w / 2}, y: ${1.2 * R}, raio: ${R}, giro: 0, longe: -9, varre: 180, onda: [9, 0], luz: [-0.55, 1.35], texto: -9 });
</script>`;
const pasta = mkdtempSync(join(tmpdir(), "luz-"));
writeFileSync(join(pasta, "luz.html"), pagina);
execFileSync(chrome, [
  "--headless=new", "--hide-scrollbars", `--window-size=${w},${h}`, "--virtual-time-budget=4000",
  `--screenshot=${join(pasta, "luz.png")}`, pathToFileURL(join(pasta, "luz.html")).href,
], { stdio: "ignore" });
const { size } = await sharp(join(pasta, "luz.png")).avif({ quality: 74, effort: 7 }).toFile(new URL("src/luz.avif", site).pathname.replace(/^\/(\w:)/, "$1"));
console.log(`site/src/luz.avif: ${w} x ${h}, ${Math.round(size / 1024)} KB`);
