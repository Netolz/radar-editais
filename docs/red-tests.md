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
