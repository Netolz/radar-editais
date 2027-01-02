# Radar de Editais — Plano de construção para o Claude Code

Versão de 4 de dezembro de 2026

## Resumo

Dá para construir, e com hospedagem gratuita: um site público que coleta editais duas vezes por dia, junta tudo num só lugar com busca e filtros, e avisa quando aparece edital novo ou quando um prazo está acabando.

**Recomendação:** um repositório no GitHub com coletores em Python que rodam sozinhos no GitHub Actions, gravam os editais num arquivo de dados versionado e publicam um site estático (Astro) no GitHub Pages, com alertas por Telegram e RSS. Nome provisório: **Radar de Editais**.

Por que esse caminho:

- **Custo zero de hospedagem.** O GitHub Actions é gratuito em repositórios públicos com os runners padrão ([GitHub Docs](https://docs.github.com/en/actions/reference/usage-limits-billing-and-administration)). A única despesa possível é a IA da cauda longa, que é opcional.
- **Nada de servidor para manter.** Se um coletor quebrar, o site continua no ar com os últimos dados e o sistema avisa qual fonte falhou.
- **Cobre as 179 fontes da sua planilha em camadas:** API onde existe, coletor sob medida para as fontes prioridade A, coletor genérico para páginas gov.br e RSS, e IA só para o que sobrar.
- **Cresce depois sem refazer o núcleo.** Contas de usuário e alertas personalizados entram numa fase opcional (Supabase).

Para quem: qualquer pessoa com o link — pesquisadores, ICTs, cooperativas, OSCs, empresas e prefeituras. Ninguém precisa criar conta para usar a versão 1.

## Teste das fontes

Das seis fontes testadas em 04/12/2026, quatro dão para coletar com código simples; o BNDES pede um pouco mais de trabalho e a FINEP é a única difícil, porque o site novo não entrega a lista de chamadas no HTML.

| Fonte | Como publica hoje | Como coletar | Dificuldade |
| --- | --- | --- | --- |
| [CNPq](https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao) | Página gov.br com cada chamada no HTML: título, resumo, anexos e a linha "Inscrições: dd/mm/aaaa a dd/mm/aaaa". 11 chamadas abertas no dia do teste. Sem RSS. | Coletor HTML; seguir o link "Próximo »" para a página seguinte. | Fácil |
| [FAPESP](https://fapesp.br/chamadas) | Uma página com "Chamadas Abertas (Todas)" gerada no servidor, com data-limite, área e modalidade. 21 abertas no dia do teste. A mesma chamada aparece em várias seções, e algumas têm prazo de pré-proposta separado da proposta completa. Sem RSS. | Coletor HTML + remoção de duplicadas pela URL. | Fácil |
| [FINEP](http://www.finep.gov.br/oportunidades) | As páginas de chamadas e oportunidades só mostram categorias; as chamadas vivem em endereços como [finep.gov.br/e/chamada-publica/…](https://agencia.fapesp.br/59071) e a lista provavelmente é carregada por JavaScript. | Primeiro, achar a API interna que o site usa (aba Rede do navegador). Se não houver, Playwright (navegador automatizado). | Difícil |
| [BNDES](https://www.bndes.gov.br/chamadadeinovacao) | Chamadas espalhadas por várias páginas: [inovação](https://www.bndes.gov.br/chamadadeinovacao), [seleção de fundos](https://www.bndes.gov.br/wps/portal/site/home/mercado-de-capitais/fundos-de-investimentos/chamadas-publicas-para-selecao-de-fundos), [Fundo Socioambiental](https://www.bndes.gov.br/fundosocioambiental), [Periferias](https://www.bndes.gov.br/wps/portal/site/home/onde-atuamos/social/bndes-periferias). Listas no HTML, mas datas no meio do texto. | Várias URLs para a mesma fonte e regras para achar as datas no meio do texto. | Média |
| [Transferegov](https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados) | Programas federais com período de recebimento de propostas, em CSV atualizado diariamente; há [APIs novas](https://api-publica.transferegov.gestao.gov.br/) para Gestão de Parcerias. | Baixar o CSV de programas e filtrar pela janela de recebimento para proponentes voluntários; há janelas separadas para emendas e para beneficiários específicos. | Fácil, com ressalva |
| [PNCP](https://www.gov.br/pncp/pt-br/pncp/perguntas-e-respostas) | Portal de contratações com consulta pública e gratuita, sem login. | API de consultas. É mais licitação que fomento: entra como fonte secundária. | Fácil |

Três lições que mudam o projeto:

- **Transferegov precisa de vigia de frescor.** O arquivo em lote ficou parado desde 17/07/2026 por mais de seis semanas, enquanto chamamentos novos continuavam abrindo no sistema ([Ingesto](https://ingesto.org.br/transferegov-e-portal-da-transparencia-o-que-mudou-e-o-que-nao-mudou-entre-julho-e-agosto-de-2026/)). O coletor deve checar a data de atualização e avisar quando o dado estiver velho.
- **Ministérios e autarquias usam o mesmo sistema de páginas do CNPq (gov.br).** Um único coletor gov.br configurável atende MAPA, MDA, MMA, MCTI, Capes e outros da sua lista.
- **Plataformas privadas como Prosas e GIFE:** o radar mostra o link para elas, mas só copia conteúdo depois de conferir os termos de uso de cada uma.

## Arquitetura

Quatro peças no mesmo repositório — coletores, normalizador, dados versionados e site estático — ligadas pelo GitHub Actions duas vezes por dia.

```text
FONTES (4 camadas)
  Dados abertos      Sob medida            Genéricos             Cauda longa (IA)
  Transferegov,PNCP  CNPq,FAPESP,FINEP,    gov.br, RSS,          o restante das
                     BNDES                 listas HTML           179 fontes
        \_________________|______________________|_____________________/
                                   |
GitHub Actions (um workflow, 2x por dia: A sempre, B 1x/dia, C às segundas)
  Coletores ──> Normalizar ──> Portão de qualidade ──> data/editais.json (git)
     │                                                        │
     └──> Saúde das fontes (issue se falhar ou zerar 2x)      │ build e publicação
                                                              v
SAÍDAS:  Site no GitHub Pages  ·  Canal no Telegram  ·  RSS e agenda (.ics)
                                   |
         Qualquer pessoa com o link
```

Se um coletor falhar, só aquela fonte para: o site continua no ar com os últimos dados e o painel de saúde aponta o problema.

### As quatro camadas de coleta

1. **Dados abertos e APIs** — Transferegov e PNCP. A camada mais confiável; roda primeiro.
2. **Coletores sob medida** — fontes prioridade A com estrutura própria: CNPq, FAPESP, FINEP, BNDES, Embrapii. Um arquivo Python por fonte, cada um com teste.
3. **Coletores genéricos configuráveis** — páginas gov.br, feeds RSS (sites WordPress) e listas HTML com seletores definidos no `fontes.yaml`. Adicionar uma fonte desse tipo é escrever algumas linhas de configuração, sem código novo.
4. **Cauda longa com IA** — o resto das 179 fontes. O coletor baixa a página, descarta menu, rodapé e datas do dia, e guarda uma impressão digital (hash) só do texto principal. Quando ela muda, o texto vai para o Claude Haiku extrair os editais num formato fixo, seguindo um nível de link para achar o prazo na página de cada edital. Opcional, com limite de gasto.

### Stack

| Peça | Escolha | Por quê |
| --- | --- | --- |
| Coleta | Python 3.12, httpx, selectolax, Playwright (só onde precisa), pydantic | Python é o padrão para raspagem; o pydantic garante que todo edital saia no mesmo formato |
| Dados | `data/editais.json` e `data/saude_fontes.json` no próprio repositório | O histórico do git vira o histórico dos editais; nenhum banco para administrar |
| Configuração | `fontes.yaml`, gerado a partir da sua planilha de 179 fontes | A prioridade A/B/C define a frequência de coleta |
| Agendamento | Um único workflow do GitHub Actions. Nas coletas agendadas (duas por dia): coleta, portão de qualidade, commit e publicação. Quando entra código novo: testes e publicação. O comando escolhe as fontes (A sempre, B na primeira execução do dia, C às segundas) | Gratuito em repositório público; com um workflow só, o commit dos dados nunca deixa de chegar ao site |
| Site | Astro (estático) + busca no navegador (MiniSearch); status recalculado no navegador; lista e busca com abertos + encerrados dos últimos 60 dias, mas página gerada para todo edital, para nenhum link compartilhado quebrar | Rápido; cada edital tem sua página e seu link para compartilhar |
| Hospedagem | GitHub Pages, publicado pelo próprio workflow e com o caminho base configurado no Astro (alternativa: Cloudflare Pages) | Gratuita, sem servidor |
| Alertas | Canal no Telegram, RSS e arquivo .ics de prazos; e-mail semanal na fase 5 | Telegram é gratuito e quase todo mundo já usa |
| IA (opcional) | API da Anthropic, Claude Haiku | Só para a cauda longa e para resumos |

### Alternativas descartadas

| Opção | Por que não agora |
| --- | --- |
| App completo (Next.js + Supabase + Vercel) desde o início | Login, banco e LGPD para cuidar antes de existir dado. Entra na fase 6, se fizer falta. |
| Só um agente de IA varrendo tudo (como o Hermes) | Caro e inconsistente para 179 fontes todo dia, e difícil de auditar. A IA fica só na cauda longa. |
| No-code (planilha + Make ou Zapier) | Limites dos planos gratuitos e raspagem fraca; filtros e compartilhamento ficam pobres. |
| Aplicativo nativo de celular | Loja custa e demora. O site vira app instalável (PWA) na fase 5. |

## Modelo de dados

Todo edital, venha de onde vier, sai no mesmo formato; o status é sempre calculado pelas datas, no build e de novo no navegador de quem abre o site, nunca copiado da fonte.

### Edital

| Campo | Tipo | Exemplo | Obrigatório |
| --- | --- | --- | --- |
| `id` | texto estável, do código da fonte ou da URL canônica | `cnpq-2026-27` | sim |
| `fonte_id` | texto | `cnpq` | sim |
| `titulo` | texto | Chamada CNPq/MCTI/FNDCT CT-HIDRO nº 27/2026 | sim |
| `url` | link oficial | página da chamada na fonte | sim |
| `orgao` | texto | CNPq | sim |
| `resumo` | 2 a 3 frases | objetivo da chamada | não |
| `data_abertura` | data | 2026-12-04 | não |
| `etapas` | lista de nome + data | pré-proposta: 2027-01-26 | não |
| `data_encerramento` | data ou vazio; é sempre a próxima etapa | 2027-02-01 | não |
| `prazo_texto` | texto do prazo como a fonte escreveu | final de março de 2027 | não |
| `prazo_precisao` | dia · mês · indefinido | mês | sim |
| `fluxo_continuo` | sim/não | não | sim |
| `status` | calculado | aberto · encerrando (até 7 dias) · encerrado · fluxo contínuo · previsto · sem prazo informado · retirado da fonte | sim |
| `valor_total`, `valor_por_projeto` | R$ | 5.000.000 | não |
| `tipo_apoio` | lista | não reembolsável · crédito · incentivo fiscal · bolsa · prêmio · investimento · contratação de inovação | não |
| `publico_alvo` | lista | ICT · empresa · MPE/startup · OSC · cooperativa · pesquisador · professor · estudante · município · estado · consórcio público · empresa pública · fundo de investimento | não |
| `temas` | lista | agro · socioambiental · clima · cti · saúde · social · cultura · energia · educação · infraestrutura · segurança | não |
| `abrangencia` | lista | nacional · SP · MG · GO · internacional | não |
| `documentos` | lista de links | PDF do edital, anexos, retificações | não |
| `coletado_em`, `atualizado_em` | data e hora | 2026-12-04T09:00-03:00 | sim |
| `visto_pela_ultima_vez` | data e hora | última coleta em que o edital apareceu na fonte | sim |
| `hash_conteudo` | texto | detecta retificação | sim |
| `extraido_por` | regra ou ia | mostra no site quando um campo veio da IA | sim |

Regras do normalizador:

- **Id estável:** vem do código da própria fonte (número da chamada, id na URL) ou da URL canônica. O título só entra em último caso, porque muda quando a chamada é retificada.
- **Duplicadas:** mesma URL canônica, ou mesmo número/ano + mesmo órgão + títulos compatíveis, viram um registro só (a FAPESP repete chamadas em várias seções; a Embrapii tem três séries com o mesmo "nº 01/2026"). Título que não diz o assunto ("Edital de Chamamento Público nº 1/2027") só conta como o mesmo se o prazo também for igual. Fora disso nada é fundido; a página do edital mostra "também divulgado por".
- **Prazos:** `prazo_texto` guarda o que a fonte escreveu. Se não der para virar data exata, `prazo_precisao` registra isso e o status fica "sem prazo informado"; nunca se inventa um dia. Prorrogação ou reabertura troca o prazo anterior da mesma etapa. Em chamada com etapas, `data_encerramento` é a próxima etapa; depois que a última passa, fica a data dela e o status vira encerrado.
- **Página válida:** cada fonte tem um `marcador`, um texto que só existe na página certa. Sem o marcador, a coleta conta como falha (layout mudou ou página de bloqueio); com o marcador e zero itens, dispara o alarme, e a fonte de até 3 editais só vale como vazia depois de 4 coletas zeradas seguidas. Se mais da metade dos editais abertos da fonte (e mais de 3) some de uma vez, a lista veio incompleta: também é alarme, não conta ausência, e só vale como mudança na 4ª vez seguida. Página de um edital que não abre, ou que mostra outra coisa no lugar, não apaga o prazo já conhecido.
- **Nada se apaga, nada vira zumbi:** edital que some da fonte continua no arquivo; se ficar ausente por 4 coletas seguidas bem-sucedidas, sem prazo vencido, passa a "retirado da fonte". Coleta que falhou não entra na conta.
- **Mudança estrutural:** se mais da metade dos itens de uma fonte aparecer como nova de uma vez, o radar trata como mudança no site: não alerta ninguém e abre uma issue para revisão.
- **Abrangência:** vem do edital quando ele diz; senão, da `abrangencia_padrao` da fonte (FAPESP = SP, FAPEMIG = MG, FAPEG = GO).
- **Status no navegador:** o site recalcula o status com o relógio de quem abre a página; o valor do build é só o inicial.
- **Retificação:** se o `hash_conteudo` muda, o edital ganha o selo "atualizado" e sai de novo nos alertas.
- **Temas e público:** primeiro por palavras-chave; a IA só preenche o que as regras não resolveram.

### Fonte (`fontes.yaml`)

```yaml
- id: cnpq
  nome: CNPq
  grupo: federal          # federal | estadual-SP | estadual-MG | estadual-GO | privado | sistema-S
  prioridade: A           # A = 2x/dia, B = diária, C = semanal
  tipo: sob_medida        # api | sob_medida | govbr | rss | html_lista | ia
  urls:
    - https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao
  url_institucional: https://www.gov.br/cnpq
  marcador: "Abertas para Submissão"   # texto que só existe na página certa
  abrangencia_padrao: nacional         # FAPESP: SP · FAPEMIG: MG · FAPEG: GO
  temas_padrao: [cti]
```

Cada coleta também grava a saúde da fonte em `data/saude_fontes.json`: horário da última coleta, deu certo ou falhou, quantos editais achou, mensagem de erro e há quantos dias a página não muda. Os alertas registram o que já foi enviado, e quando, em `data/alertas_enviados.json`; é esse registro que impede mensagem repetida.

## Funcionalidades

A versão 1 já resolve o essencial — achar o edital certo e não perder o prazo —; alertas e cobertura total vêm na versão 2, e contas de usuário só na 3.

### Versão 1 — MVP (fases 1 a 3)

- Lista de editais com busca por texto, ordenada pelo prazo mais próximo (fluxo contínuo no fim).
- Filtros por fonte, tema, público-alvo, tipo de apoio, abrangência (UF), status e faixa de prazo; os filtros ficam na URL, então dá para compartilhar uma busca pronta.
- Página inicial com "Encerrando em 7 dias" e "Novos nesta semana".
- Página de cada edital: resumo, prazos, valores, público, documentos e botão para o site oficial, com prévia bonita quando o link é colado no WhatsApp.
- Botão "Adicionar prazo à agenda" (arquivo .ics, funciona no Google Agenda e no celular).
- Página "Fontes monitoradas" com a última coleta e a saúde de cada fonte.
- Página "Sobre" com o aviso de que o edital oficial sempre prevalece.

### Versão 2 — cobertura e alertas (fases 4 e 5)

- As 179 fontes da planilha monitoradas.
- Canal no Telegram: edital novo assim que entra e lembrete 7 dias antes do prazo.
- RSS geral e por tema; e-mail semanal com o resumo.
- Resumo por IA a partir do PDF do edital.
- Site instalável no celular (PWA) e exportação da lista filtrada em CSV.

### Versão 3 — personalização (fase 6, opcional)

- Conta de usuário com favoritos e alertas por filtro salvo.
- Perfis salvos, por exemplo "ICT do agro em SP" ou "OSC socioambiental", com nota de aderência de cada edital.
- Quadro de candidaturas para acompanhar o que foi submetido.
- Painel para cadastrar fonte nova sem mexer em código.

## Plano de execução

Seis fases em sequência, com a fase 4 dividida em duas; o site já fica público no fim da fase 3, e cada fase só começa quando a anterior passa nos critérios de "Pronto quando". Ritmo sugerido: uma semana por fase, e duas para a fase 2. A preparação (fase 0) está em Próximos passos.

### Fase 1 — Fundação

1. Criar o repositório público radar-editais no GitHub (gh repo create), ativar o Pages com origem GitHub Actions pela API do GitHub e criar a estrutura descrita no CLAUDE.md (`coleta/`, `site/`, `data/`, `tests/`, `fontes.yaml`).
2. Modelos `Edital` e `Fonte` em pydantic, já com `etapas`, `prazo_texto`, `prazo_precisao` e `visto_pela_ultima_vez` no edital, e `marcador` e `abrangencia_padrao` na fonte. Normalização de datas brasileiras ("dd/mm/aaaa", "15 de maio de 2026", "final de março", "fluxo contínuo", "indeterminado") e cálculo de status no fuso America/Sao\_Paulo.
3. Coletores do CNPq e da FAPESP, conferindo o marcador de cada página, com o HTML real salvo em `tests/fixtures/` e testes que rodam sem internet. Na FAPESP, capturar as etapas (pré-proposta e proposta completa).
4. Comando `python -m coleta rodar --fonte cnpq` (ou `--todas`, ou `--agenda auto`), que grava `data/editais.json` e `data/saude_fontes.json`.
5. Workflow `teste-acesso.yml`, disparado à mão, que baixa a URL de cada fonte A a partir do GitHub Actions e registra o código HTTP, o tempo de resposta e se o marcador aparece (código 200 pode ser página de bloqueio).
6. Site Astro mínimo: lista e página do edital lendo o JSON.

Pronto quando:

- [ ] `pytest` passa.
- [ ] Uma coleta real traz todas as chamadas abertas das duas páginas, sem duplicadas (no teste de 04/12/2026 eram 11 do CNPq e 21 da FAPESP).
- [ ] Datas conferidas em 5 editais contra o site oficial, incluindo um com pré-proposta e um com prazo vago.
- [ ] O teste de acesso mostra quais fontes A respondem ao GitHub Actions com o marcador presente. Se alguma for bloqueada, a alternativa (ver Riscos) está decidida antes da fase 2.
- [ ] O site local mostra a lista ordenada por prazo.

### Fase 2 — Fontes prioritárias

1. Transferegov: programas com janela aberta para proponentes voluntários, a partir do CSV diário. Conferir nos dados reais os valores de situação. Como a extração diária termina até as 9h, só considerar desatualizado o arquivo com mais de 2 dias.
2. Coletor genérico gov.br e coletor genérico RSS.
3. BNDES (lista de páginas) e Embrapii.
4. FINEP: no primeiro dia da fase, o Claude abre o site no navegador e anota as chamadas abertas (nome e prazo) em `docs/fontes/finep-gabarito.md`. Depois investigar a API interna do site; se não existir, Playwright, com o navegador guardado em cache entre execuções. Registrar o que foi descoberto em `docs/fontes/finep.md`.
5. Classificação por palavras-chave (temas, público-alvo, tipo de apoio e UF), com a `abrangencia_padrao` da fonte quando o edital não disser.
6. Duplicadas entre fontes só pela regra do modelo de dados (mesma URL, ou mesmo número/ano + órgão); nos demais casos, "também divulgado por".

Pronto quando:

- [ ] As fontes A coletam sem erro, e com itens, por 3 dias seguidos.
- [ ] Numa amostra de 30 editais conferida pelo Claude contra a página oficial, pelo menos 85% têm tema e público-alvo corretos.
- [ ] A FINEP traz todas as chamadas do gabarito anotado no navegador.

### Fase 3 — No ar

1. Um único workflow, `radar.yml`, com dois caminhos. Coleta agendada ou manual: coleta (`--agenda auto`) → portão de qualidade → commit dos dados → build → publicação. Push de código novo: testes → build → publicação. Nada de workflow de deploy separado: commit feito com o token do Actions não dispara outro workflow.
2. Portão de qualidade antes do commit: se o total de editais abertos cair mais de 40% em relação à coleta anterior (recalculando a anterior com a data de hoje, para não contar quem venceu: só a virada de 2026 para 2027 tira 39%), ou um campo obrigatório vier vazio em massa, os dados anteriores são mantidos e uma issue é aberta.
3. No YAML: disparo a cada 2 horas, num minuto quebrado como :17, e coleta só no primeiro depois das 5h e no primeiro depois das 15h de Brasília (`coleta/agenda.py`), porque o GitHub atrasa o agendamento em 5 a 8 horas e às vezes o pula; disparo manual, `permissions` (`contents: write`, `pages: write`, `id-token: write`, `issues: write`), `concurrency` com `cancel-in-progress: false` e `git pull --rebase` antes do push.
4. Fonte que falhar, perder o marcador ou zerar itens depois de ter trazido itens, por 2 coletas seguidas, abre uma issue automática; as outras fontes seguem coletando.
5. `site` e `base` configurados no `astro.config` para o endereço `usuario.github.io/radar-editais/`.
6. Busca (MiniSearch), filtros na URL e página inicial com "Encerrando em 7 dias" e "Novos nesta semana". A lista e a busca carregam abertos + encerrados dos últimos 60 dias e recalculam o status no navegador; a página individual é gerada para todo edital, para nenhum link compartilhado quebrar.
7. Páginas Fontes monitoradas e Sobre, prévia para WhatsApp (Open Graph) mostrando o prazo, nunca a palavra de status, arquivo .ics de prazo e nota 90 ou mais no Lighthouse (celular).

Pronto quando:

- [ ] O link público abre bem no celular, com CSS e links funcionando.
- [ ] Os dados se atualizam e o site muda sozinho por 7 dias, sem ninguém mexer.
- [ ] Uma falha simulada e uma fonte zerada abrem issue e não derrubam o site.
- [ ] Uma coleta simulada com queda de 50% nos editais não é publicada e abre issue.
- [ ] Um edital com prazo vencido aparece como encerrado mesmo antes da coleta seguinte.
- [ ] O link de um edital encerrado há mais de 60 dias continua abrindo.
- [ ] Dois disparos ao mesmo tempo não geram conflito de push.

### Fase 4a — As 179 fontes: importação e coletores genéricos

1. Script que lê a planilha e gera o `fontes.yaml`, sugerindo para cada fonte o tipo de coletor (tem RSS? é gov.br? tem lista HTML simples?), o `marcador` e a `abrangencia_padrao`. O script detecta sozinho separador (vírgula ou ponto e vírgula) e codificação (UTF-8 ou Windows-1252), porque o Excel em português costuma salvar diferente.
2. Ativar as fontes dos tipos `govbr`, `rss` e `html_lista`, ajustando seletores quando preciso.
3. Frequência por prioridade via `--agenda auto`: A em toda execução, B na primeira do dia, C às segundas.
4. Relatório de cobertura na página de fontes: quantas por tipo, quantas com itens, quantas vazias de verdade e quantas falhando.

Pronto quando:

- [ ] As 179 fontes estão no `fontes.yaml`, cada uma com tipo de coletor, marcador e abrangência padrão.
- [ ] Pelo menos 90% das fontes gov.br, RSS e lista HTML respondem com o marcador presente; as que trazem zero itens com o marcador presente contam como vazias de verdade.

### Fase 4b — Cauda longa com IA

1. Coletor `ia`: baixa a página, confere o marcador, descarta menu, rodapé e datas do dia, e calcula o hash só do texto principal (ou da lista de links de editais). A IA só é chamada quando esse hash muda.
2. Para cada edital encontrado, seguir um nível de link (página do edital ou PDF), com limite por fonte, para achar o prazo.
3. Saída validada pelo pydantic; limite de gasto por execução e por mês em `LIMITE_GASTO_IA_MENSAL`. Quando o teto chega, as fontes C param antes das B; as fontes A não usam IA.

Pronto quando:

- [ ] O gasto com IA fica dentro do limite por 2 semanas, sem cortar fontes no meio do mês.
- [ ] Pelo menos 70% dos editais da cauda longa têm prazo ou "fluxo contínuo" identificado.

### Fase 5 — Alertas e compartilhamento

1. Bot do Telegram, administrador do canal, postando os editais novos e um lembrete 7 dias antes do prazo. A primeira coleta de cada fonte, inclusive das que entrarem depois, roda em modo silencioso: marca tudo como visto e não envia nada.
2. No máximo 10 mensagens individuais por execução; o resto vai num resumo único com link para o site. Pausa de 3 s entre envios e respeito ao `retry_after` que o Telegram devolve com o erro 429.
3. Fonte em que mais da metade dos itens aparece como nova de uma vez é tratada como mudança estrutural: sem alerta, com issue para revisão.
4. Registro de cada envio em `data/alertas_enviados.json`, consultado antes de mandar qualquer mensagem.
5. RSS geral e por tema (`/rss.xml`, `/rss/agro.xml`).
6. E-mail semanal por um serviço de newsletter com plano gratuito.
7. PWA (manifest e service worker), exportação em CSV e resumo por IA a partir do PDF do edital.

Pronto quando:

- [ ] Edital novo aparece no Telegram, sozinho ou no resumo, na mesma execução que o coletou.
- [ ] Ligar o bot, adicionar uma fonte nova ou mudar os links de uma fonte não gera envio em massa.
- [ ] Nenhum alerta repetido e nenhum erro 429 sem tratamento em 7 dias de uso.

### Fase 6 — Personalização (opcional)

1. Supabase (Postgres e login por e-mail), com o site estático continuando a ler um export dos dados.
2. Favoritos, filtros salvos e alertas por e-mail para cada usuário.
3. Perfis com nota de aderência.
4. Política de privacidade e termos de uso (LGPD).

Pronto quando:

- [ ] Um usuário cria conta, salva um filtro e recebe alerta só do que combina com ele.

## Instruções para o Claude Code

O Claude Code trabalha melhor com três coisas: um `CLAUDE.md` na raiz com as regras do projeto, este plano salvo como `docs/PLANO.md` e um pedido por fase, nunca o projeto inteiro de uma vez.

### Como usar

1. Use o kit `radar-editais.zip`: descompacte e abra a pasta no Claude Code (app desktop ou terminal). Ele já traz o `CLAUDE.md`, este plano em `docs/PLANO.md`, regras de bloqueio em `.claude/settings.json` (nunca forçar push, nunca ler o `.env`) e os comandos `/proxima-fase` e `/red-test`.
2. Digite `/proxima-fase`. O Claude Code lê o "Estado atual" do `CLAUDE.md`, descobre a fase seguinte, mostra o plano, executa e confere sozinho, inclusive datas e gabaritos. Só para quando precisa de algo que ele não pode fazer (login, tokens, autorizar gasto).
3. Uma fase por sessão. No fim de cada uma, ele atualiza o "Estado atual", faz commit e envia ao GitHub.
4. `/red-test` revisa a fase atual como um revisor cético e já corrige o que encontrar.
5. Prefira rodar no seu computador: as coletas precisam acessar os sites das fontes. Numa sessão na nuvem, a rede vem limitada por padrão; libere os domínios das fontes ou mude o acesso para Full nas configurações do ambiente ([Claude Code Docs](https://code.claude.com/docs/en/cloud-environments.md)).
6. Os prompts por fase, mais abaixo, continuam valendo para quem preferir conduzir à mão.

### CLAUDE.md

```markdown
# Radar de Editais

Site público que reúne editais de fomento do Brasil (FINEP, BNDES, FAPESP, CNPq,
Transferegov e as demais fontes do fontes.yaml), atualizado automaticamente.

## Antes de começar
- O plano completo está em docs/PLANO.md. Execute só a fase pedida; não adiante fases.
- Para avançar, o usuário digita /proxima-fase (.claude/skills/proxima-fase).
  Uma fase por sessão, sem passos manuais para o usuário (só login, token e gasto).
- Nomes no código em português sem acento (data_encerramento). Comentários,
  mensagens e commits em português.
- Adapte os comandos ao sistema operacional da máquina (Windows, macOS ou Linux).

## Estrutura
- coleta/                 pacote Python
  - modelos.py            Edital e Fonte (pydantic)
  - normalizar.py         datas BR, etapas, status, duplicadas na mesma fonte
  - classificar.py        temas, público-alvo, tipo de apoio e UF por palavras-chave
  - duplicadas.py         a mesma chamada em mais de uma fonte
  - portao.py             portão de qualidade antes do commit
  - alertas.py            Telegram, com registro em data/alertas_enviados.json
  - coletores/            um arquivo por fonte (cnpq.py, fapesp.py, finep.py...)
  - coletores/genericos/  govbr.py, rss.py, html_lista.py, ia.py
  - __main__.py           python -m coleta rodar --fonte X | --todas | --agenda auto
- data/editais.json, data/saude_fontes.json, data/alertas_enviados.json
                          saída versionada; nunca editar à mão
- fontes.yaml             cadastro das fontes (com marcador e abrangencia_padrao)
- site/                   Astro; lê ../data/*.json no build
- tests/                  pytest; tests/fixtures/ guarda HTML real das fontes
- docs/                   PLANO.md, red-tests.md e fontes/ (notas e gabaritos)
- .claude/                settings.json (regras de bloqueio) e skills/
                          (proxima-fase, red-test)
- .github/workflows/      radar.yml (coleta e publicação; testes quando há código novo)
                          e teste-acesso.yml (disparo manual)

## Comandos
- pip install -e ".[dev]"
- pytest
- python -m coleta rodar --todas
- no diretório site/: npm install e npm run dev

## Regras
1. Todo coletor devolve list[Edital] validada; só o __main__ grava o JSON.
2. Uma fonte com erro nunca derruba as outras: capture, registre em
   saude_fontes.json e siga. Cada fonte tem um marcador: sem ele na página, a
   coleta é falha. Zero itens numa fonte que trazia itens também dispara o alarme;
   só fonte de até 3 editais, zerada 4 vezes seguidas, passa a valer como vazia.
   Mais da metade dos abertos da fonte (e mais de 3) sumindo de uma vez é lista
   incompleta: alarme, sem contar ausência; na 4ª vez seguida, vale como mudança.
   Página de edital que não abriu nunca apaga o prazo já conhecido.
3. Coletor novo vem com fixture HTML e teste. Testes nunca acessam a internet.
4. Educação com os sites: User-Agent com e-mail de contato, no máximo 1
   requisição por segundo por domínio, timeout de 30 s, 3 tentativas com espera
   crescente, respeitar robots.txt.
5. Datas no fuso America/Sao_Paulo. Status é calculado em normalizar.py e
   recalculado no navegador; nunca copiado da fonte.
6. Nada de inventar: prazo que não vira data exata fica em prazo_texto, com
   prazo_precisao, e status "sem prazo informado". Chamada com etapas usa a
   próxima etapa como data_encerramento; depois da última, fica a data dela.
   Abrangência: do edital, senão abrangencia_padrao da fonte.
7. id vem do código da fonte ou da URL canônica; título só em último caso.
   Nunca apagar edital: ausente por 4 coletas bem-sucedidas -> "retirado da
   fonte". Coleta que falhou não conta.
8. Um único workflow coleta e publica. Commit feito com GITHUB_TOKEN não dispara
   outro workflow, então não crie deploy.yml separado. concurrency com
   cancel-in-progress: false. Portão de qualidade antes do commit: queda de mais
   de 40% nos abertos (sem contar os que venceram pela data) ou campo obrigatório
   vazio em massa -> manter os dados anteriores e abrir issue.
9. Git local: sempre git pull --rebase antes do push e nunca git push --force;
   o robô grava dados no main duas vezes por dia, e os dados ficam no main.
10. Astro com site e base para usuario.github.io/radar-editais/; todo link e
    asset montado a partir da base. Página gerada para todo edital; só a lista
    e a busca usam a janela de 60 dias. A prévia (Open Graph) mostra o prazo,
    nunca o status.
11. Alertas: primeira coleta de cada fonte é silenciosa; no máximo 10 mensagens
    por execução e o resto num resumo; pausa de 3 s e respeito ao retry_after;
    mais da metade dos itens novos de uma vez = mudança estrutural, sem alerta
    e com issue. Consultar data/alertas_enviados.json antes de qualquer envio.
12. IA só em coletores/genericos/ia.py e no resumo. Hash do texto principal,
    nunca da página inteira. Saída validada pelo pydantic; respeitar
    LIMITE_GASTO_IA_MENSAL (no teto, C para antes de B). Datas das fontes A
    sempre por regra, nunca por IA.
13. Segredos (TELEGRAM_BOT_TOKEN, ANTHROPIC_API_KEY) só em GitHub Secrets ou
    .env; .env fica no .gitignore.
14. Antes de dizer que terminou: rodar pytest e uma coleta real da fonte
    alterada, e mostrar quantos editais vieram. Commits pequenos.

## Estado atual
- Fase em andamento: 0 (preparação)
- Fontes funcionando: nenhuma
- Pendências: —
```

### Prompts por fase

| Fase | Cole no Claude Code |
| --- | --- |
| 1 | Leia o CLAUDE.md e o docs/PLANO.md. Vamos executar só a Fase 1. Antes de escrever código, mostre a lista de arquivos que vai criar e suas dúvidas. Depois implemente, rode os testes e uma coleta real do CNPq e da FAPESP, e me mostre 5 editais com as datas para eu conferir no site oficial, um deles com pré-proposta. Crie também o teste-acesso.yml (código HTTP + marcador), envie ao GitHub e me diga como dispará-lo. |
| 2 | Fase 2 do docs/PLANO.md. Anote pelo navegador as chamadas abertas da FINEP em docs/fontes/finep-gabarito.md. Comece pelo Transferegov, só com a janela de proponentes voluntários, e pelos coletores genéricos gov.br e RSS. Para a FINEP, abra o site com Playwright, observe as requisições de rede e me diga se existe uma API JSON antes de decidir como coletar. |
| 3 | Fase 3: crie o radar.yml como workflow único, com os dois caminhos do plano (coleta com portão de qualidade; testes quando há código novo), coleta às 7h e às 16h de Brasília (em UTC, num minuto quebrado como :17), permissions, concurrency com cancel-in-progress: false e git pull --rebase. Configure o base do Astro e gere página para todo edital. Depois simule a falha de uma fonte e uma queda de 50% nos dados e me mostre as issues abertas. |
| 4a | Fase 4a: a planilha de fontes está em data/fontes\_planilha.csv. Gere o fontes.yaml sugerindo tipo de coletor, marcador e abrangência padrão de cada fonte, me mostre o resumo por tipo e ative as fontes gov.br, RSS e lista HTML. |
| 4b | Fase 4b: implemente o coletor ia com hash do texto principal, um nível de link por edital e o limite de gasto que eu definir. Rode em 10 fontes e me mostre o custo e quantos editais vieram com prazo. |
| 5 | Fase 5: o token do bot está no secret TELEGRAM\_BOT\_TOKEN, o canal é @SEU\_CANAL e o bot já é administrador dele. Implemente os alertas com primeira coleta silenciosa, no máximo 10 mensagens por execução mais um resumo, detecção de mudança estrutural e registro em data/alertas\_enviados.json; depois o RSS por tema e o PWA. Teste mandando uma mensagem de exemplo no canal. |
| 6 | Fase 6 (opcional): proponha o esquema no Supabase e a migração do JSON antes de implementar login, favoritos e alertas por usuário. |

## Custos, riscos e cuidados legais

Até a fase 3 o custo é zero; o único gasto variável é a IA da cauda longa, que tem teto definido por você. O maior risco é site de fonte mudar de layout, e o plano trata isso com alerta automático.

### Custos

| Item | Custo | Observação |
| --- | --- | --- |
| GitHub: repositório público, Actions e Pages | R$ 0 | Actions é gratuito em repositório público com runners padrão e em runners próprios ([GitHub Docs](https://docs.github.com/en/actions/reference/usage-limits-billing-and-administration)) |
| Bot e canal do Telegram | R$ 0 |  |
| Claude Code | a assinatura que você já usa |  |
| API da Anthropic (fases 4 e 5, opcional) | variável, com teto | Defina um limite mensal no Console da Anthropic e no `LIMITE_GASTO_IA_MENSAL` |
| Domínio próprio .com.br (opcional) | anuidade do Registro.br | Sem domínio, o endereço fica em github.io |
| Supabase (fase 6, opcional) | plano gratuito para começar | Só se houver contas de usuário |

### Riscos

| Risco | O que acontece | Como o plano trata |
| --- | --- | --- |
| Site da fonte muda o layout | O coletor para de achar editais, às vezes sem dar erro nenhum | Marcador por fonte, teste com HTML salvo e issue automática depois de 2 falhas ou de 2 coletas com zero itens; a camada de IA serve de reserva |
| Fonte bloqueia acesso de fora do Brasil | Os servidores do GitHub Actions ficam, em geral, fora do país e podem ser recusados | Descoberto já na fase 1 pelo teste de acesso. Alternativa: rodar só aquela fonte num runner próprio, gratuito no GitHub, mas que exige um computador sempre ligado ou um servidor no Brasil (aí deixa de ser custo zero) |
| Bug publica dado errado | Um erro no normalizador iria ao ar sozinho | Portão de qualidade: queda brusca ou campo vazio em massa mantém os dados anteriores e abre issue |
| Push do Claude Code recusado | O robô grava dados no `main` duas vezes por dia; forçar o envio apagaria esses dados | Sempre `git pull --rebase` antes do push e nunca `--force` (regra no CLAUDE.md) |
| Dado aberto desatualizado | Edital aberto não aparece (caso do Transferegov em 2026) | Vigia de frescor, com tolerância de 2 dias, e aviso na página de fontes |
| Agendamento desligado | O GitHub desliga agendamentos de repositório público após 60 dias sem atividade ([GitHub Docs](https://docs.github.com/en/enterprise-server@3.16/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)) | O commit de cada coleta no `main` mantém o repositório ativo, e a página de saúde mostra a data da última coleta |
| Status desatualizado entre coletas | Edital vencido apareceria aberto até a coleta seguinte | Status recalculado no navegador de quem abre o site |
| Alertas em massa ou bloqueados | Ligar o bot, adicionar fonte ou uma fonte mudar seus links dispararia centenas de mensagens; acima de 20 por minuto num grupo, o Telegram devolve erro 429 ([Telegram Bots FAQ](https://core.telegram.org/bots/faq)) | Primeira coleta silenciosa, detecção de mudança estrutural, no máximo 10 mensagens por execução mais um resumo, e registro de envios |
| IA erra uma data | Prazo errado no site | Campo marcado como extraído por IA, validação de formato e, nas fontes A, datas sempre extraídas por regra |
| Gasto com IA sobe | Conta inesperada ou cobertura cortada no meio do mês | Hash só do texto principal, para a IA não ser chamada à toa; teto por execução e por mês, com as fontes C cortadas antes das B |

### Cuidados legais

- Coletar só informação pública e sempre apontar para o edital oficial; não hospedar cópia dos PDFs.
- Respeitar robots.txt e termos de uso; plataformas privadas (Prosas, por exemplo) só com link ou autorização.
- Aviso fixo em todas as páginas: "Confira sempre o edital oficial; em caso de divergência, ele prevalece."
- A versão 1 não guarda dado pessoal. Na fase 6, com contas e e-mails, entram política de privacidade, consentimento e opção de excluir a conta (LGPD).

## Próximos passos

A fase 0 é sua e leva uma tarde: contas, configuração e login do GitHub, instalações e a planilha de fontes em CSV. Com isso pronto, o primeiro prompt da tabela acima já pode ser colado no Claude Code.

- [ ] Criar conta no GitHub, se ainda não tiver.
- [ ] Instalar Git, Python 3.12 ou mais novo, Node.js (versão LTS), o GitHub CLI e o Claude Code num computador pessoal, sem bloqueio de acesso ao Claude.
- [ ] Rodar `gh auth login` no terminal. Com isso, o Claude Code cria o repositório `radar-editais` e ativa o Pages na fase 1; se a API do GitHub recusar, ele pede para você escolher "GitHub Actions" em Settings → Pages.
- [ ] Descompactar o kit e abrir a pasta no Claude Code. Sem o kit: criar a pasta, salvar este documento como `docs/PLANO.md` e criar o `CLAUDE.md`.
- [ ] Exportar a planilha das 179 fontes, com nome, grupo, prioridade, URL de editais e URL institucional, em "CSV UTF-8" (no Excel: Salvar como → CSV UTF-8), como `data/fontes_planilha.csv` (usada na fase 4a).
- [ ] Escolher um e-mail de contato do projeto para identificar os coletores junto aos sites.
- [ ] Para a fase 5: criar o bot no Telegram com o @BotFather, criar um canal público e adicionar o bot como administrador do canal; o token vai para os Secrets do GitHub, nunca para o código.
- [ ] Para a fase 4b, se quiser a camada de IA: conta no Console da Anthropic com limite de gasto mensal.
- [ ] Decidir o nome final e se vale ter domínio próprio.

O gabarito da FINEP não entra aqui: o Claude levanta no primeiro dia da fase 2, para não chegar desatualizado.

## Fontes consultadas

- [CNPq — chamadas abertas para submissão](https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao)
- [FAPESP — chamadas de propostas](https://fapesp.br/chamadas)
- [FINEP — oportunidades](http://www.finep.gov.br/oportunidades) e [notícia com o novo formato de link de chamada](https://agencia.fapesp.br/59071)
- [BNDES — chamadas públicas para contratação de inovação](https://www.bndes.gov.br/chamadadeinovacao)
- [Transferegov — download de dados](https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados) e [APIs de dados abertos](https://api-publica.transferegov.gestao.gov.br/)
- [Ingesto — atraso nos dados do Transferegov em 2026](https://ingesto.org.br/transferegov-e-portal-da-transparencia-o-que-mudou-e-o-que-nao-mudou-entre-julho-e-agosto-de-2026/)
- [PNCP — perguntas e respostas](https://www.gov.br/pncp/pt-br/pncp/perguntas-e-respostas)
- [GitHub Docs — cobrança do Actions](https://docs.github.com/en/actions/reference/usage-limits-billing-and-administration) e [desativação de workflows agendados](https://docs.github.com/en/enterprise-server@3.16/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)
