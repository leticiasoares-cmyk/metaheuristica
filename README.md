# CFLP com conflitos: VNS e VNS + VND

Trabalho da disciplina de Metaheurísticas em Otimização Combinatória (PPE/COPPE-UFRJ).

Resolve o Problema de Localização de Facilidades Capacitadas (CFLP, *Capacitated Facility Location Problem*),
versão de múltiplas fontes, com pares de clientes conflitantes que não podem ser atendidos pela mesma facilidade.

## Métodos

| Método | Descrição |
|---|---|
| Apenas VNS | Solução inicial gulosa; agitação (realoca k clientes ao acaso) + busca local por swap |
| VNS + VND | Igual ao anterior, mas a busca local é um VND com duas vizinhanças: realocação e swap |

As buscas locais podem usar **melhor melhoria** ou **primeira melhoria** (parâmetro `criterio`).
O valor ótimo de referência é calculado por um modelo exato de programação inteira (`scipy`), só para medir o gap.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `vns_vnd.ipynb` | Notebook com a leitura da instância, os métodos, as tabelas e os gráficos |
| `toy.txt` | Instância pequena (4 facilidades, 10 clientes, 3 pares conflitantes) |
| `requirements.txt` | Bibliotecas Python necessárias |

## Como executar

1. Instale as bibliotecas:
   ```
   pip install -r requirements.txt
   ```
2. Abra o `vns_vnd.ipynb` no Jupyter ou no VS Code e execute todas as células, na ordem.
3. Para usar outra instância, troque `CAMINHO_INSTANCIA` na célula de leitura.
