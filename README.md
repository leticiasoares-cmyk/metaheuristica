# CFLP com conflitos: VNS, VNS + VND e ACO

Trabalho da disciplina de Metaheurísticas em Otimização Combinatória (CPS783, PPE/COPPE-UFRJ).

Resolve o Problema de Localização de Facilidades Capacitadas (CFLP, *Capacitated Facility Location Problem*),
versão de múltiplas fontes, com pares de clientes conflitantes que não podem ser atendidos pela mesma facilidade.

## Métodos

| Método | Tipo | Notebook | Descrição |
|---|---|---|---|
| Apenas VNS | Ponto a ponto | `vns_vnd.ipynb` | Solução inicial gulosa; agitação (realoca k clientes ao acaso) + busca local por swap |
| VNS + VND | Ponto a ponto | `vns_vnd.ipynb` | Igual ao anterior, mas a busca local é um VND com duas vizinhanças: realocação e swap |
| ACO (Ant System) | Populacional | `aco/aco.ipynb` | Cada formiga constrói uma solução escolhendo, por roleta, a facilidade de cada cliente com base no feromônio e na heurística (1/custo de transporte); as formigas completas depositam feromônio |

- As buscas locais do VNS podem usar **melhor melhoria** ou **primeira melhoria** (parâmetro `criterio`).
- O `k_max` do VNS pode ser fixo (inteiro) ou uma fração do número de clientes da instância.
- Os parâmetros do ACO (número de formigas, α, β, ρ, Q, τ0) seguem o Tema 12 e são configurados no módulo aco/nucleo.py e no executor.
- O valor ótimo de referência é calculado por um modelo exato de programação inteira (`scipy`), também disponível para certificar a toy no notebook ACO.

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
├── aco/aco.ipynb        # ACO: método e experimento oficial
├── instancias/
│   └── reais/             # as 13 instâncias (.txt), nomeadas pelo número de facilidades (I_10, I_20, I_50, ...)
├── saida_vns/             # resultados do VNS (CSVs e figuras)
├── saida_aco/             # resultados do ACO (CSVs)
├── requirements.txt       # bibliotecas Python necessárias
└── README.md
```

O notebook VNS/VND permanece independente. O ACO usa o mesmo modelo e reproduz
o construtivo até a seção 2.2, sem a alocação alternativa do Bruno.

### Executar o ACO

Execute os comandos a partir da raiz deste clone, com as dependências de
[requirements.txt](requirements.txt) instaladas. O [notebook ACO](aco/aco.ipynb)
valida a toy e não inicia produção ao executar todas as células.

```shell
python -m aco --protocolo calibracao --jobs 3 --retomar
```

A calibração testa I_50, I_400 e I_1000 por padrão. Use `--instancias` para
trocar as referências e `--segundos 30` para uma triagem curta, separada da
calibração com orçamento padrão. São 12 rodadas por referência: três valores de
ρ, duas colônias e duas sementes comuns, com α=β=1. Na pasta impressa ao fim,
abra `comparacao_calibracao.csv` para comparar custos médios **dentro de cada
instância**. Confira os dois custos em `resultados_rodadas.csv` e as gerações
antes de escolher; em empate prático prefira a colônia menor. Pilotos antigos
com apenas uma colônia não substituem essa comparação.

Para a estratégia adotada, os valores escolhidos e o piloto complementar
com evaporação fixa, consulte [Calibração do ACO](saida_aco/calibracao.md).

Crie `saida_aco/parametros_calibrados.json` e informe **um par escolhido por
referência**. Exemplo apenas de formato (não são resultados de calibração):

```json
{
  "I_50": {"rho": 0.5, "colonia": 6},
  "I_400": {"rho": 0.5, "colonia": 12},
  "I_1000": {"rho": 0.5, "colonia": 24}
}
```

O executor usa o ρ da referência mais próxima em número de clientes (empate:
menor referência) e interpola o tamanho da colônia, arredondando ao inteiro
mais próximo. Fora do intervalo usa o extremo mais próximo; o teto é 24.
Os valores efetivos por instância ficam no manifesto da campanha.

```shell
python -m aco --protocolo grade --jobs 4 --parametros saida_aco/parametros_calibrados.json --retomar
```

O modo `grade` roda dois testes por par (0,5;1), (1;0,5), (1;1), (2;1) e
(1;2), com sementes 0 a 9 na ordem indicada. ρ e colônia não mudam nas dez
rodadas de uma instância. Consulte `comparacao_pares.csv` na pasta da campanha
para ler a média por par; o resumo geral mistura os cinco pares.

Em [saida_aco/](saida_aco/), pilotos ficam separados das campanhas completas.
Na campanha oficial, a menor instância entra primeiro, seguida das demais
em ordem decrescente. Com quatro processos, as primeiras são I_50, I_1000,
I_900 e I_800. Quando um processo termina as rodadas de uma instância, pega
a maior que ainda está na fila. Os pilotos mantêm a ordem crescente.
O terminal imprime a pasta da campanha no início e o caminho do resumo ao
final de cada rodada. Em `<instância>/rodada_NN/`, `resumo.json` contém
custo, trajetória e tempos, `solucao.json` registra a solução esparsa em
base zero e `concluida.json` confirma a gravação. Os CSVs consolidados só
são publicados ao fim. A retomada confere o resumo e revalida a solução;
rodadas interrompidas recomeçam com a mesma semente. Os CSVs na raiz são
substituídos só depois de concluir a campanha oficial. A métrica de gravação
inclui solução e resumo, excluindo a escrita do pequeno marcador final.
O desvio é amostral; “Gap” compara BIni com Best, não com o ótimo.

### Arquivos de saída

| Arquivo | Conteúdo |
|---|---|
| `resultados_rodadas.csv` | Uma linha por execução (instância, método, semente, custo inicial, custo final, tempo) |
| `tabela_resumo.csv` | Tabela final por instância e método (BIni, Best, Gap, Max, AvgV, StdV, AvgT) |
| `sensibilidade_kmax_tempo_<instância>_semente<s>.png` | Gráfico do gap em relação ao ótimo ao longo do tempo para vários `k_max` (só no VNS) |

## Como executar o VNS/VND

1. Instale as bibliotecas:
   ```
   pip install -r requirements.txt
   ```
2. Abra o notebook desejado (`vns_vnd.ipynb`) no Jupyter ou no VS Code.
3. Na célula de configuração do experimento, escolha:
   - `INSTANCIAS_ESCOLHIDAS`: lista com os nomes das instâncias a rodar (ex.: `["I_50", "I_100"]`); lista vazia roda todas;
   - `METODOS_EXPERIMENTO`: os métodos e seus parâmetros;
   - `SEMENTES`: as sementes das execuções.
4. Execute todas as células, na ordem (*Restart* + *Run All*).
5. No `vns_vnd.ipynb`, as instâncias do gráfico de sensibilidade são escolhidas separadamente, em `INSTANCIAS_SENSIBILIDADE`.

A célula de leitura imprime um resumo de todas as instâncias da pasta (facilidades, clientes e conflitos).

**Tempo de execução:** como cada execução dura o número de facilidades em segundos, rodar todas as instâncias
com 10 sementes leva bastante tempo. A célula de configuração mostra uma estimativa antes de começar.

