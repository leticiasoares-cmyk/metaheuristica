"""Executor de campanhas ACO. Rode python -m aco --help."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
from time import perf_counter as clock
from uuid import uuid4

# Aplicado também nos processos criados por spawn no Windows.
for variavel in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variavel] = "1"

import pandas as pd

from .nucleo import configuracoes, rodada, verificar
from .cflp import load_instance_from_txt, preparar_instancia

PACOTE = Path(__file__).resolve().parent
RAIZ = PACOTE.parent
SAIDA = RAIZ / "saida_aco"
REFERENCIAS = ("I_50", "I_400", "I_1000")
PARES = ((0.5, 1), (1, 0.5), (1, 1), (2, 1), (1, 2))
LIMITE_COLONIA = 24
PARES_FEROMONIO = ((1, 1), (0.1, 1), (10, 1), (1, 0.01), (1, 100))


def numero_clientes(arquivo):
    with arquivo.open(encoding="utf-8-sig") as entrada:
        for linha in entrada:
            campo = re.fullmatch(r"\s*Clientes\s*=\s*(\d+)\s*;\s*", linha)
            if campo:
                return int(campo[1])
    raise ValueError(f"Campo Clientes não encontrado em {arquivo}")


def parametros_por_instancia(caminho, fontes, arquivos):
    with open(caminho, encoding="utf-8-sig") as entrada:
        valores = json.load(entrada)
    if not isinstance(valores, dict) or not valores:
        raise ValueError("Informe ao menos uma referência no JSON de parâmetros")
    referencias = []
    for nome, parametros in valores.items():
        if nome not in fontes or not isinstance(parametros, dict):
            raise ValueError(f"Referência inválida: {nome}")
        rho, colonia = parametros.get("rho"), parametros.get("colonia")
        if (type(rho) not in (int, float) or not 0 < rho <= 1
                or type(colonia) is not int or not 1 <= colonia <= LIMITE_COLONIA):
            raise ValueError(f"{nome}: informe rho em (0, 1] e colônia inteira de 1 a {LIMITE_COLONIA}")
        referencias.append((numero_clientes(fontes[nome]), nome, rho, colonia))
    referencias.sort()
    if len({r[0] for r in referencias}) != len(referencias):
        raise ValueError("As referências devem ter números de clientes distintos")
    efetivos = {}
    for arquivo in arquivos:
        clientes = numero_clientes(arquivo)
        menor = next((r for r in reversed(referencias) if r[0] <= clientes), referencias[0])
        maior = next((r for r in referencias if r[0] >= clientes), referencias[-1])
        proxima = min((menor, maior), key=lambda r: (abs(r[0] - clientes), r[0]))
        colonia = menor[3]
        if menor != maior:
            fracao = (clientes - menor[0]) / (maior[0] - menor[0])
            colonia = int(menor[3] + fracao * (maior[3] - menor[3]) + 0.5)
        efetivos[arquivo.stem] = dict(rho=proxima[2], colonia=colonia)
    return efetivos


def atomico(path, texto):
    tmp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        tmp.write_text(texto, encoding="utf8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def salvar(path, dados):
    atomico(path, json.dumps(dados, ensure_ascii=False, allow_nan=False))


def hash_arquivo(path):
    return sha256(path.read_bytes()).hexdigest()


@contextmanager
def exclusividade(destino):
    """Trava do SO: mesmo após queda, o arquivo pode permanecer sem travar a retomada."""
    with (destino/"execucao.lock").open("a+b") as arquivo:
        arquivo.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(arquivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def versao():
    return {nome: hash_arquivo(PACOTE / nome) for nome in
            ("nucleo.py", "campanha_aco.py", "cflp.py")}


def valido(inst, pasta, chave):
    try:
        resumo = json.loads((pasta / "resumo.json").read_text(encoding="utf8"))
        sol = json.loads((pasta / "solucao.json").read_text(encoding="utf8"))
        fechamento = json.loads((pasta / "concluida.json").read_text(encoding="utf8"))
        if fechamento["hash_resumo"] != hash_arquivo(pasta/"resumo.json"):
            return None
        resumo.update(fechamento)
        if (resumo["chave"] == chave and sol["dimensoes"] == [inst.I, inst.J]
                and sol["base"] == 0 and sum(verificar(inst, sol["fluxos"])) == resumo["Best"]):
            return resumo
    except (ValueError, TypeError, KeyError, OSError):
        pass
    return None


def executar_instancia(tarefa):
    arquivo, destino, protocolo, rho, limite, jobs, vers, retomar, parametros = tarefa
    inicio = clock()
    inst = preparar_instancia(load_instance_from_txt(arquivo))
    leitura = clock() - inicio
    nome = arquivo.stem
    pasta = destino / nome
    pasta.mkdir(parents=True, exist_ok=True)
    orcamento = inst.J if limite is None else limite
    configs = configuracoes(inst.I, rho)
    if protocolo == "calibracao":
        grade = [(s, replace(cfg, rho=r)) for r in (0.2, 0.5, 0.8) for cfg in configs[:2]
                 for s in (101, 102)]
    elif protocolo == "colonia":
        orcamento = limite if limite is not None else (60 if nome == "I_1000" else 30)
        tamanhos = (6, 12, 18) if nome == "I_50" else (6, 12, 18, 24)
        grade = [(s, replace(configs[0], rho=parametros["rho"], colonia=tamanho))
                 for tamanho in tamanhos for s in (101, 102)]
    elif protocolo == "feromonio":
        orcamento = limite if limite is not None else (60 if nome == "I_1000" else 30)
        base = replace(configs[0], alfa=1, beta=2, **parametros)
        grade = [(s, replace(base, q=q, tau0=tau0))
                 for q, tau0 in PARES_FEROMONIO for s in (201, 202)]
    elif protocolo == "escala":
        grade = [(101, configs[1])]
    elif protocolo == "fixo":
        grade = [(s, configs[0]) for s in range(10)]
    else:
        base = replace(configs[0], **parametros)
        grade = list(enumerate(replace(base, alfa=a, beta=b)
                               for a, b in PARES for _ in range(2)))
    digest = hash_arquivo(arquivo)
    linhas = []
    for numero, (semente, cfg) in enumerate(grade, 1):
        chave = dict(instancia=nome, hash_instancia=digest, versao=vers, jobs=jobs,
                     protocolo=protocolo, semente=semente, orcamento_s=orcamento, **asdict(cfg))
        dir_run = pasta / f"rodada_{numero:02d}"
        dir_run.mkdir(exist_ok=True)
        anterior = valido(inst, dir_run, chave) if retomar else None
        if anterior:
            linhas.append(anterior)
            continue
        print(f"Início {nome} {numero}/{len(grade)}: {cfg}, semente={semente}", flush=True)

        def log(tempo, geracoes, completas, bloqueios, best, ultima):
            print(f"{nome} α={cfg.alfa} β={cfg.beta} ρ={cfg.rho} col={cfg.colonia} "
                  f"seed={semente} t={tempo:.1f}s it={geracoes} completas={completas} "
                  f"bloqueios={bloqueios} best={best} última={ultima:.2f}s", flush=True)

        inicio_rodada = clock()
        fluxos, resumo = rodada(inst, cfg, semente, orcamento, log)
        escrita = clock()
        salvar(dir_run / "solucao.json", dict(base=0, dimensoes=[inst.I, inst.J], fluxos=fluxos))
        resumo.update(chave=chave, leitura_preparacao_instancia_s=leitura,
                      gravacao_solucao_s=clock()-escrita, total_ate_resumo_s=clock()-inicio_rodada)
        salvar(dir_run / "resumo.json", resumo)
        fechamento = dict(hash_resumo=hash_arquivo(dir_run/"resumo.json"),
                          gravacao_s=clock()-escrita, tempo_total_s=clock()-inicio_rodada)
        salvar(dir_run / "concluida.json", fechamento)
        print(f"Concluída {nome} {numero}/{len(grade)}: custo={resumo['Best']} | {dir_run / 'resumo.json'}",
              flush=True)
        resumo.update(fechamento)
        linhas.append(resumo)
    return linhas


def tabelas(resultados):
    dados = []
    for r in resultados:
        linha = {k: v for k, v in r.items() if k not in ("historico", "chave")}
        linha.update({k: v for k, v in r["chave"].items() if k != "versao"})
        linha.update(Inst=linha.pop("instancia"), MH="ACO", Viável=True)
        dados.append(linha)
    df = pd.DataFrame(dados).rename(columns={"semente":"Semente", "BIni":"Custo inicial",
        "Best":"Custo final", "busca_s":"Tempo (s)", "ultima_melhora_s":"Tempo até o best (s)",
        "geracoes":"Gerações"})
    resumo = df.groupby(["Inst", "MH"], sort=False).agg(**{
        "BIni":("Custo inicial","min"), "Best":("Custo final","min"),
        "Max":("Custo final","max"), "AvgV":("Custo final","mean"),
        "StdV":("Custo final","std"), "AvgT (s)":("Tempo (s)","mean"),
        "Rodadas":("Viável","size"), "Todas viáveis":("Viável","all")}).reset_index()
    resumo["Gap (%)"] = 100*(resumo.BIni-resumo.Best)/resumo.Best.where(resumo.Best != 0)
    return df, resumo


def campanha(protocolo="grade", instancias=None, jobs=4, rho=0.5, segundos=None,
             retomar=True, saida=SAIDA, parametros=None):
    if protocolo not in ("grade", "fixo", "calibracao", "escala", "colonia", "feromonio"):
        raise ValueError("Protocolo desconhecido")
    if jobs < 1 or not 0 < rho <= 1 or (segundos is not None and not 0 < segundos < float("inf")):
        raise ValueError("Concorrência, evaporação ou tempo inválido")
    reais = sorted((RAIZ/"instancias/reais").glob("I_*.txt"),
                   key=lambda p: int(p.stem[2:]))
    if not instancias and protocolo in ("calibracao", "colonia", "feromonio"):
        instancias = REFERENCIAS
    fontes = {p.stem:p for p in reais}
    fontes["toy"] = RAIZ/"instancias/toy/toy.txt"
    if instancias:
        if set(instancias) - fontes.keys():
            raise ValueError("Instância desconhecida")
        arquivos = sorted((fontes[n] for n in set(instancias)),
                          key=lambda p: 0 if p.stem=="toy" else int(p.stem[2:]))
    else:
        arquivos = reais
    usa_parametros = protocolo in ("grade", "colonia", "feromonio")
    if usa_parametros and parametros is None:
        raise ValueError(f"O protocolo {protocolo} exige --parametros com as referências calibradas")
    if not usa_parametros and parametros is not None:
        raise ValueError("--parametros é usado apenas nos protocolos grade, colonia e feromonio")
    efetivos = parametros_por_instancia(parametros, fontes, arquivos) if parametros else {}
    oficial = arquivos == reais and segundos is None and protocolo in ("grade","fixo")
    fila = arquivos
    if oficial:
        # Resultados iniciais da menor, enquanto as maiores já ocupam o restante do pool.
        fila = arquivos[:1] + arquivos[:0:-1]
    manifesto = dict(protocolo=protocolo, jobs=jobs, rho=rho, segundos=segundos, parametros=efetivos,
                     instancias={p.stem:hash_arquivo(p) for p in arquivos}, versao=versao(),
                     plataforma=platform.platform(), cpu=platform.processor(),
                     python=platform.python_version())
    identidade = sha256(json.dumps(manifesto, sort_keys=True).encode()).hexdigest()[:16]
    pasta_campanhas = {"feromonio": "campanhas/complementar_feromonio"}
    destino = Path(saida) / pasta_campanhas.get(protocolo, "campanhas" if oficial else "pilotos") / identidade
    destino.mkdir(parents=True, exist_ok=True)
    with exclusividade(destino):
        salvar(destino/"manifesto.json", manifesto)
        print(f"Saída da campanha: {destino}", flush=True)
        tarefas = [(p, destino, protocolo, rho, segundos, jobs, manifesto["versao"], retomar, efetivos.get(p.stem))
                   for p in fila]
        with ProcessPoolExecutor(max_workers=min(jobs,len(tarefas))) as pool:
            resultados = [r for grupo in pool.map(executar_instancia, tarefas) for r in grupo]
        df, resumo = tabelas(resultados)
        grupos = {"calibracao": ["Inst", "rho", "colonia"], "colonia": ["Inst", "rho", "colonia"],
                  "grade": ["Inst", "alfa", "beta"], "feromonio": ["Inst", "q", "tau0"]}
        if protocolo in grupos:
            comparacao = df.groupby(grupos[protocolo], sort=False).agg(
                rodadas=("Custo final", "size"), melhor=("Custo final", "min"),
                media=("Custo final", "mean"), desvio=("Custo final", "std"),
                geracoes_medias=("Gerações", "mean"), avaliacoes_s_media=("avaliacoes_s", "mean"),
                primeira_atualizacao_media_s=("primeira_atualizacao_s", "mean")).reset_index()
            nomes = {"grade": "comparacao_pares.csv", "feromonio": "comparacao_feromonio.csv"}
            nome = nomes.get(protocolo, "comparacao_calibracao.csv")
            atomico(destino/nome, comparacao.to_csv(index=False))
        for pasta in ([destino, Path(saida)] if oficial else [destino]):
            atomico(pasta/"resultados_rodadas.csv", df.to_csv(index=False))
            atomico(pasta/"tabela_resumo.csv", resumo.to_csv(index=False))
        return destino


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocolo", choices=["grade","fixo","calibracao","escala","colonia","feromonio"],
                        default="grade")
    parser.add_argument("--instancias", nargs="+")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--rho", type=float, default=0.5)
    parser.add_argument("--parametros", type=Path, help="JSON de referências para grade, colonia ou feromonio")
    parser.add_argument("--segundos", type=float, help="Orçamento de piloto; nunca publica como oficial")
    parser.add_argument("--retomar", action="store_true", default=True, help="Pula resultados íntegros (padrão)")
    print(campanha(**vars(parser.parse_args())))


if __name__ == "__main__":
    main()
