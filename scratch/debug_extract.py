"""Debug script để xem full AI response và tại sao extract_recommended_listings không hoạt động."""
import requests
import re
import sys

sys.path.insert(0, ".")

BASE_URL = "http://localhost:8000"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwidGVuYW50X2lkIjoiMSIsImV4cCI6MTc3OTk3MzAzNSwidHlwZSI6ImFjY2VzcyJ9.AYJo8S8kzf1QjgRpfOd6csjcdpsDLOxaplpI2KsQ-8U"
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

# Gọi API chat
payload = {
    "session_id": 32,
    "content": "Tìm nhà cho khách khoảng 8-9 tỷ ở Phú Nhuận",
    "message_type": "text",
    "meta_data": {},
}
print("Sending chat request...")
resp = requests.post(
    f"{BASE_URL}/api/v1/chat/messages/ai", headers=HEADERS, json=payload, timeout=60
)
data = resp.json().get("data", {})
ai_content = data.get("content", "")
meta = data.get("meta_data", {})
context_listings = meta.get("context_listings", [])

print("=== FULL AI RESPONSE ===")
print(ai_content)
print()

print(f"=== CONTEXT LISTINGS ({len(context_listings)} items) ===")
for l in context_listings:
    lid = l.get("id")
    title = l.get("title", "")[:80]
    status = l.get("status", "?")
    print(f"  ID={lid} status={status} title={title}")

print()
print("=== REGEX DEBUG ===")
from app.orchestrator.memory_summary import extract_recommended_listings

search_ctx = {"items": context_listings}
ids = extract_recommended_listings(ai_content, search_ctx)
print(f"Extracted IDs: {ids}")

print()
print("=== PER-ITEM PATTERN CHECK ===")
for i, item in enumerate(context_listings, 1):
    pattern = rf"(BDS\s*{i}|BĐS\s*{i}|Bất\s*động\s*sản\s*{i}|Mã\s*số\s*{i})"
    found_pattern = bool(re.search(pattern, ai_content, re.IGNORECASE))
    title = item.get("title", "")
    found_title = bool(title and title.lower() in ai_content.lower())
    lid = item.get("id")
    print(f"  Item {i} (id={lid}): pattern={found_pattern} title={found_title}")
    print(f"    Title (full): {title}")

# Check numbered bold format: **1.**, **2.** etc.
print()
print("=== NUMBERED FORMAT CHECK ===")
numbered_matches = re.findall(r"\*\*\d+[\.\)][^\*]*\*\*", ai_content)
print(f"Bold numbered items found: {numbered_matches}")
