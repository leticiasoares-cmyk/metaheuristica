# CFLP com conflitos: VNS, VNS + VND e ACO

Trabalho da disciplina de Metaheurísticas em Otimização Combinatória (CPS783, PPE/COPPE-UFRJ).

Resolve o Problema de Localização de Facilidades Capacitadas (CFLP, *Capacitated Facility Location Problem*),
versão de múltiplas fontes, com pares de clientes conflitantes que não podem ser atendidos pela mesma facilidade.

## Métodos

| Método | Tipo | Notebook | Descrição |
|---|---|---|---|
| Apenas VNS | Ponto a ponto | `vns_vnd.ipynb` | Solução inicial gulosa; agitação (realoca k clientes ao acaso) + busca local por swap |
| VNS + VND | Ponto a ponto | `vns_vnd.ipynb` | Igual ao anterior, mas a busca local é um VND com duas vizinhanças: realocação e swap |
| ACO (Ant System) | Populacional | `ACO_teste.ipynb` | Cada formiga constrói uma solução escolhendo, por roleta, a facilidade de cada cliente com base no feromônio e na heurística (1/custo de transporte); todas as formigas depositam feromônio |

- As buscas locais do VNS podem usar **melhor melhoria** ou **primeira melhoria** (parâmetro `criterio`).
- O `k_max` do VNS pode ser fixo (inteiro) ou uma fração do número de clientes da instância.
- Os parâmetros do ACO (número de formigas, α, β, ρ, Q, τ0) seguem os slides da disciplina e ficam na célula de configuração.
- O valor ótimo de referência é calculado por um modelo exato de programação inteira (`scipy`), usado apenas no gráfico de sensibilidade para medir o gap.

## Regras do experimento

1. As instâncias são fixas e não são alteradas.
2. Todos os métodos e variantes rodam em todas as instâncias.
3. Critério de parada: tempo, em segundos, igual ao número de facilidades da instância (ex.: `I_50` → 50 s).
4. 10 execuções por instância, com sementes distintas (0 a 9).
5. Resultados reportados: BIni, Best, Gap = (BIni − Best)/Best × 100%, Max, AvgV, StdV e AvgT.

## Estrutura do repositório

```
metaheuristica/
├── vns_vnd.ipynb          # VNS e VNS + VND: métodos, experimento oficial e gráfico de sensibilidade
├── ACO_teste.ipynb        # ACO: método e experimento oficial
├── instancias/
│   └── reais/             # as 13 instâncias (.txt), nomeadas pelo número de facilidades (I_10, I_20, I_50, ...)
├── saida_vns/             # resultados do VNS (CSVs e figuras)
├── saida_aco/             # resultados do ACO (CSVs)
├── requirements.txt       # bibliotecas Python necessárias
└── README.md
```

Cada notebook é independente: as células comuns (leitura da instância, cálculo de custo, verificação de viabilidade
e solução gulosa) estão repetidas nos dois, então cada um pode ser executado sozinho.

### Arquivos de saída

| Arquivo | Conteúdo |
|---|---|
| `resultados_rodadas.csv` | Uma linha por execução (instância, método, semente, custo inicial, custo final, tempo) |
| `tabela_resumo.csv` | Tabela final por instância e método (BIni, Best, Gap, Max, AvgV, StdV, AvgT) |
| `sensibilidade_kmax_tempo_<instância>_semente<s>.png` | Gráfico do gap em relação ao ótimo ao longo do tempo para vários `k_max` (só no VNS) |

## Como executar

1. Instale as bibliotecas:
   ```
   pip install -r requirements.txt
   ```
2. Abra o notebook desejado (`vns_vnd.ipynb` ou `ACO_teste.ipynb`) no Jupyter ou no VS Code.
3. Na célula de configuração do experimento, escolha:
   - `INSTANCIAS_ESCOLHIDAS`: lista com os nomes das instâncias a rodar (ex.: `["I_50", "I_100"]`); lista vazia roda todas;
   - `METODOS_EXPERIMENTO`: os métodos e seus parâmetros;
   - `SEMENTES`: as sementes das execuções.
4. Execute todas as células, na ordem (*Restart* + *Run All*).
5. No `vns_vnd.ipynb`, as instâncias do gráfico de sensibilidade são escolhidas separadamente, em `INSTANCIAS_SENSIBILIDADE`.

A célula de leitura imprime um resumo de todas as instâncias da pasta (facilidades, clientes e conflitos).

**Tempo de execução:** como cada execução dura o número de facilidades em segundos, rodar todas as instâncias
com 10 sementes leva bastante tempo. A célula de configuração mostra uma estimativa antes de começar.

