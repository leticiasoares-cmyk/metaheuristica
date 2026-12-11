"""Domínio do ACO baseado no VNS/VND (seções 1 a 2.2)."""
import re
import numpy as np


class Instance:
    def __init__(
        self,
        n_facilidades,
        n_clientes,
        capacidades,
        custos_fixos,
        demandas,
        custos_transporte,
        n_conflitos,
        pares_conflitantes,
    ):
        #verifica se o valor é inteiro e positivo
        if not isinstance(n_facilidades, int) or n_facilidades <= 0:
            raise ValueError(f"Número de facilidades inválido: {n_facilidades}. Deve ser > 0.")
        if not isinstance(n_clientes, int) or n_clientes <= 0:
            raise ValueError(f"Número de clientes inválido: {n_clientes}. Deve ser > 0.")

        # transforma as listas em arrays numpy para facilitar validações e operações posteriores
        cap_arr = np.asarray(capacidades, dtype=int)
        cfixo_arr = np.asarray(custos_fixos, dtype=int)
        dem_arr = np.asarray(demandas, dtype=int)

        #verifica se os arrays possuem dimensões corretas e correspondem ao número de facilidades e clientes esperados
        if cap_arr.ndim != 1 or len(cap_arr) != n_facilidades:
            raise ValueError(
                f"Capacidades deve ter tamanho {n_facilidades}, mas recebeu {len(cap_arr)}."
            )
        if cfixo_arr.ndim != 1 or len(cfixo_arr) != n_facilidades:
            raise ValueError(
                f"CustosFixos deve ter tamanho {n_facilidades}, mas recebeu {len(cfixo_arr)}."
            )
        if dem_arr.ndim != 1 or len(dem_arr) != n_clientes:
            raise ValueError(
                f"Demandas deve ter tamanho {n_clientes}, mas recebeu {len(dem_arr)}."
            )

        # a matriz precisa ser uma lista ou um array e ter uma linha por cliente e colunas correspondentes às facilidades
        # cada linha representa os custos de transporte de um cliente para todas as facilidades
        # e cada coluna representa os custos de transporte de todos os clientes para uma facilidade específica
        if not isinstance(custos_transporte, (list, np.ndarray)) or len(custos_transporte) != n_clientes:
            raise ValueError(
                f"CustosTransporte deve ter {n_clientes} linhas, mas recebeu {len(custos_transporte)}."
            )
        for idx, linha in enumerate(custos_transporte):
            if len(linha) != n_facilidades:
                raise ValueError(
                    f"Linha {idx + 1} de CustosTransporte deve ter {n_facilidades} colunas, mas recebeu {len(linha)}."
                )
        
        ctransp_arr = np.array(custos_transporte, dtype=int)

        # verifica se as variáveis numéricas possuem valores não negativos
        if np.any(cap_arr < 0):
            raise ValueError("Capacidades não podem ser negativas.")
        if np.any(cfixo_arr < 0):
            raise ValueError("CustosFixos não podem ser negativos.")
        if np.any(dem_arr < 0):
            raise ValueError("Demandas não podem ser negativas.")
        if np.any(ctransp_arr < 0):
            raise ValueError("CustosTransporte não podem conter valores negativos.")

        # se a soma das capacidades for menor que a demanda, o problema não tem solução factível
        if np.sum(cap_arr) < np.sum(dem_arr):
            raise ValueError(
                f"Capacidade total ({np.sum(cap_arr)}) é menor que a demanda total ({np.sum(dem_arr)})."
            )

        # o n° de conflitos precisa ser um inteiro não negativo
        if not isinstance(n_conflitos, int) or n_conflitos < 0:
            raise ValueError(f"Conflitos deve ser um inteiro não negativo, recebeu {n_conflitos}.")
        
        # verifica se o número de pares conflitantes corresponde ao número de conflitos declarado
        pares_list = list(pares_conflitantes) if pares_conflitantes is not None else []
        if len(pares_list) != n_conflitos:
            raise ValueError(
                f"Inconsistência: Conflitos = {n_conflitos}, mas ParesConflitantes possui {len(pares_list)} par(es)."
            )

        # cria um atributo: uma informação que fica guardada dentro do objeto da classe
        self.J = n_facilidades
        self.I = n_clientes
        self.capacidades = cap_arr
        self.custos_fixos = cfixo_arr
        self.demandas = dem_arr
        self.custos_transporte = ctransp_arr
        self.n_conflitos = n_conflitos
        self.conflitos = {i: set() for i in range(self.I)} #guarda os conflitantes com cada cliente i (0-based)
        self.pares_conflitantes_brutos = []
        self.pares_conflitantes_0based = []

        for idx, par in enumerate(pares_list):
            if len(par) != 2: #verifica se o par é par (tem que ter exatamente 2 elementos)
                raise ValueError(
                    f"Par conflitante na posição {idx + 1} deve ter exatamente 2 clientes, recebeu: {par}."
                )
            i1, i2 = int(par[0]), int(par[1])
            if not (1 <= i1 <= self.I) or not (1 <= i2 <= self.I): # verifica se o cliente existe
                raise ValueError(
                    f"Par conflitante ({i1}, {i2}) fora do intervalo de clientes [1, {self.I}]."
                )
            if i1 == i2: # verifica se o par não é um auto-conflito
                raise ValueError(f"Auto-conflito inválido no par ({i1}, {i2}).")
            
            # adiciona o par conflitante à lista de pares brutos e à lista 0-based, e atualiza o dicionário de conflitos
            self.pares_conflitantes_brutos.append([i1, i2])

            # converte para a numeração 0-based (índices começam em 0)
            # (2,5) vira (1,4) em 0-based
            u, v = i1 - 1, i2 - 1
            self.pares_conflitantes_0based.append((u, v))

            # registram o conflito nos dois sentidos (u conflita com v e v conflita com u)
            self.conflitos[u].add(v)
            self.conflitos[v].add(u)


def load_instance_from_txt(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        raw_text = f.read()

    def extract_int(name):
        match = re.search(rf"\b{name}\s*=\s*(-?\d+)\s*;", raw_text)
        if not match:
            raise ValueError(f"Campo inteiro '{name}' não encontrado ou mal formatado em '{filepath}'.")
        return int(match.group(1))

    def extract_1d_array(name):
        match = re.search(rf"\b{name}\s*=\s*\[(.*?)\]\s*;", raw_text, re.DOTALL)
        if not match:
            raise ValueError(f"Vetor '{name}' não encontrado ou mal formatado em '{filepath}'.")
        content = match.group(1).strip()
        if not content:
            return []
        try:
            return [int(x.strip()) for x in content.split(",")]
        except ValueError as exc:
            raise ValueError(f"Valor não inteiro encontrado em '{name}'.") from exc

    def extract_2d_array(name, allow_empty=False):
        match = re.search(rf"\b{name}\s*=\s*\[\|(.*?)\|\]\s*;", raw_text, re.DOTALL)
        if not match:
            if allow_empty and re.search(rf"\b{name}\s*=\s*\[\s*\]\s*;", raw_text):
                return []
            raise ValueError(f"Matriz '{name}' não encontrada ou mal formatada em '{filepath}'.")
        body = match.group(1).strip()
        if not body:
            return []
        rows = [r.strip() for r in body.split("|") if r.strip()]
        matrix = []
        for r in rows:
            try:
                nums = [int(x.strip()) for x in r.split(",") if x.strip()]
            except ValueError as exc:
                raise ValueError(f"Valor não inteiro encontrado na linha '{r}' de '{name}'.") from exc
            if nums:
                matrix.append(nums)
        return matrix

    n_facilidades = extract_int("Facilidades")
    n_clientes = extract_int("Clientes")
    capacidades = extract_1d_array("Capacidades")
    custos_fixos = extract_1d_array("CustosFixos")
    demandas = extract_1d_array("Demandas")
    custos_transporte = extract_2d_array("CustosTransporte")
    n_conflitos = extract_int("Conflitos")
    pares_conflitantes = extract_2d_array("ParesConflitantes", allow_empty=True)

    # cria o objeto, que dispara a inicialização da instância com os dados carregados do arquivo
    # e retorna a instância pronta para uso
    return Instance(
        n_facilidades=n_facilidades,
        n_clientes=n_clientes,
        capacidades=capacidades,
        custos_fixos=custos_fixos,
        demandas=demandas,
        custos_transporte=custos_transporte,
        n_conflitos=n_conflitos,
        pares_conflitantes=pares_conflitantes,
    )


def preparar_instancia(instance):
    # Capacidade_j
    # Ex. (toy): array([95, 30, 30, 35]) -> [95, 30, 30, 35]
    instance.cap = instance.capacidades.tolist()

    # CustoFixo_j
    # Ex. (toy): [600, 250, 430, 590]
    instance.cf = instance.custos_fixos.tolist()

    # Demanda_i
    # Ex. (toy): [10, 20, 8, 12, 23, 25, 16, 18, 13, 21]
    instance.dem = instance.demandas.tolist()

    # CustoTransporte_ij (linha = cliente i, coluna = facilidade j)
    # A matriz vira uma lista de listas: cada lista interna é a linha de um cliente.
    # Ex. (toy): [[23, 70, 45, 65], [43, 39, 37, 36], ...]
    # Acesso: instance.ct[i][j] -> primeiro a linha do cliente i, depois a coluna da facilidade j
    # Ex.: custo da facilidade 1 para o cliente 1 = instance.ct[0][0] = 23 (no Python a contagem começa em 0)
    instance.ct = instance.custos_transporte.tolist()

    # Soma das demandas, calculada uma vez só e guardada no objeto
    # Ex. (toy): 166
    instance.demanda_total = sum(instance.dem)

    # O return não é obrigatório: as alterações já ficaram gravadas no próprio objeto.
    # Ele só permite as duas formas de chamar:
    #   preparar_instancia(instance)              -> forma usada no notebook
    #   instance = preparar_instancia(instance)   -> também funciona, dá no mesmo
    return instance


def calcular_cargas(solucao, instance):
    """Calcula a carga total de cada facilidade em uma solução.
    Retorna uma lista com a carga de cada facilidade (soma das colunas da matriz solucao).
    
    Parâmetros:
        solucao: matriz de quantidades x_ij (linhas = clientes, colunas = facilidades)
        instance: objeto da classe Instance com os dados do problema
    Retorna:
        lista com a carga total de cada facilidade
    """
    cargas = []                          # Lista que vai guardar a carga de cada facilidade

    for j in range(instance.J):          # Para cada facilidade j (0 a 3 na toy)
        carga_j = 0                      # Começa a soma da coluna j em zero
        for i in range(instance.I):      # Percorre todos os clientes i (0 a 9 na toy)
            carga_j += solucao[i][j]     # Soma o que a facilidade j envia para o cliente i
        cargas.append(carga_j)           # Terminou a coluna j: guarda a carga na lista

    return cargas                        # Ex. (solução ótima da toy): [71, 30, 30, 35]


def calcular_custo(solucao, instance):
    """Função objetivo da formulação.
    Calcula o custo total de uma solução, somando os custos fixos das facilidades abertas
    e os custos de transporte de cada cliente para cada facilidade.
    Retorna uma tupla com (custo_total, custo_fixo, custo_transporte).
    
    Parâmetros:
        solucao: matriz de quantidades x_ij (linhas = clientes, colunas = facilidades)
        instance: objeto da classe Instance com os dados do problema
    Retorna:
        tupla (custo_total, custo_fixo, custo_transporte)
    """
    custo_fixo = 0
    custo_transporte = 0
    cargas = calcular_cargas(solucao, instance)

    # Parte 1: soma de CustoFixo_j * y_j
    # para cada facilidade, se ela envia alguma coisa, soma o seu custo fixo
    for j in range(instance.J):
        if cargas[j] > 0:                # Facilidade j aberta (y_j = 1)
            custo_fixo += instance.cf[j]

    # Parte 2: soma de CustoTransporte_ij * x_ij
    # para cada cliente i e cada facilidade j, multiplica o custo de transporte pela quantidade enviada
    for i in range(instance.I):
        for j in range(instance.J):
            custo_transporte += instance.ct[i][j] * solucao[i][j]

    custo_total = custo_fixo + custo_transporte
    return custo_total, custo_fixo, custo_transporte   # Ex. (solução ótima da toy): 7932, 1870, 6062


def tem_conflito(solucao, instance, i, j):
    for outro in instance.conflitos[i]:  # Clientes que não podem dividir facilidade com o cliente i
        if solucao[outro][j] > 0:        # O outro cliente já recebe algo da facilidade j
            return True
    return False


def solucao_viavel(solucao, instance):
    """Verifica as três restrições od problema: demanda, capacidade e conflitos
     Parâmetros: solucao (matriz de quantidades x_ij) e instance (objeto da classe Instance)
     Retorna:
         True se a solução satisfaz todas as restrições, False caso contrário
     """
    # Restrição 1: demanda integralmente atendida (soma da LINHA do cliente i = Demanda_i)
    for i in range(instance.I):
        recebido_i = 0                   # Quanto o cliente i recebe no total
        for j in range(instance.J):
            recebido_i += solucao[i][j]
        if recebido_i != instance.dem[i]: # verifica se o que o cliente i recebeu é igual à sua demanda
            return False

    # Restrição 2: capacidade não excedida (soma da COLUNA da facilidade j <= Capacidade_j)
    cargas = calcular_cargas(solucao, instance) # recebe a carga total de cada facilidade
    for j in range(instance.J):
        if cargas[j] > instance.cap[j]: # verifica se a carga da facilidade j excede sua capacidade
            return False

    # Restrição 3: clientes conflitantes nunca na mesma facilidade
    for par in instance.pares_conflitantes_0based:
        i1 = par[0]                      # Primeiro cliente do par
        i2 = par[1]                      # Segundo cliente do par
        for j in range(instance.J):
            if solucao[i1][j] > 0 and solucao[i2][j] > 0: # verifica se os dois clientes conflitantes estão alocados na mesma facilidade
                return False

    return True                          # Passou pelas três restrições


def alocar_clientes_na_facilidade_guloso(j,
                                  solucao,
                                  cargas,
                                  demanda_restante,
                                  instance):

    for i in range(instance.I):
        if demanda_restante[i] == 0:                  # O cliente i já foi totalmente atendido
            continue                                  # Pula para o próximo cliente
        residual = instance.cap[j] - cargas[j]        # Capacidade que ainda sobra na facilidade j
        if residual == 0:                             # A facilidade j não tem mais capacidade
            break                                     # Encerra o laço: ninguém mais cabe em j
        if tem_conflito(solucao, instance, i, j):     # O cliente i conflita com alguém já atendido por j
            continue                                  # Pula para o próximo cliente

        # Faz a alocação: min{demanda não atendida de i, capacidade residual de j}
        quantidade = min(demanda_restante[i], residual)
        solucao[i][j] = quantidade                    # x_ij recebe a quantidade
        cargas[j] += quantidade                       # A facilidade j fica com menos espaço
        demanda_restante[i] -= quantidade             # O cliente i precisa de menos


def facilidades_por_razao(instance):
    razoes = []
    for j in range(instance.J):
        if instance.cap[j] == 0:
            continue
        razao = instance.cf[j] / instance.cap[j]
        razoes.append([razao, j])
    razoes.sort()

    # razoes = [[4.0, 2], [6.0, 0], [7.0, 3], [9.0, 1]]   # depois do sort
    facilidades_ordenadas = []
    for par in razoes:
        facilidades_ordenadas.append(par[1]) # guarda o numero da facilidade
    return facilidades_ordenadas


def gerar_solucao_gulosa(instance):
    # Facilidades da mais barata para a mais cara (por unidade de capacidade = CustoFixo/Capacidade)
    # Ex. (toy): [0, 1, 2, 3]  -> coincidência: as razões da toy já estão em ordem crescente
    # Ex. (hipotético): razões F0 = 6.0, F1 = 9.0, F2 = 4.0, F3 = 7.0
    #                   -> ordenadas: [2, 0, 3, 1]  (F2 é a mais barata por unidade, F1 a mais cara)
    facilidades_ordenadas = facilidades_por_razao(instance)

    # 1. Escolha das facilidades a serem abertas: abre na ordem até a capacidade aberta cobrir a demanda total
    facilidades_abertas = []
    capacidade_acumulada = 0
    for j in facilidades_ordenadas:
        if capacidade_acumulada >= instance.demanda_total: # Já há capacidade suficiente
            break
        facilidades_abertas.append(j)
        capacidade_acumulada += instance.cap[j]
    
    # No final dessa etapa temos a lista facilidades_ordenadas com toda as facilidades
    # que foram abertas obecedendo a premissa gulosa
    # Solução inicializada vazia: matriz I x J cheia de zeros
    solucao = []
    for i in range(instance.I):
        linha = []
        for j in range(instance.J):
            linha.append(0)
        solucao.append(linha)

    # Cópia das demandas: vai diminuindo conforme os clientes são atendidos
    # (é uma cópia para não alterar instance.dem, que precisa continuar com as demandas originais)
    # lista de tamanho i, uma posição por cliente
    demanda_restante = []
    for i in range(instance.I):
        demanda_restante.append(instance.dem[i])

    # Carga de cada facilidade: começa em zero
    # lista de tamanho J; cargas [1] = quanto a facilidade 2 está enviando
    cargas = []
    for j in range(instance.J):
        cargas.append(0)

    # 2 e 3. Aloca os clientes em cada facilidade aberta, na ordem
    for j in facilidades_abertas:
        alocar_clientes_na_facilidade_guloso(j,
        solucao,
        cargas,
        demanda_restante,
        instance)
    # solucao, carga e demanda_restante da facilidade j alterada

    # Segurança: se os conflitos deixarem demanda sem atender,
    # abre as próximas facilidades da mesma ordem
    for j in facilidades_ordenadas:
        if not any(demanda_restante):
            break
        if j not in facilidades_abertas:              # A facilidade j ainda não foi aberta
            facilidades_abertas.append(j)
            alocar_clientes_na_facilidade_guloso(j,
             solucao,
             cargas,
             demanda_restante,
             instance)

    return solucao
