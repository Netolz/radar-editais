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
