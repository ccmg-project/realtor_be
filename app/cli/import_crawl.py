"""CLI tool for normalizing and importing crawled data.

Usage examples:
    python -m app.cli.import_crawl normalize reference/crawl-data.json reference/normalized-data.json
    python -m app.cli.import_crawl import-db reference/normalized-data.json --tenant-id 1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import get_session
from app.models import Listing


def normalize_data(input_file: str, output_file: str) -> None:
    """Normalize raw crawl data into a format suitable for DB import."""
    input_path = Path(input_file)
    output_path = Path(output_file)

    if not input_path.exists():
        print(f"Error: Input file {input_path} does not exist.")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    normalized_data = []
    for item in raw_data:
        # Map location
        location = item.get("location", {})
        address_parts = []
        if location.get("number") and location["number"] != "NaN":
            address_parts.append(location["number"])
        if location.get("street"):
            address_parts.append(location["street"])
        if location.get("ward"):
            address_parts.append(f"Ward {location['ward']}")
        if location.get("district"):
            address_parts.append(f"District {location['district']}")
        if location.get("province"):
            address_parts.append(f"Province {location['province']}")
        address_text = ", ".join(address_parts) if address_parts else None

        # Map price: e.g. 6850 -> 6,850,000,000 VND
        price_dict = item.get("price", {})
        price_val = price_dict.get("absolute", 0) * 1_000_000

        # Map property type: simple heuristic based on segment
        property_type = "house"
        if item.get("segment") == 4:
            property_type = "land"

        normalized = {
            "source_ref": item.get("id"),
            "source_type": "crawl",
            "title": item.get("title", "Untitled"),
            "description": item.get("description", ""),
            "price": price_val,
            "area": item.get("area", 0),
            "listing_type": "sale",
            "property_type": property_type,
            "status": "active",
            "address_text": address_text,
            "location_json": location,
            "tags": item.get("attribute", []),
            "attributes": item.get("additional", {}),
            "media": item.get("images", []),
        }
        normalized_data.append(normalized)

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(normalized_data, f, ensure_ascii=False, indent=2)
    print(f"Normalized {len(normalized_data)} records to {output_path}")


def import_db(input_file: str, tenant_id: int) -> None:
    """Import normalized data into the database."""
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file {input_path} does not exist.")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    inserted = 0
    skipped = 0

    with get_session() as session:
        for item in data:
            # Check if exists
            exists = session.query(Listing).filter_by(
                source_type=item["source_type"], 
                source_ref=item["source_ref"], 
                tenant_id=tenant_id
            ).first()
            
            if exists:
                skipped += 1
                continue
            
            listing = Listing(
                tenant_id=tenant_id,
                title=item["title"],
                description=item["description"],
                price=item["price"],
                area=item["area"],
                listing_type=item["listing_type"],
                property_type=item["property_type"],
                status=item["status"],
                address_text=item["address_text"],
                location_json=item["location_json"],
                tags=item["tags"],
                attributes=item["attributes"],
                media=item["media"],
                source_type=item["source_type"],
                source_ref=item["source_ref"]
            )
            session.add(listing)
            inserted += 1
            
            if inserted % 100 == 0:
                session.flush()

        session.commit()

    print(f"Import complete. Inserted: {inserted}, Skipped (already exists): {skipped}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Crawl Data Import Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    norm_parser = subparsers.add_parser("normalize", help="Normalize crawl data")
    norm_parser.add_argument("input", help="Path to raw JSON file")
    norm_parser.add_argument("output", help="Path to save normalized JSON file")

    imp_parser = subparsers.add_parser("import-db", help="Import normalized data to DB")
    imp_parser.add_argument("input", help="Path to normalized JSON file")
    imp_parser.add_argument("--tenant-id", type=int, default=1, help="Tenant ID to assign the listings to")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "normalize":
        normalize_data(args.input, args.output)
    elif args.command == "import-db":
        import_db(args.input, args.tenant_id)


if __name__ == "__main__":
    main()
