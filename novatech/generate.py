"""Encadeia as tabelas na ordem das dependências."""

from pathlib import Path

import pandas as pd

from . import report
from .accounts import accounts, contacts
from .catalog import campaigns, products, sales_reps
from .config import Config
from .customers import customers, drop_after_churn
from .database import write_sqlite
from .dirty import dirty
from .leads import leads
from .opportunities import opportunities


def generate(cfg: Config) -> dict[str, pd.DataFrame]:
    prod = products()
    reps = sales_reps(cfg)
    camp = campaigns(cfg)
    lead = leads(cfg, camp, reps)
    acc = accounts(cfg, lead)
    cont = contacts(cfg, acc, lead)
    opps, history, items = opportunities(cfg, acc, reps, prod)
    subs, invoices, tickets, reviews = customers(cfg, opps, items)
    opps, history, items = drop_after_churn(opps, history, items, subs)
    return {
        "products": prod, "sales_reps": reps, "campaigns": camp, "leads": lead,
        "accounts": acc, "contacts": cont, "opportunities": opps,
        "opportunity_stage_history": history, "opportunity_line_items": items,
        "subscriptions": subs, "invoices": invoices, "tickets": tickets, "reviews": reviews,
    }


FORMATS = ("csv", "parquet", "sqlite")


def for_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """Prepara os tipos para Athena, Glue e Spark lerem sem surpresa.

    Coluna só de data vira DATE, como já sai no CSV. As outras datas ficam
    em milissegundos: o nanossegundo do pandas é lido errado ou recusado
    por leitores mais antigos de Parquet.
    """
    df = df.copy()
    for col in df.select_dtypes("datetime").columns:
        values = df[col].dropna()
        if (values == values.dt.normalize()).all():
            df[col] = df[col].dt.date
        else:
            df[col] = df[col].astype("datetime64[ms]")
    return df


def write(cfg: Config, out: Path, formats=("csv",)) -> dict[str, int]:
    """Grava clean/ (referência), raw/ (com sujeira) e relatorio.html.

    Cada tabela sai em cada formato pedido; sqlite junta tudo em novatech.db.
    Devolve as linhas de cada tabela.
    """
    unknown = set(formats) - set(FORMATS)
    if unknown or not formats:
        raise ValueError(f"formato inválido: {sorted(unknown)}; use {', '.join(FORMATS)}")
    if "parquet" in formats:
        # checa antes de gerar: falhar depois de 30s de geração seria pior
        try:
            import pyarrow  # noqa: F401
        except ImportError:
            raise ValueError('Parquet precisa do pyarrow: pip install "novatech[parquet]"') from None
    clean = generate(cfg)
    raw, issues = dirty(cfg, clean)
    outputs = {f"clean/{n}": df for n, df in clean.items()}
    outputs |= {f"raw/{n}": raw.get(n, df) for n, df in clean.items()}
    outputs["quality_issues"] = issues

    counts = {}
    out.mkdir(parents=True, exist_ok=True)
    for name, df in outputs.items():
        if not {"csv", "parquet"} & set(formats):
            counts[name] = len(df)
            continue
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        if "csv" in formats:
            df.to_csv(out / f"{name}.csv", index=False, encoding="utf-8", lineterminator="\n")
        if "parquet" in formats:
            for_parquet(df).to_parquet(out / f"{name}.parquet", index=False)
        counts[name] = len(df)
    if "sqlite" in formats:
        write_sqlite(out / "novatech.db", clean, raw, issues)
    html = report.build(cfg, clean, issues)
    (out / "relatorio.html").write_bytes(html.encode("utf-8"))
    return counts
