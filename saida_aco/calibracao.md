# Calibração do ACO

## Desenho do experimento

Calibrar em três referências de porte diferente: I_50, I_400 e I_1000. Em todos os pilotos, `alfa = beta = 1`, com sementes 101 e 102 em **cada** configuração. O mesmo orçamento é usado em todas as configurações da mesma instância. Menor custo é melhor; o objetivo inclui transporte e abertura de facilidades.

1. **Triagem conjunta:** cruzar evaporação `rho = 0.2, 0.5, 0.8` com as duas colônias originais por instância. Foram 36 rodadas de 30 s. Usar [a comparação agrupada](pilotos/024057f6ad0ae731/comparacao_calibracao.csv) junto com [os custos por semente](pilotos/024057f6ad0ae731/resultados_rodadas.csv). Em I_400 e I_1000, 24 formigas tiveram a melhor média por margem de cerca de 0,4% e 1,1%, respectivamente, mas 12 entregaram aproximadamente o dobro de atualizações. A escolha provisória está no [JSON original](parametros_calibrados.json).
2. **Piloto complementar:** congelar o rho escolhido e variar apenas o tamanho da colônia. Testar 6, 12 e 18 em I_50, e 6, 12, 18 e 24 nas outras duas. São 22 rodadas, com 30 s em I_50 e I_400 e 60 s em I_1000. Repetir o tamanho 12 no próprio piloto como controle; não comparar diretamente rodadas sob cargas ou orçamentos distintos.
3. **Decisão:** comparar custo final pareado nas duas sementes e a média. Para substituir o tamanho de referência, buscar melhora nas duas sementes e uma redução média de pelo menos 2% frente ao controle de 12 formigas. Esse limiar é uma regra prática para o piloto, não um teste estatístico. Examinar também custo na metade do orçamento, avaliações viáveis por segundo, gerações e tempo até a primeira atualização. Gerações medem a frequência de atualização do feromônio, não quantas soluções foram avaliadas.

## Configuração original

| Referência | rho | Formigas |
|---|---:|---:|
| I_50 | 0,5 | 12 |
| I_400 | 0,2 | 12 |
| I_1000 | 0,5 | 12 |

## Reproduzir o piloto complementar

Na raiz do repositório:

```powershell
.\.venv\Scripts\python.exe -m aco --protocolo colonia --jobs 3 --parametros saida_aco/parametros_calibrados.json --retomar
```

O terminal imprime a pasta do piloto. Lá ficam o manifesto, a comparação agrupada, os resultados por semente e os históricos por rodada. Não altera os CSVs oficiais.

Na campanha oficial, a colônia é interpolada pelo número de clientes, com arredondamento e teto 24; o rho vem da referência mais próxima. Ambos ficam fixos nas dez rodadas de cada instância, enquanto cada um dos cinco pares de alfa e beta roda duas vezes com sementes distintas. Não há alteração dos arquivos de instância.

## Resultado do piloto complementar e decisão

Foram concluídas 22 rodadas. Consulte o [manifesto](pilotos/3299c108890542fc/manifesto.json), a [comparação agrupada](pilotos/3299c108890542fc/comparacao_calibracao.csv) e os [custos por semente](pilotos/3299c108890542fc/resultados_rodadas.csv).

| Referência | Orçamento | Média com 6 | Média com 12 | Média com 18 | Média com 24 | Decisão |
|---|---:|---:|---:|---:|---:|---|
| I_50 | 30 s | 41.552 | 40.469,5 | 40.992,5 | — | Manter 12, menor média. |
| I_400 | 30 s | 272.513 | 269.779,5 | 276.149 | 433.496 | Manter 12, menor custo nas duas sementes. |
| I_1000 | 60 s | 678.753 | 638.043 | 625.540,5 | 627.707 | Manter 12 pelo critério de troca; 18 é candidata. |

Em I_1000, 18 formigas melhoraram o custo nas duas sementes (626.088 e 624.993 versus 639.990 e 636.096), mas a redução média foi de **1,96%**, logo abaixo do limiar prático de 2%. Aos 30 s, 12 formigas já tinham custos de 662.850 e 650.474, contra 1.358.150 e 1.346.924 com 18. No orçamento completo, 18 fez 46 gerações em média contra 66 com 12, mas avaliou mais soluções viáveis por segundo (13,98 contra 13,28). Portanto, 18 terminou melhor, mas a vantagem foi tardia; 12 é a recomendação conservadora. Com duas sementes e um piloto de 60 s, isso não prova superioridade no orçamento oficial da maior instância.

O [JSON revisado](parametros_calibrados_2.json) confirma os valores originais: I_50 (0,5; 12), I_400 (0,2; 12) e I_1000 (0,5; 12). O arquivo original não foi alterado.
