"""O esquema publicado não muda sem querer.

Se este teste quebrar, alguma coluna sumiu ou mudou de tipo, e pelo menos
um dos 18 projetos que consomem o pacote vai quebrar junto.
"""

import json

import pytest

from novatech.config import Config
from novatech.contrato import ARQUIVO, diferencas, esquema, subiu, versao_exigida
from novatech.generate import generate


@pytest.fixture(scope="module")
def atual():
    return esquema(generate(Config(leads=1500, seed=7)))


def test_esquema_igual_ao_contrato(atual):
    contrato = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    d = diferencas(atual, contrato)
    assert not d["quebra"], "mudança que quebra consumidor: " + "; ".join(d["quebra"])
    assert not d["novo"], "coluna nova fora do contrato: rode python -m novatech.contrato"


def test_contrato_acusa_coluna_renomeada_e_tipo_trocado(atual):
    """A falha provocada: o que o teste acima pegaria."""
    mexido = json.loads(json.dumps(atual))
    mexido["leads"]["empresa"] = mexido["leads"].pop("company")
    mexido["invoices"]["amount"] = "object"
    d = diferencas(mexido, atual)
    assert "leads.company sumiu" in d["quebra"]
    assert "invoices.amount: float64 -> object" in d["quebra"]
    assert d["novo"] == ["leads.empresa"]


def test_coluna_nova_nao_quebra_ninguem(atual):
    mais = json.loads(json.dumps(atual))
    mais["accounts"]["segmento"] = "str"
    d = diferencas(mais, atual)
    assert d == {"quebra": [], "novo": ["accounts.segmento"]}


@pytest.mark.parametrize("anterior,nova,parte", [
    ("v1.1.1", "v2.0.0", "major"), ("v1.1.1", "v1.2.0", "minor"), ("v1.1.1", "v1.1.2", "patch")])
def test_qual_parte_da_versao_subiu(anterior, nova, parte):
    assert subiu(anterior, nova) == parte


def test_renomear_coluna_exige_major(atual):
    mexido = json.loads(json.dumps(atual))
    mexido["leads"]["empresa"] = mexido["leads"].pop("company")
    assert versao_exigida(diferencas(mexido, atual)) == "major"
    assert versao_exigida(diferencas(atual, atual)) == "patch"
