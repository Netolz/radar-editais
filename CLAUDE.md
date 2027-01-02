# Radar de Editais

Site público que reúne editais de fomento do Brasil (FINEP, BNDES, FAPESP, CNPq,
Transferegov e as demais fontes do fontes.yaml), atualizado automaticamente.

## Antes de começar
- O plano completo está em docs/PLANO.md. Execute só a fase pedida; não adiante fases.
- Para avançar, o usuário digita /proxima-fase (.claude/skills/proxima-fase).
  Uma fase por sessão, sem passos manuais para o usuário: anotar e conferir é
  trabalho do Claude. Só pare para login, token nos Secrets, conta ou gasto.
- Primeira vez (o usuário escreve "prepare o projeto"), nesta ordem:
  1. Se existir config-claude/ e não existir .claude/, renomeie config-claude/
     para .claude/.
  2. Confira git, python (ou py), node e gh. Se faltar algum, instale com
     winget install --id <id> --exact --source winget
     --accept-package-agreements --accept-source-agreements (Node:
     OpenJS.NodeJS.LTS) e avise o usuário para clicar em "Sim" na janela do
     Windows, que pode aparecer só piscando na barra de tarefas.
  3. Se gh auth status disser que não há login, rode
     gh auth login --hostname github.com --git-protocol https --web
     e explique em passos simples: copiar o código de 8 caracteres, abrir
     https://github.com/login/device, colar o código e clicar em Authorize
     (sem conta: criar em https://github.com/signup). Depois rode
     gh auth setup-git. Nunca peça senha ou token no chat.
  4. Peça ao usuário para abrir uma sessão nova, para os comandos
     /proxima-fase e /red-test aparecerem.
- Nomes no código em português sem acento (data_encerramento). Comentários,
  mensagens e commits em português.
- Adapte os comandos ao sistema operacional da máquina (Windows, macOS ou Linux).

## Estrutura
- coleta/                 pacote Python
  - modelos.py            Edital e Fonte (pydantic)
  - normalizar.py         datas BR, etapas, status, duplicadas na mesma fonte
  - classificar.py        temas, público-alvo, tipo de apoio e UF por palavras-chave
  - duplicadas.py         a mesma chamada em mais de uma fonte
  - agenda.py             se este disparo do GitHub é hora de coletar (sem dependências)
  - portao.py             portão de qualidade antes do commit e issues automáticas
  - alertas.py            Telegram, com registro em data/alertas_enviados.json
  - coletores/            um arquivo por fonte (cnpq.py, fapesp.py, finep.py...)
  - coletores/genericos/  govbr.py, rss.py, html_lista.py, ia.py
  - __main__.py           python -m coleta rodar --fonte X | --todas | --agenda auto
                          (e portao / avisar, usados pelo radar.yml)
- data/editais.json, data/saude_fontes.json, data/alertas_enviados.json
                          saída versionada; nunca editar à mão
- fontes.yaml             cadastro das fontes (com marcador e abrangencia_padrao)
- site/                   Astro; lê ../data/*.json no build. As regras (status,
                          prazo, ordem, filtros, .ics) ficam em src/lib, puras, e
                          valem no build e no navegador; testes em site/tests.
                          luz.ts (WebGL, a luz do radar) e luz-fundo.ts (worker que
                          a desenha); src/luz.avif é a foto da mesma cena. previa.ts
                          (sharp) faz no build a prévia de link de cada edital aberto
- tests/                  pytest; tests/fixtures/ guarda HTML real das fontes
- video/                  vídeo de 12 s da página Sobre, em Remotion; fora do site e
                          do workflow, só gera site/public/radar.mp4 e radar.jpg
- docs/                   PLANO.md, red-tests.md, fontes/ (notas e gabaritos) e
                          design/ (DESIGN.md: cores, letra, forma, movimento, marca)
- .claude/                settings.json (regras de bloqueio) e skills/
                          (proxima-fase, red-test; Ponytail, Superpowers e as de
                          design, de terceiros, com versões em skills/ORIGEM.md)
- .github/workflows/      radar.yml (coleta e publicação; testes quando há código novo)
                          e teste-acesso.yml (disparo manual)

## Comandos
- Ambiente Python (uma vez): python -m venv .venv e depois
  .venv\Scripts\python -m pip install -e ".[dev]" (Windows) ou
  .venv/bin/python -m pip install -e ".[dev]" (Linux/macOS). Os comandos abaixo
  usam esse python (.venv\Scripts\python no Windows).
- pytest e, no diretório site/, npm test
- python -m coleta rodar --todas (sai com 0 mesmo se uma fonte falhar; a falha
  fica em data/saude_fontes.json; --estrito sai com 1)
- python -m coleta testar-acesso
- gh workflow run radar.yml (coleta agora). Com -f aceitar_queda=true, publica
  mesmo com queda de mais de 40%: só depois de conferir que a queda é verdadeira
- no diretório site/: npm install e npm run dev (Astro 7 pede Node >= 22.23.4)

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
8. Um único workflow coleta e publica. Dispara a cada 2 horas, porque o GitHub
   atrasa o agendamento em horas; coleta.agenda só deixa coletar no primeiro
   disparo depois das 5h e no primeiro depois das 15h. Commit feito com GITHUB_TOKEN não dispara
   outro workflow, então não crie deploy.yml separado. concurrency com
   cancel-in-progress: false. Portão de qualidade antes do commit: queda de mais
   de 40% nos abertos (sem contar os que venceram pela data) ou campo obrigatório
   vazio em massa -> manter os dados anteriores e abrir issue.
9. Git local: sempre git pull --rebase antes do push e nunca git push --force;
   o robô grava dados no main duas vezes por dia, e os dados ficam no main.
   Com o robô ativo (fase 3 em diante), coleta local é só para conferir: antes
   do commit, git restore data/ para não brigar com os dados do robô.
   Campo novo no Edital ou na saúde precisa de valor padrão, para o JSON já
   gravado continuar válido.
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

## Backup
O usuário pediu uma versão salva antes de cada mudança. Cada backup é uma tag
backup-AAAA-MM-DD no GitHub e um arquivo em D:\Documentos\radar-editais-backup\.
- Antes de começar uma fase ou mudança no projeto, com o main limpo, atualizado e
  a última publicação boa: se git diff --quiet <última tag> -- . ":!data" acusar
  diferença, crie um backup novo (segundo do mesmo dia: sufixo -2):
  git tag -a <tag> -m "<o que está pronto>"; git push origin <tag>;
  git bundle create <pasta>/<tag>.bundle --all; git bundle verify <arquivo>.
- Nunca mova nem apague uma tag de backup.
- Voltar, só quando o usuário pedir, com um commit novo e sem mexer no histórico:
  1. git tag -a antes-de-voltar-AAAA-MM-DD, para a versão atual não se perder.
  2. git restore --source=<tag> --staged --worktree -- . ":!data"
     Os dados ficam os de hoje: voltar data/ perderia editais do robô e
     repetiria alertas já enviados.
  3. pytest, npm test e build. Os modelos recusam campo desconhecido: se os dados
     tiverem um campo criado depois do backup, tire só esse campo, por script.
  4. commit, git pull --rebase, push, e conferir o site no ar.
- Fora da tag: a skill remotion-best-practices (cópia na mesma pasta do disco) e o
  que se reinstala (.venv, node_modules).

## Skills em todo trabalho
O usuário pediu Ponytail e Superpowers em tudo daqui para a frente. Chame a skill
com a ferramenta Skill antes de começar; não siga de memória.
- Sempre que mexer em código: ponytail, nível full. Antes do commit final de uma
  fase ou correção: ponytail-review no que mudou.
- Função ou correção nova: test-driven-development (o teste falha antes).
- Erro, teste quebrado ou fonte com falha: systematic-debugging antes de corrigir.
- Fase com várias partes: writing-plans e depois executing-plans.
- Pedido que não está no docs/PLANO.md: brainstorming.
- Antes de dizer que terminou: verification-before-completion.

O usuário também pediu as skills de design ao longo de todo o projeto. Mexeu no
que a pessoa vê (página, componente, CSS, texto, imagem, mensagem do Telegram):
- Primeiro leia docs/design/DESIGN.md: a direção já está escolhida. Siga; se
  mudar algo de propósito, atualize o arquivo.
- Página ou componente: frontend-design, taste-skill e impeccable. Textos:
  taste-copywriting.
- Animação: impeccable, em reference/animate.md (é a "animate" que ele pediu).
- Luz, vidro, WebGL (site/src/lib/luz.ts): shader-dev.
- Marca, ícone ou peça nova: brandkit. Imagem parada (prévia, cartaz): canvas-design.
- Vídeo: remotion-best-practices (fora do git; se faltar, ORIGEM.md diz de onde
  baixar).
- Acabamento e revisão, se estiverem na conta do usuário (não ficam no projeto):
  audit-suite:web-design-guidelines, audit-suite:make-interfaces-feel-better e
  ux-grandmaster:refining-generated-designs. DESIGN.md vence onde discordarem
  (sombra no lugar de linha, por exemplo).
- Antes de dizer que terminou: ver as páginas em 320, 375, 768, 1440 e 1920 px, usar só
  o teclado, ligar "reduzir movimento" e medir o Lighthouse no celular (90 ou mais;
  em 31/12/2026 deu 100).

Se uma skill discordar deste arquivo ou do usuário, ela perde. Na prática:
- Não pare para pedir aprovação nem para o usuário escolher como executar: as
  fases do PLANO.md já estão aprovadas. Escolha, siga e registre a escolha.
- Trabalho direto no main, sem worktree, branch ou PR. Subagentes, só se o
  usuário pedir; sem eles, execute e revise na própria sessão.
- O "mínimo de código" do Ponytail não corta as regras acima: fixture, teste,
  marcador, validação e registro de falha continuam obrigatórios.
- Código que já existe não é apagado por ter nascido sem teste antes.
- Nada publicado em repositório de terceiros (diagnosing-superpowers oferece
  abrir issue) e ponytail-task-to-pr só quando o usuário chamar.
- Respostas em português simples, mesmo quando a skill traz modelo em inglês.

## Estado atual
- Fase concluída: 3 (no ar, 30/12/2026). Próxima: 4a (importar as 179 fontes)
- No ar: https://netolz.github.io/radar-editais/, atualizado pelo radar.yml de manhã
  e à tarde (regra 8). Visual refeito em 30/12/2026 e, em 31/12/2026, de cor chapada para
  "vidro aceso": mesmas cores, letra e funcionamento, com luz e material
  (docs/design/DESIGN.md, seção Luz). Em 01/01/2027, editais como bolinhas de luz
  que balançam, e cena mais leve; no mesmo dia, polimento de todas as páginas
  (textos da lista, página Fontes, painel do edital, filtros, celular). Na mesma
  madrugada, o radar passou a trabalhar em todas as páginas (Cena.astro), a página
  Fontes ganhou a agenda de seis meses, e cada edital aberto, a própria prévia de link.
  O início tem o radar interativo (áreas, ficha e avanço no tempo), em
  site/src/components/Radar.astro.
- E-mail de contato do projeto (User-Agent): netolzradardeeditais@gmail.com
- Repositório: https://github.com/Netolz/radar-editais (Pages com origem GitHub
  Actions)
- Fontes em 30/12/2026, com o número de editais da coleta real (todas funcionam
  pelo robô, menos o BNDES, que recusa o GitHub; ver Pendências):
  bndes 6, capes 37, cnpq 12, embrapii 8, fapesc 3,
  fapesp 19, finep 34, minc 1, transferegov 25. No arquivo: 150.
- Conferências (como e quando, em docs/fontes/):
  - Fase 1: 5 editais do CNPq e da FAPESP, datas conferidas pelo usuário.
  - Fase 2, pelo Claude: FINEP com 34 de 34 chamadas do gabarito e prazos iguais;
    tema e público certos em 26 de 30 editais sorteados (87%; meta 85%).
  - Fase 3, pelo Claude, no GitHub e no site publicado: 150 de 150 páginas abrem,
    36 delas de editais encerrados há mais de 60 dias; Lighthouse no celular 100;
    relógio adiantado mostra os vencidos como encerrados; no ramo de simulação,
    queda de 62 para 21 abertos não foi publicada e abriu issue, FAPESP sem
    marcador e Embrapii zerada abriram issue, dois disparos juntos gravaram sem
    conflito; a coleta boa no main fechou as issues.
- Red test: fase 1 feito em 09/12/2026 (docs/red-tests.md, rodada 3); fase 2 feito em
  30/12/2026 (rodada 4: 1 bloqueador, 7 graves e 10 médios, todos corrigidos); fase 3
  feito em 02/01/2027, antes da apresentação de 04/01 (rodada 5, coleta e robô: 3
  graves e 7 médios; rodada 6, site e design: 3 graves e 5 médios; todos corrigidos).
- Pendências:
  - BNDES recusa conexão vinda do GitHub Actions desde 30/12/2026 (em 09/12
    respondia). Os 6 editais ficam com a última leitura boa, a página Fontes diz
    "com falha" e o robô tenta duas vezes por dia; a issue abre e fecha sozinha.
    Não contornar com proxy. Diagnóstico e saídas em docs/fontes/bndes.md.
  - "7 dias se atualizando sozinho" (fase 3): conferir a partir de 06/01/2027, no
    começo da fase 4, se há commits "Coleta de ..." de manhã e à tarde em cada dia. O
    disparo a cada 2 horas é de 02/01/2027; antes, o GitHub atrasava de 5 a 8 horas.
  - Fase 4a: com 600 editais o site aguenta (teste de 02/01/2027), mas o radar do
    início vira uma nuvem de pontos. Decidir o que ele mostra quando passar de uns 150.
  - "3 dias seguidos sem erro" (fase 2) só se prova com o robô no ar: conferir o
    campo sem_falha_desde de cada fonte A em data/saude_fontes.json, a partir do
    dia 02/01/2027. É o Claude quem confere, no começo da fase 4.
  - A API da FINEP responde sem login. Se fechar, usar Playwright; nunca a
    credencial que aparece no código da página (docs/fontes/finep.md).
  - Transferegov: quase todos os programas vencem em 31/12. Lista curta em
    janeiro é esperada: só a virada do ano leva os abertos de 62 para 38 (39%).
    Por isso o portão da fase 3 não conta quem venceu pela data.
