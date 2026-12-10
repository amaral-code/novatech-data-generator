"""Os números do README dependem da seed 42?

Gera os dados com 30 seeds e mede a dispersão de cada indicador do topo do
README. Se a seed 42 estiver fora da faixa das outras, o número publicado é
sorte, não comportamento do gerador.

    python experimentos/sementes.py        # ~4 min, grava resultados/sementes.csv
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from novatech import report  # noqa: E402
from novatech.config import Config  # noqa: E402
from novatech.dirty import dirty  # noqa: E402
from novatech.generate import generate  # noqa: E402
from novatech.opportunities import LOST, WON  # noqa: E402

SEEDS = range(1, 31)
SAIDA = Path(__file__).resolve().parents[1] / "resultados"


def indicadores(seed: int) -> dict:
    cfg = Config(seed=seed)
    t = generate(cfg)
    _, issues = dirty(cfg, t)
    m = report.metrics(t, issues)
    demo = m["demo"]
    compare = {nome: (ficou, saiu) for nome, ficou, saiu, _ in m["compare"]}
    opps = t["opportunities"]
    fechadas = opps[opps["stage"].isin([WON, LOST])]
    ganho = fechadas.groupby("type")["stage"].apply(lambda s: s.eq(WON).mean())
    return {
        "seed": seed,
        "conversao": m["conversion"],
        "conversao_com_demo": float(demo.get(1, float("nan"))),
        "conversao_sem_demo": float(demo.get(0, float("nan"))),
        "ganho_novo": float(ganho.get("novo_negocio", float("nan"))),
        "ganho_expansao": float(ganho.get("expansao", float("nan"))),
        "churn_mensal": m["monthly_churn"],
        "mrr_final": m["mrr_last"],
        "clientes": m["customers"],
        "tickets_ficou": compare["Tickets por mês"][0],
        "tickets_saiu": compare["Tickets por mês"][1],
        "nota_ficou": compare["Nota média das avaliações"][0],
        "nota_saiu": compare["Nota média das avaliações"][1],
        "problemas": len(issues),
    }


def main() -> None:
    linhas = []
    for seed in [42, *SEEDS]:
        linhas.append(indicadores(seed))
        print(f"seed {seed}: conversão {linhas[-1]['conversao']:.3f}", file=sys.stderr)
    df = pd.DataFrame(linhas)
    SAIDA.mkdir(exist_ok=True)
    df.to_csv(SAIDA / "sementes.csv", index=False, float_format="%.6g", lineterminator="\n")

    outras = df[df["seed"] != 42].drop(columns="seed")
    s42 = df[df["seed"] == 42].drop(columns="seed").iloc[0]
    resumo = pd.DataFrame({
        "seed_42": s42,
        "p5": outras.quantile(0.05),
        "mediana": outras.median(),
        "p95": outras.quantile(0.95),
    })
    resumo["42_dentro_p5_p95"] = (resumo["seed_42"] >= resumo["p5"]) & (resumo["seed_42"] <= resumo["p95"])
    # o sinal de negócio vale em todas as seeds?
    sinais = {
        "demo converte mais": (outras["conversao_com_demo"] > outras["conversao_sem_demo"]).mean(),
        "expansão ganha mais que novo negócio": (outras["ganho_expansao"] > outras["ganho_novo"]).mean(),
        "quem cancelou abre mais tickets": (outras["tickets_saiu"] > outras["tickets_ficou"]).mean(),
        "quem cancelou dá nota menor": (outras["nota_saiu"] < outras["nota_ficou"]).mean(),
    }
    resumo.to_csv(SAIDA / "sementes_resumo.csv", float_format="%.6g", lineterminator="\n")
    print(resumo.to_string())
    for nome, fracao in sinais.items():
        print(f"{nome}: {fracao:.0%} das 30 seeds")


if __name__ == "__main__":
    main()
