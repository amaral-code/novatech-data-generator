"""Vida do cliente: assinaturas, cancelamento, faturas, tickets e avaliações.

Cada cliente tem uma "saúde" escondida. Cliente com saúde baixa abre mais
tickets, avalia pior, atrasa mais e cancela mais. A saúde não é gravada: os
modelos precisam inferi-la pelos sinais, como numa empresa de verdade.
"""

import numpy as np
import pandas as pd

from .config import Config, make_ids
from .opportunities import WON
from .texts import review_text, ticket_text

BASE_MONTHLY_CHURN = 0.014


def customers(cfg: Config, opportunities: pd.DataFrame, line_items: pd.DataFrame):
    rng = cfg.rng(7)
    won = opportunities[opportunities["stage"] == WON]
    items_by_opp = {k: v for k, v in line_items.groupby("opportunity_id")}
    subs, invoices, tickets, reviews = [], [], [], []

    for account_id, deals in won.groupby("account_id", sort=True):
        deals = deals.sort_values("closed_date")
        health = float(rng.beta(4, 2.2))
        start = deals.iloc[0]["closed_date"]

        churn_date = pd.NaT
        month = 0
        while True:
            period = start + pd.DateOffset(months=month)
            if period > cfg.end_ts:
                break
            active = deals[deals["closed_date"] <= period]
            mrr = sum(items_by_opp[o]["monthly_price"].sum() for o in active["opportunity_id"])

            late = rng.random() < 0.03 + 0.22 * (1 - health) ** 2
            invoices.append((account_id, period, round(float(mrr), 2),
                             "paga_com_atraso" if late else "paga"))

            for _ in range(int(rng.poisson(0.08 + 0.9 * (1 - health) ** 1.5))):
                opened = period + pd.Timedelta(days=int(rng.integers(0, 28)),
                                               minutes=int(rng.integers(8 * 60, 19 * 60)))
                if opened.normalize() > cfg.end_ts:
                    continue
                bad = rng.random() > health
                category, subject, description = ticket_text(rng, bad)
                priority = str(rng.choice(["baixa", "média", "alta", "urgente"],
                                          p=[0.15, 0.35, 0.33, 0.17] if bad
                                          else [0.40, 0.40, 0.15, 0.05]))
                hours = float(rng.lognormal(2.6 if bad else 2.0, 0.8))
                closed = (opened + pd.Timedelta(hours=hours)).floor("s")
                resolved = closed.normalize() <= cfg.end_ts
                # nem todo cliente responde a pesquisa de satisfação
                csat = (int(np.clip(round(rng.normal(1.8 + 3.0 * health, 0.8)), 1, 5))
                        if resolved and rng.random() < 0.6 else None)
                tickets.append((account_id, opened, closed if resolved else pd.NaT, category,
                                priority, subject, description,
                                "resolvido" if resolved else "aberto", csat))

            if month > 0 and rng.random() < 0.07:
                rating = int(np.clip(round(rng.normal(1.2 + 4.0 * health, 0.8)), 1, 5))
                reviews.append((account_id, period, rating, review_text(rng, rating)))

            # cancela com mais chance quem tem saúde baixa e está há pouco tempo
            hazard = BASE_MONTHLY_CHURN * np.exp(-4.5 * (health - 0.65))
            hazard *= 1.4 if month < 6 else 1.0
            next_period = start + pd.DateOffset(months=month + 1)
            if next_period <= cfg.end_ts and rng.random() < min(hazard, 0.5):
                churn_date = next_period
                break
            health = float(np.clip(health + rng.normal(0, 0.035), 0.02, 0.98))
            month += 1

        for deal in deals.itertuples():
            if pd.notna(churn_date) and deal.closed_date >= churn_date:
                continue
            for item in items_by_opp[deal.opportunity_id].itertuples():
                subs.append((account_id, item.product_id, deal.opportunity_id,
                             deal.closed_date, churn_date, item.monthly_price,
                             "ativa" if pd.isna(churn_date) else "cancelada"))

    def frame(rows, columns, prefix, id_name):
        df = pd.DataFrame(rows, columns=columns)
        df.insert(0, id_name, make_ids(prefix, len(df)))
        return df

    subscriptions = frame(subs, ["account_id", "product_id", "opportunity_id", "start_date",
                                 "end_date", "mrr", "status"], "SUB", "subscription_id")
    invoices = frame(invoices, ["account_id", "invoice_date", "amount", "status"],
                     "INV", "invoice_id")
    tickets = frame(tickets, ["account_id", "opened_at", "closed_at", "category", "priority",
                              "subject", "description", "status", "csat"], "TIC", "ticket_id")
    tickets["csat"] = tickets["csat"].astype("Int64")
    reviews = frame(reviews, ["account_id", "review_date", "rating", "text"],
                    "REV", "review_id")
    return subscriptions, invoices, tickets, reviews


def drop_after_churn(opportunities, history, line_items, subscriptions):
    """Remove oportunidades criadas depois que a conta cancelou."""
    churn = subscriptions.dropna(subset=["end_date"]).groupby("account_id")["end_date"].first()
    if churn.empty or opportunities.empty:
        # período curto ou poucos leads: ninguém cancelou, nada a remover
        return opportunities, history, line_items
    limit = opportunities["account_id"].map(churn)
    gone = limit.notna() & (
        (opportunities["created_date"] >= limit)
        | (opportunities["closed_date"].isna())
        | (opportunities["closed_date"] >= limit))
    ids = set(opportunities.loc[gone, "opportunity_id"])
    keep = lambda df: df[~df["opportunity_id"].isin(ids)].reset_index(drop=True)
    return keep(opportunities), keep(history), keep(line_items)
