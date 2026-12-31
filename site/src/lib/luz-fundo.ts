// Desenha a luz do radar fora da linha principal da página: preparar a placa de vídeo leva
// até 0,7 s, e aqui essa espera não prende o clique, a rolagem nem o texto.
import { acender, type Cena } from "./luz";

let desenhar: ((c: Cena) => void) | undefined;
let cena: Cena | undefined;

onmessage = ({ data }: MessageEvent<Cena | { canvas: OffscreenCanvas; placas: number[] }>) => {
  if ("canvas" in data) {
    data.canvas.addEventListener("webglcontextlost", () => postMessage(false));
    desenhar = acender(data.canvas, data.placas);
    return postMessage(!!desenhar);
  }
  // Só a cena mais nova interessa: se a placa atrasar, as antigas não fazem fila
  if (!cena) {
    requestAnimationFrame(() => {
      desenhar?.(cena!);
      cena = undefined;
    });
  }
  cena = data;
};
