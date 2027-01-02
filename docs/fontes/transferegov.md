# Transferegov

Levantado em 30/12/2026.

## De onde vêm os dados

O endereço antigo dos dados abertos (`repositorio.dados.gov.br/seges/detru`) saiu do ar. O portal oficial agora é <https://api-publica.transferegov.gestao.gov.br>:

| Endereço | Para quê |
| --- | --- |
| `/downloads/dadosgov/siconv_programa.zip` | Todos os programas (11 MB; aberto, 354 MB) |
| `/downloads/dadosgov/data_carga_siconv.zip` | Dia em que o arquivo foi gerado |
| `/discricionarias/todos-programas?id_programa=N` | Descrição de um programa |
| `/parcerias/programa?ano_programa=AAAA` | Programas do módulo novo, Parcerias |

## Regras do coletor

- **Situação:** só `DISPONIBILIZADO`. `CADASTRADO` é rascunho do órgão (um deles tem prazo no ano 5008) e `INATIVO` foi cancelado.
- **Janela:** só a de proposta voluntária (`DT_PROG_INI/FIM_RECEB_PROP`). As de emenda parlamentar e de beneficiário específico não são abertas a qualquer interessado.
- **Frescor:** arquivo com mais de 2 dias é falha, não dado bom.
- O CSV repete o programa em uma linha por UF e natureza jurídica: daí saem a abrangência e o público.
- O filtro de prazo da API (`expiracao_prog_prop_voluntaria`) demora mais de 30 s; por isso a lista vem do CSV.

## Link de cada programa

A consulta "Acesso Livre", publicada em <https://www.gov.br/transferegov/pt-br/sistemas/acesso-livre>, abre o programa sem login, com o usuário de visitante que o próprio gov.br divulga (`Usr=guest`). No módulo Parcerias, o endereço é `…/ep-atos-prep-web/atos-prep/programa/detalhamento/{id}`, também sem login (conferido em 02/01/2027: a consulta pública com o filtro "Recebendo Propostas" traz 1 programa, o 174, o mesmo do radar, com as mesmas datas).

## Conferência (30/12/2026)

24 programas no arquivo oficial com janela voluntária aberta, 24 no coletor, com os mesmos prazos, mais 1 do módulo Parcerias. Quase todos terminam em 31/12/2026: no começo do ano é normal a lista ficar curta até os órgãos abrirem os programas novos.
