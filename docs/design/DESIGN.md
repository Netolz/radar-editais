# Design do Radar de Editais

Vale para tudo o que o público vê: site, prévia de link, vídeo e mensagens. Quem mexer no visual lê este arquivo antes e atualiza depois. As skills de design (lista no CLAUDE.md) opinam; em conflito, vale o CLAUDE.md e depois este arquivo.

## Para quem e para quê

- Quem usa: pesquisador, startup, prefeitura, coletivo de cultura, OSC. Chega com pressa, muitas vezes no celular, para saber o que está aberto e até quando.
- O que só este site faz: junta as chamadas das fontes oficiais e põe tudo **na ordem do prazo**.
- Tarefa principal: achar um edital que sirva, ver o prazo e abrir a página oficial.
- Tom: serviço público bem feito. Direto, sem propaganda, sem número que os dados não sustentem.

## A ideia

**O radar é um meio-disco.** O centro é hoje; cada faixa é uma distância em dias; cada ponto é um edital aberto de verdade. A mesma forma é a barriga do R da marca, a abertura do site, a prévia de link, o vídeo e o rodapé.

A linguagem vem dos programas de identidade das instituições brasileiras dos anos 1960 e 70: círculo e faixa concêntrica, letra larga e firme, poucas cores. Desde 31/12/2026 essa geometria é de **vidro aceso**: o "hoje" é um sol rosa que ilumina as faixas por dentro. A forma, as cores e a letra são as mesmas de antes; o que mudou foi o material. Nada de tela de radar militar.

## Luz

- **Uma fonte de luz só.** Quem ilumina é o "hoje". Por isso o que está perto do prazo recebe mais luz, e o brilho quer dizer alguma coisa.
- **Quatro placas de vidro**, uma por faixa, com sombra de uma na outra, fio claro na borda e reflexo num chão polido, abaixo do horizonte. Os editais são bolinhas de luz (pedido do usuário em 01/01/2027; antes eram contas de vidro): miolo branco, cor em volta, menta ou rosa, e um halo que se perde no vidro. Sem contorno, sem sombra e sem lado iluminado: a luz é delas.
- **Onde há texto a luz se acalma.** A cena sabe onde fica a coluna do texto e apaga o brilho ali; cada rótulo do disco leva o próprio fundo. O contraste de 4,5:1 é medido no pixel, com a luz no pior lugar.
- **Vidro só sobre o verde**: ficha, botões do radar e áreas (`--vidro` e `--quina`), sem `backdrop-filter`: o fundo já é desfocado na cena, e desfocar de novo a cada quadro era o maior peso da rolagem. Sobre o branco, o texto fica em fundo liso.
- **O que se aperta ou está aceso** recebe a mesma luz por cima (`--luz`, sem faixa visível) e um fio claro na borda de cima (`--brilho`): botões, área escolhida, menu, lista do filtro.
- Fora da abertura a luz vem de uma foto da mesma cena (`luz.avif`, 23 KB): cabeçalhos, rodapé, prévia, cartaz e vídeo.
- **No rodapé o radar está mais perto**: o mesmo disco, com o dobro do tamanho e o sol na linha do pé; no celular, no meio, abaixo do aviso. A máscara dele é uma só: duas juntas custavam um quadro de 110 ms na rolagem.
- Lista, tabela e texto corrido continuam lisos. A luz é da moldura, não do conteúdo.

Caminhos descartados em 30/12/2026:

| Caminho | Por que não |
| --- | --- |
| Azul-marinho com cartões brancos (o visual anterior) | É a cara padrão de painel; não se distingue de nenhum outro site |
| Papel creme com letra serifada, em clima de Diário Oficial | Bonito, mas virou clichê, e fantasia de jornal atrapalha uma ferramenta de busca |
| Cor chapada, sem luz (o visual até 31/12/2026) | O usuário gostou das cores, da letra e do funcionamento, mas achou as formas "cruas"; a geometria ficou e ganhou material |
| Verde e amarelo | Confunde com site do governo e tem leitura política; o radar não tem vínculo com os órgãos |

## Cor

A cor tem função: verde é aberto, rosa é prazo acabando.

| Nome no CSS | Valor | Uso |
| --- | --- | --- |
| `--mata` | `#05372A` | cabeçalho, abertura, rodapé e títulos |
| `VIDRO`, em `luz.ts` | `#064534` `#08523E` `#0B614A` `#0F7358` | as quatro placas do meio-disco, de longe para perto |
| `--rosa` | `#FF9DB8` | hoje, prazo acabando, destaque sobre o verde |
| `--verde` | `#00694C` | botões e links |
| `--folha` | `#E4F1EA` | aberto, fundo de apoio |
| `--nevoa` | `#F3F7F5` | fundo alternado |
| `--tinta` / `--suave` / `--linha` | `#0A231B` / `#4C625A` / `#D3DFD9` | texto, texto de apoio, divisórias |

Texto sempre com contraste de 4,5:1 ou mais. Estado nunca só pela cor: o selo traz a palavra. A exceção são as áreas que recuam quando outra é apontada, no bloco rosa: letra grande, com 3:1 ou mais.

## Letra

Archivo variável (Omnibus-Type, Argentina, licença OFL), hospedada no próprio site. Uma família, duas vozes: larga (`font-stretch: 118%`, peso 700) em título, data e marca; normal em todo o resto. Algarismos de mesma largura (`tabular-nums`) nas datas. Texto corrido com cerca de 68 letras por linha: no CSS, `max-width: 58ch`, porque `ch` é a largura do zero, maior que a média das letras da Archivo.

O site acerta a escrita do que vem da fonte, nunca a palavra (`arrumar`, em `site/src/lib/editais.ts`): travessão no lugar do hífen solto, "nº" com o ordinal certo e preso ao número, aspas curvas. Os dados gravados não mudam.

## Grade e escala

- Uma grade para todas as páginas, em `:root` (`estilo.css`): `--largura` (conteúdo, de 72 a 82rem), `--lateral` (coluna do título ou dos filtros) e `--vao` (entre as colunas). Página nova usa essas três; nada de largura própria.
- Até 1440 px a letra-base é 16 px. Daí em diante ela cresce com o monitor (18 px em 1920, 20 px em 2400 ou mais), e tudo cresce junto, porque as medidas são em `rem`. Em 1920 × 1080 o conteúdo ocupa 77% da tela.
- Tudo começa na mesma margem à esquerda e termina na mesma à direita. Conta o que se vê: os três pontos do menu e a última palavra do rodapé param na margem, e o respiro do botão passa dela.
- Na abertura, texto, busca e ficha têm a mesma coluna (`--col`), o título ocupa a coluna, e o centro do radar fica no meio exato do gráfico. A abertura inteira cabe em 1920 × 937, a área útil do Chrome num monitor comum.
- Em tela baixa de notebook (até 800 px de altura útil) a abertura encolhe: disco e título menores, áreas em duas linhas. Cabe inteira em 1536 × 730; em 1366 × 641 e 1280 × 585 o "hoje" e o começo da linha do tempo aparecem sem rolar.
- No computador, cada seção começa com uma linha de ponta a ponta, e o título fica na altura do primeiro dia da lista.

## Forma e espaço

- Botão, busca, selo, área do radar e filtro escolhido: pílula. Bloco: canto de 1,75rem (`--canto`), sem borda; sombra só em quem flutua (prazo do edital, menu, lista do filtro). O bloco rosa das áreas passa um pouco da margem para o texto dele ficar alinhado com o da página; no celular vai de ponta a ponta. Ele é o "hoje" visto de perto: rosa com os quatro arcos do radar em tom sobre tom.
- A lista é uma tabela de horários: dia grande à esquerda, edital no meio, situação à direita, uma linha fina entre um e outro.
- O dia grande aparece só no primeiro edital de cada data; nos seguintes a coluna fica em branco e volta quando a linha é apontada ou recebe o foco. O prazo continua escrito em todos. A regra é `repetidas`, em `site/src/lib/status.ts`, e vale para o que está à vista, com filtro ou sem. Esconder todos até apontar foi testado em 01/01/2027, e o usuário preferiu esta regra.
- O resumo da lista começa pelo que o edital faz, e não pelo título de novo (`trecho`, em `site/src/lib/editais.ts`). O que sai da vista continua valendo para a busca, e a página do edital mostra o resumo inteiro.
- A página Fontes usa a mesma linha da lista: número grande (editais em aberto), nome e, no lugar do resumo, a agenda da fonte: seis meses, um ponto por edital no dia em que fecha (`tira`, em `radar.ts`), e por escrito o que não tem dia marcado. A linha toda abre os editais da fonte. O selo só aparece na que falhou.
- Na lista, o selo "aberto" não aparece: numa lista de abertos ele se repetia em toda linha. Selo à vista é exceção. A palavra continua para o leitor de tela e para a busca.
- A palavra buscada aparece realçada no resultado (`trechosAchados`, em `filtros.ts`), pintada pelo navegador, sem mexer no texto.
- A contagem de editais é maior que o nome do mês. O mês, com a contagem, fica preso no alto enquanto os editais dele passam. No início e no fim da página do edital, quem acompanha a lista é o título da seção.
- Nada de rótulo em maiúsculas acima do título, numeração 01/02/03, setinha em botão ou fileira de três cartões iguais.
- Alvo de toque de 44 px ou mais.
- Fileira que corre de lado no celular mostra uma peça cortada na borda: é o que avisa que há mais.

## O radar das páginas internas

`site/src/components/Cena.astro` põe os editais de verdade sobre a foto do meio-disco, em telas de 960 px ou mais; `site/src/lib/cena.ts` acerta tudo para o dia de quem vê.

- Não tem ponteiro: a linha que liga o "hoje" a um edital é só do radar do início, onde ela conversa com a ficha ao lado. Pedido do usuário em 02/01/2027.
- Em Editais, os pontos fora da busca se apagam. Em Fontes, apontar uma linha acende só os pontos daquela fonte. Em Sobre, todos ficam acesos.
- Apontado, o ponto mostra o dia e o nome, e o clique abre o edital. A etiqueta escorrega para não sair da largura do disco nem encostar no menu.
- É desenho (`aria-hidden`, fora do Tab): tudo o que ele diz está na página.
- Entre uma página interna e outra o disco fica no lugar e não acende de novo (classe `veio`, no `Base.astro`). Em Editais e no edital o horizonte está na mesma altura (`--chao`): ao abrir um edital só as luzes mudam.
- No máximo 150 pontos, os prazos mais próximos.

## Página do edital

- A ação vem antes da explicação: data, situação, prazo e botões; só depois "Como a fonte escreveu", que pode ser longo.
- No computador o radar nasce de trás do painel da data, da mesma largura, com a luz só neste edital; os outros ficam quase apagados. Edital encerrado ou sem dia marcado: nenhum aceso. O título para antes do disco; com mais de 110 letras, usa letra menor.
- Em Datas, o sol rosa é "Hoje", entre o que passou (vazado) e o que vem (verde; rosa com contorno se fecha em até 7 dias).
- Os temas são pílulas que abrem a lista filtrada. Com vírgula não dá: "Ciência, tecnologia e inovação" já tem uma no nome.
- Quem veio da lista vê "Voltar para a lista" e volta com os filtros e na mesma altura. Quem chegou por um link vê "Todos os editais".
- No fim, até três editais abertos do tema mais específico deste ("Mais em Cultura"). Sem edital aberto para mostrar, a seção não aparece.
- Impressa ou em PDF, sai só o edital, em texto escuro, com o endereço oficial por extenso. Nas outras páginas somem menu, busca, filtros, botões internos e o radar; a agenda da página Fontes sai com os pontos coloridos. As regras ficam no fim do `estilo.css`.

## Busca e filtros

- A busca é por palavra, sem acento, e trata singular e plural como a mesma palavra (`raiz`, em `filtros.ts`). Sigla continua inteira: SUS não acha "sustentável".
- O dado guarda a sigla; a tela diz o nome que todo mundo conhece: "universidade ou ICT", "ONG ou OSC", "São Paulo". A busca aceita os dois, e também outro nome da área ("meio ambiente" acha Socioambiental).
- São `<select>` do navegador, com a lista desenhada por CSS (`appearance: base-select`): teclado, leitor de tela e toque vêm prontos. Navegador que ainda não aceita o desenho mostra a lista do sistema.
- A lista é o bloco do menu "Mais opções": verde-menta com luz por cima, canto redondo, da largura do campo. Opção apontada fica branca; a escolhida, verde-mata com o sinal de certo. Sobre fundo claro, "escolhido" é verde-mata; rosa é só sobre o verde.
- Ao lado de cada opção vai quantos editais ela traz com os outros filtros como estão. Em Situação, as opções são os próprios selos.
- Campo em uso fica em verde-folha e negrito. A altura não muda, nem com nome em duas linhas.
- Link com filtro mostra a lista só depois de filtrada: nada pula ao abrir. Sem o script em 3 s, a lista completa aparece.
- Abre em 140 ms, para baixo. Só vai para cima quando embaixo não cabem umas seis opções.
- Quando a busca sai da tela, um botão redondo no canto volta para ela. Ele some no alto e para antes do rodapé.

## Vazio e erro

- Busca sem resultado mostra o meio-disco sem nenhum ponto, uma dica que depende do que foi usado (só busca, só filtro ou os dois) e um botão que limpa tudo. Página que não existe oferece a busca; nela, topo e rodapé são uma cena só, sem emenda.
- Os selos da legenda, na página Sobre, são os mesmos da lista. Situação nova entra nos dois lugares.

## Menu do topo

- À vista ficam só os lugares principais: Editais, Fontes e Sobre. O resto mora no ícone de três pontos, "Mais opções" (`site/src/components/MaisOpcoes.astro`), em dois grupos: Editais e Sobre o site.
- Função secundária nova entra ali, não na barra. Só entra o que já funciona; nada de "em breve".
- O menu é transparente e a cena da página começa atrás dele (`--topo` é a altura). O painel é um bloco redondo em verde-menta, a mesma cor do ícone aberto. Rosa, no menu, é só a página atual: um "hoje", o meio-disco do radar, debaixo do nome, que desliza de um item para o outro na troca de página.
- No celular (até 479 px), "Sobre" vai para dentro do painel, que ocupa a largura toda. Abaixo de 360 px, a marca fica só com o símbolo.
- "Compartilhar esta página" abre o compartilhamento do aparelho no celular e copia o link no computador. A resposta ("Link copiado") aparece no próprio botão, sem aviso flutuante.
- Aberto, os três pontos viram um arco e o painel cresce em círculo a partir do ícone. Fecha com Esc, com toque fora ou no próprio ícone.

## O radar do início

Tudo em `site/src/components/Radar.astro`; as contas (distância, ângulo, prazos por semana) em `site/src/lib/radar.ts`; a luz em `site/src/lib/luz.ts`.

- **A luz.** Desenho próprio em WebGL2, sem biblioteca, num canvas atrás de tudo; pontos, textos e controles continuam HTML. Ela roda numa linha separada (`luz-fundo.ts`), porque preparar a placa de vídeo leva até 0,7 s e travaria a página. Segue o mouse, acende o vidro embaixo do edital apontado e se entorta quando a onda passa. Só desenha enquanto algo se mexe, e rolar a página com o mouse parado não conta. Mede a página só quando ela muda de tamanho.
- **O facho da entrada é da cena, não do CSS.** Um degradê de CSS que gira é repintado a cada quadro: sozinho, custava 0,2 s de página parada ao abrir. O elemento `.varredura` só dá a altura do disco e o giro. Pelo mesmo motivo, as barras sobem com `translate`, não com recorte.
- **Sem placa de vídeo, navegador antigo ou sem JavaScript**, aparece a foto da mesma cena no mesmo lugar (classe `foto`).
- **Cada bolinha é uma peça só**: `translate` é o lugar, `rotate` o balanço, `scale` o tamanho. Com a luz num `::before`, o "Avançar no tempo" caía de 94 para 49 quadros por segundo no celular simulado. A caixa inclui o halo; o miolo tem uns 9 px no celular e 13 px no computador.
- **Balanço.** Cada luz gira devagar em volta de um "prego" ao lado dela, como lanterna pendurada, a menos de 5 px por segundo e fora do compasso das outras. Sai até 4 px do lugar em tela de 1280 px ou mais e até 2 px nas menores, para vizinhas não se tocarem. Descansa fora da tela e com o tempo avançando.
- **O edital apontado** não balança: a bolinha dele se apaga e a luz forte fica na ponta do ponteiro (`.mira::after`).
- **Ponteiro e ficha.** Com o mouse, o ponteiro vai ao ponto mais perto e o clique abre o edital. No toque, o dedo só escolhe; quem abre é o título na ficha. Os botões anterior e próximo percorrem todos os pontos, também pelo teclado.
- **Dia cheio.** Prazos do mesmo dia caem no mesmo arco. Até cinco, espalham-se; acima disso vão em passos iguais e, a cada onze, abrem mais uma fileira, sem chegar ao arco do dia seguinte. Nenhum ponto encosta no outro, nem em 320 px: `aberturas` e `raios`, em `radar.ts`, com teste. Vale até uns 30 no mesmo dia.
- **Etiqueta.** A data fica do lado de fora do ponteiro, depois das fileiras, e não cobre nenhum ponto.
- **Áreas.** No computador são texto, com pílula só na escolhida; no celular todas têm fundo, porque passam por cima do disco. Escolher uma área muda tudo em cadeia: uma onda sai do centro, os pontos de fora se apagam quando ela passa, e ponteiro, ficha, barras e contagem acompanham.
- **Tempo.** A régua vai até 26 semanas e abre com o nome do mês de hoje, a não ser que o próximo comece em menos de três semanas: os dois nomes se encostariam. Os pontos andam para o centro e somem debaixo do "hoje" quando o prazo passa. A conta usa os prazos de hoje e o mesmo `calcularStatus` do resto do site; nada é estimado. A alça é uma luz na ponta da linha, a mesma do ponteiro do disco, acima da barra mais alta: bola cheia na base cobria a primeira barra e encostava no nome do mês. Com o mouse em cima ela aviva; no teclado, ganha um anel. Nada ali muda de lugar enquanto a pessoa arrasta: a ficha ao lado tem altura fixa, e por isso o nome da etapa cabe numa linha, com a data sempre inteira.
- O disco é ilustração para quem lê com os olhos (`aria-hidden`). Áreas, ficha e régua são controles nativos e dizem a mesma coisa em texto.
- Sem JavaScript ficam o disco, a ficha do prazo mais próximo e a busca; controle que não responderia não aparece.

## Alto contraste do Windows

As cores são as que a pessoa escolheu. Ficam com a cor nossa só os pontos, a mira e as barras, que sem ela somem (`forced-colors`, no `estilo.css`).

## Movimento

- Um momento só ao abrir o início, de uns 1,8 s, e não repete: a luz acende, um facho varre o vidro e acende os pontos, as barras sobem e o ponteiro para no prazo mais próximo. Título e busca já estão prontos desde o primeiro quadro.
- O balanço das bolinhas é o único movimento que não para, a pedido do usuário. O resto responde a uma ação, em até 0,25 s no ponteiro e na etiqueta. "Avançar no tempo" roda por 11 s, só quando a pessoa pede, e tem botão de parar.
- Ao abrir um edital, a data clicada voa e vira a data grande da página dele; na volta, faz o caminho contrário. O resto da página troca em 180 ms. Nas páginas internas, o meio-disco do cabeçalho acende em 0,9 s, só para quem chega de fora ou do início.
- Apontar um link já prepara a página (`speculationrules`, no `Base.astro`; Chrome e Edge), e ela abre quase na hora. O início fica de fora: a cena dele é pesada.
- A regra que liga a troca entre páginas fica no `<style>` do `Base.astro`. No `estilo.css` ela podia chegar depois do primeiro desenho, e o navegador cortava a transição.
- Todo botão cede 3% ao ser pressionado.
- Só animar posição, escala, giro, opacidade e cor; a exceção é a altura do ponteiro. Medido em 01/01/2027: 120 quadros por segundo no computador; num celular 4 vezes mais lento, com o tempo avançando, de 73 a 87 (sem o balanço, de 76 a 94).
- Com "reduzir movimento" ligado, nada varre nem desliza e o botão de avançar some; a régua continua, no ritmo da pessoa.

### Estilo de site animado: o que veio do exemplo

Em 30/12/2026 o usuário mandou um painel animado (Vintra, de uma galeria de sites animados) como inspiração. Dele ficou o método, não a aparência:

- a primeira tela é um palco, com uma peça principal e painéis ligados a ela;
- a entrada tem ordem, uma peça chama a outra;
- gráfico se desenha e número corre até o valor;
- clicar num ponto abre a ficha dele, e uma escolha muda todos os painéis juntos.

Ficaram de fora vídeo de fundo e números de enfeite. Aqui todo ponto, barra e contagem é edital de verdade.

### Luz e material: o que veio das referências

Em 31/12/2026 o usuário mandou três telas e três vídeos do Pinterest (loja de telefonia em vidro, app de padel, painel com degradês, e sites animados de cripto, museu e estúdio) como régua de qualidade, pedindo para manter a identidade. O que elas têm em comum e veio para cá:

- luz e material no lugar de cor chapada; profundidade feita com sombra, reflexo e foco;
- fundo que responde ao mouse e à escolha, sem se mexer sozinho (quem balança são as bolinhas);
- controles em pílula de vidro e cantos redondos;
- poucos elementos, um protagonista por tela.

Não vieram as cores, as fontes, os objetos em 3D nem as telas escuras com neon: cada uma é a identidade de outra marca.

## Marca

O R tem haste, meio-disco e perna, separados pelo mesmo vão. O miolo é rosa. Fundo verde-mata ou branco; não girar, não contornar, não pôr em caixa arredondada. A marca é sempre chapada: brilho e vidro ficam atrás dela, nunca nela. O nome vem ao lado, em uma ou duas linhas. Tamanho mínimo: 16 px de altura.

## Filosofia da prévia (canvas-design): "Horizonte próximo"

O tempo tem peso. O que está perto pesa mais, ocupa mais calor e fica no centro; o que está longe se espalha em arcos largos e quietos. A peça é um horizonte: metade de um círculo apoiada na borda de baixo, como algo que chega.

A cor é calibrada à mão, em passos curtos de verde, até um único núcleo quente, e é dele que sai toda a luz. O vidro guarda essa luz nas bordas e a devolve no chão. O brilho nunca é enfeite: ele mede a distância.

Os pontos são a matéria. Repetidos com paciência, cada um no seu lugar por uma regra, formam uma constelação que o olho lê antes de ler qualquer palavra. A regra é real: a peça mostra os editais do dia em que foi feita.

O texto quase some: o nome e uma linha. Tudo o que sobra foi retirado de propósito, com o cuidado de quem ajusta um cartaz antes de imprimir.

## Prévia de cada edital

Link de edital em aberto tem imagem própria (`site/src/lib/previa.ts`), feita na publicação: a cena do site com o título, o órgão e a data grande. Os aplicativos de mensagem guardam a imagem por semanas; por isso ela nunca diz a situação nem quantos dias faltam, e os pontos do disco são desenho, sempre os mesmos. O título fica na maior letra que couber em três linhas. Edital fechado, e imagem que der erro, usam a prévia geral.

## Vídeo

`site/public/radar.mp4`: 12,7 s, 1280 × 720, sem som, feito com Remotion a partir de `video/`. Conta a ideia do radar em três frases e termina com o "hoje" saindo do lugar, girando e virando o miolo do R. Fica na página Sobre e só é baixado quando a pessoa aperta o play. Antes disso aparece só o cartaz, com um botão nosso no canto; os controles do navegador chegam com o vídeo. Os pontos são os prazos reais de 30/12/2026.

## Arquivos

| Arquivo | O que é | Como gerar de novo |
| --- | --- | --- |
| `site/src/components/Marca.astro`, `site/public/icone.svg` | a marca em desenho vetorial | à mão |
| `site/src/luz.avif` | foto da cena da abertura (1664 × 1088) | `node docs/design/fonte/luz.mjs`; refazer quando `luz.ts` mudar, e depois a prévia, o quadro e o vídeo, que usam essa foto |
| `site/public/previa.jpg` | imagem que aparece quando alguém manda o link (1200 × 630, 72 KB: leve, para abrir bem em aplicativo de mensagem) | foto de `docs/design/fonte/previa.html`, gravada em JPG |
| `site/src/fontes/archivo-larga.ttf`, `archivo-texto.ttf` | a Archivo em duas formas fixas, só para as prévias dos editais (não vão para o navegador) | `python docs/design/fonte/letra.py site/src/fontes/archivo.woff2 <saída> 118 700 "Radar Larga"` e `100 500 "Radar Texto"`; pede `fonttools` e `brotli` |
| `site/public/icone-180.png` | ícone na tela inicial do celular | foto de `docs/design/fonte/icone.html` (180 × 180) |
| `docs/design/marca.png` | quadro da marca | foto de `docs/design/fonte/marca.html` (1800 × 1350) |
| `site/public/radar.mp4`, `site/public/radar.jpg` | o vídeo e o quadro parado aos 6 s | em `video/`: `npm install`, `npm run gerar` e `npm run capa` |

A foto de uma página é tirada com o Chrome sem janela: `chrome --headless=new --hide-scrollbars --window-size=1200,630 --screenshot=<caminho completo> <arquivo>`. O caminho de saída precisa ser completo. Prévia e quadro usam `luz.avif`: acrescente `--allow-file-access-from-files --virtual-time-budget=3000`.
