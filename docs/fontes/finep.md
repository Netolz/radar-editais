# FINEP

Levantado em 30/12/2026.

## Como o site carrega as chamadas

A página <https://www.finep.gov.br/oportunidades> chega vazia e monta a lista por JavaScript, a partir de uma API JSON do próprio site (Liferay):

`https://www.finep.gov.br/o/c/chamadapublicas?sort=dataDePublicacao:desc&pageSize=250&page=1`

- Responde sem login e sem chave. Por isso o coletor não precisa de Playwright.
- O `robots.txt` permite o nosso acesso.
- Traz as 481 chamadas desde o começo, em 2 páginas; `totalCount` diz o total e o coletor acusa falha se vier menos.
- A página de cada chamada é `https://www.finep.gov.br/e/chamada-publica/222684/{id}`.

## Cuidados

- **Situação não é status.** O campo `situacao` fica "aberta" muito depois do prazo. O coletor traz tudo que não está "encerrada" (34 chamadas) e o status sai das datas. A 1075469 tem a situação vazia e o site também a mostra entre as abertas.
- **O fuso é falso.** `prazoProposto` vem como `2027-03-25T17:00:00.000Z`, mas a página mostra 17:00 no horário de Brasília. Só a data é usada, sem converter.
- **11 chamadas não têm prazo no campo.** O coletor procura na descrição (achou em 1); as outras ficam "sem prazo informado". Quase todas são antigas, de 2015 a 2025; por isso o resumo delas começa com a data em que a FINEP as publicou. A API só manda o campo `prazoProposto` nas chamadas que têm prazo: se nenhuma vier com ele, a coleta acusa falha.
- `vigenciaInicio` e `vigenciaFim` não são confiáveis (há fim antes do início) e não são usados.
- O campo `creator` traz o nome de quem publicou: não é lido e foi retirado das fixtures.
- As linhas de crédito e os programas permanentes da mesma página não são chamadas e ficam de fora.

## Se a API parar de responder

O código da página traz uma credencial própria do site para a API. Ela **não** deve ser usada: é da FINEP, não nossa. Se o acesso sem login for fechado, o caminho é abrir a página como um navegador comum (Playwright).
