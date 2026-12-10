"""Entradas nas bordas: poucos leads e períodos curtos.

Antes da revisão de 10/12/2026, 5 de 6 casos de experimentos/limites.py paravam com KeyError ou
TypeError no meio da geração (ver docs/decisoes.md, desvios). Agora geram
tabelas válidas, vazias quando não há o que gerar, e um relatório que diz
por que não foi montado.
"""

from datetime import date

import pandas as pd
import pytest

from novatech.config import Config
from novatech.generate import write
from novatech.schema import PRIMARY_KEYS

CASOS = {
    "1 lead": Config(leads=1),
    "10 leads": Config(leads=10),
    "100 leads em 31 dias": Config(leads=100, start=date(2026, 11, 1), end=date(2026, 11, 30)),
    "300 leads em 2 dias": Config(leads=300, start=date(2026, 11, 29), end=date(2026, 11, 30)),
}


@pytest.mark.parametrize("cfg", CASOS.values(), ids=CASOS.keys())
def test_gera_sem_quebrar_e_com_chaves_validas(tmp_path, cfg):
    # o SQLite recusa linha órfã, então gravar nele já confere as chaves estrangeiras
    linhas = write(cfg, tmp_path, ("csv", "sqlite"))
    assert linhas["clean/leads"] == cfg.leads
    assert (tmp_path / "novatech.db").stat().st_size > 0
    for tabela, chaves in PRIMARY_KEYS.items():
        df = pd.read_csv(tmp_path / "clean" / f"{tabela}.csv")
        assert not df.duplicated(subset=chaves).any(), tabela


def test_relatorio_explica_por_que_nao_foi_gerado(tmp_path):
    write(Config(leads=1), tmp_path)
    html = (tmp_path / "relatorio.html").read_text(encoding="utf-8")
    assert "Relatório não gerado: nenhum lead virou cliente" in html
