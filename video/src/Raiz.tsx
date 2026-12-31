import { loadFont } from "@remotion/fonts";
import { Composition, staticFile } from "remotion";

import { Radar } from "./Radar";

loadFont({ family: "Archivo", url: staticFile("fontes/archivo.woff2"), weight: "400 800", stretch: "100% 125%" });

export const Raiz = () => (
  <Composition id="Radar" component={Radar} width={1280} height={720} fps={30} durationInFrames={380} />
);
