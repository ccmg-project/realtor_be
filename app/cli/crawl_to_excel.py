"""CLI tool to convert raw crawl data into a normalized Excel file.

Usage examples:
    python -m app.cli.crawl_to_excel export reference/crawl-data.json reference/crawl-data.xlsx
    python -m app.cli.crawl_to_excel export reference/crawl-data.json reference/crawl-data.xlsx --sheet-name Listings
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


EXCEL_COLUMNS = [
    "source_ref",
    "source_type",
    "title",
    "description",
    "price",
    "area",
    "listing_type",
    "property_type",
    "status",
    "address_text",
    "location_json",
    "tags",
    "attributes",
    "media",
]


def _load_json(input_file: Path) -> list[dict[str, Any]]:
    if not input_file.exists():
        print(f"Error: Input file {input_file} does not exist.")
        sys.exit(1)

    with input_file.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        print("Error: Expected the JSON root to be a list of listings.")
        sys.exit(1)

    return data


def _safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _build_address(location: dict[str, Any]) -> str | None:
    parts: list[str] = []
    if location.get("number") and location["number"] != "NaN":
        parts.append(str(location["number"]))
    if location.get("street"):
        parts.append(str(location["street"]))
    if location.get("ward"):
        parts.append(f"Ward {location['ward']}")
    if location.get("district"):
        parts.append(f"District {location['district']}")
    if location.get("province"):
        parts.append(f"Province {location['province']}")
    return ", ".join(parts) if parts else None


def _normalize_price(item: dict[str, Any]) -> int:
    price = item.get("price")
    if isinstance(price, (int, float)):
        return int(price)
    if isinstance(price, dict):
        absolute = price.get("absolute")
        if isinstance(absolute, (int, float)):
            return int(float(absolute) * 1_000_000)
    return 0


def _normalize_property_type(item: dict[str, Any]) -> str:
    value = item.get("property_type")
    if isinstance(value, str) and value:
        return value
    segment = item.get("segment")
    return "land" if segment == 4 else "house"


def _normalize_listing_type(item: dict[str, Any]) -> str:
    value = item.get("listing_type")
    return value if isinstance(value, str) and value else "sale"


def normalize_rows(raw_data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in raw_data:
        location = item.get("location_json") or item.get("location") or {}
        tags = item.get("tags") or []
        media = item.get("media") or item.get("images") or []
        attributes = item.get("attributes") or item.get("additional") or {}

        row = {
            "source_ref": item.get("source_ref") or item.get("id"),
            "source_type": item.get("source_type") or "crawl",
            "title": item.get("title") or "Untitled",
            "description": item.get("description") or "",
            "price": _normalize_price(item),
            "area": item.get("area") or 0,
            "listing_type": _normalize_listing_type(item),
            "property_type": _normalize_property_type(item),
            "status": item.get("status") or "active",
            "address_text": item.get("address_text") or _build_address(location),
            "location_json": _safe_json(location),
            "tags": _safe_json(tags if isinstance(tags, list) else [tags]),
            "attributes": _safe_json(attributes),
            "media": _safe_json(media if isinstance(media, list) else []),
        }
        rows.append(row)
    return rows


def export_excel(input_file: str, output_file: str, sheet_name: str = "Listings") -> None:
    input_path = Path(input_file)
    output_path = Path(output_file)

    raw_data = _load_json(input_path)
    rows = normalize_rows(raw_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name[:31]

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    for col_idx, column_name in enumerate(EXCEL_COLUMNS, start=1):
        cell = worksheet.cell(row=1, column=col_idx, value=column_name)
        cell.fill = header_fill
        cell.font = header_font

    for row_idx, row in enumerate(rows, start=2):
        for col_idx, column_name in enumerate(EXCEL_COLUMNS, start=1):
            worksheet.cell(row=row_idx, column=col_idx, value=row.get(column_name))

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for col_idx, column_name in enumerate(EXCEL_COLUMNS, start=1):
        max_len = len(column_name)
        for cell in worksheet[get_column_letter(col_idx)]:
            if cell.value is not None:
                max_len = max(max_len, min(len(str(cell.value)), 60))
        worksheet.column_dimensions[get_column_letter(col_idx)].width = max_len + 2

    workbook.save(output_path)
    print(f"Exported {len(rows)} records to {output_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert crawl-data.json to normalized Excel")
    subparsers = parser.add_subparsers(dest="command", required=True)

    export_parser = subparsers.add_parser("export", help="Export crawl JSON to Excel")
    export_parser.add_argument("input", help="Path to raw crawl JSON file")
    export_parser.add_argument("output", help="Path to output Excel file")
    export_parser.add_argument("--sheet-name", default="Listings", help="Excel sheet name")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "export":
        export_excel(args.input, args.output, args.sheet_name)


if __name__ == "__main__":
    main()
