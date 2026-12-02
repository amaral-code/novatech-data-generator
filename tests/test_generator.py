import filecmp
from pathlib import Path

import pandas as pd
import pytest

from novatech.config import Config
from novatech.dirty import dirty
from novatech.generate import generate, write
from novatech.schema import FOREIGN_KEYS, PRIMARY_KEYS

CFG = Config(leads=1500, seed=7)


@pytest.fixture(scope="module")
def data():
    return generate(CFG)


@pytest.mark.parametrize("table,keys", PRIMARY_KEYS.items())
def test_primary_keys_are_unique(data, table, keys):
    assert len(data[table]) > 0
    assert not data[table].duplicated(subset=keys).any()


@pytest.mark.parametrize("child,column,parent,key", FOREIGN_KEYS)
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
    write(cfg, tmp_path / "a", ("csv", "parquet", "sqlite"))
    write(cfg, tmp_path / "b", ("csv", "parquet", "sqlite"))
    files = sorted(p.relative_to(tmp_path / "a") for p in (tmp_path / "a").rglob("*")
                   if p.is_file())
    assert len(files) == 27 * 2 + 2  # cada tabela em CSV e Parquet, o banco e o relatório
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


@pytest.fixture(scope="module")
def both_formats(tmp_path_factory):
    out = tmp_path_factory.mktemp("formatos")
    write(Config(leads=400, seed=3), out, ("csv", "parquet"))
    return out


@pytest.mark.parametrize("name", ["clean/leads", "clean/tickets", "clean/subscriptions",
                                  "raw/contacts", "quality_issues"])
def test_parquet_has_the_same_content_as_csv(both_formats, name):
    from_csv = pd.read_csv(both_formats / f"{name}.csv", dtype=str, keep_default_na=False)
    from_parquet = pd.read_parquet(both_formats / f"{name}.parquet")
    assert list(from_parquet.columns) == list(from_csv.columns)
    as_text = from_parquet.astype(object).where(from_parquet.notna(), "").astype(str)
    pd.testing.assert_frame_equal(as_text, from_csv, check_dtype=False)


def test_parquet_types_for_athena_and_spark(both_formats):
    import pyarrow as pa
    import pyarrow.parquet as pq

    def column_type(name, column):
        return pq.read_schema(both_formats / f"clean/{name}.parquet").field(column).type

    assert column_type("leads", "created_date") == pa.date32()
    assert column_type("tickets", "opened_at") == pa.timestamp("ms")
    assert column_type("tickets", "csat") == pa.int64()
    assert column_type("opportunities", "amount") == pa.float64()


def test_only_the_requested_format_is_written(tmp_path):
    write(Config(leads=200, seed=5), tmp_path, ("parquet",))
    assert not list(tmp_path.rglob("*.csv"))
    assert len(list(tmp_path.rglob("*.parquet"))) == 27
    with pytest.raises(ValueError):
        write(Config(leads=200, seed=5), tmp_path, ("xlsx",))


def test_command_line_end_to_end(tmp_path, capsys):
    from novatech.__main__ import main
    main(["--leads", "200", "--seed", "9", "--out", str(tmp_path), "--format", "parquet"])
    assert len(list(tmp_path.rglob("*.parquet"))) == 27
    assert (tmp_path / "relatorio.html").stat().st_size > 0
    assert "clean/leads" in capsys.readouterr().out


def test_version_matches_package_metadata(capsys):
    import novatech
    from novatech.__main__ import main
    with pytest.raises(SystemExit):
        main(["--version"])
    assert capsys.readouterr().out.strip() == f"novatech {novatech.__version__}"


# ---------- SQLite e KPIs em SQL ----------

SQL_DIR = Path(__file__).parents[1] / "sql"


@pytest.fixture(scope="module")
def db(data, tmp_path_factory):
    import sqlite3

    from novatech.database import write_sqlite
    raw, issues = dirty(CFG, data)
    path = tmp_path_factory.mktemp("banco") / "novatech.db"
    write_sqlite(path, data, raw, issues)
    con = sqlite3.connect(path)
    yield con
    con.close()


def run_sql(con, name):
    return pd.read_sql((SQL_DIR / name).read_text(encoding="utf-8"), con)


def test_database_keeps_every_row_and_key(db, data):
    for table, df in data.items():
        assert db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == len(df)
    db.execute("PRAGMA foreign_keys = ON")
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    with pytest.raises(Exception, match="FOREIGN KEY"):
        db.execute("INSERT INTO contacts (contact_id, account_id) VALUES ('CON-X', 'ACC-NAO-EXISTE')")
    with pytest.raises(Exception, match="UNIQUE"):
        db.execute("INSERT INTO leads (lead_id) VALUES ('LEA-000001')")
    db.rollback()


@pytest.fixture(scope="module")
def kpis(data):
    from novatech import report
    return report.metrics(data, dirty(CFG, data)[1])


def test_sql_conversion_matches_python(db, kpis):
    assert run_sql(db, "01_conversao_de_leads.sql")["taxa_conversao"][0] == pytest.approx(kpis["conversion"], abs=1e-4)


def test_sql_mrr_matches_python(db, kpis):
    df = run_sql(db, "02_mrr_mensal.sql")
    assert df["mrr"].tolist() == pytest.approx(kpis["mrr"].round(2).tolist())
    assert df["clientes_ativos"].iloc[-1] == kpis["active"]
    assert pd.isna(df["crescimento_mensal"].iloc[0])


def test_sql_churn_matches_python(db, kpis):
    assert run_sql(db, "03_churn_mensal.sql")["churn_mensal"][0] == pytest.approx(kpis["monthly_churn"], abs=1e-4)


def test_sql_channels_match_python(db, kpis):
    df = run_sql(db, "04_conversao_por_canal.sql").set_index("canal")
    expected = kpis["by_channel"]
    assert df["taxa_conversao"].reindex(expected.index).tolist() == pytest.approx(expected.tolist(), abs=1e-4)
    assert df["posicao"].min() == 1


def test_sql_funnel_matches_python(db, kpis):
    df = run_sql(db, "05_funil_de_oportunidades.sql")
    assert df["etapa"].tolist() == kpis["funnel"].index.tolist()
    assert df["oportunidades"].tolist() == kpis["funnel"].tolist()
    assert df["da_primeira_etapa"].iloc[0] == 1


def test_sql_churn_signals_match_python(db, kpis):
    df = run_sql(db, "06_sinais_de_churn.sql").set_index("grupo")
    (_, t_stay, t_left, _), (_, r_stay, r_left, _), (_, l_stay, l_left, _) = kpis["compare"]
    assert df.loc["ficou", "tickets_por_mes"] == pytest.approx(t_stay, abs=1e-4)
    assert df.loc["cancelou", "tickets_por_mes"] == pytest.approx(t_left, abs=1e-4)
    assert df.loc["ficou", "nota_media"] == pytest.approx(r_stay, abs=1e-4)
    assert df.loc["cancelou", "nota_media"] == pytest.approx(r_left, abs=1e-4)
    assert df.loc["ficou", "faturas_com_atraso"] == pytest.approx(l_stay, abs=1e-4)
    assert df.loc["cancelou", "faturas_com_atraso"] == pytest.approx(l_left, abs=1e-4)
