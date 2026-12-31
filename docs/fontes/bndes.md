# BNDES

Levantado em 30/12/2026. São quatro páginas, cada uma com um formato e um marcador próprio (`marcadores` no `fontes.yaml`).

- **Inovação** (`/chamadadeinovacao`): três chamadas CPSI em "Chamadas em andamento". A página não dá prazo e os links levam ao worldlabs.org, cujo `robots.txt` barra robôs de IA e cuja página só abre com JavaScript: o radar só aponta para lá, sem ler. Ficam "sem prazo informado".
- **Fundos de investimento:** a página se chama "Modalidades e Critérios de Seleção de Fundos de Investimentos", mas ainda é a das chamadas. O prazo está na página de cada chamada. As duas "em andamento" já venceram; o status sai da data.
- **Fundo Socioambiental:** uma frase diz que "A Chamada Permanente está aberta", sem data.
- **BNDES Periferias:** diz "No momento, não há chamadas abertas", o que contradiz a página anterior, que fala do 6º ciclo do mesmo programa. O radar mostra a chamada permanente com um aviso sobre a diferença. A mesma página tem uma segunda frase, "Editais abertos: não há". Só vira edital se uma das duas passar a dizer que há chamada; se as duas sumirem, a coleta do BNDES acusa falha, porque a página mudou.

## Acesso pelo GitHub Actions

Em 09/12/2026, três execuções leram o BNDES sem problema. Em 30/12/2026, entre 20h45 e 20h57, seis máquinas diferentes do GitHub, em cinco regiões dos Estados Unidos, receberam "conexão recusada".

O diagnóstico feito de uma delas tentou `www.bndes.gov.br` e `bndes.gov.br` nos três endereços do BNDES (200.225.101.94, .102.94 e .103.94), nas portas 443 e 80: as doze tentativas foram recusadas. Na mesma hora, gov.br e FINEP responderam à mesma máquina, e do Brasil os três endereços abriram. Portanto, não é erro do coletor nem um servidor fora do ar: a recusa é da rede do BNDES e vale para as máquinas do GitHub. Não dá para saber daqui se é proposital ou passageira.

O que o radar faz: mantém os editais da última leitura boa, mostra "com falha" na página Fontes, tenta de novo a cada coleta e abre uma issue, que se fecha quando a fonte voltar.

Saídas, se não voltar:

1. Ler o BNDES de um computador no Brasil, com `python -m coleta rodar --fonte bndes`, e enviar os dados. Precisa mudar a regra 9 do CLAUDE.md.
2. Runner próprio do GitHub só para esta fonte, num computador no Brasil que fique ligado (ver Riscos no PLANO.md).
3. Escrever ao BNDES pedindo a liberação.

Não usar proxy nem outro disfarce: se a recusa é proposital, contornar vai contra a regra de educação com os sites.
