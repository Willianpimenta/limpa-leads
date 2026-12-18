"""Leitura e escrita de CSV/XLSX."""

from __future__ import annotations

import csv
from pathlib import Path


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não consegui identificar a codificação de {path}")


def read_rows(path: str | Path) -> list[dict[str, object]]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        return _read_xlsx(path)
    if suffix not in (".csv", ".txt"):
        raise ValueError("Formato não suportado. Use .csv ou .xlsx")

    text = _read_text(path)
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(text.splitlines(), delimiter=delimiter)
    return [row for row in reader if any((v or "").strip() for v in row.values())]


def _read_xlsx(path: Path) -> list[dict[str, object]]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Para ler .xlsx instale: pip install 'limpa-leads[xlsx]'") from exc

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(workbook.active.iter_rows(values_only=True))
    finally:
        workbook.close()
    if not rows:
        return []
    headers = [str(h).strip() if h is not None else f"coluna_{i}" for i, h in enumerate(rows[0])]
    return [
        dict(zip(headers, values))
        for values in rows[1:]
        if any(v not in (None, "") for v in values)
    ]


def write_rows(path: str | Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(fields)
        for row in rows:
            ws.append([row.get(f, "") for f in fields])
        wb.save(path)
        return
    # utf-8-sig: abre com acentos corretos no Excel
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
