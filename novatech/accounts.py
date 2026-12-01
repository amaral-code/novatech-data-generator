"""Cada lead convertido vira uma conta com um ou mais contatos."""

import pandas as pd

from .catalog import email_slug
from .config import Config, make_ids
from .leads import SENIORITY, SENIORITY_PROBS, SIZES

EMPLOYEE_RANGE = {"1-10": (2, 10), "11-50": (11, 50), "51-200": (51, 200),
                  "201-1000": (201, 1000), "1000+": (1001, 8000)}


def accounts(cfg: Config, leads: pd.DataFrame) -> pd.DataFrame:
    rng, fake = cfg.rng(4), cfg.faker(4)
    won = leads[leads["status"] == "convertido"].sort_values(["converted_date", "lead_id"])
    n = len(won)
    employees = [int(rng.integers(*EMPLOYEE_RANGE[s], endpoint=True)) for s in won["company_size"]]
    return pd.DataFrame({
        "account_id": make_ids("ACC", n),
        "source_lead_id": won["lead_id"].to_numpy(),
        "name": won["company"].to_numpy(),
        "industry": won["industry"].to_numpy(),
        "company_size": pd.Categorical(won["company_size"], SIZES).astype(str),
        "employees": employees,
        "city": [fake.city() for _ in range(n)],
        "state": won["state"].to_numpy(),
        "owner_rep_id": won["owner_rep_id"].to_numpy(),
        "created_date": won["converted_date"].to_numpy(),
    })


def contacts(cfg: Config, accounts: pd.DataFrame, leads: pd.DataFrame) -> pd.DataFrame:
    rng, fake = cfg.rng(5), cfg.faker(5)
    lead_by_id = leads.set_index("lead_id")
    rows = []
    for acc in accounts.itertuples():
        lead = lead_by_id.loc[acc.source_lead_id]
        domain = lead["email"].split("@")[1]
        # o primeiro contato é a própria pessoa que era lead
        rows.append((acc.account_id, lead["first_name"], lead["last_name"], lead["email"],
                     lead["phone"], lead["seniority"], True, acc.created_date))
        for _ in range(int(rng.poisson(0.9))):
            first, last = fake.first_name(), fake.last_name()
            rows.append((
                acc.account_id, first, last,
                f"{email_slug(first + ' ' + last)}.{len(rows) + 1}@{domain}",
                f"+55{rng.integers(11, 99)}9{rng.integers(0, 10**8):08d}",
                str(rng.choice(SENIORITY, p=SENIORITY_PROBS)), False, acc.created_date))
    df = pd.DataFrame(rows, columns=["account_id", "first_name", "last_name", "email",
                                     "phone", "seniority", "is_primary", "created_date"])
    df.insert(0, "contact_id", make_ids("CON", len(df)))
    return df
