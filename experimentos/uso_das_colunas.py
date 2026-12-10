"""Quem quebra se eu mudar uma coluna?

Procura cada coluna do contrato no código dos projetos que instalam este
pacote (clonados lado a lado, em ~/<repo>). Conta só arquivos de código e
consulta, não README. Uma coluna citada por 8 projetos não se renomeia numa
versão MINOR.

Limite: é busca de texto. Nomes comuns (status, name, stage) aparecem em
contextos que não são esta coluna, então ficam marcados como "genérico" e
fora do ranking.

    python experimentos/uso_das_colunas.py   # grava resultados/uso_das_colunas.csv
"""

import json
import re
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CASA = RAIZ.parent
EXTENSOES = {".py", ".sql", ".yml", ".yaml", ".tmdl", ".dax", ".cls", ".js", ".ipynb", ".hcl"}
IGNORAR = {".venv", "node_modules", ".git", "data", "dados", "saida", "target", "dbt_packages"}


def consumidores() -> list[Path]:
    achados = []
    for req in sorted(CASA.glob("*/requirements*.txt")):
        if req.parent == RAIZ:
            continue
        if "novatech-data-generator" in req.read_text(encoding="utf-8", errors="ignore"):
            achados.append(req.parent)
    return sorted(set(achados))


def codigo(repo: Path) -> str:
    partes = []
    for p in repo.rglob("*"):
        if p.suffix in EXTENSOES and not IGNORAR & set(p.relative_to(repo).parts) and p.is_file():
            partes.append(p.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(partes)


def main() -> None:
    contrato = json.loads((RAIZ / "contrato" / "esquema.json").read_text(encoding="utf-8"))
    repos = consumidores()
    textos = {r.name: codigo(r) for r in repos}
    contagem_nome = pd.Series([c for cols in contrato.values() for c in cols]).value_counts()

    linhas = []
    for tabela, colunas in contrato.items():
        for col in colunas:
            padrao = re.compile(rf"\b{re.escape(col)}\b")
            usam = sorted(nome for nome, txt in textos.items() if padrao.search(txt))
            generico = contagem_nome[col] > 1 or "_" not in col
            linhas.append({"tabela": tabela, "coluna": col, "projetos": len(usam),
                           "generico": generico, "quais": " ".join(usam)})
    df = pd.DataFrame(linhas).sort_values(["generico", "projetos"], ascending=[True, False])
    (RAIZ / "resultados").mkdir(exist_ok=True)
    df.to_csv(RAIZ / "resultados" / "uso_das_colunas.csv", index=False, lineterminator="\n")

    especificas = df[~df["generico"]]
    print(f"{len(repos)} projetos consumidores; {len(df)} colunas, {len(especificas)} com nome específico")
    print(especificas.head(15)[["tabela", "coluna", "projetos"]].to_string(index=False))
    print("colunas específicas que nenhum projeto usa:",
          ", ".join((z := especificas.query("projetos == 0"))["tabela"] + "." + z["coluna"]))


if __name__ == "__main__":
    main()
