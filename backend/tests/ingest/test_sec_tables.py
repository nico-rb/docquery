"""El extractor debe quedarse solo con tablas de datos financieros y descartar la
maquetación de los 10-K: portada (texto + algún número suelto) e índice (nombres +
número de página). También limpia las columnas de relleno vacías."""

from ingest.sec_tables import extract_sec_tables, tables_to_json, tables_to_markdown

HTML = """
<html><body>
  <table>
    <tr><td></td><td>2024</td><td></td><td>2023</td></tr>
    <tr><td>Revenue</td><td>$391,035</td><td></td><td>$383,285</td></tr>
    <tr><td>Cost of sales</td><td>$210,352</td><td></td><td>$214,137</td></tr>
    <tr><td>Net income</td><td>$93,736</td><td></td><td>$96,995</td></tr>
  </table>
  <table>
    <tr><td>(State or other jurisdiction)</td><td>(I.R.S. Employer ID)</td></tr>
    <tr><td>One Apple Park Way, Cupertino, California</td><td>95014</td></tr>
  </table>
  <table>
    <tr><td>Item 1. Business</td><td>1</td></tr>
    <tr><td>Item 1A. Risk Factors</td><td>5</td></tr>
    <tr><td>Item 7. MD&amp;A</td><td>27</td></tr>
    <tr><td>Item 8. Financial Statements</td><td>40</td></tr>
  </table>
</body></html>
"""


def test_keeps_only_financial_data_tables():
    # La portada (2 filas, números sin formato) y el índice (páginas) quedan fuera.
    assert len(extract_sec_tables(HTML)) == 1


def test_drops_empty_filler_columns():
    rows = extract_sec_tables(HTML)[0].rows
    assert rows[0] == ["", "2024", "2023"]
    assert rows[1] == ["Revenue", "$391,035", "$383,285"]


def test_markdown_has_separator_and_data():
    md = tables_to_markdown(extract_sec_tables(HTML))
    assert "| --- | --- | --- |" in md
    assert "$391,035" in md


def test_json_shape():
    data = tables_to_json(extract_sec_tables(HTML))
    assert data[0]["index"] == 1
    assert data[0]["rows"][1] == ["Revenue", "$391,035", "$383,285"]
