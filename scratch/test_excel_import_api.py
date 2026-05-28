import sys
from pathlib import Path
from openpyxl import Workbook

# Add the project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from fastapi.testclient import TestClient
from app.main import app

# Create a temporary excel file for Listing Import containing:
# 1. Valid row
# 2. Invalid price (string)
# 3. Invalid status (paused)
# 4. Negative price
def create_test_listing_file(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    ws.append(["source_ref", "title", "description", "price", "area", "listing_type", "property_type", "status", "address_text", "location_json", "geo", "tags", "attributes", "media"])
    # 1. Valid row
    ws.append(["ref-test-api-1", "Listing Test Good", "Description good", 3500000000, 75.0, "sale", "apartment", "active", "District 1, HCMC", "{}", "{}", "[]", "{}", "[]"])
    # 2. Invalid price
    ws.append(["ref-test-api-2", "Listing Test Bad Price", "Invalid price", "not-a-number", 80.0, "sale", "house", "active", "District 2, HCMC", "{}", "{}", "[]", "{}", "[]"])
    # 3. Invalid status
    ws.append(["ref-test-api-3", "Listing Test Bad Status", "Invalid status", 4000000000, 90.0, "sale", "house", "paused", "District 3, HCMC", "{}", "{}", "[]", "{}", "[]"])
    # 4. Negative price
    ws.append(["ref-test-api-4", "Listing Test Negative Price", "Negative price", -50000, 100.0, "sale", "land", "active", "District 4, HCMC", "{}", "{}", "[]", "{}", "[]"])
    wb.save(path)

# Create a temporary excel file for User Import containing:
# 1. Valid row
# 2. Missing password
# 3. Existing user (skip/duplicate test if email exists)
def create_test_user_file(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Users"
    ws.append(["email", "password", "full_name", "phone", "role_code", "status"])
    # 1. Valid row
    ws.append(["newuser123@example.com", "Password@123", "New User 123", "0900000123", "BROKER", "active"])
    # 2. Missing password
    ws.append(["newuser456@example.com", "", "New User 456", "0900000456", "BROKER", "active"])
    # 3. Existing email (should skip/already exists)
    ws.append(["broker@realtor.ai", "Password@123", "Broker User", "0900000789", "BROKER", "active"])
    wb.save(path)

def run_tests():
    scratch_dir = Path(__file__).resolve().parent
    
    listing_path = scratch_dir / "temp_listing_test.xlsx"
    user_path = scratch_dir / "temp_user_test.xlsx"
    
    create_test_listing_file(listing_path)
    create_test_user_file(user_path)
    
    print("Test Excel files created successfully.")
    
    client = TestClient(app)
    
    # 1. Log in to get tokens
    print("\n--- Logging in ---")
    login_res = client.post("/api/v1/auth/login", json={
        "email": "tenantadmin@realtor.ai",
        "password": "sample-password"
    })
    
    if login_res.status_code != 200:
        print(f"Login failed: {login_res.text}")
        return
        
    login_data = login_res.json()["data"]
    token = login_data["tokens"]["access_token"]
    print("Logged in successfully.")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Import Listings
    print("\n--- Testing Listing Excel Import ---")
    with open(listing_path, "rb") as f:
        files = {"file": ("listing_test.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        listing_res = client.post(
            "/api/v1/listings/import-excel",
            params={"source_type": "crawl", "replace_existing": False},
            files=files,
            headers=headers
        )
    
    print(f"Status Code: {listing_res.status_code}")
    if listing_res.status_code == 200:
        data = listing_res.json()["data"]
        print(f"Total Rows: {data['total_rows']}")
        print(f"Success Rows: {data['success_rows']}")
        print(f"Failed Rows: {data['failed_rows']}")
        print(f"Skipped Rows: {data['skipped_rows']}")
        print("Row Results:")
        for res in data["results"]:
            print(f" - Row {res['index']} ({res.get('source_ref') or 'N/A'}): Status={res['status']} Message={res.get('message') or 'N/A'}")
    else:
        print(f"Error response: {listing_res.text}")

    # 3. Import Users
    print("\n--- Testing User Excel Import ---")
    with open(user_path, "rb") as f:
        files = {"file": ("user_test.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        user_res = client.post(
            "/api/v1/users/import-excel",
            files=files,
            headers=headers
        )
        
    print(f"Status Code: {user_res.status_code}")
    if user_res.status_code == 200:
        data = user_res.json()["data"]
        print(f"Total Rows: {data['total_rows']}")
        print(f"Success Rows: {data['success_rows']}")
        print(f"Failed Rows: {data['failed_rows']}")
        print(f"Skipped Rows: {data['skipped_rows']}")
        print("Row Results:")
        for res in data["results"]:
            print(f" - Row {res['index']} ({res.get('email') or 'N/A'}): Status={res['status']} Message={res.get('message') or 'N/A'}")
    else:
        print(f"Error response: {user_res.text}")

    # Clean up temp files
    try:
        listing_path.unlink()
        user_path.unlink()
    except Exception:
        pass

if __name__ == "__main__":
    run_tests()
