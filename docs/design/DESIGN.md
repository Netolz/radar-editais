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

Archivo variável (Omnibus-Type, Argentina, licença OFL), hospedada no próprio site. Uma família, duas vozes: larga (`font-stretch: 118%`, peso 700) em título, data e marca; normal em todo o resto. Algarismos de mesma largura (`tabular-nums`) nas datas. Texto corrido com no máximo 68 caracteres por linha.

## Forma e espaço

- Botão, busca, selo e filtro escolhido: pílula. Bloco de conteúdo: canto reto, cor chapada, sem sombra e sem borda em volta.
- A lista é uma tabela de horários: dia grande à esquerda, edital no meio, situação à direita, uma linha fina entre um e outro. Cabeçalho por mês.
- Nada de rótulo em maiúsculas acima do título, numeração 01/02/03, setinha em botão ou fileira de três cartões iguais.
- Alvo de toque de 44 px ou mais.

## Movimento

- Um momento só: ao abrir o início, a varredura passa uma vez pelo meio-disco e acende os pontos. Não repete.
- O resto responde a uma ação: passar o mouse num ponto mostra o edital; mudar de página faz uma troca suave de 180 ms.
- Com "reduzir movimento" ligado, nada varre nem desliza; o desenho já aparece pronto.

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
