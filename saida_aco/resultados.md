# Resultados oficiais do ACO

**Campanha:** [0b4a34c4126c0a6d](campanhas/0b4a34c4126c0a6d/manifesto.json). Fontes: [resultados por rodada](resultados_rodadas.csv), [resumo por instância](tabela_resumo.csv) e [comparação por par de parâmetros](campanhas/0b4a34c4126c0a6d/comparacao_pares.csv). Os resultados abaixo são descritivos; menor custo é melhor.

## O que foi executado

Foram concluídas **130 rodadas**, dez em cada uma das 13 instâncias reais. Todas foram registradas como viáveis e todas melhoraram o custo guloso inicial. Cada rodada teve orçamento de relógio igual ao número de facilidades, em segundos. A colônia permaneceu em 12 formigas; a evaporação foi fixa dentro de cada instância (0,2 em I_250, I_300, I_400, I_500 e I_600; 0,5 nas demais). A origem desses valores está em [calibracao.md](calibracao.md).

Os cinco pares de (α; β) foram executados na mesma ordem em todas as instâncias, com duas sementes distintas por par. O melhor ACO de cada instância reduziu o custo guloso entre **58,14% (I_150)** e **67,59% (I_500)**, usando `100 × (BIni − Best) / BIni`. Esse percentual **não é o Gap (%) do CSV**, cujo denominador é `Best`, nem mede distância ao ótimo. O desvio-padrão geral por instância mistura resultados de cinco configurações e não representa dez repetições de um mesmo par.

## Tempo até o best: o padrão é real, mas não é aprendizado entre rodadas

Nas 13 instâncias, a média do tempo até o best das últimas cinco rodadas foi menor que a das primeiras cinco. A queda **não foi monotônica**: em I_50, por exemplo, o tempo diminuiu em apenas três das nove transições entre rodadas. Em I_1000, as duas rodadas de (0{,}5;1) encontraram seu melhor aos 851,86 e 967,26 s; com (1;2), isso ocorreu aos 71,93 e 46,09 s.

**As rodadas não herdam feromônio, solução ou estado aleatório umas das outras.** A [função de rodada](../aco/nucleo.py#L99) reinicializa o feromônio uniformemente, começa pelo guloso e cria um gerador a partir da semente da rodada. A atualização de feromônio só influencia gerações da mesma rodada. A coluna `Tempo até o best (s)` mede quando o melhor custo **da própria rodada** foi atingido pela primeira vez, não o tempo para atingir um custo comum. A execução continua até o prazo.

Há uma explicação plausível para o padrão: `alfa` dá peso ao feromônio e `beta` dá peso à heurística de custo unitário de transporte na roleta. Um `alfa` menor reduz a influência das trilhas e pode prolongar a exploração; maior peso do feromônio ou da heurística pode concentrar as escolhas mais cedo. Isso não garante melhora, e a sequência testada **não é um aumento monotônico dos dois expoentes**. Além disso, par, semente e posição na sequência mudaram juntos; o experimento não separa causalmente seus efeitos. A concorrência da máquina também pode variar durante uma execução com prazo de relógio.

## Qualidade sob o mesmo tempo

| Par (α; β) | Mediana do orçamento até o best | Redução média aos 10% | Redução média aos 50% | Redução média aos 100% |
|---|---:|---:|---:|---:|
| (0,5; 1) | 84,1% | 58,47% | 61,89% | 62,22% |
| (1; 0,5) | 17,1% | 57,48% | 59,20% | 59,21% |
| (1; 1) | 8,0% | 62,76% | 62,91% | 62,91% |
| (2; 1) | 7,4% | 61,11% | 61,13% | 61,14% |
| (1; 2) | 9,4% | 63,77% | 63,84% | 63,84% |

Cada linha reúne 26 rodadas (duas por instância). Para cada fração do orçamento, foi usado o melhor custo registrado no histórico da rodada até aquele instante, com o guloso como referência. Calculou-se `100 × (BIni − custo) / BIni` por rodada antes de tirar a média, para que as instâncias maiores não dominem a comparação por terem custos absolutos maiores. Médias iguais na tabela podem ocultar diferenças após o arredondamento.

- **Best cedo não significa custo melhor.** Em I_50, uma rodada com (2;1) encontrou 43.708 em 0,45 s, mas outra com (0{,}5;1) chegou a 38.737 em 34,31 s. O segundo resultado é melhor apesar de mais tardio.
- **Em média, (0{,}5;1) continuou ganhando depois dos primeiros 10%.** A redução frente ao guloso passou de 58,47% aos 10% para 62,22% ao fim. Já (2;1) encontrou seu best cedo, mas sua redução final média foi menor, 61,14%.
- **(1;2) foi o destaque desta campanha, não uma regra universal.** Teve o menor custo médio das duas rodadas em **12 de 13 instâncias**; a exceção foi I_50, em que (0{,}5;1) venceu na média. Pelo melhor custo individual, (1;2) venceu **11 de 13**: as exceções foram I_50 (38.737, com (0{,}5;1)) e I_500 (317.576, com (1;1), embora (1;2) tenha vencido na média). Em I_1000, (1;2) chegou a 598.355 e 599.136 nas duas sementes.

Para comparar velocidade de busca, prefira **custo no mesmo ponto do orçamento** ou **tempo até um mesmo alvo de custo por instância**, registrando quando uma rodada não o atinge. Para testar se as diferenças vêm de alfa e beta, seria necessário cruzar os pares com as mesmas sementes, variar a ordem de execução e ampliar as repetições. Esta campanha sustenta a comparação descritiva, mas não uma conclusão de significância estatística.
