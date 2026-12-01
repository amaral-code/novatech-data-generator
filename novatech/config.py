"""Parâmetros da geração e fontes de aleatoriedade."""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from faker import Faker


@dataclass(frozen=True)
class Config:
    leads: int = 8000
    seed: int = 42
    # Datas fixas, e não "hoje": a mesma seed precisa gerar os mesmos dados
    # daqui a um ano.
    start: date = date(2023, 1, 1)
    end: date = date(2026, 11, 30)

    def __post_init__(self):
        if self.leads < 1:
            raise ValueError("leads precisa ser pelo menos 1")
        if self.end <= self.start:
            raise ValueError("end precisa ser depois de start")

    @property
    def start_ts(self) -> pd.Timestamp:
        return pd.Timestamp(self.start)

    @property
    def end_ts(self) -> pd.Timestamp:
        return pd.Timestamp(self.end)

    def rng(self, stream: int) -> np.random.Generator:
        """Um gerador por tabela: mexer em uma não embaralha as anteriores."""
        return np.random.default_rng([self.seed, stream])

    def faker(self, stream: int) -> Faker:
        fake = Faker("pt_BR")
        fake.seed_instance(self.seed * 1000 + stream)
        return fake


def make_ids(prefix: str, n: int) -> list[str]:
    return [f"{prefix}-{i:06d}" for i in range(1, n + 1)]


def sigmoid(x):
    return 1 / (1 + np.exp(-x))
