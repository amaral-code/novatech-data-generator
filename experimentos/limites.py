"""Até onde o gerador vai, e o que ele faz com entrada estranha.

1. Escala: de 2 mil a 64 mil leads, cada tamanho num processo novo. Mede
   tempo, pico de memória do processo (lido do sistema operacional, sem
   rastrear alocações, que deixaria tudo mais lento) e tamanho em disco.
2. Entradas nas bordas: poucos leads, período curto, período que começa
   antes da empresa ter clientes. Cada caso gera CSV e SQLite (o SQLite
   recusa linha órfã) e roda as checagens de integridade abaixo.

    python experimentos/limites.py        # grava resultados/escala.csv e resultados/bordas.csv
"""

import json
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from novatech.config import Config  # noqa: E402
from novatech.generate import write  # noqa: E402
from novatech.schema import PRIMARY_KEYS  # noqa: E402

SAIDA = RAIZ / "resultados"
TAMANHOS = [2_000, 8_000, 16_000, 32_000, 64_000]

BORDAS = {
    "1 lead": Config(leads=1),
    "10 leads": Config(leads=10),
    "100 leads": Config(leads=100),
    "período de 31 dias": Config(start=date(2026, 11, 1), end=date(2026, 11, 30)),
    "período de 2 dias": Config(start=date(2026, 11, 29), end=date(2026, 11, 30)),
    "100 leads em 31 dias": Config(leads=100, start=date(2026, 11, 1), end=date(2026, 11, 30)),
}


def pico_memoria() -> int:
    """Pico de memória do processo, em bytes."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Contadores(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        c = Contadores()
        c.cb = ctypes.sizeof(c)
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Contadores), wintypes.DWORD]
        if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            raise OSError("GetProcessMemoryInfo falhou")
        return c.PeakWorkingSetSize
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def medir_tamanho(leads: int) -> dict:
    """Roda num processo próprio, para o pico de memória não vazar entre tamanhos."""
    with tempfile.TemporaryDirectory() as pasta:
        inicio = time.perf_counter()
        linhas = write(Config(leads=leads), Path(pasta), ("csv", "parquet"))
        segundos = time.perf_counter() - inicio
        pico = pico_memoria()
        csv = sum(p.stat().st_size for p in Path(pasta).rglob("*.csv"))
        parquet = sum(p.stat().st_size for p in Path(pasta).rglob("*.parquet"))
    return {
        "leads": leads,
        "segundos": round(segundos, 1),
        "pico_memoria_mb": round(pico / 2**20),
        "csv_mb": round(csv / 2**20, 1),
        "parquet_mb": round(parquet / 2**20, 1),
        "linhas_limpas": sum(n for k, n in linhas.items() if k.startswith("clean/")),
    }


def integridade(pasta: Path) -> list[str]:
    """As mesmas regras dos testes, aplicadas a dados gerados com entrada de borda."""
    t = {p.stem: pd.read_csv(p) for p in (pasta / "clean").glob("*.csv")}
    erros = []
    for nome, chaves in PRIMARY_KEYS.items():
        if len(t[nome]) and t[nome].duplicated(subset=chaves).any():
            erros.append(f"{nome}: chave primária repetida")
    # mesma regra de tests/test_generator.py::test_nothing_happens_after_churn
    fim = (t["subscriptions"].dropna(subset=["end_date"])
           .groupby("account_id")["end_date"].first().map(pd.Timestamp))
    for tabela, coluna in [("invoices", "invoice_date"), ("tickets", "opened_at"),
                           ("reviews", "review_date"), ("opportunities", "created_date")]:
        df = t[tabela]
        if not len(df) or not len(fim):
            continue
        tarde = pd.to_datetime(df[coluna]) >= df["account_id"].map(fim)
        if tarde.any():
            erros.append(f"{tabela}: {int(tarde.sum())} linhas depois do cancelamento")
    leads = t["leads"]
    if len(leads):
        convertidos = leads["status"].eq("convertido").sum()
        if convertidos != len(t["accounts"]):
            erros.append(f"{convertidos} leads convertidos para {len(t['accounts'])} contas")
    return erros


def testar_borda(nome: str, cfg: Config) -> dict:
    with tempfile.TemporaryDirectory() as pasta:
        try:
            linhas = write(cfg, Path(pasta), ("csv", "sqlite"))
        except Exception as erro:  # o experimento quer ver qualquer falha
            return {"caso": nome, "resultado": "erro",
                    "detalhe": f"{type(erro).__name__}: {str(erro)[:120]}"}
        erros = integridade(Path(pasta))
        vazias = [k.split("/")[1] for k, n in linhas.items() if k.startswith("clean/") and n == 0]
        return {
            "caso": nome,
            "resultado": "ok" if not erros else "dados inválidos",
            "detalhe": "; ".join(erros) or (f"tabelas vazias: {', '.join(vazias)}" if vazias else ""),
            "leads": linhas["clean/leads"],
            "contas": linhas["clean/accounts"],
            "faturas": linhas["clean/invoices"],
        }


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--tamanho":
        print(json.dumps(medir_tamanho(int(sys.argv[2]))))
        return
    SAIDA.mkdir(exist_ok=True)

    escala = []
    for n in TAMANHOS:
        r = subprocess.run([sys.executable, __file__, "--tamanho", str(n)],
                           capture_output=True, text=True, check=True)
        escala.append(json.loads(r.stdout))
        print(escala[-1], flush=True)
    escala = pd.DataFrame(escala)
    base = escala.set_index("leads").loc[8_000, "segundos"]
    escala["segundos_por_mil_leads"] = (escala["segundos"] / escala["leads"] * 1000).round(2)
    escala["vezes_o_tempo_de_8mil"] = (escala["segundos"] / base).round(1)
    escala.to_csv(SAIDA / "escala.csv", index=False, lineterminator="\n")
    print(escala.to_string(index=False))

    bordas = pd.DataFrame([testar_borda(n, c) for n, c in BORDAS.items()])
    bordas.to_csv(SAIDA / "bordas.csv", index=False, lineterminator="\n")
    print(bordas.to_string(index=False))


if __name__ == "__main__":
    main()
