// A luz do radar: as faixas viram placas de vidro acesas pelo "hoje", com o reflexo
// delas no chão. Só o fundo; pontos, textos e botões continuam sendo HTML. Se o
// aparelho não tiver placa de vídeo, fica a foto da mesma cena (src/luz.avif, que também
// ilumina as outras páginas e sai de docs/design/fonte/luz.mjs).
export interface Cena {
  /** tamanho do canvas em pixels do CSS, e quantos pixels da tela cabem em cada um */
  largura: number;
  altura: number;
  nitidez: number;
  /** centro do meio-disco e raio, em pixels do CSS, a partir do canto de cima do canvas */
  x: number;
  y: number;
  raio: number;
  /** ponto apontado: abertura em graus (0 é para cima) e distância em raios */
  giro: number;
  longe: number;
  /** ponta do facho da entrada, em graus; em 180 ele está abaixo do horizonte */
  varre: number;
  /** raio da onda e força dela, de 0 a 1 */
  onda: [number, number];
  /** de onde vem a luz de fora, em raios a partir do centro */
  luz: [number, number];
  /** até onde vai a coluna de texto, em raios: dali para a esquerda a luz se acalma */
  texto: number;
}

const DESENHO = `#version 300 es
precision highp float;
uniform vec3 disco;   // centro (de baixo para cima) e raio, em pixels
uniform vec4 placas;  // raio de cada placa, de fora para dentro
uniform vec2 mira;    // giro (0 é para cima) e distância do edital apontado
uniform float varre;
uniform vec2 onda;
uniform vec2 luz;
uniform float texto;
out vec4 saida;

const vec3 MATA = vec3(.020, .216, .165);
const vec3 MENTA = vec3(.812, .902, .859);
const vec3 AGUA = vec3(.48, .87, .72); // a cor da luz que corre dentro do vidro verde
const vec3 ROSA = vec3(1., .616, .722);
const vec3 VIDRO[4] = vec3[4](
  vec3(.024, .271, .204), vec3(.031, .322, .243), vec3(.043, .380, .290), vec3(.059, .451, .345));

float acaso(vec2 p) {
  vec3 q = fract(p.xyx * .1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float ruido(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(mix(acaso(i), acaso(i + vec2(1, 0)), f.x), mix(acaso(i + vec2(0, 1)), acaso(i + 1.), f.x), f.y);
}
vec3 clarear(vec3 c, vec3 l) { return 1. - (1. - c) * (1. - l); }

// p em raios, com o centro no "hoje"; suave é a largura das bordas (o reflexo é borrado)
// e sol, quanto do rosa aparece
vec3 cena(vec2 p, float suave, float sol) {
  float calma = mix(.04, 1., smoothstep(texto - .02, texto + .22, p.x)); // nada brilha atrás do texto
  float r = length(p);
  vec2 fora = p / max(r, 1e-3);
  float o = r - onda.x;
  float crista = onda.y * exp(-o * o * 260.);
  r += crista * o * 1.5; // a onda entorta o vidro por onde passa

  float nevoa = ruido(fora * 2.3 + r * 1.4 + 3.) - .5;
  float brilho = exp(-r * 2.1);
  vec3 c = MATA + (VIDRO[3] - MATA) * (.7 * exp(-r * 1.2) + .5 * calma * exp(-length(p - luz) * 1.5) + .3 * nevoa);

  float frente = max(dot(fora, normalize(luz - p)), 0.); // a borda que olha para a luz
  float frente2 = frente * frente;
  // perto do "hoje" o vidro escurece, e o rosa dele aparece rosa, não cinza
  float miolo = .95 * exp(-r * r * 9.);
  vec3 aura = ROSA * .8 * sol * exp(-max(r - .17, 0.) * 17.);
  float nucleo = sol * smoothstep(.2, .09, r); // só aparece no reflexo: em cima fica o "hoje"
  for (int i = 0; i < 4; i++) {
    float d = placas[i] - r; // quanto para dentro da borda
    if (d < -.25) break; // longe demais para fazer sombra, e as de dentro estão mais longe ainda
    if (i < 3 && placas[i + 1] - r > suave) continue; // coberta pela placa de cima
    float dentro = smoothstep(-suave, suave, d);
    if (d < -suave * 2. - .008) { // fora da placa: só a sombra dela
      c *= 1. - .34 * exp(d / .035) * (1. - .55 * frente);
      continue;
    }
    // a placa de cima faz sombra na de baixo, do lado contrário ao da luz
    c *= 1. - .34 * (1. - dentro) * exp(-max(-d, 0.) / .035) * (1. - .55 * frente);
    float prox = i < 3 ? placas[i + 1] : .17;
    float meio = clamp(d / (placas[i] - prox), 0., 1.);
    vec3 v = mix(VIDRO[i] * 1.12, VIDRO[i] * .84, smoothstep(0., .75, meio));
    v += (VIDRO[3] - VIDRO[0]) * .45 * nevoa;
    v = mix(clarear(mix(v, MATA * .8, miolo), aura), vec3(.96, .38, .53), nucleo);
    // borda: o brilho largo que entra pela lateral e, por cima, um fio claro
    float quina = d / (.0022 + suave);
    quina = exp(-quina * quina);
    v = clarear(v, AGUA * calma * exp(-max(d, 0.) / .022) * (.07 + .32 * frente2 * frente + .10 * brilho));
    c = mix(c, v, dentro);
    c = clarear(c, mix(AGUA, MENTA, frente) * calma * quina * (.22 + .66 * frente2 * frente2 + .12 * brilho));
  }
  c = clarear(c, AGUA * calma * crista * .34);

  // o facho que varre o vidro na entrada, com o rastro atrás dele
  float volta = atan(p.x, p.y);
  if (varre < 3.) {
    float rastro = clamp(1. - (varre - volta) / 1.4, 0., 1.) * smoothstep(0., .008, varre - volta);
    c = mix(c, MENTA, .36 * rastro * rastro * smoothstep(placas[0] + suave, placas[0] - suave, r));
  }

  // o edital apontado acende o vidro embaixo dele, e o facho vai do "hoje" até lá
  float a = volta - mira.x;
  float ate = smoothstep(mira.y + .02, mira.y - .25, r);
  c = clarear(c, mix(ROSA, AGUA, clamp(r * 1.8, 0., 1.)) * .22 * exp(-a * a * 110.) * ate);
  vec2 q = p - mira.y * vec2(sin(mira.x), cos(mira.x));
  c = clarear(c, AGUA * .34 * exp(-dot(q, q) * 170.));
  return c;
}

void main() {
  vec2 p = (gl_FragCoord.xy - disco.xy) / disco.z;
  float px = 1. / disco.z;
  // chão polido: abaixo do horizonte vem a mesma cena, de cabeça para baixo; desce, borra e some
  float fundo = max(-p.y, 0.);
  vec2 q = p;
  if (fundo > 0.) {
    q = vec2(p.x * (1. - fundo * .12), fundo * 1.25);
    q.x += (ruido(vec2(p.x * 5., fundo * 26.)) - .5) * .05 * fundo;
  }
  // uma chamada só: o programa dobra de tamanho, e de espera, se a cena entrar duas vezes
  vec3 c = cena(q, px * 1.1 + fundo * .10, exp(-fundo * 14.));
  if (fundo > 0.) {
    c = mix(MATA * .92, c, .62 * exp(-fundo * 3.4));
    c = clarear(c, ROSA * .30 * exp(-abs(p.x) * 5. - fundo * 14.));
  }
  // o fio de luz do horizonte
  c = clarear(c, mix(MENTA, ROSA, exp(-abs(p.x) * 3.)) * exp(-pow(p.y / (px * 1.2), 2.)) * .75 * exp(-p.x * p.x * 1.6));
  // grão: tira as listras do degradê
  saida = vec4(c + (acaso(gl_FragCoord.xy) - .5) * .016, 1.);
}`;

const TUDO = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0, 1); }`;

const PIXELS = 2_200_000; // teto do desenho: monitor grande não pesa mais que um comum

/** Devolve a função que desenha, ou nada, se este aparelho não desenhar bem. */
export function acender(canvas: HTMLCanvasElement | OffscreenCanvas, placas: number[]): ((c: Cena) => void) | undefined {
  const gl = canvas.getContext("webgl2", {
    alpha: false,
    antialias: false,
    failIfMajorPerformanceCaveat: true,
  }) as WebGL2RenderingContext | null;
  if (!gl) return;
  const programa = gl.createProgram();
  for (const [tipo, texto] of [[gl.VERTEX_SHADER, TUDO], [gl.FRAGMENT_SHADER, DESENHO]] as const) {
    const parte = gl.createShader(tipo)!;
    gl.shaderSource(parte, texto);
    gl.compileShader(parte);
    gl.attachShader(programa, parte);
  }
  gl.linkProgram(programa);
  if (!gl.getProgramParameter(programa, gl.LINK_STATUS)) {
    console.error(gl.getProgramInfoLog(programa), gl.getAttachedShaders(programa)?.map((s) => gl.getShaderInfoLog(s)));
    return;
  }
  gl.useProgram(programa);
  const u = (nome: string) => gl.getUniformLocation(programa, nome);
  const [disco, mira, varre, onda, luz, texto] = ["disco", "mira", "varre", "onda", "luz", "texto"].map(u);
  gl.uniform4fv(u("placas"), placas);

  return (c) => {
    const escala = Math.min(c.nitidez, 2, Math.sqrt(PIXELS / (c.largura * c.altura)));
    const [w, h] = [Math.round(c.largura * escala), Math.round(c.altura * escala)];
    if (canvas.width !== w || canvas.height !== h) {
      [canvas.width, canvas.height] = [w, h];
      gl.viewport(0, 0, w, h);
    }
    gl.uniform3f(disco, c.x * escala, h - c.y * escala, c.raio * escala);
    gl.uniform2f(mira, (c.giro * Math.PI) / 180, c.longe);
    gl.uniform1f(varre, (c.varre * Math.PI) / 180);
    gl.uniform2f(onda, ...c.onda);
    gl.uniform2f(luz, ...c.luz);
    gl.uniform1f(texto, c.texto);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
}
