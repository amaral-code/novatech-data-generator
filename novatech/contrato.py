"""Contrato de esquema: as colunas e tipos que os outros projetos consomem.

18 projetos do portfólio instalam este pacote fixando a versão. Renomear,
tirar ou mudar o tipo de uma coluna quebra quem a usa, então o esquema fica
gravado em contrato/esquema.json e um teste compara a saída com ele.

Mudou de propósito? Rode `python -m novatech.contrato` para regravar o
arquivo, e a mudança passa a pedir versão MAJOR (ver docs/runbook.md).
Coluna nova não quebra ninguém: é versão MINOR.
"""

import json
from pathlib import Path

import pandas as pd

ARQUIVO = Path(__file__).resolve().parents[1] / "contrato" / "esquema.json"


def _tipo(tipo) -> str:
    # A resolução (ns, us, s) é inferida pelo pandas e muda entre versões; o
    # consumidor nunca a vê: o CSV grava texto e o Parquet sai sempre em ms.
    return "datetime" if pd.api.types.is_datetime64_any_dtype(tipo) else str(tipo)


def esquema(tabelas: dict[str, pd.DataFrame]) -> dict[str, dict[str, str]]:
    return {nome: {col: _tipo(tipo) for col, tipo in df.dtypes.items()}
            for nome, df in sorted(tabelas.items())}


def diferencas(atual: dict, contrato: dict) -> dict[str, list[str]]:
    """Separa o que quebra consumidor (removido, tipo mudou) do que não quebra (novo)."""
    quebra, novo = [], []
    for tabela, colunas in contrato.items():
        if tabela not in atual:
            quebra.append(f"tabela {tabela} sumiu")
            continue
        for col, tipo in colunas.items():
            if col not in atual[tabela]:
                quebra.append(f"{tabela}.{col} sumiu")
            elif atual[tabela][col] != tipo:
                quebra.append(f"{tabela}.{col}: {tipo} -> {atual[tabela][col]}")
    for tabela, colunas in atual.items():
        for col in colunas:
            if col not in contrato.get(tabela, {}):
                novo.append(f"{tabela}.{col}")
    return {"quebra": quebra, "novo": novo}


def versao_exigida(d: dict[str, list[str]]) -> str:
    return "major" if d["quebra"] else "minor" if d["novo"] else "patch"


def subiu(anterior: str, nova: str) -> str:
    """Que parte da versão subiu: v1.1.1 -> v2.0.0 é major."""
    a = [int(x) for x in anterior.lstrip("v").split(".")]
    n = [int(x) for x in nova.lstrip("v").split(".")]
    return "major" if n[0] > a[0] else "minor" if n[1] > a[1] else "patch"


def checar_release(anterior: str, nova: str) -> str | None:
    """Erro se a versão nova sobe menos do que a mudança de esquema exige."""
    import subprocess

    r = subprocess.run(["git", "show", f"{anterior}:contrato/esquema.json"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        return None  # a tag anterior é de antes do contrato existir
    d = diferencas(json.loads(ARQUIVO.read_text(encoding="utf-8")), json.loads(r.stdout))
    ordem = ["patch", "minor", "major"]
    exigida, feita = versao_exigida(d), subiu(anterior, nova)
    if ordem.index(feita) < ordem.index(exigida):
        return (f"{anterior} -> {nova} é {feita}, mas o esquema pede {exigida}: "
                + "; ".join(d["quebra"] or d["novo"]))
    return None


def main() -> None:
    import sys

    if len(sys.argv) == 4 and sys.argv[1] == "--release":
        erro = checar_release(sys.argv[2], sys.argv[3])
        print(erro or f"{sys.argv[2]} -> {sys.argv[3]}: versão compatível com o esquema")
        raise SystemExit(1 if erro else 0)

    from .config import Config
    from .generate import generate

    ARQUIVO.parent.mkdir(exist_ok=True)
    dados = esquema(generate(Config(leads=1500, seed=7)))
    ARQUIVO.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{sum(map(len, dados.values()))} colunas em {len(dados)} tabelas gravadas em {ARQUIVO}")


if __name__ == "__main__":
    main()
