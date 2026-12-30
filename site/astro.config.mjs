// O site fica em https://netolz.github.io/radar-editais/.
// Todo link e asset é montado a partir da base (ver src/lib/caminhos.ts).
import { defineConfig, fontProviders } from "astro/config";

export default defineConfig({
  site: "https://netolz.github.io",
  base: "/radar-editais",
  trailingSlash: "always",
  // Arquivo no próprio site: quem visita não faz pedido a nenhum serviço de fora.
  fonts: [
    {
      name: "Archivo",
      cssVariable: "--fonte",
      provider: fontProviders.local(),
      fallbacks: ["Arial", "sans-serif"],
      options: {
        variants: [
          { src: ["./src/fontes/archivo.woff2"], weight: "400 800", style: "normal", stretch: "100% 125%" },
        ],
      },
    },
  ],
});
