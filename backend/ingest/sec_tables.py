"""Extracción normalizada de las tablas financieras de los 10-K (HTML de SEC).

docling convierte bien el cuerpo del filing a Markdown, pero las tablas SEC se
degradan: usan celdas vacías para maquetar, ponen el símbolo `$` y los paréntesis
en columnas separadas del número, y mezclan tablas de datos con tablas de layout.
Aquí las sacamos del HTML crudo, descartamos el relleno y nos quedamos solo con las
que de verdad contienen datos, para añadirlas al Markdown y guardarlas en JSON.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup
from bs4.element import Tag

_WHITESPACE = re.compile(r"\s+")
_DIGIT = re.compile(r"\d")


@dataclass
class Table:
    rows: list[list[str]]


def _clean(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def _row_cells(tr: Tag) -> list[str]:
    return [_clean(cell.get_text(" ")) for cell in tr.find_all(["td", "th"])]


def _drop_empty_columns(rows: list[list[str]]) -> list[list[str]]:
    if not rows:
        return rows
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]
    keep = [col for col in range(width) if any(row[col] for row in padded)]
    return [[row[col] for col in keep] for row in padded]


def _looks_financial(cell: str) -> bool:
    # Una celda de cifra financiera: número con poca letra y con alguna marca de
    # magnitud monetaria/porcentual ('$', '%', separador de miles, decimal o
    # paréntesis de negativo). Así "$391,035", "(1,234)" o "25.5%" cuentan, pero
    # un número suelto de página ("47") o un año ("2024") no.
    if not _DIGIT.search(cell):
        return False
    if sum(ch.isalpha() for ch in cell) > 3:
        return False
    return any(mark in cell for mark in ("$", "%", ",", ".", "("))


def _is_data_table(rows: list[list[str]]) -> bool:
    # Filtro para quedarnos con tablas de datos financieros y descartar las de
    # maquetación (portada, índice con nº de página, checkbox del formulario):
    # exige varias filas, dos columnas y una masa real de celdas que son cifras
    # financieras (no simples enteros de página/año).
    if len(rows) < 3 or max((len(r) for r in rows), default=0) < 2:
        return False
    non_empty = [cell for row in rows for cell in row if cell]
    if not non_empty:
        return False
    financial = sum(_looks_financial(cell) for cell in non_empty)
    return financial >= 4 and financial / len(non_empty) >= 0.25


def extract_sec_tables(html: str) -> list[Table]:
    soup = BeautifulSoup(html, "html.parser")
    tables: list[Table] = []
    for element in soup.find_all("table"):
        rows = [_row_cells(tr) for tr in element.find_all("tr")]
        rows = [row for row in rows if any(cell for cell in row)]
        rows = _drop_empty_columns(rows)
        if _is_data_table(rows):
            tables.append(Table(rows=rows))
    return tables


def _table_to_markdown(table: Table, index: int) -> str:
    rows = table.rows
    width = max(len(row) for row in rows)
    padded = [row + [""] * (width - len(row)) for row in rows]

    def fmt(cells: list[str]) -> str:
        return "| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |"

    header, *body = padded
    lines = [
        f"## Table {index}",
        "",
        fmt(header),
        "| " + " | ".join(["---"] * width) + " |",
        *[fmt(row) for row in body],
    ]
    return "\n".join(lines)


def tables_to_markdown(tables: list[Table]) -> str:
    return "\n\n".join(
        _table_to_markdown(table, index) for index, table in enumerate(tables, start=1)
    )


def tables_to_json(tables: list[Table]) -> list[dict]:
    return [{"index": index, "rows": table.rows} for index, table in enumerate(tables, start=1)]
