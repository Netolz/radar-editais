// O site fica em https://netolz.github.io/radar-editais/.
// Todo link e asset é montado a partir da base (ver src/lib/caminhos.ts).
import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://netolz.github.io",
  base: "/radar-editais",
  trailingSlash: "always",
});
