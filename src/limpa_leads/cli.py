"""Interface de linha de comando: limpa-leads entrada.csv -o saida.csv"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cleaner import OUTPUT_FIELDS, clean_leads
from .io import read_rows, write_rows


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="limpa-leads",
        description="Limpa, padroniza e deduplica planilhas de leads (CSV ou XLSX).",
    )
    p.add_argument("entrada", help="arquivo .csv ou .xlsx de entrada")
    p.add_argument("-o", "--saida", help="arquivo de saída (padrão: <entrada>_limpo.csv)")
    p.add_argument(
        "--rejeitados",
        help="onde salvar as linhas rejeitadas (padrão: <entrada>_rejeitados.csv)",
    )
    p.add_argument(
        "--ddd",
        type=int,
        help="DDD para telefones sem DDD (ex.: 85). Sem isso, eles são rejeitados.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    entrada = Path(args.entrada)
    if not entrada.exists():
        print(f"Arquivo não encontrado: {entrada}", file=sys.stderr)
        return 1

    saida = Path(args.saida) if args.saida else entrada.with_name(f"{entrada.stem}_limpo.csv")
    rejeitados = (
        Path(args.rejeitados) if args.rejeitados else entrada.with_name(f"{entrada.stem}_rejeitados.csv")
    )

    try:
        result = clean_leads(read_rows(entrada), default_ddd=args.ddd)
    except (ValueError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    for warning in result.warnings:
        print(f"Aviso: {warning}", file=sys.stderr)

    write_rows(saida, result.leads, OUTPUT_FIELDS)
    if result.rejected:
        write_rows(rejeitados, result.rejected, ["linha", "motivo", *OUTPUT_FIELDS])

    print(result.summary())
    print(f"\nSalvo em: {saida}")
    if result.rejected:
        print(f"Rejeitados em: {rejeitados}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
