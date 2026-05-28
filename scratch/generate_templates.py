import os
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

def create_user_template(dest_path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "User Import Template"
    
    # Enable grid lines
    ws.views.sheetView[0].showGridLines = True

    # Style definitions
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    desc_font = Font(name="Segoe UI", size=10, italic=True, color="555555")
    data_font = Font(name="Segoe UI", size=11, color="000000")
    
    header_fill_req = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid") # Dark Blue for required
    header_fill_opt = PatternFill(start_color="5B9BD5", end_color="5B9BD5", fill_type="solid") # Light Blue for optional
    
    border_side = Side(border_style="thin", color="D9D9D9")
    thin_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
    
    # Headers
    # Row 1: Columns definitions / headers
    headers = ["email", "password", "full_name", "phone", "role_code", "status"]
    required_cols = {"email", "password", "full_name"}
    
    # Row 2: Explanations/Descriptions
    explanations = [
        "Email address (Required, unique)",
        "Plain text password (Required)",
        "Full name of the user (Required)",
        "Phone number (Optional)",
        "Role code e.g. SUPER_ADMIN, TENANT_ADMIN, BROKER, CLIENT (Optional)",
        "Status e.g. active, inactive (Optional, default is active)"
    ]
    
    # Write Headers & Explanations
    ws.append(headers)
    ws.append(explanations)
    
    # Formatting
    for col_idx, header in enumerate(headers, 1):
        cell_header = ws.cell(row=1, column=col_idx)
        cell_desc = ws.cell(row=2, column=col_idx)
        
        # Header fonts & fills
        cell_header.font = header_font
        cell_header.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if header in required_cols:
            cell_header.fill = header_fill_req
        else:
            cell_header.fill = header_fill_opt
            
        # Description font
        cell_desc.font = desc_font
        cell_desc.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        cell_desc.border = thin_border
        
    # Sample data rows
    samples = [
        ["admin@example.com", "Admin@123", "System Administrator", "0901234567", "TENANT_ADMIN", "active"],
        ["broker.john@example.com", "BrokerJohn#456", "John Doe", "0987654321", "BROKER", "active"]
    ]
    
    for row in samples:
        ws.append(row)
        
    # Format sample rows
    for row_idx in range(3, 3 + len(samples)):
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left", vertical="center")
            
    # Adjust column widths
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 36
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 25
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 18
    ws.column_dimensions['F'].width = 15

    wb.save(dest_path)
    print(f"Created user template at: {dest_path}")

def create_listing_template(dest_path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Listing Import Template"
    
    ws.views.sheetView[0].showGridLines = True

    # Style definitions
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    desc_font = Font(name="Segoe UI", size=10, italic=True, color="555555")
    data_font = Font(name="Segoe UI", size=11, color="000000")
    
    header_fill_req = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid") # Dark Red for required
    header_fill_opt = PatternFill(start_color="F2DCDB", end_color="F2DCDB", fill_type="solid") # Light red for optional
    # Let's adjust optional fill font color to dark so it's readable
    header_font_opt = Font(name="Segoe UI", size=11, bold=True, color="000000")
    
    border_side = Side(border_style="thin", color="D9D9D9")
    thin_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
    
    # Headers
    headers = [
        "source_ref", "title", "listing_type", "property_type", "description", 
        "price", "area", "status", "address_text", "location_json", 
        "geo", "tags", "attributes", "media", "owner_user_id"
    ]
    required_cols = {"source_ref", "title", "listing_type", "property_type"}
    
    explanations = [
        "External reference ID (Required, unique per source_type)",
        "Title of the listing (Required)",
        "Listing type: sale, rent (Required)",
        "Property type: house, apartment, land, etc. (Required)",
        "Detailed description (Optional)",
        "Price in VND (Optional, default 0)",
        "Area in sqm (Optional, default 0)",
        "Status: active, draft, inactive, sold, rented (Optional, default draft)",
        "Address text (Optional)",
        "Location in JSON format (Optional, e.g. {\"province\": \"Thành phố Hồ Chí Minh\", \"district\": \"Quận 10\", \"ward\": \"Phường 4\"})",
        "Geographical coords in JSON format (Optional, e.g. {\"lat\": 10.7, \"lon\": 106.6})",
        "Tags as a JSON list (Optional, e.g. [\"Mặt phố\", \"Kinh doanh\"])",
        "Attributes as a JSON object (Optional, e.g. {\"front\": 4, \"room\": 0, \"toilet\": 0, \"floor\": 4})",
        "Media list in JSON format (Optional, e.g. [{\"id\": \"abc\", \"image\": \"http://example.com/img.jpg\", \"thumb\": \"http://example.com/thumb.jpg\"}])",
        "Owner User ID (Optional, defaults to current importer user)"
    ]
    
    ws.append(headers)
    ws.append(explanations)
    
    # Formatting
    for col_idx, header in enumerate(headers, 1):
        cell_header = ws.cell(row=1, column=col_idx)
        cell_desc = ws.cell(row=2, column=col_idx)
        
        cell_header.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if header in required_cols:
            cell_header.font = header_font
            cell_header.fill = header_fill_req
        else:
            cell_header.font = header_font_opt
            cell_header.fill = header_fill_opt
            
        cell_desc.font = desc_font
        cell_desc.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        cell_desc.border = thin_border
        
    # Sample data rows
    samples = [
        [
            "crawl-001", 
            "Luxury Apartment 2BR District 2", 
            "rent", 
            "apartment", 
            "Beautiful apartment with river view and high-class amenities.", 
            15000000, 
            75.5, 
            "active", 
            "12 Mai Chi Tho, Ward An Phu, District 2, Thu Duc, HCMC", 
            '{"province": "Thành phố Hồ Chí Minh", "district": "Quận 10", "ward": "Phường 4", "street": "Hai Bà Trưng", "number": "130"}', 
            '{"lat": 10.7876, "lon": 106.7412}', 
            '["Mặt phố", "Kinh doanh"]', 
            '{"front": 4, "room": 0, "toilet": 0, "floor": 4}', 
            '[{"id": "005a45f91157ee8260b972d283649bfa7e54d04c", "image": "https://bucket4.daitheky.net/2026/03/29/1fa5f8ce707e238f2d1914ea27a92cb8.jpg", "medium": "https://bucket4.daitheky.net/2026/03/29/1fa5f8ce707e238f2d1914ea27a92cb8.md.jpg", "thumb": "https://bucket4.daitheky.net/2026/03/29/1fa5f8ce707e238f2d1914ea27a92cb8.th.jpg", "gallery_id": "fu2KDr", "album": "8xQjEY", "category": "5"}]', 
            ""
        ],
        [
            "crawl-002", 
            "Spacious Land Plot for Sale", 
            "sale", 
            "land", 
            "Residential land plot near future Metro Station, prime location.", 
            4200000000, 
            120, 
            "active", 
            "Road 4, Ward Cat Lai, District 2, Thu Duc, HCMC", 
            '{"province": "Thành phố Hồ Chí Minh", "district": "Quận Tân Bình", "ward": "Phường 3", "street": "Cách Mạng Tháng Tám", "number": "268"}', 
            '{"lat": 10.7651, "lon": 106.7823}', 
            '["Mặt phố", "Ô tô"]', 
            '{"front": 6, "room": 0, "toilet": 0, "floor": 0}', 
            '[{"id": "b918ab76f4b4b79ea70c13437a6be12003d04b07", "image": "https://bucket4.daitheky.net/2026/03/29/f465cc5140ab64f90ee12ad2d3a376a2.jpg", "medium": "https://bucket4.daitheky.net/2026/03/29/f465cc5140ab64f90ee12ad2d3a376a2.md.jpg", "thumb": "https://bucket4.daitheky.net/2026/03/29/f465cc5140ab64f90ee12ad2d3a376a2.th.jpg", "gallery_id": "fu22dM", "album": "8xQjEY", "category": "5"}]', 
            ""
        ]
    ]
    
    for row in samples:
        ws.append(row)
        
    # Format sample rows
    for row_idx in range(3, 3 + len(samples)):
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left", vertical="center")
            
    # Adjust column widths
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 54
    for col_idx in range(1, len(headers) + 1):
        col_letter = chr(64 + col_idx) if col_idx <= 26 else f"A{chr(64 + col_idx - 26)}"
        if col_idx in [1, 3, 4, 8]:
            ws.column_dimensions[col_letter].width = 16
        elif col_idx in [2, 9]:
            ws.column_dimensions[col_letter].width = 30
        elif col_idx in [5]:
            ws.column_dimensions[col_letter].width = 40
        elif col_idx in [10, 11, 12, 13, 14]:
            ws.column_dimensions[col_letter].width = 25
        else:
            ws.column_dimensions[col_letter].width = 12

    wb.save(dest_path)
    print(f"Created listing template at: {dest_path}")

if __name__ == "__main__":
    ref_dir = Path("reference")
    ref_dir.mkdir(parents=True, exist_ok=True)
    
    create_user_template(ref_dir / "user_import_template.xlsx")
    create_listing_template(ref_dir / "listing_import_template.xlsx")
