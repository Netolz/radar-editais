# Noite de design: plano

> Execução na própria sessão, direto no `main` (regra do CLAUDE.md), uma rodada por vez, com commit e publicação só do que passou em tudo.

**Objetivo:** subir o nível do site sem trocar a identidade, e tirar o que tem cara de página gerada: enfeite repetido, pílula em tudo e vazio sem função.

**Ideia:** *o radar trabalha em toda página.* Hoje ele só informa no início; nas páginas internas o meio-disco é uma foto igual em todas. Cada cena passa a mostrar editais de verdade e a responder ao que a pessoa faz.

**Fonte:** pedido do usuário em 01/01/2027 e `docs/design/DESIGN.md`.

## Limites

- Mesmas cores, mesma letra, mesmo radar no início. O celular do início não muda de desenho.
- Nada de biblioteca nova no navegador. Ferramenta gratuita só no preparo (fonttools, para gerar a letra das prévias).
- Contraste 4,5:1 (3:1 em letra grande), teclado, "reduzir movimento", sem JavaScript, 320 a 1920 px, Lighthouse no celular 90 ou mais.
- Dia grande só no primeiro edital de cada data; filtros continuam `<select>`.
- Toda conta nova fica em `site/src/lib`, com teste que falhou antes.

## O que pode dar errado

- HTML do dia anterior: ponto de edital que já fechou precisa sumir no navegador de quem vê.
- Busca sem resultado, ou só com editais sem dia marcado: radar sem nenhum ponto aceso e sem ponteiro.
- Dia com muitos prazos (31/12 no Transferegov): pontos não podem virar um borrão na tira da página Fontes.
- Título de 200 letras: não pode passar do espaço na prévia de link nem bater no painel da data.
- Letra não encontrada no Linux do GitHub: a prévia sairia com outra fonte sem ninguém ver. Um teste mede a largura do texto.

## Rodadas

### 1. Acabamento que vale para tudo
- [ ] Página atual no menu: um "hoje" (meio-disco rosa) debaixo do nome, no lugar da pílula; desliza de um item para o outro na troca de página.
- [ ] Botões e peças acesas: luz em fio na borda, no lugar do degradê com faixa visível.
- [ ] Áreas do radar no computador: texto, com pílula só na escolhida; duas fileiras em 1905 px.
- [ ] Páginas internas prontas antes do clique (`speculationrules`), fora do início.

### 2. Radar ao vivo na busca
- [ ] `site/src/components/Cena.astro`: meio-disco com um ponto por edital com dia marcado (`data-id`, `data-fonte`, `data-fins`) e ponteiro no prazo mais próximo.
- [ ] `site/src/lib/cena.ts`: `proximoFim(fins: string[], hoje: string): string | null` e `acender(quais: (el: HTMLElement) => boolean)`.
- [ ] Editais: os pontos fora da busca se apagam e o ponteiro vai para o primeiro resultado. Sobre: todos acesos. 404: nenhum ponto.
- [ ] Selo só no que é exceção: "aberto" sai da vista nas linhas da lista (continua para leitor de tela e busca).
- [ ] Palavra buscada realçada nos resultados: `trechosAchados(texto: string, busca: string): [number, number][]` em `filtros.ts`, pintado com `CSS.highlights` (sem mexer no HTML).

### 3. Fontes com a agenda de cada uma
- [ ] Tira de seis meses por fonte, um ponto por edital no dia do prazo, com os meses no alto; quem não tem dia marcado vai escrito.
- [ ] `tira(dias: number[]): { x: number; fila: number }[]` em `radar.ts`: posição de 0 a 1 e fileira, para pontos do mesmo dia não se cobrirem.
- [ ] Apontar uma fonte acende só os pontos dela na cena do alto. Selo só na que falhou.

### 4. Página do edital e compartilhamento
- [ ] Cena do edital: as faixas saem de trás do painel da data, com a luz dele na distância certa.
- [ ] "Hoje" na linha do tempo das datas, entre o que passou e o que vem.
- [ ] `site/src/pages/edital/[id].jpg.ts`: prévia de link de cada edital (1200 × 630) com data, título e órgão; mostra o prazo, nunca o status.

### 5. Acabamento fino
- [ ] Rodapé com composição própria (o horizonte de perto), no lugar do mesmo disco do cabeçalho.
- [ ] Passar todas as páginas em 320, 375, 768, 1440 e 1905 px, teclado, contraste, movimento reduzido e sem JavaScript; corrigir o que aparecer.
- [ ] `ponytail-review`, pytest, npm test, Lighthouse, desempenho antes e depois, `DESIGN.md`, `CLAUDE.md`, publicar e conferir no ar.
