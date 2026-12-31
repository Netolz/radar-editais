# Design do Radar de Editais

Vale para tudo o que o público vê: site, prévia de link, vídeo e mensagens. Quem mexer no visual lê este arquivo antes e atualiza depois. As skills de design (lista no CLAUDE.md) opinam; em conflito, vale o CLAUDE.md e depois este arquivo.

## Para quem e para quê

- Quem usa: pesquisador, startup, prefeitura, coletivo de cultura, OSC. Chega com pressa, muitas vezes no celular, para saber o que está aberto e até quando.
- O que só este site faz: junta as chamadas das fontes oficiais e põe tudo **na ordem do prazo**.
- Tarefa principal: achar um edital que sirva, ver o prazo e abrir a página oficial.
- Tom: serviço público bem feito. Direto, sem propaganda, sem número que os dados não sustentem.

## A ideia

**O radar é um meio-disco.** O centro é hoje; cada faixa é uma distância em dias; cada ponto é um edital aberto de verdade. A mesma forma é a barriga do R da marca, a abertura do site, a prévia de link, o vídeo e o rodapé.

A linguagem vem dos programas de identidade das instituições brasileiras dos anos 1960 e 70: cor chapada, círculo e faixa concêntrica, letra larga e firme. Nada de brilho, vidro, sombra, degradê ou tela de radar militar.

Caminhos descartados em 30/12/2026:

| Caminho | Por que não |
| --- | --- |
| Azul-marinho com cartões brancos (o visual anterior) | É a cara padrão de painel; não se distingue de nenhum outro site |
| Papel creme com letra serifada, em clima de Diário Oficial | Bonito, mas virou clichê, e fantasia de jornal atrapalha uma ferramenta de busca |
| Verde e amarelo | Confunde com site do governo e tem leitura política; o radar não tem vínculo com os órgãos |

## Cor

A cor tem função: verde é aberto, rosa é prazo acabando.

| Nome no CSS | Valor | Uso |
| --- | --- | --- |
| `--mata` | `#05372A` | cabeçalho, abertura, rodapé e títulos |
| `--faixa-1` a `--faixa-4` | `#064534` `#08523E` `#0B614A` `#0F7358` | faixas do meio-disco, de longe para perto |
| `--rosa` | `#FF9DB8` | hoje, prazo acabando, destaque sobre o verde |
| `--verde` | `#00694C` | botões e links |
| `--folha` | `#E4F1EA` | aberto, fundo de apoio |
| `--nevoa` | `#F3F7F5` | fundo alternado |
| `--tinta` / `--suave` / `--linha` | `#0A231B` / `#4C625A` / `#D3DFD9` | texto, texto de apoio, divisórias |

Texto sempre com contraste de 4,5:1 ou mais. Estado nunca só pela cor: o selo traz a palavra.

## Letra

Archivo variável (Omnibus-Type, Argentina, licença OFL), hospedada no próprio site. Uma família, duas vozes: larga (`font-stretch: 118%`, peso 700) em título, data e marca; normal em todo o resto. Algarismos de mesma largura (`tabular-nums`) nas datas. Texto corrido com cerca de 68 letras por linha: no CSS, `max-width: 58ch`, porque `ch` é a largura do zero, maior que a média das letras da Archivo.

## Grade e escala

- Uma grade para todas as páginas, em `:root` (`estilo.css`): `--largura` (conteúdo, de 72 a 82rem), `--lateral` (coluna do título ou dos filtros) e `--vao` (entre as colunas). Página nova usa essas três; nada de largura própria.
- Até 1440 px a letra-base é 16 px. Daí em diante ela cresce com o monitor (18 px em 1920, 20 px em 2400 ou mais), e tudo cresce junto, porque as medidas são em `rem`. Em 1920 × 1080 o conteúdo ocupa 77% da tela.
- Tudo começa na mesma margem à esquerda e termina na mesma à direita. Conta o que se vê: os três pontos do menu e a última palavra do rodapé param na margem, e o respiro do botão passa dela.
- Na abertura, texto, busca e ficha têm a mesma coluna (`--col`), o título ocupa a coluna, e o centro do radar fica no meio exato do gráfico. A abertura inteira cabe em 1920 × 937, a área útil do Chrome num monitor comum.
- No computador, cada seção começa com uma linha de ponta a ponta, e o título fica na altura do primeiro dia da lista.

## Forma e espaço

- Botão, busca, selo, área do radar e filtro escolhido: pílula. Bloco de conteúdo: canto reto, cor chapada, sem sombra e sem borda em volta.
- A lista é uma tabela de horários: dia grande à esquerda, edital no meio, situação à direita, uma linha fina entre um e outro.
- O dia grande aparece só no primeiro edital de cada data; nos seguintes a coluna fica em branco e volta quando a linha é apontada ou recebe o foco. O prazo continua escrito em todos. A regra é `repetidas`, em `site/src/lib/status.ts`, e vale para o que está à vista, com filtro ou sem.
- O mês, com a contagem, fica preso no alto enquanto os editais dele passam. No início e no fim da página do edital, quem acompanha a lista é o título da seção.
- Nada de rótulo em maiúsculas acima do título, numeração 01/02/03, setinha em botão ou fileira de três cartões iguais.
- Alvo de toque de 44 px ou mais.

## Página do edital

- A ação vem antes da explicação: data, situação, prazo e botões; só depois "Como a fonte escreveu", que pode ser longo.
- Quem veio da lista vê "Voltar para a lista" e volta com os filtros e na mesma altura. Quem chegou por um link vê "Todos os editais".
- No fim, até três editais abertos do tema mais específico deste ("Mais em Cultura"). Sem edital aberto para mostrar, a seção não aparece.
- Impressa ou em PDF, sai só o edital, em texto escuro, com o endereço oficial por extenso.

## Filtros

- São `<select>` do navegador, com a lista desenhada por CSS (`appearance: base-select`): teclado, leitor de tela e toque vêm prontos. Navegador que ainda não aceita o desenho mostra a lista do sistema.
- A lista é o bloco do menu "Mais opções": verde-menta, canto reto, da largura do campo. Opção apontada fica branca; a escolhida, verde-mata com o sinal de certo. Sobre fundo claro, "escolhido" é verde-mata; rosa é só sobre o verde.
- Ao lado de cada opção vai quantos editais ela traz com os outros filtros como estão. Em Situação, as opções são os próprios selos.
- Campo em uso fica em verde-folha e negrito. A altura não muda, nem com nome em duas linhas.
- Link com filtro mostra a lista só depois de filtrada: nada pula ao abrir. Sem o script em 3 s, a lista completa aparece.
- Abre em 140 ms, sem direção: a lista vai para baixo ou para cima, onde houver mais tela.

## Vazio e erro

- Busca sem resultado mostra o meio-disco sem nenhum ponto, uma dica e um botão que limpa tudo. Página que não existe oferece a busca.
- Os selos da legenda, na página Sobre, são os mesmos da lista. Situação nova entra nos dois lugares.

## Menu do topo

- À vista ficam só os lugares principais: Editais, Fontes e Sobre. O resto mora no ícone de três pontos, "Mais opções" (`site/src/components/MaisOpcoes.astro`), em dois grupos: Editais e Sobre o site.
- Função secundária nova entra ali, não na barra. Só entra o que já funciona; nada de "em breve".
- O painel é um bloco de canto reto em verde-menta, a mesma cor do ícone aberto. Rosa, no menu, é só a página atual.
- No celular (até 479 px), "Sobre" vai para dentro do painel, que ocupa a largura toda. Abaixo de 360 px, a marca fica só com o símbolo.
- "Compartilhar esta página" abre o compartilhamento do aparelho no celular e copia o link no computador. A resposta ("Link copiado") aparece no próprio botão, sem aviso flutuante.
- Aberto, os três pontos viram um arco e o painel cresce em círculo a partir do ícone. Fecha com Esc, com toque fora ou no próprio ícone.

## O radar do início

Tudo em `site/src/components/Radar.astro`; as contas (distância, ângulo, prazos por semana) em `site/src/lib/radar.ts`.

- **Ponteiro e ficha.** Com o mouse, o ponteiro vai ao ponto mais perto e o clique abre o edital. No toque, o dedo só escolhe; quem abre é o título na ficha. Os botões anterior e próximo percorrem todos os pontos, também pelo teclado.
- **Dia cheio.** Prazos do mesmo dia caem no mesmo arco. Até cinco, espalham-se; acima disso vão em passos iguais e, a cada onze, abrem mais uma fileira, sem chegar ao arco do dia seguinte. Nenhum ponto encosta no outro, nem em 320 px: `aberturas` e `raios`, em `radar.ts`, com teste. Vale até uns 30 no mesmo dia.
- **Etiqueta.** A data fica do lado de fora do ponteiro, depois das fileiras, e não cobre nenhum ponto.
- **Áreas.** Escolher uma área muda tudo em cadeia: uma onda sai do centro, os pontos de fora se apagam quando ela passa, e ponteiro, ficha, barras e contagem acompanham.
- **Tempo.** A régua vai até 26 semanas. Os pontos andam para o centro e somem debaixo do "hoje" quando o prazo passa. A conta usa os prazos de hoje e o mesmo `calcularStatus` do resto do site; nada é estimado.
- O disco é ilustração para quem lê com os olhos (`aria-hidden`). Áreas, ficha e régua são controles nativos e dizem a mesma coisa em texto.
- Sem JavaScript ficam o disco, a ficha do prazo mais próximo e a busca; controle que não responderia não aparece.

## Movimento

- Um momento só ao abrir o início, de uns 2,5 s, e não repete: as faixas nascem do centro, a varredura acende os pontos, as barras sobem e o ponteiro para no prazo mais próximo. Título e busca já estão prontos desde o primeiro quadro.
- O resto responde a uma ação. "Avançar no tempo" roda por 11 s, só quando a pessoa pede, e tem botão de parar.
- Ao abrir um edital, a data clicada voa e vira a data grande da página dele; na volta, faz o caminho contrário. O resto da página troca em 180 ms. Nas páginas internas, o meio-disco do cabeçalho abre em 0,8 s.
- A regra que liga a troca entre páginas fica no `<style>` do `Base.astro`. No `estilo.css` ela podia chegar depois do primeiro desenho, e o navegador cortava a transição.
- Todo botão cede 3% ao ser pressionado.
- Só animar posição, escala, giro, opacidade e cor; as exceções são a altura do ponteiro e as faixas do cabeçalho. Medido num celular 4 vezes mais lento: cerca de 60 quadros por segundo no avanço do tempo e mais de 100 no resto.
- Com "reduzir movimento" ligado, nada varre nem desliza e o botão de avançar some; a régua continua, no ritmo da pessoa.

### Estilo de site animado: o que veio do exemplo

Em 30/12/2026 o usuário mandou um painel animado (Vintra, de uma galeria de sites animados) como inspiração. Dele ficou o método, não a aparência:

- a primeira tela é um palco, com uma peça principal e painéis ligados a ela;
- a entrada tem ordem, uma peça chama a outra;
- gráfico se desenha e número corre até o valor;
- clicar num ponto abre a ficha dele, e uma escolha muda todos os painéis juntos.

Ficaram de fora vídeo de fundo, vidro fosco, brilho, animação que não para e números de enfeite. Aqui todo ponto, barra e contagem é edital de verdade.

## Marca

O R tem haste, meio-disco e perna, separados pelo mesmo vão. O miolo é rosa. Fundo verde-mata ou branco; não girar, não contornar, não pôr em caixa arredondada. O nome vem ao lado, em uma ou duas linhas. Tamanho mínimo: 16 px de altura.

## Filosofia da prévia (canvas-design): "Horizonte próximo"

O tempo tem peso. O que está perto pesa mais, ocupa mais calor e fica no centro; o que está longe se espalha em arcos largos e quietos. A peça é um horizonte: metade de um círculo apoiada na borda de baixo, como algo que chega.

A cor é chapada e calibrada à mão, em passos curtos de verde, até um único núcleo quente. Não há brilho para fingir profundidade; a profundidade é a ordem das faixas.

Os pontos são a matéria. Repetidos com paciência, cada um no seu lugar por uma regra, formam uma constelação que o olho lê antes de ler qualquer palavra. A regra é real: a peça mostra os editais do dia em que foi feita.

O texto quase some: o nome e uma linha. Tudo o que sobra foi retirado de propósito, com o cuidado de quem ajusta um cartaz antes de imprimir.

## Vídeo

`site/public/radar.mp4`: 12,7 s, 1280 × 720, sem som, feito com Remotion a partir de `video/`. Conta a ideia do radar em três frases e termina com o meio-disco girando até virar a barriga do R. Fica na página Sobre e só é baixado quando a pessoa aperta o play. Os pontos são os prazos reais de 30/12/2026.

## Arquivos

| Arquivo | O que é | Como gerar de novo |
| --- | --- | --- |
| `site/src/components/Marca.astro`, `site/public/icone.svg` | a marca em desenho vetorial | à mão |
| `site/public/previa.png` | imagem que aparece quando alguém manda o link (1200 × 630) | foto de `docs/design/fonte/previa.html` |
| `site/public/icone-180.png` | ícone na tela inicial do celular | foto de `docs/design/fonte/icone.html` (180 × 180) |
| `docs/design/marca.png` | quadro da marca | foto de `docs/design/fonte/marca.html` (1800 × 1350) |
| `site/public/radar.mp4`, `site/public/radar.jpg` | o vídeo e o quadro parado aos 6 s | em `video/`: `npm install`, `npm run gerar` e `npx remotion ffmpeg -ss 6 -i ../site/public/radar.mp4 -frames:v 1 -q:v 4 ../site/public/radar.jpg` |

A foto de uma página é tirada com o Chrome sem janela: `chrome --headless=new --hide-scrollbars --window-size=1200,630 --screenshot=<caminho completo> <arquivo>`. O caminho de saída precisa ser completo.
