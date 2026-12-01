"""Cadastros pequenos: produtos, vendedores e campanhas."""

import unicodedata

import pandas as pd

from .config import Config, make_ids

# (nome, categoria, preço mensal por conta em R$)
PRODUCTS = [
    ("NovaCRM Starter", "plataforma", 490.0),
    ("NovaCRM Pro", "plataforma", 1290.0),
    ("NovaCRM Enterprise", "plataforma", 3900.0),
    ("Analytics", "add-on", 690.0),
    ("Assistente IA", "add-on", 890.0),
    ("Automação de Marketing", "add-on", 750.0),
    ("API e Integrações", "add-on", 420.0),
    ("Suporte Premium", "serviço", 550.0),
]

REGIONS = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]

CHANNELS = {
    # canal: (custo médio por campanha em R$, peso no volume de leads)
    "google_ads": (18000, 0.26),
    "linkedin_ads": (22000, 0.16),
    "email": (3000, 0.18),
    "webinar": (8000, 0.12),
    "evento": (35000, 0.08),
    "indicacao": (2000, 0.08),
    "organico": (4000, 0.12),
}


def email_slug(text: str) -> str:
    """'João Sá' vira 'joao.sa', para montar e-mails sem acento."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return ".".join("".join(c for c in w if c.isalnum()) for w in ascii_text.lower().split())


def products() -> pd.DataFrame:
    df = pd.DataFrame(PRODUCTS, columns=["name", "category", "monthly_price"])
    df.insert(0, "product_id", make_ids("PRD", len(df)))
    return df


def sales_reps(cfg: Config, n: int = 15) -> pd.DataFrame:
    rng, fake = cfg.rng(1), cfg.faker(1)
    names = [f"{fake.first_name()} {fake.last_name()}" for _ in range(n)]
    ids = make_ids("REP", n)
    return pd.DataFrame({
        "rep_id": ids,
        "name": names,
        # o id no endereço evita colisão entre vendedores homônimos
        "email": [f"{email_slug(nm)}.{i[-2:]}@novatech.example" for nm, i in zip(names, ids)],
        "region": rng.choice(REGIONS, n),
        # habilidade influencia a taxa de ganho: alimenta o ranking de vendedores
        "skill": rng.normal(0, 0.35, n).round(3),
    })


def campaigns(cfg: Config) -> pd.DataFrame:
    """Uma campanha por canal e por trimestre dentro do período."""
    rng = cfg.rng(2)
    rows = []
    for quarter in pd.period_range(cfg.start_ts, cfg.end_ts, freq="Q"):
        first = max(quarter.start_time.normalize(), cfg.start_ts)
        last = min(quarter.end_time.normalize(), cfg.end_ts)
        for channel, (base_cost, _) in CHANNELS.items():
            rows.append({
                "name": f"{channel} {quarter.year} T{quarter.quarter}",
                "channel": channel,
                "start_date": first,
                "end_date": last,
                "cost": round(float(base_cost * rng.lognormal(0, 0.25)), 2),
            })
    df = pd.DataFrame(rows)
    df.insert(0, "campaign_id", make_ids("CMP", len(df)))
    return df
