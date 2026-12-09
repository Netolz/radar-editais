# Comece aqui

Esta pasta é o projeto Radar de Editais pronto para o Claude Code. O plano completo está em `docs/PLANO.md`; as regras que o Claude Code segue estão em `CLAUDE.md`.

## O que só você pode fazer (uma vez)

1. Instalar no seu computador pessoal: Git, Python 3.12 ou mais novo, Node.js (versão LTS), GitHub CLI e Claude Code.
2. Criar uma conta no GitHub, se ainda não tiver, e rodar no terminal:

   ```
   gh auth login
   ```

   Com isso, o próprio Claude Code cria o repositório e ativa o site no GitHub.
3. Colocar a planilha das 179 fontes em `data/fontes_planilha.csv`, salva como "CSV UTF-8". Ela só é usada na fase 4a, então pode ficar para depois.

## Como executar

1. Abra esta pasta no Claude Code (app desktop ou terminal, com `claude` dentro da pasta).
   Na primeira vez, escreva "prepare o projeto": ele renomeia a pasta `config-claude` para `.claude`
   (o Windows não deixou criá-la de fora). Feche e abra uma sessão nova.
2. Digite:

   ```
   /proxima-fase
   ```

3. Ele confere o que falta, mostra o plano da fase e espera seu ok. Depois implementa, testa, mostra o resultado e para nos pontos que precisam de você.
4. Uma fase por sessão. Para a seguinte, abra uma sessão nova e digite `/proxima-fase` de novo.
5. Depois de uma fase grande, digite `/red-test`: ele revisa a fase como um revisor cético e já corrige o que encontrar.

## Mais tarde

- Fase 2: no primeiro dia, abra o site da FINEP no navegador e anote as chamadas abertas (nome e prazo) em `docs/fontes/finep-gabarito.md`.
- Fase 4b (opcional): conta no Console da Anthropic com limite de gasto mensal. A chave vai para os Secrets do GitHub, nunca para o chat.
- Fase 5: crie o bot no Telegram com o @BotFather, crie um canal público, adicione o bot como administrador e coloque o token nos Secrets do GitHub.

## Onde rodar

Prefira o seu computador: os coletores precisam acessar os sites das fontes. Numa sessão do Claude Code na nuvem, a rede vem limitada por padrão; para usar a nuvem, libere os domínios das fontes ou mude o acesso de rede do ambiente para Full.

## Proteções que já vêm ligadas

`.claude/settings.json` bloqueia push forçado (que apagaria os dados gravados pelo robô) e a leitura do arquivo `.env`, onde ficam segredos.
