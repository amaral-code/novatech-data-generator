"""Encadeia as tabelas na ordem das dependências."""

from pathlib import Path

import pandas as pd

from . import report
from .accounts import accounts, contacts
from .catalog import campaigns, products, sales_reps
from .config import Config
from .customers import customers, drop_after_churn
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


def write(cfg: Config, out: Path) -> dict[str, int]:
    """Grava clean/ (referência), raw/ (com sujeira) e relatorio.html.

    Devolve as linhas de cada CSV.
    """
    clean = generate(cfg)
    raw, issues = dirty(cfg, clean)
    outputs = {f"clean/{n}": df for n, df in clean.items()}
    outputs |= {f"raw/{n}": raw.get(n, df) for n, df in clean.items()}
    outputs["quality_issues"] = issues

    counts = {}
    for name, df in outputs.items():
        path = out / f"{name}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
        counts[name] = len(df)
    html = report.build(cfg, clean, issues)
    (out / "relatorio.html").write_bytes(html.encode("utf-8"))
    return counts
