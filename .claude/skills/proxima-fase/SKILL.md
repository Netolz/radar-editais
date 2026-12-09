---
name: proxima-fase
description: Executa a próxima fase do plano do Radar de Editais (docs/PLANO.md) a partir do "Estado atual" do CLAUDE.md e para nos pontos que precisam do usuário.
argument-hint: "[fase, ex.: 2 ou 4b]"
disable-model-invocation: true
---

# Próxima fase do Radar de Editais

Siga estes passos em ordem. Fale com o usuário em português, de forma simples: ele não é programador experiente.

## 1. Descobrir a fase

- Leia o `CLAUDE.md` inteiro, principalmente "Estado atual", e a seção da fase em `docs/PLANO.md` (tarefas e "Pronto quando").
- Se o usuário passou uma fase ($ARGUMENTS), execute essa. Senão, execute a fase seguinte à última registrada como concluída. A ordem é 0, 1, 2, 3, 4a, 4b, 5 e 6 (a 6 é opcional: pergunte antes).

## 2. Conferir os pré-requisitos antes de escrever código

| Fase | Confira |
| --- | --- |
| 0 | `git --version`, `python --version` (3.12 ou mais novo), `node --version`, `gh --version` e `gh auth status`. Pergunte o e-mail de contato do projeto (vai no User-Agent dos coletores). |
| 1 | `gh auth status` ok. Se o repositório `radar-editais` ainda não existir, crie-o público com `gh repo create` e ligue a pasta a ele. Ative o GitHub Pages com origem GitHub Actions pela API (`gh api`); se a API recusar, peça ao usuário para escolher "GitHub Actions" em Settings → Pages. |
| 2 | `docs/fontes/finep-gabarito.md` anotado hoje pelo usuário (nome e prazo das chamadas abertas que ele vê no site da FINEP pelo navegador). |
| 3 | Pages ativo com origem GitHub Actions. |
| 4a | `data/fontes_planilha.csv` presente. |
| 4b | Valor de `LIMITE_GASTO_IA_MENSAL` (pergunte) e `ANTHROPIC_API_KEY` nos Secrets do GitHub (`gh secret list`); nunca peça para colar a chave no chat. |
| 5 | Secret `TELEGRAM_BOT_TOKEN` (`gh secret list`), nome do canal e confirmação de que o bot é administrador do canal. |

Se faltar algo que só o usuário pode fazer (instalar programa, fazer login, criar bot, conferir um site, colocar um token nos Secrets), diga exatamente o que é, passo a passo, e pare. Nunca peça senha ou token no chat.

Fase 0 é só conferência. Quando tudo estiver ok, registre a fase 0 como concluída no "Estado atual" e pergunte se pode seguir para a fase 1 na mesma sessão.

## 3. Mostrar o plano e esperar o ok

Antes de implementar, mostre: os arquivos que vai criar ou mudar, a ordem do trabalho e as dúvidas. Espere o "ok" do usuário. Se ele disser para seguir sem parar, siga.

## 4. Implementar

Siga as regras do `CLAUDE.md`. Commits pequenos, mensagens em português. Antes de cada push: `git pull --rebase`. Nunca force o push.

## 5. Verificar o "Pronto quando"

- O que dá para conferir sozinho (testes, coleta real, workflow no GitHub com `gh run watch`, site publicado), confira e mostre a evidência: números, trechos de saída, links.
- O que depende do usuário (comparar datas com o site oficial, olhar no celular, conferir o gabarito), liste com instruções curtas e diga como ele confirma.
- Item que não passou não vira "pronto": registre como pendência.

## 6. Fechar a sessão

- Atualize a seção "Estado atual" do `CLAUDE.md`: fase concluída ou em andamento, fontes funcionando, pendências.
- Commit, `git pull --rebase` e push.
- Termine com um resumo curto: o que ficou pronto, o que o usuário precisa conferir e qual é a próxima fase. Sugira rodar `/red-test` se a fase mexeu em coleta, workflow ou alertas.
- Não comece a fase seguinte na mesma sessão (a exceção é passar da 0 para a 1).
