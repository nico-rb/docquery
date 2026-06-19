from __future__ import annotations

import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from docling.document_converter import DocumentConverter

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ingest.sec_tables import extract_sec_tables, tables_to_markdown


INPUT_DIR = Path(__file__).resolve().parent / "downloads"
OUTPUT_DIR = Path(__file__).resolve().parent / "markdown"
CLEAR_OUTPUT_DIR = False
SKIP_EXISTING = True


def convert_downloads_to_markdown() -> dict:
    manifest_path = INPUT_DIR / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Missing {manifest_path}. Run `uv run data/download.py` first."
        )

    source_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    filings = source_manifest.get("filings", [])
    if not filings:
        raise ValueError(f"No filings listed in {manifest_path}")

    if CLEAR_OUTPUT_DIR and OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    converter = DocumentConverter()
    manifest = {
        "source": source_manifest.get("source", "SEC EDGAR"),
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "form": source_manifest.get("form", "10-K"),
        "downloaded_count": 0,
        "filings": [],
    }

    for filing in filings:
        html_relative = filing["local_path"]
        html_path = INPUT_DIR / html_relative
        if not html_path.is_file():
            raise FileNotFoundError(f"Missing HTML file: {html_path}")

        md_relative = str(Path(html_relative).with_suffix(".md"))
        md_path = OUTPUT_DIR / md_relative
        md_path.parent.mkdir(parents=True, exist_ok=True)
        html = html_path.read_text(encoding="utf-8")
        tables = extract_sec_tables(html)

        if SKIP_EXISTING and md_path.exists():
            print(f"Skipping existing {md_relative}")
            if tables and "# Normalized Tables" not in md_path.read_text(encoding="utf-8"):
                with md_path.open("a", encoding="utf-8") as output:
                    output.write(f"\n\n# Normalized Tables\n\n{tables_to_markdown(tables)}")
        else:
            print(f"Converting {html_relative}...")
            result = converter.convert(html_path)
            markdown = result.document.export_to_markdown()
            if tables:
                markdown = f"{markdown}\n\n# Normalized Tables\n\n{tables_to_markdown(tables)}"
            md_path.write_text(markdown, encoding="utf-8")

        # Mismo shape que data/downloads/manifest.json: se conservan todas las
        # claves del filing original y solo se reapunta local_path al .md.
        manifest["filings"].append({**filing, "local_path": md_relative})
        manifest["downloaded_count"] += 1

    output_manifest_path = OUTPUT_DIR / "manifest.json"
    output_manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


if __name__ == "__main__":
    result = convert_downloads_to_markdown()
    print(
        f"Converted {result['downloaded_count']} filing(s) from {INPUT_DIR} to {OUTPUT_DIR}"
    )
    print(f"Manifest: {OUTPUT_DIR / 'manifest.json'}")