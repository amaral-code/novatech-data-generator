"""Leads com sazonalidade e conversão que depende do perfil e do engajamento."""

import numpy as np
import pandas as pd

from .catalog import CHANNELS, email_slug
from .config import Config, make_ids, sigmoid

# Sazonalidade de um B2B brasileiro: janeiro e dezembro fracos, março,
# agosto e setembro fortes.
MONTH_WEIGHT = {1: 0.70, 2: 0.85, 3: 1.20, 4: 1.05, 5: 1.10, 6: 0.95,
                7: 0.85, 8: 1.15, 9: 1.25, 10: 1.15, 11: 1.00, 12: 0.65}
YEARLY_GROWTH = 0.25

INDUSTRIES = ["Tecnologia", "Varejo", "Indústria", "Serviços Financeiros",
              "Saúde", "Educação", "Logística", "Agronegócio"]
INDUSTRY_EFFECT = np.array([0.45, 0.10, -0.15, 0.35, 0.00, -0.35, 0.05, -0.20])

SIZES = ["1-10", "11-50", "51-200", "201-1000", "1000+"]
SIZE_PROBS = [0.22, 0.34, 0.25, 0.14, 0.05]
SIZE_EFFECT = np.array([-0.60, -0.10, 0.30, 0.45, 0.20])

SENIORITY = ["analista", "coordenador", "gerente", "diretor", "c-level"]
SENIORITY_PROBS = [0.36, 0.22, 0.24, 0.12, 0.06]
SENIORITY_EFFECT = np.array([-0.45, -0.10, 0.25, 0.60, 0.55])

CHANNEL_EFFECT = {"google_ads": 0.0, "linkedin_ads": 0.05, "email": -0.30,
                  "webinar": 0.25, "evento": 0.35, "indicacao": 0.85,
                  "organico": 0.20}


def lead_dates(cfg: Config, rng: np.random.Generator) -> pd.DatetimeIndex:
    days = pd.date_range(cfg.start_ts, cfg.end_ts, freq="D")
    years = np.arange(len(days)) / 365.25
    weight = (1 + YEARLY_GROWTH) ** years
    weight *= days.month.map(MONTH_WEIGHT).to_numpy()
    weight *= np.where(days.day_of_week >= 5, 0.25, 1.0)
    picked = rng.choice(len(days), cfg.leads, p=weight / weight.sum())
    return days[np.sort(picked)]


def leads(cfg: Config, campaigns: pd.DataFrame, reps: pd.DataFrame) -> pd.DataFrame:
    rng, fake = cfg.rng(3), cfg.faker(3)
    n = cfg.leads
    created = lead_dates(cfg, rng)

    channels = list(CHANNELS)
    channel_p = np.array([CHANNELS[c][1] for c in channels])
    channel = rng.choice(channels, n, p=channel_p / channel_p.sum())
    campaign_of = {(r.channel, r.start_date.to_period("Q")): r.campaign_id
                   for r in campaigns.itertuples()}
    campaign_id = [campaign_of[(c, d.to_period("Q"))] for c, d in zip(channel, created)]

    industry = rng.integers(0, len(INDUSTRIES), n)
    size = rng.choice(len(SIZES), n, p=SIZE_PROBS)
    seniority = rng.choice(len(SENIORITY), n, p=SENIORITY_PROBS)

    # "interesse" não é gravado: o modelo do projeto 14 só vê os sinais dele.
    interest = rng.normal(0, 1, n)
    page_views = rng.poisson(np.exp(1.5 + 0.45 * interest))
    email_opens = rng.poisson(np.exp(0.8 + 0.35 * interest))
    webinar = (rng.random(n) < sigmoid(-2.0 + 0.7 * interest)).astype(int)
    demo = (rng.random(n) < sigmoid(-2.2 + 1.1 * interest)).astype(int)

    logit = (-2.45
             + INDUSTRY_EFFECT[industry] + SIZE_EFFECT[size] + SENIORITY_EFFECT[seniority]
             + np.array([CHANNEL_EFFECT[c] for c in channel])
             + 0.07 * np.minimum(page_views, 20) + 0.08 * np.minimum(email_opens, 10)
             + 0.45 * webinar + 1.35 * demo)
    converts = rng.random(n) < sigmoid(logit)

    days_to_convert = 1 + rng.gamma(2.0, 10.0, n).astype(int)
    converted_at = pd.Series(created + pd.to_timedelta(days_to_convert, unit="D"))
    # conversão que cairia depois do fim do período ainda não aconteceu
    converted = converts & (converted_at <= cfg.end_ts).to_numpy()
    converted_at = converted_at.where(converted)

    age = (cfg.end_ts - created).days.to_numpy()
    status = np.select(
        [converted, age > 90, age > 14],
        ["convertido", "descartado", "em_qualificacao"], default="novo")

    ids = make_ids("LEA", n)
    first = [fake.first_name() for _ in range(n)]
    last = [fake.last_name() for _ in range(n)]
    company = [fake.company() for _ in range(n)]

    return pd.DataFrame({
        "lead_id": ids,
        "created_date": created,
        "first_name": first,
        "last_name": last,
        # domínio .example é reservado (RFC 2606): nunca chega a ninguém
        "email": [f"{email_slug(f + ' ' + l)}.{i[-6:]}@{email_slug(c).replace('.', '')}.example"
                  for f, l, c, i in zip(first, last, company, ids)],
        "phone": [f"+55{rng.integers(11, 99)}9{rng.integers(0, 10**8):08d}" for _ in range(n)],
        "company": company,
        "industry": np.array(INDUSTRIES)[industry],
        "company_size": np.array(SIZES)[size],
        "seniority": np.array(SENIORITY)[seniority],
        "state": [fake.estado_sigla() for _ in range(n)],
        "channel": channel,
        "campaign_id": campaign_id,
        "owner_rep_id": rng.choice(reps["rep_id"], n),
        "page_views": page_views,
        "email_opens": email_opens,
        "attended_webinar": webinar,
        "requested_demo": demo,
        "status": status,
        "converted_date": converted_at.to_numpy(),
    })
