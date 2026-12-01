"""Suja uma cópia dos cadastros para o projeto de qualidade de dados.

As tabelas limpas não mudam. Cada problema injetado vai para um gabarito, o
que permite medir quantos o projeto 03 consegue encontrar e corrigir.
"""

import pandas as pd

from .config import Config

# fração das linhas atingidas por cada problema
RATES = {"duplicate": 0.05, "casing": 0.06, "whitespace": 0.05,
         "phone_format": 0.15, "missing": 0.04, "invalid_email": 0.02}

TABLES = {
    "accounts": {"id": "account_id", "text": "name", "missing": "city", "email": None, "phone": None},
    "contacts": {"id": "contact_id", "text": "first_name", "missing": "seniority", "email": "email", "phone": "phone"},
    "leads": {"id": "lead_id", "text": "company", "missing": "industry", "email": "email", "phone": "phone"},
}


def _format_phone(phone: str, style: int) -> str:
    area, a, b = phone[3:5], phone[5:10], phone[10:]
    return [f"({area}) {a}-{b}", f"{area} {a} {b}", f"0{area}{a}{b}", f"+55 {area} {a}-{b}"][style]


def dirty_table(rng, df: pd.DataFrame, spec: dict, table: str):
    out = df.copy().reset_index(drop=True)
    issues = []
    key = spec["id"]

    def sample(kind):
        k = int(round(len(df) * RATES[kind]))
        return rng.choice(len(df), k, replace=False)

    def change(kind, column, fn):
        if column is None:
            return
        for i in sample(kind):
            before = out.at[i, column]
            if pd.isna(before):
                continue
            after = fn(before)
            if after is None or after != before:
                out.at[i, column] = after
                issues.append((table, out.at[i, key], column, kind, before))

    change("casing", spec["text"], lambda v: v.upper() if rng.random() < 0.5 else v.lower())
    change("whitespace", spec["text"], lambda v: f"  {v} " if rng.random() < 0.5 else v.replace(" ", "  ") + " ")
    change("phone_format", spec["phone"], lambda v: _format_phone(v, int(rng.integers(4))) if v.startswith("+55") else v)
    change("missing", spec["missing"], lambda v: None)
    change("invalid_email", spec["email"],
           lambda v: str(rng.choice([v.replace("@", ""), v.replace("@", "@@"), v.replace(".example", ",example")])))

    # duplicatas: cópia com id novo e pequenas diferenças, como num cadastro refeito
    dups = out.iloc[sample("duplicate")].copy()
    prefix = df[key].iloc[0].split("-")[0] if len(df) else ""
    new_ids = [f"{prefix}-{len(df) + i:06d}" for i in range(1, len(dups) + 1)]
    for new_id, original in zip(new_ids, dups[key]):
        issues.append((table, new_id, key, "duplicate", original))
    dups[key] = new_ids
    dups[spec["text"]] = dups[spec["text"]].map(
        lambda v: v.upper() if rng.random() < 0.4 else f"{v} " if rng.random() < 0.5 else v)
    if spec["email"]:
        dups[spec["email"]] = dups[spec["email"]].map(
            lambda v: v.upper() if rng.random() < 0.5 else v)

    out = pd.concat([out, dups], ignore_index=True)
    out = out.iloc[rng.permutation(len(out))].reset_index(drop=True)
    return out, issues


def dirty(cfg: Config, tables: dict[str, pd.DataFrame]):
    rng = cfg.rng(8)
    raw, issues = {}, []
    for name, spec in TABLES.items():
        raw[name], found = dirty_table(rng, tables[name], spec, name)
        issues.extend(found)
    columns = ["table", "record_id", "column", "issue", "original_value"]
    return raw, pd.DataFrame(issues, columns=columns)
