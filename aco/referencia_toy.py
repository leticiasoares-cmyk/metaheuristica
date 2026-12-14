"""Referência exata da toy: modelo multifonte independente do ACO."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .nucleo import verificar


def otimo_toy(inst):
    if (inst.I, inst.J) != (10, 4):
        raise ValueError("Esta referência densa é exclusiva da toy 10 × 4")
    # Variáveis: fluxo inteiro x, uso binário u, abertura binária y.
    n = inst.I * inst.J
    total = 2*n + inst.J
    linhas, baixos, altos = [], [], []

    def restricao(termos, baixo, alto):
        linha = np.zeros(total)
        for indice, coef in termos:
            linha[indice] = coef
        linhas.append(linha)
        baixos.append(baixo)
        altos.append(alto)

    for i, demanda in enumerate(inst.dem):
        restricao([(i*inst.J+j, 1) for j in range(inst.J)], demanda, demanda)
        for j in range(inst.J):
            k = i*inst.J+j
            restricao([(k,1), (n+k,-demanda)], -np.inf, 0)
    for j in range(inst.J):
        termos = [(i*inst.J+j,1) for i in range(inst.I)]
        restricao(termos + [(2*n+j,-inst.cap[j])], -np.inf, 0)
        for a,b in inst.pares_conflitantes_0based:
            restricao([(n+a*inst.J+j,1),(n+b*inst.J+j,1)], -np.inf, 1)
    objetivo = np.r_[inst.custos_transporte.ravel(), np.zeros(n), inst.custos_fixos]
    maximos = np.r_[np.repeat(inst.demandas,inst.J), np.ones(n+inst.J)]
    res = milp(objetivo, integrality=np.ones(total), bounds=Bounds(0,maximos),
               constraints=LinearConstraint(np.asarray(linhas), baixos, altos),
               options={"mip_rel_gap":0})
    if not res.success or res.status != 0:
        raise RuntimeError(res.message)
    matriz = np.rint(res.x[:n]).astype(int).reshape(inst.I,inst.J)
    fluxos = [(int(i),int(j),int(matriz[i,j])) for i,j in zip(*np.nonzero(matriz))]
    custo = sum(verificar(inst,fluxos))
    if not np.isclose(custo,res.fun,rtol=0,atol=1e-6):
        raise ValueError("Objetivo não coincide com a solução reconstruída")
    return custo, matriz
