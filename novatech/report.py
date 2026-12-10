"""Relatório HTML dos dados gerados.

Um arquivo só, sem biblioteca de gráfico nem internet: abre direto no
navegador. Todo número da tela é calculado das tabelas, então o relatório
também prova que os números do README saem dos dados.
"""

from html import escape

import numpy as np
import pandas as pd

from .config import Config
from .opportunities import OPEN_STAGES, WON

# Largura do viewBox perto da largura real na tela, para o texto do SVG sair
# em tamanho de leitura: o SVG escala tudo junto, inclusive a fonte.
WIDE, HALF = 1100, 520
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
CHANNEL_NAMES = {"google_ads": "Google Ads", "linkedin_ads": "LinkedIn Ads", "email": "E-mail",
                 "webinar": "Webinar", "evento": "Evento", "indicacao": "Indicação",
                 "organico": "Orgânico"}
ISSUE_NAMES = {"phone_format": "Telefone fora do padrão", "casing": "Maiúsculas trocadas",
               "whitespace": "Espaços sobrando", "duplicate": "Registro duplicado",
               "missing": "Campo vazio", "invalid_email": "E-mail inválido"}


def num(v, dec=0) -> str:
    return f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(v, dec=1) -> str:
    return f"{num(v * 100, dec)}%"


def brl(v) -> str:
    return f"R$ {num(v)}"


def short(v) -> str:
    """Rótulo de eixo: 900 mil, 1,2 mi."""
    if abs(v) >= 1e6:
        return f"{num(v / 1e6, 1)} mi"
    if abs(v) >= 1e3:
        return f"{num(v / 1e3)} mil"
    return num(v, 0 if float(v).is_integer() else 1)


def month_name(p: pd.Period) -> str:
    return f"{MONTHS[p.month - 1]} {p.year}"


def metrics(t: dict[str, pd.DataFrame], issues: pd.DataFrame) -> dict:
    leads, inv = t["leads"], t["invoices"]
    month = inv["invoice_date"].dt.to_period("M")
    mrr = inv.groupby(month)["amount"].sum()
    churned = set(t["subscriptions"].query("status == 'cancelada'")["account_id"])
    converted = leads["status"].eq("convertido")

    # sinais por cliente, para comparar quem cancelou com quem ficou
    months = inv.groupby("account_id").size()
    tickets = t["tickets"].groupby("account_id").size().reindex(months.index, fill_value=0) / months
    late = inv.assign(late=inv["status"].ne("paga")).groupby("account_id")["late"].mean()
    reviews = t["reviews"]

    def split(series, accounts):
        left = accounts.isin(churned)
        return float(series[~left].mean()), float(series[left].mean())

    stages = OPEN_STAGES + [WON]
    funnel = (t["opportunity_stage_history"].groupby("stage")["opportunity_id"].nunique()
              .reindex(stages, fill_value=0))

    return {
        "leads": len(leads),
        "conversion": float(converted.mean()),
        "customers": int(months.size),
        "active": int((month == month.max()).sum()),
        "mrr_last": float(mrr.iloc[-1]),
        "mrr_last_month": mrr.index[-1],
        # cliente cancelado dividido por cliente-mês faturado
        "monthly_churn": len(churned) / len(inv),
        "mrr": mrr,
        "leads_month": leads.groupby(leads["created_date"].dt.to_period("M")).size(),
        "by_channel": converted.groupby(leads["channel"]).mean().sort_values(ascending=False),
        "demo": converted.groupby(leads["requested_demo"]).mean(),
        "funnel": funnel,
        "compare": [
            ("Tickets por mês", *split(tickets, tickets.index.to_series()), lambda v: num(v, 2)),
            ("Nota média das avaliações", *split(reviews["rating"], reviews["account_id"]),
             lambda v: num(v, 2)),
            ("Faturas pagas com atraso", *split(late, late.index.to_series()), pct),
        ],
        "issues": issues["issue"].value_counts(),
        "issues_by_table": issues["table"].value_counts(),
    }


# ---------- gráficos em SVG ----------

def ticks(vmax: float, n: int = 4) -> list[float]:
    raw = vmax / n
    mag = 10 ** np.floor(np.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    return [step * i for i in range(int(np.ceil(vmax / step - 1e-9)) + 1)]


def vbar(x, top, w, base, r=4.0) -> str:
    """Barra vertical com só a ponta de cima arredondada."""
    r = min(r, w / 2, base - top)
    return (f"M{x:.1f},{base:.1f}V{top + r:.1f}Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f}"
            f"H{x + w - r:.1f}Q{x + w:.1f},{top:.1f} {x + w:.1f},{top + r:.1f}V{base:.1f}Z")


def hbar(x0, y, length, h, r=4.0) -> str:
    r = min(r, h / 2, length)
    x1 = x0 + length
    return (f"M{x0:.1f},{y:.1f}H{x1 - r:.1f}Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f}"
            f"V{y + h - r:.1f}Q{x1:.1f},{y + h:.1f} {x1 - r:.1f},{y + h:.1f}H{x0:.1f}Z")


def svg(width, height, parts, label) -> str:
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f'{"".join(parts)}</svg>')


def mark(tip: str, inner: str) -> str:
    return f'<g class="mark" data-tip="{escape(tip)}">{inner}</g>'


class Frame:
    """Área de plotagem com eixo y, grade e rótulos de mês no eixo x."""

    L, R, T, B = 56, 10, 12, 26

    def __init__(self, values, width=WIDE, height=280):
        self.w, self.h = width, height
        self.pw = width - self.L - self.R
        self.ph = height - self.T - self.B
        self.tk = ticks(max(values))
        self.base = self.T + self.ph
        self.step = self.pw / len(values)

    def y(self, v):
        return self.base - v / self.tk[-1] * self.ph

    def axes(self, periods) -> list[str]:
        out = []
        for v in self.tk:
            cls = "base" if v == 0 else "gl"
            out.append(f'<line class="{cls}" x1="{self.L}" x2="{self.w - self.R}" '
                       f'y1="{self.y(v):.1f}" y2="{self.y(v):.1f}"/>'
                       f'<text class="tick" x="{self.L - 8}" y="{self.y(v) + 4:.1f}" '
                       f'text-anchor="end">{short(v)}</text>')
        for i, p in enumerate(periods):
            if p.month == 1:  # um rótulo por ano, em janeiro
                x = self.L + (i + 0.5) * self.step
                out.append(f'<text class="tick" x="{x:.1f}" y="{self.h - 6}" '
                           f'text-anchor="middle">{p.year}</text>')
        return out


def column_chart(series: pd.Series, label: str, fmt) -> str:
    f = Frame(series.to_numpy())
    parts = f.axes(series.index)
    for i, (p, v) in enumerate(series.items()):
        x = f.L + i * f.step
        # alvo do mouse é a coluna inteira, maior que a barra
        parts.append(mark(f"{month_name(p)}\n{fmt(v)}",
                          f'<rect class="hit" x="{x:.1f}" y="{f.T}" width="{f.step:.1f}" height="{f.ph}"/>'
                          f'<path class="bar s1" d="{vbar(x + 1, f.y(v), f.step - 2, f.base)}"/>'))
    return svg(f.w, f.h, parts, label)


def line_chart(series: pd.Series, label: str, fmt) -> str:
    f = Frame(series.to_numpy())
    parts = f.axes(series.index)
    pts = [(f.L + (i + 0.5) * f.step, f.y(v)) for i, v in enumerate(series)]
    parts.append(f'<path class="ln" d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
    x_end, y_end = pts[-1]
    parts.append(f'<circle class="dot-end" cx="{x_end:.1f}" cy="{y_end:.1f}" r="4"/>'
                 f'<text class="val" x="{x_end - 8:.1f}" y="{y_end - 10:.1f}" '
                 f'text-anchor="end">{fmt(series.iloc[-1])}</text>')
    parts.append(f'<line class="cross" x1="0" x2="0" y1="{f.T}" y2="{f.base}"/>'
                 f'<circle class="dot" r="5" cx="0" cy="0"/>')
    for (p, v), (x, y) in zip(series.items(), pts):
        parts.append(f'<rect class="hit" data-tip="{escape(month_name(p))}&#10;{escape(fmt(v))}" '
                     f'data-cx="{x:.1f}" data-cy="{y:.1f}" x="{x - f.step / 2:.1f}" y="{f.T}" '
                     f'width="{f.step:.1f}" height="{f.ph}"/>')
    return svg(f.w, f.h, parts, label)


def bar_rows(rows, label, width=HALF, label_w=120, row=30, classes=None) -> str:
    """Barras horizontais com o valor escrito na ponta. rows: (nome, valor, texto, dica)."""
    vmax = max(v for _, v, _, _ in rows)
    room = width - label_w - 70
    h = len(rows) * row + 4
    parts = []
    for i, (name, v, text, tip) in enumerate(rows):
        y, bh = 2 + i * row, row - 10
        cls = classes[i] if classes else "s1"
        length = max(v / vmax * room, 2)
        parts.append(mark(tip,
                          f'<rect class="hit" x="0" y="{y}" width="{width}" height="{row}"/>'
                          f'<text x="{label_w - 10}" y="{y + bh / 2 + 4:.1f}" text-anchor="end">{escape(name)}</text>'
                          f'<path class="bar {cls}" d="{hbar(label_w, y, length, bh)}"/>'
                          f'<text class="val" x="{label_w + length + 8:.1f}" y="{y + bh / 2 + 4:.1f}">{escape(text)}</text>'))
    parts.insert(0, f'<line class="base" x1="{label_w}" x2="{label_w}" y1="0" y2="{h}"/>')
    return svg(width, h, parts, label)


def table(headers, rows) -> str:
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<details><summary>Ver como tabela</summary>'
            f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></details>')


def card(title, note, body, wide=False) -> str:
    return (f'<section class="card{" wide" if wide else ""}"><h2>{escape(title)}</h2>'
            f'<p class="note">{escape(note)}</p>{body}</section>')


# ---------- página ----------

def insufficient(t: dict[str, pd.DataFrame]) -> str | None:
    """O relatório conta uma história de pelo menos um ano de faturamento, com
    clientes que ficaram e que cancelaram. Sem isso, diz por que está vazio."""
    inv = t["invoices"]
    if inv.empty:
        return "nenhum lead virou cliente, então não há faturas"
    years = inv["invoice_date"].dt.year
    if years.nunique() < 2:
        return "o faturamento não chega a passar de um ano para o outro"
    churned = t["subscriptions"]["status"].eq("cancelada")
    if churned.all() or not churned.any():
        return "não há clientes nos dois grupos, os que ficaram e os que cancelaram"
    if t["leads"]["requested_demo"].nunique() < 2:
        return "não há leads com e sem pedido de demonstração"
    return None


def build(cfg: Config, t: dict[str, pd.DataFrame], issues: pd.DataFrame) -> str:
    reason = insufficient(t)
    if reason:
        return (
            '<!DOCTYPE html>\n<html lang="pt-BR"><meta charset="utf-8">'
            "<title>NovaTech · relatório dos dados gerados</title>"
            f"<p>Relatório não gerado: {escape(reason)}. As tabelas foram gravadas; "
            f"aumente --leads ({num(len(t['leads']))} agora) ou o período.</p></html>\n")
    m = metrics(t, issues)

    kpis = [
        (num(m["leads"]), "leads gerados"),
        (pct(m["conversion"]), "dos leads viraram cliente"),
        (num(m["active"]), f"clientes ativos de {num(m['customers'])}"),
        (brl(m["mrr_last"]), f"MRR em {month_name(m['mrr_last_month'])}"),
        (pct(m["monthly_churn"]), "churn mensal de clientes"),
    ]
    kpi_html = "".join(f'<div class="kpi"><b>{escape(v)}</b><span>{escape(k)}</span></div>'
                       for v, k in kpis)

    mrr, lm = m["mrr"], m["leads_month"]
    first_year = mrr[mrr.index.year == mrr.index[0].year + 1]
    mrr_card = card(
        "Receita recorrente mensal (MRR)",
        f"Soma das faturas de cada mês. Passa de {brl(first_year.iloc[0])} em "
        f"{month_name(first_year.index[0])} para {brl(m['mrr_last'])}.",
        line_chart(mrr, "MRR por mês", brl)
        + table(["Mês", "MRR"], [(month_name(p), brl(v)) for p, v in mrr.items()]), wide=True)

    leads_card = card(
        "Leads por mês",
        "Sazonalidade programada: março, agosto e setembro fortes, dezembro e janeiro fracos, "
        "e crescimento de 25% ao ano.",
        column_chart(lm, "Leads por mês", num)
        + table(["Mês", "Leads"], [(month_name(p), num(v)) for p, v in lm.items()]), wide=True)

    ch = m["by_channel"]
    channel_card = card(
        "Conversão de lead por canal",
        f"Pedir demonstração leva a conversão de {pct(m['demo'][0])} para {pct(m['demo'][1])}.",
        bar_rows([(CHANNEL_NAMES[c], v, pct(v), f"{CHANNEL_NAMES[c]}\n{pct(v)} de conversão")
                  for c, v in ch.items()], "Conversão por canal")
        + table(["Canal", "Conversão"], [(CHANNEL_NAMES[c], pct(v)) for c, v in ch.items()]))

    fn = m["funnel"]
    funnel_card = card(
        "Funil de oportunidades",
        "Quantas oportunidades chegaram a cada etapa, com a fração da primeira.",
        bar_rows([(s, v, num(v), f"{s}\n{num(v)} oportunidades, {pct(v / fn.iloc[0])} da primeira etapa")
                  for s, v in fn.items()], "Funil de oportunidades")
        + table(["Etapa", "Oportunidades", "Da primeira etapa"],
                [(s, num(v), pct(v / fn.iloc[0])) for s, v in fn.items()]))

    minis = []
    for title, stayed, left, fmt in m["compare"]:
        minis.append(f'<div><h3>{escape(title)}</h3>' + bar_rows(
            [("Ficou", stayed, fmt(stayed), f"Quem ficou\n{title}: {fmt(stayed)}"),
             ("Cancelou", left, fmt(left), f"Quem cancelou\n{title}: {fmt(left)}")],
            title, width=340, label_w=76, classes=["s1", "s2"]) + "</div>")
    legend = ('<div class="legend"><span><i class="sw s1"></i>Ficou</span>'
              '<span><i class="sw s2"></i>Cancelou</span></div>')
    churn_card = card(
        "Quem cancelou x quem ficou",
        "A saúde do cliente é escondida. O que aparece são os sinais dela, que o modelo de churn "
        "(projeto 15) vai usar.",
        legend + f'<div class="minis">{"".join(minis)}</div>'
        + table(["Sinal", "Ficou", "Cancelou"],
                [(tt, f(s), f(lv)) for tt, s, lv, f in m["compare"]]), wide=True)

    iss = m["issues"]
    issues_card = card(
        "Sujeira injetada para o projeto 03",
        f"{num(iss.sum())} problemas em contas, contatos e leads, todos registrados no gabarito "
        "quality_issues.csv.",
        bar_rows([(ISSUE_NAMES[k], v, num(v), f"{ISSUE_NAMES[k]}\n{num(v)} registros")
                  for k, v in iss.items()], "Problemas de qualidade por tipo", label_w=170)
        + table(["Problema", "Registros"], [(ISSUE_NAMES[k], num(v)) for k, v in iss.items()]))

    tb = m["issues_by_table"]
    table_names = {"leads": "Leads", "contacts": "Contatos", "accounts": "Contas"}
    tables_card = card(
        "Problemas por tabela",
        "Leads têm mais linhas e mais campos que podem sujar (e-mail e telefone), "
        "por isso concentram os problemas.",
        bar_rows([(table_names[k], v, num(v), f"{table_names[k]}\n{num(v)} problemas")
                  for k, v in tb.items()], "Problemas por tabela")
        + table(["Tabela", "Problemas"], [(table_names[k], num(v)) for k, v in tb.items()]))

    period = f"{cfg.start:%d/%m/%Y} a {cfg.end:%d/%m/%Y}"
    return PAGE.format(
        meta=escape(f"seed {cfg.seed} · {num(cfg.leads)} leads · {period}"),
        kpis=kpi_html,
        cards="".join([mrr_card, leads_card, channel_card, funnel_card, churn_card,
                       issues_card, tables_card]),
    )


PAGE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NovaTech · relatório dos dados gerados</title>
<style>
:root {{
  color-scheme: light;
  --bg: #f4f3f0; --surface-1: #fcfcfb; --border: #e2e1dc;
  --text-primary: #0b0b0b; --text-secondary: #52514e; --text-muted: #6f6e69;
  --grid: #e8e7e2; --axis: #b9b8b2; --s1: #2a78d6; --s2: #eb6834;
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    color-scheme: dark;
    --bg: #111110; --surface-1: #1a1a19; --border: #2e2e2b;
    --text-primary: #f0efec; --text-secondary: #c3c2b7; --text-muted: #9a998f;
    --grid: #2b2b29; --axis: #55544f; --s1: #3987e5; --s2: #d95926;
  }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--text-primary);
  font: 15px/1.5 system-ui, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 1180px; margin: 0 auto; padding: 32px 20px 64px; }}
header h1 {{ font-size: 26px; margin: 0; letter-spacing: -0.01em; }}
header p {{ margin: 4px 0 20px; color: var(--text-secondary); }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; }}
.kpi, .card {{ background: var(--surface-1); border: 1px solid var(--border); border-radius: 12px; }}
.kpi {{ padding: 14px 16px; }}
.kpi b {{ display: block; font-size: 24px; white-space: nowrap; font-weight: 650; font-variant-numeric: tabular-nums; }}
.kpi span {{ color: var(--text-secondary); font-size: 13px; }}
.cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(460px, 100%), 1fr));
  gap: 16px; margin-top: 16px; }}
.card {{ padding: 18px 20px; min-width: 0; }}
.card.wide {{ grid-column: 1 / -1; }}
h2 {{ font-size: 16px; margin: 0; }}
h3 {{ font-size: 13px; font-weight: 600; margin: 0 0 6px; color: var(--text-secondary); }}
.note {{ color: var(--text-secondary); font-size: 13px; margin: 2px 0 12px; }}
svg {{ width: 100%; height: auto; display: block; overflow: visible; }}
svg text {{ fill: var(--text-secondary); font-size: 12px; }}
svg .tick {{ fill: var(--text-muted); font-variant-numeric: tabular-nums; }}
svg .val {{ fill: var(--text-primary); font-weight: 600; font-variant-numeric: tabular-nums; }}
.gl {{ stroke: var(--grid); }}
.base {{ stroke: var(--axis); }}
.s1 {{ fill: var(--s1); }} .s2 {{ fill: var(--s2); }}
.hit {{ fill: transparent; }}
.mark:hover .bar {{ opacity: 0.75; }}
.ln {{ fill: none; stroke: var(--s1); stroke-width: 2; stroke-linejoin: round; }}
.dot-end {{ fill: var(--s1); stroke: var(--surface-1); stroke-width: 2; }}
.cross {{ stroke: var(--text-muted); stroke-dasharray: 3 3; display: none; }}
.dot {{ fill: var(--s1); stroke: var(--surface-1); stroke-width: 2; display: none; }}
.minis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; }}
.legend {{ display: flex; gap: 16px; font-size: 13px; color: var(--text-secondary); margin-bottom: 12px; }}
.sw {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px;
  vertical-align: -1px; }}
.sw.s1 {{ background: var(--s1); }} .sw.s2 {{ background: var(--s2); }}
details summary {{ cursor: pointer; color: var(--text-secondary); font-size: 13px; margin-top: 10px; }}
table {{ border-collapse: collapse; font-size: 13px; margin-top: 6px; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 3px 12px; text-align: right; border-bottom: 1px solid var(--border); }}
th:first-child, td:first-child {{ text-align: left; }}
#tip {{ position: fixed; pointer-events: none; z-index: 10; background: var(--text-primary);
  color: var(--surface-1); padding: 6px 10px; border-radius: 8px; font-size: 13px; white-space: pre; }}
footer {{ margin-top: 24px; color: var(--text-muted); font-size: 13px; }}
</style>
</head>
<body>
<main>
<header>
<h1>NovaTech · relatório dos dados gerados</h1>
<p>{meta}</p>
</header>
<div class="kpis">{kpis}</div>
<div class="cards">{cards}</div>
<footer>Gerado por <code>python -m novatech</code>. Os padrões foram programados no gerador:
servem para praticar método, não são descobertas sobre o mercado.</footer>
</main>
<div id="tip" hidden></div>
<script>
const tip = document.getElementById("tip");
function hide() {{
  tip.hidden = true;
  document.querySelectorAll(".cross, .dot").forEach(e => e.style.display = "none");
}}
document.addEventListener("pointermove", e => {{
  const m = e.target.closest && e.target.closest("[data-tip]");
  if (!m) return hide();
  tip.textContent = m.dataset.tip;
  tip.hidden = false;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = (e.clientY + 14) + "px";
  if (m.dataset.cx) {{
    const s = m.ownerSVGElement, c = s.querySelector(".cross"), d = s.querySelector(".dot");
    c.setAttribute("x1", m.dataset.cx); c.setAttribute("x2", m.dataset.cx); c.style.display = "";
    d.setAttribute("cx", m.dataset.cx); d.setAttribute("cy", m.dataset.cy); d.style.display = "";
  }}
}});
document.addEventListener("pointerleave", hide);
// rolar a página tira o mouse da marca sem gerar pointermove
addEventListener("scroll", hide, {{ passive: true }});
</script>
</body>
</html>
"""
