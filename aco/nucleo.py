"""Ant System para alocação multifonte. Tempos em segundos de parede."""
from dataclasses import dataclass
from math import ceil, sqrt
from time import perf_counter as clock

import numpy as np

from .cflp import gerar_solucao_gulosa


@dataclass(frozen=True)
class Config:
    alfa: float
    beta: float
    colonia: int
    rho: float = 0.5
    q: float = 1.0
    tau0: float = 1.0


def configuracoes(clientes, rho=0.5):
    pequena = min(12, max(2, ceil(sqrt(clientes) / 2)))
    return [Config(a, b, tamanho, rho)
            for a, b in [(1, 1), (0.5, 1), (2, 1), (1, 0.5), (1, 2)]
            for tamanho in (pequena, 2 * pequena)]


def verificar(inst, fluxos):
    """Confere triplas 0-based independentemente do estado da formiga."""
    cargas = [0] * inst.J
    demandas = [0] * inst.I
    atendidos = [set() for _ in cargas]
    transporte = 0
    for i, j, quantidade in fluxos:
        if not all(isinstance(x, (int, np.integer)) for x in (i, j, quantidade)):
            raise ValueError("Fluxo não inteiro")
        if not (0 <= i < inst.I and 0 <= j < inst.J and quantidade > 0):
            raise ValueError("Fluxo fora do domínio")
        if i in atendidos[j] or not atendidos[j].isdisjoint(inst.conflitos[i]):
            raise ValueError("Par repetido ou clientes incompatíveis")
        atendidos[j].add(i)
        cargas[j] += quantidade
        demandas[i] += quantidade
        transporte += quantidade * inst.ct[i][j]
    if demandas != inst.dem or any(x > y for x, y in zip(cargas, inst.cap)):
        raise ValueError("Demanda ou capacidade violada")
    fixo = sum(c for c, carga in zip(inst.cf, cargas) if carga)
    return int(fixo), int(transporte)


def inicial(inst):
    matriz = np.asarray(gerar_solucao_gulosa(inst))
    if (matriz.shape != (inst.I, inst.J) or matriz.dtype.kind not in "iu"
            or np.any(matriz < 0)):
        raise ValueError("Matriz gulosa inválida")
    i, j = np.nonzero(matriz)
    fluxos = list(zip(i.tolist(), j.tolist(), matriz[i, j].tolist()))
    return fluxos, sum(verificar(inst, fluxos))


class Prazo(Exception):
    """Interrompe uma construção sem aceitar uma solução parcial."""


def formiga(inst, pesos, rng, prazo):
    residual = inst.capacidades.copy()
    destinos = [() for _ in range(inst.I)]
    fluxos = []
    custo = 0
    for cliente in rng.permutation(inst.I):
        i = int(cliente)
        saldo = inst.dem[i]
        linha = pesos[i].copy()
        usados = []
        for vizinho in inst.conflitos[i]:
            for j in destinos[vizinho]:
                linha[j] = 0
        while saldo:
            if clock() >= prazo:
                raise Prazo
            linha[residual == 0] = 0
            somas = np.cumsum(linha)
            if somas[-1] <= 0:
                return None
            sorteio = min(rng.random() * somas[-1], np.nextafter(somas[-1], 0))
            j = int(somas.searchsorted(sorteio, side="right"))
            quantidade = min(saldo, int(residual[j]))
            if residual[j] == inst.cap[j]:
                custo += inst.cf[j]
            custo += quantidade * inst.ct[i][j]
            residual[j] -= quantidade
            saldo -= quantidade
            usados.append(j)
            fluxos.append((i, j, quantidade))
        destinos[i] = usados
    return fluxos, custo


def rodada(inst, cfg, semente, segundos, log=None):
    inicio = clock()
    prazo = inicio + segundos
    melhor, bini = inicial(inst)
    t_guloso = clock() - inicio
    if t_guloso >= segundos:
        raise ValueError("O guloso não terminou dentro do orçamento")
    best = bini
    ultimo = t_guloso
    historico = [(ultimo, best)]
    rng = np.random.default_rng(semente)
    custos = inst.custos_transporte
    eta = np.power(1.0 / (custos + int(np.any(custos == 0))), cfg.beta)
    tau = np.full(eta.shape, cfg.tau0)
    t_init = clock() - inicio - t_guloso
    construcao = atualizacao = t_log = 0.0
    completas = bloqueios = geracoes = 0
    primeira = None
    proximo_log = inicio
    while clock() < prazo:
        marco = clock()
        pesos = np.maximum(tau, 1e-12) ** cfg.alfa * eta
        depositos = []
        construcao += clock() - marco
        for _ in range(cfg.colonia):
            marco = clock()
            try:
                resultado = formiga(inst, pesos, rng, prazo)
            except Prazo:
                construcao += clock() - marco
                break
            agora = clock()
            construcao += agora - marco
            if agora >= prazo:
                break
            melhora = False
            if resultado is None:
                bloqueios += 1
            else:
                fluxos, custo = resultado
                completas += 1
                depositos.append((fluxos, cfg.q / max(1, custo)))
                if custo < best:
                    melhor, best, ultimo = fluxos, custo, agora - inicio
                    historico.append((ultimo, best))
                    melhora = True
            if log and (agora >= proximo_log or melhora):
                marca_log = clock()
                log(agora - inicio, geracoes, completas, bloqueios, best, ultimo)
                t_log += clock() - marca_log
                proximo_log = agora + 10
        else:
            marco = clock()
            nova = tau * (1 - cfg.rho)
            for fluxos, valor in depositos:
                if clock() >= prazo:
                    break
                if fluxos:
                    ii, jj, _ = zip(*fluxos)
                    nova[ii, jj] += valor
            agora = clock()
            if agora < prazo:
                tau = nova
                geracoes += 1
                if primeira is None:
                    primeira = agora - inicio
            atualizacao += clock() - marco
    busca = clock() - inicio
    marco = clock()
    if sum(verificar(inst, melhor)) != best:
        raise ValueError("Custo incremental divergente")
    avaliacao_final = clock() - marco
    return melhor, dict(BIni=bini, Best=best, geracoes=geracoes, completas=completas,
        bloqueios=bloqueios, ultima_melhora_s=ultimo, percentual_ate_best=100*ultimo/segundos,
        melhorou_guloso=best < bini, historico=historico, primeira_atualizacao_s=primeira,
        avaliacoes_s=completas/busca, busca_s=busca, guloso_s=t_guloso,
        inicializacao_s=t_init, construcao_com_avaliacao_s=construcao,
        atualizacao_s=atualizacao, log_s=t_log, avaliacao_final_s=avaliacao_final,
        residual_busca_s=busca-t_guloso-t_init-construcao-atualizacao-t_log)
