import filecmp

import pandas as pd
import pytest

from novatech.config import Config
from novatech.dirty import dirty
from novatech.generate import generate, write

CFG = Config(leads=1500, seed=7)


@pytest.fixture(scope="module")
def data():
    return generate(CFG)


@pytest.mark.parametrize("table,key", [
    ("accounts", "account_id"), ("contacts", "contact_id"), ("leads", "lead_id"),
    ("opportunities", "opportunity_id"), ("subscriptions", "subscription_id"),
    ("invoices", "invoice_id"), ("tickets", "ticket_id"), ("reviews", "review_id"),
])
def test_primary_keys_are_unique(data, table, key):
    assert len(data[table]) > 0
    assert data[table][key].is_unique


@pytest.mark.parametrize("child,column,parent,key", [
    ("leads", "campaign_id", "campaigns", "campaign_id"),
    ("leads", "owner_rep_id", "sales_reps", "rep_id"),
    ("accounts", "source_lead_id", "leads", "lead_id"),
    ("contacts", "account_id", "accounts", "account_id"),
    ("opportunities", "account_id", "accounts", "account_id"),
    ("opportunity_stage_history", "opportunity_id", "opportunities", "opportunity_id"),
    ("opportunity_line_items", "opportunity_id", "opportunities", "opportunity_id"),
    ("opportunity_line_items", "product_id", "products", "product_id"),
    ("subscriptions", "opportunity_id", "opportunities", "opportunity_id"),
    ("invoices", "account_id", "accounts", "account_id"),
    ("tickets", "account_id", "accounts", "account_id"),
    ("reviews", "account_id", "accounts", "account_id"),
])
def test_foreign_keys_exist(data, child, column, parent, key):
    assert data[child][column].isin(data[parent][key]).all()


def test_dates_stay_inside_the_period(data):
    for table, column in [("leads", "created_date"), ("leads", "converted_date"),
                          ("opportunities", "created_date"), ("opportunities", "closed_date"),
                          ("invoices", "invoice_date"), ("tickets", "opened_at"),
                          ("tickets", "closed_at"), ("subscriptions", "end_date")]:
        values = data[table][column].dropna().dt.normalize()
        assert values.between(CFG.start_ts, CFG.end_ts).all(), (table, column)


def test_events_happen_in_order(data):
    leads, opps = data["leads"], data["opportunities"]
    converted = leads.dropna(subset=["converted_date"])
    assert (converted["converted_date"] > converted["created_date"]).all()
    closed = opps.dropna(subset=["closed_date"])
    assert (closed["closed_date"] > closed["created_date"]).all()
    history = data["opportunity_stage_history"]
    assert history.groupby("opportunity_id")["entered_date"].apply(
        lambda s: s.is_monotonic_increasing).all()


def test_nothing_happens_after_churn(data):
    churn = (data["subscriptions"].dropna(subset=["end_date"])
             .groupby("account_id")["end_date"].first())
    assert len(churn) > 0
    for table, column in [("invoices", "invoice_date"), ("tickets", "opened_at"),
                          ("reviews", "review_date"), ("opportunities", "created_date")]:
        df = data[table]
        limit = df["account_id"].map(churn)
        # ticket pode ser aberto nos últimos dias do ciclo, antes do cancelamento
        assert not (df[column] >= limit).any(), table


def test_cross_sell_affinity_exists(data):
    """Quem tem Analytics leva Assistente IA bem mais que os demais."""
    items = data["opportunity_line_items"].merge(data["opportunities"], on="opportunity_id")
    names = data["products"].set_index("product_id")["name"]
    baskets = items.groupby("account_id")["product_id"].agg(lambda s: set(s.map(names)))
    has_analytics = baskets.map(lambda b: "Analytics" in b)
    has_ai = baskets.map(lambda b: "Assistente IA" in b)
    assert has_ai[has_analytics].mean() > has_ai[~has_analytics].mean() * 2


def test_only_won_deals_become_subscriptions(data):
    stage = data["opportunities"].set_index("opportunity_id")["stage"]
    assert (data["subscriptions"]["opportunity_id"].map(stage) == "Fechada Ganha").all()


def test_signals_that_later_projects_rely_on():
    # tamanho padrão: em amostra pequena há poucas avaliações de quem cancelou
    data = generate(Config())
    leads = data["leads"].assign(won=lambda d: d["status"] == "convertido")
    rate = leads.groupby("requested_demo")["won"].mean()
    assert rate[1] > rate[0] * 1.5
    churned = set(data["subscriptions"].query("status == 'cancelada'")["account_id"])
    reviews = data["reviews"]
    lost = reviews["account_id"].isin(churned)
    assert reviews.loc[lost, "rating"].mean() < reviews.loc[~lost, "rating"].mean() - 0.2
    months = data["invoices"].groupby("account_id").size()
    per_month = data["tickets"].groupby("account_id").size().reindex(months.index, fill_value=0) / months
    left = per_month.index.isin(churned)
    assert per_month[left].mean() > per_month[~left].mean() * 1.2


def test_dirty_data_matches_its_answer_key(data):
    raw, issues = dirty(CFG, data)
    for table, key in [("accounts", "account_id"), ("contacts", "contact_id"), ("leads", "lead_id")]:
        found = issues[issues["table"] == table]
        duplicates = found[found["issue"] == "duplicate"]
        assert len(raw[table]) == len(data[table]) + len(duplicates)
        assert raw[table][key].is_unique
        assert duplicates["original_value"].isin(data[table][key]).all()
    assert set(issues["issue"]) == {"duplicate", "casing", "whitespace", "phone_format",
                                    "missing", "invalid_email"}


def test_same_seed_same_files(tmp_path):
    cfg = Config(leads=300, seed=1)
    write(cfg, tmp_path / "a")
    write(cfg, tmp_path / "b")
    files = sorted(p.relative_to(tmp_path / "a") for p in (tmp_path / "a").rglob("*.csv"))
    assert len(files) == 27
    for name in files:
        assert filecmp.cmp(tmp_path / "a" / name, tmp_path / "b" / name, shallow=False), name


def test_different_seed_different_data(data):
    other = generate(Config(leads=1500, seed=8))
    assert not other["leads"]["company"].equals(data["leads"]["company"])


@pytest.mark.parametrize("kwargs", [{"leads": 0}, {"end": pd.Timestamp("2020-01-01").date()}])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        Config(**kwargs)


def test_report_numbers_come_from_the_data(data):
    from novatech import report
    _, issues = dirty(CFG, data)
    m = report.metrics(data, issues)
    leads = data["leads"]
    assert m["conversion"] == pytest.approx((leads["status"] == "convertido").mean())
    assert m["leads_month"].sum() == len(leads)
    assert m["mrr"].sum() == pytest.approx(data["invoices"]["amount"].sum())
    assert m["issues"].sum() == len(issues)
    funnel = m["funnel"].to_numpy()
    assert (funnel[:-1] >= funnel[1:]).all()  # funil só afunila
    html = report.build(CFG, data, issues)
    assert report.pct(m["conversion"]) in html
    assert html.count("<svg") == 9


def test_number_format_is_brazilian():
    from novatech.report import brl, num, pct
    assert num(1234567.891, 2) == "1.234.567,89"
    assert pct(0.2066) == "20,7%"
    assert brl(928579.4) == "R$ 928.579"
