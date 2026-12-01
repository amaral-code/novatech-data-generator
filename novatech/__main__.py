"""Linha de comando: python -m novatech --leads 8000 --seed 42 --format csv parquet sqlite"""

import argparse
import sys
import time
from datetime import date
from pathlib import Path

from . import __version__
from .config import Config
from .generate import FORMATS, write


def main(argv=None) -> None:
    default = Config()
    parser = argparse.ArgumentParser(prog="novatech", description="Gera os dados sintéticos da NovaTech.")
    parser.add_argument("--leads", type=int, default=default.leads, help="quantidade de leads (padrão: %(default)s)")
    parser.add_argument("--seed", type=int, default=default.seed, help="semente aleatória (padrão: %(default)s)")
    parser.add_argument("--start", type=date.fromisoformat, default=default.start, help="AAAA-MM-DD (padrão: %(default)s)")
    parser.add_argument("--end", type=date.fromisoformat, default=default.end, help="AAAA-MM-DD (padrão: %(default)s)")
    parser.add_argument("--out", type=Path, default=Path("data"), help="pasta de saída (padrão: %(default)s)")
    parser.add_argument("--format", nargs="+", choices=FORMATS, default=["csv"], dest="formats",
                        help="um ou mais formatos de saída (padrão: csv)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    try:
        cfg = Config(args.leads, args.seed, args.start, args.end)
    except ValueError as error:
        parser.error(str(error))

    started = time.perf_counter()
    try:
        counts = write(cfg, args.out, args.formats)
    except ValueError as error:
        parser.error(str(error))
    for name, rows in counts.items():
        if not name.startswith("raw/"):
            print(f"{name:40s}{rows:>8d}")
    print(f"Pronto em {time.perf_counter() - started:.1f}s. Arquivos em {args.out.resolve()}", file=sys.stderr)
    print(f"Relatório: {(args.out / 'relatorio.html').resolve()}", file=sys.stderr)


if __name__ == "__main__":
    main()
