---
name: red-test
description: Revisa como um revisor cético a fase atual do Radar de Editais (código, workflows e trechos do plano ligados a ela), corrige no próprio projeto o que encontrar e registra em docs/red-tests.md.
argument-hint: "[fase, ex.: 3]"
disable-model-invocation: true
---

# Red test da fase

O objetivo é achar o que quebra na vida real e já corrigir. Não basta listar problemas e perguntar.

1. Leia o "Estado atual" do `CLAUDE.md` e a fase indicada ($ARGUMENTS) ou a última trabalhada, no `docs/PLANO.md` e no código.
2. Percorra o que foi feito perguntando o que acontece de verdade em cada situação:
   - execução agendada no GitHub (token, permissões, o que dispara o quê);
   - fonte fora do ar, página que mudou, página de bloqueio ou captcha, lista vazia;
   - primeira execução, execução duplicada, push do usuário ao mesmo tempo que o do robô;
   - datas vagas, etapas, retificações, fuso horário;
   - limites: GitHub Actions, Telegram, gasto com IA, tamanho do JSON no celular;
   - Windows e Linux (comandos, caminhos, codificação de arquivos).
3. Classifique cada problema: bloqueador (a fase não funciona), grave (funciona, mas entrega errado) ou médio (critério fraco ou detalhe faltando).
4. Corrija tudo no código, nos workflows, no `CLAUDE.md` ou no `docs/PLANO.md`. Se a correção depender do usuário, diga exatamente o que ele precisa fazer.
5. Rode `pytest` e, se a correção mexeu em coleta, uma coleta real da fonte afetada.
6. Registre no fim de `docs/red-tests.md`: data, fase, uma tabela com cada problema (onde, o que quebrava, o que foi feito) e o que resistiu ao teste.
7. Commit, `git pull --rebase`, push e um resumo curto para o usuário.
