# Teste complementar: Q e feromônio inicial

**Objetivo:** verificar se a relação entre o depósito de feromônio e a trilha inicial altera a trajetória de busca e o custo final. Este protocolo não substitui a campanha oficial.

No [núcleo do ACO](../../../aco/nucleo.py), todas as trilhas começam em τ₀ e cada formiga viável reforça os componentes usados com Q/custo. Na primeira geração, τ₀ uniforme cancela na normalização da roleta; Q ainda não foi depositado. A partir da segunda geração, é principalmente a razão **Q/τ₀** que muda o peso relativo dos depósitos frente à trilha inicial evaporada. Multiplicar os dois pela mesma constante preservaria as probabilidades em aritmética ideal, sem o piso de feromônio do código. Por isso, não tratamos os dois como fatores independentes nem usamos razões repetidas.

| Q | τ₀ | Q/τ₀ |
|---:|---:|---:|
| 1 | 1 | 1 (controle oficial) |
| 0,1 | 1 | 0,1 |
| 10 | 1 | 10 |
| 1 | 0,01 | 100 |
| 1 | 100 | 0,01 |

Usar I_50, I_400 e I_1000, sementes comuns 201 e 202 em cada par, e (α; β) = (1; 2), fixo. Esse par foi o destaque em custo médio na [campanha oficial](../../resultados.md), sem ser o melhor em todas as instâncias. A evaporação e a colônia vêm dos [parâmetros calibrados](../../parametros_calibrados.json). São 30 rodadas, com 30 s por rodada nas duas primeiras instâncias e 60 s na maior. Com três processos, o orçamento nominal de relógio é de cerca de 10 minutos, mais preparação e gravação.

## Execução e leitura

A partir da raiz do repositório:

```powershell
.\.venv\Scripts\python.exe -m aco --protocolo feromonio --jobs 3 --parametros saida_aco/parametros_calibrados.json --retomar
```

O terminal informa a subpasta identificada da execução. Compare `comparacao_feromonio.csv` por instância; confira os dois custos em `resultados_rodadas.csv` e compare as trajetórias dos resumos por rodada no mesmo ponto do orçamento. Use o tempo até o best como diagnóstico, não como substituto da qualidade. Com duas sementes, interprete os resultados como triagem. Repetir o comando com os mesmos argumentos permite retomar. Este protocolo não sobrescreve os CSVs oficiais.
