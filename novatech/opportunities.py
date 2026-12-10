"""Oportunidades, histórico de etapas e itens vendidos."""

import pandas as pd

from .config import Config, make_ids, sigmoid

OPEN_STAGES = ["Qualificação", "Descoberta", "Proposta", "Negociação"]
WON, LOST = "Fechada Ganha", "Fechada Perdida"
LOSS_REASONS = ["preço", "concorrente", "sem orçamento", "sem resposta", "falta de funcionalidade"]

# Probabilidade de cada plano conforme o porte da conta (Starter, Pro, Enterprise)
PLAN_BY_SIZE = {"1-10": [0.80, 0.19, 0.01], "11-50": [0.50, 0.46, 0.04],
                "51-200": [0.15, 0.70, 0.15], "201-1000": [0.03, 0.47, 0.50],
                "1000+": [0.00, 0.20, 0.80]}

# Chance de levar cada add-on. As afinidades abaixo são o sinal que o
# projeto 18 (cross-sell) precisa descobrir.
ADDON_BASE = {"Analytics": 0.22, "Assistente IA": 0.08, "Automação de Marketing": 0.16,
              "API e Integrações": 0.12, "Suporte Premium": 0.10}
AFFINITY = {("Analytics", "Assistente IA"): 0.38,
            ("Automação de Marketing", "API e Integrações"): 0.30,
            ("NovaCRM Enterprise", "Suporte Premium"): 0.50,
            ("NovaCRM Enterprise", "API e Integrações"): 0.30}


def pick_products(rng, size: str, owned: set[str], expansion: bool) -> list[str]:
    chosen = []
    if not expansion:
        plan = rng.choice(["NovaCRM Starter", "NovaCRM Pro", "NovaCRM Enterprise"],
                          p=PLAN_BY_SIZE[size])
        chosen.append(str(plan))
    for addon, base in ADDON_BASE.items():
        if addon in owned:
            continue
        have = owned | set(chosen)
        prob = base + sum(v for (a, b), v in AFFINITY.items() if b == addon and a in have)
        if rng.random() < min(prob, 0.95):
            chosen.append(addon)
    if expansion and not chosen:
        rest = [a for a in ADDON_BASE if a not in owned]
        if rest:
            chosen.append(str(rng.choice(rest)))
    return chosen


def _cycle(rng, created: pd.Timestamp, win_prob: float):
    """Simula a passagem pelas etapas. Devolve (histórico, fechamento, ganhou)."""
    won = bool(rng.random() < win_prob)
    reached = 4 if won else int(rng.choice([1, 2, 3, 4], p=[0.30, 0.28, 0.27, 0.15]))
    history, when = [], created
    for stage in OPEN_STAGES[:reached]:
        history.append((stage, when))
        when = when + pd.Timedelta(days=int(1 + rng.gamma(2.0, 6.0)))
    return history, when, won


def opportunities(cfg: Config, accounts: pd.DataFrame, reps: pd.DataFrame,
                  products: pd.DataFrame):
    rng = cfg.rng(6)
    skill = reps.set_index("rep_id")["skill"]
    price = products.set_index("name")["monthly_price"]
    product_id = products.set_index("name")["product_id"]

    opps, history, items = [], [], []

    for acc in accounts.itertuples():
        owned: set[str] = set()
        created, expansion = acc.created_date, False
        while created <= cfg.end_ts:
            win_prob = sigmoid((0.45 if expansion else -0.35) + skill[acc.owner_rep_id])
            stages, close, won = _cycle(rng, created, float(win_prob))
            chosen = pick_products(rng, acc.company_size, owned, expansion)
            if not chosen:
                break
            opp_id = f"OPP-{len(opps) + 1:06d}"
            amount = 0.0
            for name in chosen:
                discount = round(float(rng.choice([0, 0.05, 0.10, 0.15], p=[0.55, 0.2, 0.15, 0.1])), 2)
                monthly = round(float(price[name] * (1 - discount)), 2)
                amount += monthly * 12
                items.append((opp_id, product_id[name], monthly, discount))

            still_open = close > cfg.end_ts
            seen = [(s, d) for s, d in stages if d <= cfg.end_ts]
            if still_open:
                stage, closed_date, reason = seen[-1][0], pd.NaT, None
                # previsão do vendedor para um negócio ainda aberto
                expected = cfg.end_ts + pd.Timedelta(days=int(rng.integers(5, 60)))
            else:
                stage, closed_date, expected = (WON if won else LOST), close, close
                reason = None if won else str(rng.choice(LOSS_REASONS))
                seen.append((stage, close))
            history.extend((opp_id, s, d) for s, d in seen)
            opps.append({
                "opportunity_id": opp_id,
                "account_id": acc.account_id,
                "rep_id": acc.owner_rep_id,
                "type": "expansao" if expansion else "novo_negocio",
                "created_date": created,
                "stage": stage,
                "expected_close_date": expected,
                "closed_date": closed_date,
                "amount": round(amount, 2),
                "loss_reason": reason,
            })

            if still_open:
                break
            if won:
                owned |= set(chosen)
                expansion = True
            elif not expansion:
                break  # perdeu o primeiro negócio: a conta não vira cliente
            if rng.random() > 0.45:
                break
            created = close + pd.Timedelta(days=int(60 + rng.gamma(2.0, 60.0)))

    stage_history = pd.DataFrame(history, columns=["opportunity_id", "stage", "entered_date"])
    line_items = pd.DataFrame(items, columns=["opportunity_id", "product_id",
                                              "monthly_price", "discount"])
    line_items.insert(0, "line_item_id", make_ids("LIN", len(line_items)))
    # colunas explícitas: com poucos leads pode não haver nenhuma oportunidade,
    # e um DataFrame vazio sem colunas quebrava as tabelas seguintes
    columns = ["opportunity_id", "account_id", "rep_id", "type", "created_date", "stage",
               "expected_close_date", "closed_date", "amount", "loss_reason"]
    return pd.DataFrame(opps, columns=columns), stage_history, line_items
