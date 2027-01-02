# Red tests

Registro das revisões céticas do projeto. Cada rodada nova entra no fim deste arquivo (o comando `/red-test` faz isso).

## Rodadas 1 e 2 — planejamento, 04/12/2026

Feitas sobre o plano, antes de qualquer código. Acharam 39 problemas (21 na primeira rodada, 18 na segunda), todos já incorporados ao `docs/PLANO.md` e ao `CLAUDE.md`. Os principais:

| Tema | Problema | Como ficou no plano |
| --- | --- | --- |
| Publicação | Commit feito com o token do Actions não dispara outro workflow, então um deploy separado nunca rodaria | Um único workflow coleta e publica |
| Acesso às fontes | Bloqueio a servidores fora do Brasil só seria descoberto na fase 3 | Teste de acesso, com marcador, na fase 1 |
| Prazos | Etapas (pré-proposta), datas vagas e editais que somem da fonte | `etapas`, `prazo_texto`, `prazo_precisao` e status "retirado da fonte" |
| Status | Status calculado só no build ficaria velho entre coletas | Recalculado no navegador |
| Integridade | Bug publicaria dado errado sozinho; push forçado apagaria dados | Portão de qualidade e regra de nunca forçar push |
| Alertas | Envio em massa na primeira execução e limite do Telegram | Primeira coleta silenciosa, até 10 mensagens + resumo |
| Coleta | Lista vazia não distingue "sem edital" de "site mudou" | `marcador` por fonte |

## Rodada 3 — fase 1 (fundação), 09/12/2026

Feita sobre o código da fase 1, testando cada situação com HTML montado e com as páginas reais salvas. Achou 19 problemas: 8 graves e 11 médios, nenhum bloqueador. Todos foram corrigidos e ganharam teste (78 testes passam). A coleta real depois das correções trouxe os mesmos 31 editais (11 CNPq, 20 FAPESP), sem nenhuma mudança de conteúdo.

| Gravidade | Onde | O que quebrava | O que foi feito |
| --- | --- | --- | --- |
| Grave | `normalizar.py`, número da chamada | "Region 1/2027" era lido como nº 1/2027 e fundia dois editais diferentes do mesmo órgão; um sumia | O "n" precisa começar a palavra e vir com º, °, "." ou "o." |
| Grave | `normalizar.py`, prazo | "fluxo contínuo até 30/06/2027" perdia a data e ficava "fluxo contínuo" para sempre | A data vira a etapa "Fim do fluxo contínuo"; depois dela, "encerrado" |
| Grave | `cnpq.py` e `fapesp.py` | Um item com link de imagem sem texto ou com link `javascript:` dava erro de validação e derrubava a fonte inteira | Item sem título ou sem link http(s) é ignorado |
| Grave | `cnpq.py`, paginação | Só seguia link com o texto "Próximo"; a paginação do gov.br com "2" ou "»" seria ignorada e as chamadas da página 2 sumiriam sem aviso | Segue o link com o menor `b_start` depois do atual, qualquer que seja o texto |
| Grave | `cnpq.py`, prorrogação | "Prorrogação das inscrições até ..." numa linha separada era ignorada: prazo antigo e "encerrado" errado | Linhas de prorrogação, novo prazo ou nova data entram; vale a data mais tardia |
| Grave | `fapesp.py`, linha do prazo | "Data-limite 15/03/2027" sem dois-pontos virava "sem prazo informado" | Sem rótulo, vale a primeira linha com data ou fluxo contínuo |
| Grave | `cnpq.py` e `fapesp.py`, layout | Layout mudado com o marcador ainda na página: todos os itens iriam ao site como "sem prazo informado" | Mais da metade dos itens sem nenhum prazo (de 4 itens em diante) conta como falha da fonte |
| Grave | `__main__.py`, código de saída | Uma fonte com erro fazia o comando terminar com 1; na fase 3 o workflow pararia antes de gravar os dados das outras fontes e o registro da falha | Sai com 0 e avisa; `--estrito` sai com 1 para conferir à mão |
| Médio | `normalizar.py`, datas | "versão 1.2.26" virava 01/02/2026 | Data com ponto só com ano de 4 dígitos |
| Médio | `normalizar.py`, prazo vago | "março/2027" e "03/2027" ficavam "indefinido" em vez de "mês" | Mês e ano com barra e mês numérico viram precisão "mes" |
| Médio | `fapesp.py`, página da chamada | "Resultado da proposta completa: 30/06/2027" podia virar o prazo da proposta completa | Só vale linha de prazo (prazo, limite, submissão, apresentação, envio, entrega) |
| Médio | `rede.py`, robots.txt | robots.txt fora do ar (5xx, timeout) era tratado como "tudo liberado" e guardado assim | Conta como falha naquela execução, com 3 tentativas, e não é guardado |
| Médio | `rede.py`, 429 | O `Retry-After` do site era ignorado | Respeitado, com teto de 120 s |
| Médio | `rede.py`, codificação | Página que declara ISO-8859-1 só no `<meta>` sairia com acentos trocados (sites antigos das fases 2 e 4) | Sem charset no cabeçalho, vale o `<meta charset>`; senão, UTF-8 |
| Médio | `teste-acesso.yml` | `checkout@v4` e `setup-python@v5` rodam em Node 20, que o GitHub está desligando (aviso no run) | Atualizados para v7; o run 48439071871 passou sem aviso |
| Médio | `pyproject.toml` | Sem teto de versão, e `selectolax>=0.3` enquanto o código usa o parser da 1.x; uma versão nova de httpx ou pydantic quebraria o robô | Faixas com teto (`httpx<1`, `pydantic<3`, `selectolax>=1.0,<2`...) |
| Médio | `site/src/lib/editais.ts` | O build só funcionava de dentro de `site/`; sem o JSON, erro obscuro | Procura em `site/..` e na pasta atual, aceita `RADAR_DADOS` e explica o que fazer; `engines` com Node >= 22.23.4 |
| Médio | `.gitignore` | Um `editais.json.tmp` de coleta interrompida podia entrar num commit | `*.tmp` ignorado |
| Médio | `CLAUDE.md` | Faltavam o ambiente Python no Windows, o cuidado com dados locais quando o robô estiver ativo e o aviso de que campo novo precisa de valor padrão | Comandos com `.venv`, `git restore data/` antes do commit a partir da fase 3, regra do valor padrão e notas para a fase 3 |

O que resistiu ao teste:

- Texto escondido em comentário do HTML: o marcador ali não conta, e um prazo antigo comentado entre o título e a linha do prazo é ignorado.
- O "Próximo »" do CNPq que leva para outra seção do site não é seguido, e o marcador do CNPq não aparece nessa outra página.
- Fonte com erro não derruba as outras; zero itens numa fonte que trazia itens dispara o alarme; coleta que falhou ou zerou não conta ausência.
- Fuso e status: o dia é o de São Paulo, o dia do prazo ainda vale, e a regra do navegador deu o mesmo resultado que a do Python em 93 comparações.
- Retificação: o hash ignora horários; duas coletas reais seguidas não mudaram nenhum edital.
- Acesso pelo GitHub Actions: as 8 URLs das fontes A respondem 200 com o mesmo título visto do Brasil.
- Base do site: nenhum link sai de `/radar-editais/`.
- Testes sem internet: o `conftest.py` bloqueia qualquer conexão.
- Windows e Linux: JSON em UTF-8 com quebra de linha LF; testes passam no Windows e o workflow roda no Linux com Python 3.12.

Limitações aceitas, sem correção agora:

- A ordem da lista e a seção de encerrados são montadas no build; o selo de status é recalculado no navegador, mas um edital que encerrou depois do build continua na lista de ativos até o build seguinte (duas vezes por dia a partir da fase 3).
- O timeout de 30 s do httpx vale por etapa (conexão, cada leitura), não para a página inteira; o `timeout-minutes` do workflow é o teto.
- Execução agendada, push do robô ao mesmo tempo que o do usuário, Telegram e IA não existem na fase 1: entram nos red tests das fases 3, 5 e 4b.

## Rodada 4 — fase 2 (fontes prioritárias), 30/12/2026

Feita sobre o código da fase 2, com as páginas reais salvas, o CSV do Transferegov, os feeds no ar e simulações de falha. Achou 18 problemas: 1 bloqueador, 7 graves e 10 médios. Todos foram corrigidos, e cada correção de código ganhou um teste que falhava antes.

| Gravidade | Onde | O que quebrava | O que foi feito |
| --- | --- | --- | --- |
| Bloqueador | `rede.py` | Site travado prendia a coleta inteira: com o gov.br parado, as 37 páginas da Capes levavam 56 minutos de espera, e o robô seria cortado sem gravar nenhuma fonte | Depois de 3 endereços seguidos sem resposta, o site é deixado de lado naquela execução (5 minutos no mesmo teste); os outros seguem |
| Grave | `prazos.py`, prorrogação | "Inscrições prorrogadas até", "retificação" e "reabertura" eram ignoradas ou viravam uma segunda etapa. Caso real: o OBEDUC-EI da Capes reabriu até 13/10/2026 e o radar parava em 05/10 | O prazo novo troca o anterior da mesma etapa e guarda a data de abertura; aviso sem "até" ou "para" uma data não mexe em nada |
| Grave | `paginas.py`, `rss.py`, `bndes.py`, `transferegov.py` | Uma página fora do ar, ou uma página de bloqueio no lugar dela, apagava o prazo e o resumo já publicados; na coleta seguinte tudo "mudava" de novo | O edital sai marcado como incompleto e `mesclar` mantém o que já se sabia |
| Grave | `rss.py` | O WordPress entrega 10 itens por página do feed: o 11º edital aberto da FAPESC seria dado como "retirado da fonte" | Lê as páginas seguintes (`?paged=2`...) até acabar |
| Grave | `normalizar.py` e `duplicadas.py` | "Edital de Chamamento Público nº 1/2027", sem assunto no título, era fundido com qualquer outro de mesmo número. Caso real: programas 51896 e 51859 do MinC, abertos ao mesmo tempo em 2023 | Sem assunto no título, só vale como o mesmo se o prazo for igual |
| Grave | `normalizar.py`, ids | Endereços como `edital.php?id=1` e `?id=2`, ou `/danca/edital` e `/teatro/edital`, davam o mesmo id e um edital sumia | O parâmetro entra no id; no segundo caso, os dois ficam, cada um com o seu id |
| Grave | `__main__.py` | Fonte com 1 edital (MinC) que esvaziasse de verdade ficava "zerada" para sempre, e o edital antigo continuaria aberto no site | Fonte de até 3 editais, na 4ª coleta zerada seguida, passa a valer como vazia; as maiores continuam em alarme |
| Grave | `bndes.py`, Periferias | Se a frase "não há chamadas abertas" fosse reescrita, o radar publicaria uma chamada que não existe | Só publica se a página disser que há chamada; frase desconhecida é falha da coleta |
| Médio | `normalizar.py`, `mesclar` | Edital que trocava de endereço (do PDF para a página) aparecia em dobro | Mantém o id já publicado |
| Médio | `normalizar.py`, `mesclar` | Quatro coletas manuais em uma hora davam um edital ausente como "retirado da fonte" | Cada ausência só conta com pelo menos 6 horas de intervalo |
| Médio | `prazos.py` | "Envio de pré-propostas até ..." não era reconhecido como prazo | Reconhecido |
| Médio | `prazos.py` | "Inscrições suspensas em 20/12/2026" virava o prazo do edital | Data de suspensão fica de fora |
| Médio | `duplicadas.py` | O mesmo prêmio em 2025 e em 2026 aparecia como "também divulgado por" | Anos diferentes no título não são ligados |
| Médio | `duplicadas.py` | Comparar todos com todos levava 43 s com 2.000 editais, e o arquivo só cresce | Só compara quem tem palavras ou número em comum: 0,5 s |
| Médio | `finep.py` | Chamadas de 2015 e 2017, que a FINEP ainda mostra como abertas, apareciam sem nenhum sinal da idade | O resumo começa com a data em que a FINEP publicou |
| Médio | `finep.py` | Se a FINEP fechasse as chamadas vencidas, as antigas sem prazo virariam maioria e a fonte entraria em falha à toa | O alarme agora olha se o campo `prazoProposto` ainda existe na API |
| Médio | `base.py` | Com o site fora do ar, a mensagem culpava o layout | A mensagem diz que as páginas não abriram |
| Médio | `docs/PLANO.md`, fase 3 | O portão de 40% quase bloquearia a publicação na virada do ano: 24 dos 62 abertos (39%) vencem até 31/12 | O portão compara com a coleta anterior recalculada para a data de hoje; `timeout-minutes: 45` anotado para o `radar.yml` |

O que resistiu ao teste:

- As mesmas páginas salvas, antes e depois das correções: 145 editais iguais, com só duas mudanças de conteúdo, as esperadas (prazo do OBEDUC-EI e aviso de publicação em 10 chamadas da FINEP). Nenhum id mudou.
- Bloqueio na FINEP, lista incompleta, ZIP estragado, colunas trocadas e arquivo velho no Transferegov: tudo vira falha registrada, sem apagar dado.
- Cada página do BNDES tem o seu marcador; o marcador da FAPESC também vale na página 2 do feed.
- Virada de ano: "de 15/12 a 20/01/2027" abre em 2026; o Transferegov consulta o ano atual e o anterior.
- Volume do Transferegov: o pico desde 2023 foi de 92 programas abertos, cerca de 2 minutos de consultas.
- Linhas de lista de documentos da Capes ("09/07/2026 | Prorrogação do Edital ..., pdf, 65kb") não viram prazo.
- Uma página com erro isolado não desliga o site inteiro.

Limitações aceitas, sem correção agora:

- Prorrogação publicada só dentro de um PDF não é lida; vale o que está na página.
- Aviso de suspensão sem data nova não muda o status: o prazo que está na página continua valendo.
- O teste de acesso pelo GitHub (run 52846498551) ficou na fila por uma instabilidade do próprio GitHub em 30/12/2026. É preciso ler o resultado antes de ligar o robô na fase 3.
- Execução agendada e push ao mesmo tempo que o do robô só existem a partir da fase 3.

## Rodada 5 — coleta, dados e robô, 02/01/2027

Feita com o site no ar: histórico das execuções do GitHub, coleta completa de verdade, prazos comparados com as páginas oficiais e falhas simuladas. Achou 11 problemas: 3 graves e 8 médios. Todos foram corrigidos; os de código Python ganharam teste que falhava antes.

| Gravidade | Onde | O que quebrava | O que foi feito |
| --- | --- | --- | --- |
| Grave | `radar.yml` | O GitHub atrasa o agendamento de 5 a 8 horas: a coleta das 7h17 rodou às 14h54 e às 15h12, e a das 16h17, depois das 21h30 | Dispara a cada 2 horas; `coleta/agenda.py` só deixa coletar no primeiro disparo depois das 5h e no primeiro depois das 15h |
| Grave | `__main__.py` | Uma fonte que entregasse a lista pela metade passava como coleta boa, e em 4 coletas o resto viraria "retirado da fonte" | Mais da metade dos abertos (e mais de 3) sumindo de uma vez é "lista incompleta": alarme, sem contar ausência; na 4ª vez seguida, vale como mudança |
| Grave | `fapesp.py` | O período "29/01 a 30/04/2027" perdia a abertura: a chamada CEPID aparecia como aberta antes de abrir | A primeira data do período vira abertura, e o edital sai como "previsto" |
| Médio | `radar.yml` | Se o GitHub recusasse uma issue de aviso, a coleta boa não era publicada | O aviso não impede a publicação; a coleta seguinte refaz as issues |
| Médio | `radar.yml` | Recusa passageira do Pages deixava o site velho até a próxima coleta | Segunda tentativa na mesma execução |
| Médio | `normalizar.py` | Data com espaço na barra ("21 /12/2026", no CNPq 40/2026) não era lida | Aceita o espaço |
| Médio | `transferegov.py` | O edital do módulo Parcerias levava a uma página de dados crus | Leva à página pública do programa, que abre sem login |
| Médio | `transferegov.py` | Órgão do módulo Parcerias todo em maiúsculas | Sai escrito normal ("Estado de Roraima") |
| Médio | `index.astro`, `sobre.astro` | O site prometia atualização às 7h e às 16h, o que não acontecia | Diz "duas vezes por dia, de manhã e à tarde" |
| Médio | `classificar.py` | A chamada BIOTA-FAPESP, de biodiversidade, estava em Social por causa de "Ciências Naturais e Sociais" | Ciências sociais são área do saber, não tema; "biota" conta como Socioambiental. Nos 152 editais, só ela muda |
| Médio | `agenda.py` | Arquivo de saúde sem a data da última coleta derrubava a agenda, e o robô pararia de coletar | Sem data legível, coleta |

O que resistiu ao teste:

- Coleta completa nesta máquina em 2 min 25 s: 152 editais, as 9 fontes com a mesma quantidade publicada.
- 37 de 37 prazos futuros de CNPq, FAPESP, Capes e Embrapii achados nas páginas oficiais; os links de FINEP e Transferegov e os dos editais sem data respondem.
- A consulta pública do Transferegov mostra 1 programa de Parcerias recebendo propostas, o mesmo do radar.
- Com o relógio em 2028, todos os testes de Python e do site passam.

Limitações aceitas, sem correção agora:

- 10 chamadas da FINEP, de 2015 a 2025, seguem em "sem dia marcado", porque a própria FINEP as mostra como abertas. O resumo diz quando foram publicadas.
- O BNDES continua recusando o GitHub (issue nº 5).
- Build que quebra depois do commit dos dados só avisa por e-mail do GitHub.

## Rodada 6 — site e design, 02/01/2027

Feita com dados extremos (nenhum edital, um só, 600, título de 500 letras, texto com código malicioso, todas as fontes com falha), alto contraste, zoom de 200%, telas de notebook, impressão, 52 buscas e a apresentação de 04/01 ensaiada com o relógio adiantado. Achou 8 problemas: 3 graves e 5 médios. Todos foram corrigidos.

| Gravidade | Onde | O que quebrava | O que foi feito |
| --- | --- | --- | --- |
| Grave | `filtros.ts`, busca | "bolsa" achava 11 editais e "bolsas", 2; "São Paulo" achava 1 dos 19 | Singular e plural são a mesma palavra, e a sigla do estado vale pelo nome |
| Grave | `Radar.astro` | Em notebook (1536 × 730, 1366 × 641, 1280 × 585) o "hoje" e a linha do tempo ficavam cortados na primeira tela | Medidas próprias para tela baixa |
| Grave | `estilo.css`, alto contraste do Windows | Faixa branca em cima do menu, e pontos e barras invisíveis | Faixa na cor do fundo; pontos, mira e barras guardam a cor |
| Médio | busca e filtros | "ONG", "universidade" e "meio ambiente" não achavam nada ou quase nada; os filtros mostravam só "ICT", "OSC" e a sigla do estado | Nome por extenso na tela, e a busca aceita os dois |
| Médio | `estilo.css` | Texto comprido sem espaço passava da largura da tela | Quebra dentro da palavra |
| Médio | `radar.ts` | A partir de 2 de janeiro a régua começava em "fev" | Abre com o mês de hoje |
| Médio | `estilo.css`, impressão | O início gastava duas páginas com o radar apagado, o link oficial saía em duas colunas e os pontos da página Fontes sumiam | Regras de impressão revistas nas cinco páginas |
| Médio | `editais.astro` | Busca de duas palavras sem resultado sugeria "uma palavra mais curta" | A dica muda com a busca e com os filtros |

O que resistiu ao teste:

- Código malicioso num título ou resumo aparece como texto e não roda.
- Sem dados, com um edital ou com todas as fontes em falha, o site monta e todas as páginas ficam inteiras.
- 157 páginas sem link interno quebrado, e 43 arquivos de agenda válidos.
- Lighthouse no celular: 100 nas cinco páginas. Contraste, teclado, "reduzir movimento" e leitura sem JavaScript, sem falha.
- Projetor e TV: 1024 × 640, 1280 × 600, 2560 × 1300 e 3840 × 2000 sem sobra lateral e com o "hoje" na primeira tela.
- Sem placa de vídeo, no Chrome e no Edge, a foto entra no lugar da cena e tudo roda a 60 quadros por segundo; no Edge com placa, a 120.
- Com 600 editais a lista abre em 2 s e filtra em até 0,7 s num celular simulado, 4 vezes mais lento.

Limitações aceitas, sem correção agora:

- Com centenas de editais com data, o radar do início vira uma nuvem de pontos (hoje são 43). Rever na fase 4a.
- Três pares de chamadas têm o mesmo nome na fonte e, por isso, o mesmo título de página.
- Safari, Firefox e celular de verdade continuam sem teste.
