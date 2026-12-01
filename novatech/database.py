"""Banco SQLite com chaves primárias e estrangeiras, pronto para consultar em SQL.

SQLite vem com o Python: nenhuma dependência nova, e o arquivo abre no
DBeaver, no DB Browser for SQLite ou em qualquer cliente de SQL.
"""

import sqlite3
from pathlib import Path

import pandas as pd

from .schema import FOREIGN_KEYS, PRIMARY_KEYS


def sql_type(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series) or pd.api.types.is_integer_dtype(series):
        return "INTEGER"
    if pd.api.types.is_float_dtype(series):
        return "REAL"
    return "TEXT"  # texto e datas: SQLite guarda data como texto ISO


def q(name: str) -> str:
    """Aspas em todo nome: quality_issues tem uma coluna chamada table."""
    return f'"{name}"'


def ddl(name: str, df: pd.DataFrame, with_keys: bool) -> str:
    lines = [f"    {q(col)} {sql_type(df[col])}" for col in df.columns]
    if with_keys:
        if name in PRIMARY_KEYS:
            lines.append(f"    PRIMARY KEY ({', '.join(map(q, PRIMARY_KEYS[name]))})")
        lines += [f"    FOREIGN KEY ({q(column)}) REFERENCES {q(parent)} ({q(key)})"
                  for child, column, parent, key in FOREIGN_KEYS if child == name]
    return f"CREATE TABLE {q(name)} (\n" + ",\n".join(lines) + "\n)"


def rows(df: pd.DataFrame) -> list[tuple]:
    """Converte para tipos do Python; datas em texto ISO, como no CSV."""
    df = df.copy()
    for col in df.select_dtypes("datetime").columns:
        values = df[col].dropna()
        only_date = (values == values.dt.normalize()).all()
        df[col] = df[col].dt.strftime("%Y-%m-%d" if only_date else "%Y-%m-%d %H:%M:%S")
    df = df.astype(object).where(df.notna(), None)
    return [tuple(r) for r in df.itertuples(index=False, name=None)]


def write_sqlite(path: Path, clean: dict[str, pd.DataFrame], raw: dict[str, pd.DataFrame],
                 issues: pd.DataFrame) -> None:
    """clean entra com chaves; raw_* e quality_issues entram sem, porque têm duplicatas."""
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    try:
        # com a checagem ligada, uma linha órfã derruba a carga inteira
        con.execute("PRAGMA foreign_keys = ON")
        tables = [(n, df, True) for n, df in clean.items()]  # já em ordem de dependência
        tables += [(f"raw_{n}", df, False) for n, df in raw.items()]
        tables.append(("quality_issues", issues, False))
        for name, df, with_keys in tables:
            con.execute(ddl(name, df, with_keys))
            marks = ", ".join("?" * len(df.columns))
            con.executemany(f"INSERT INTO {q(name)} VALUES ({marks})", rows(df))
        con.commit()
    finally:
        con.close()
