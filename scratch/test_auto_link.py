"""
Test auto-link listing feature.
Kiểm tra chức năng: khi AI gợi ý BĐS, hệ thống có tự động lưu vào client_listings không.

Steps:
1. Gọi GET /api/v1/clients/6/listings để xem listing hiện tại (trước test)
2. Gọi POST /api/v1/chat/messages/ai với nội dung tìm nhà ở khu vực có dữ liệu
3. Gọi lại GET /api/v1/clients/6/listings để kiểm tra listing mới được thêm
4. In ra kết quả so sánh
"""

import json
import os
import sys
import requests

BASE_URL = "http://localhost:8000"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwidGVuYW50X2lkIjoiMSIsImV4cCI6MTc3OTk3MzAzNSwidHlwZSI6ImFjY2VzcyJ9.AYJo8S8kzf1QjgRpfOd6csjcdpsDLOxaplpI2KsQ-8U"
SESSION_ID = 32
CLIENT_ID = 6

HEADERS = {
    "accept": "application/json",
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}


def get_client_listings(label=""):
    """GET danh sách BĐS đã gửi cho client."""
    resp = requests.get(
        f"{BASE_URL}/api/v1/clients/{CLIENT_ID}/listings?limit=50&offset=0",
        headers=HEADERS,
    )
    data = resp.json()
    listings = data.get("data", [])
    ids = [l.get("listing_id") or l.get("id") for l in listings]
    print(f"\n{'='*60}")
    print(f"[{label}] GET /clients/{CLIENT_ID}/listings → {len(listings)} listings")
    print(f"  IDs: {ids}")
    return set(str(i) for i in ids if i)


def send_chat_message(content: str):
    """POST gửi tin nhắn AI và trả về response."""
    payload = {
        "session_id": SESSION_ID,
        "content": content,
        "message_type": "text",
        "meta_data": {},
    }
    print(f"\n{'='*60}")
    print(f"[CHAT] Sending: '{content}'")
    resp = requests.post(
        f"{BASE_URL}/api/v1/chat/messages/ai",
        headers=HEADERS,
        json=payload,
        timeout=60,
    )
    data = resp.json()
    if not data.get("success"):
        print(f"  ERROR: {data}")
        return None

    msg_data = data.get("data", {})
    ai_content = msg_data.get("content", "")
    meta = msg_data.get("meta_data", {})
    context_listings = meta.get("context_listings", [])
    intent = meta.get("intent", "?")
    latency_ms = meta.get("latency_ms", 0)

    print(f"  Intent: {intent} | Latency: {latency_ms}ms")
    print(f"  Context listings truyền vào AI: {len(context_listings)} căn")
    print(f"  IDs context: {[l.get('id') for l in context_listings]}")
    print(f"\n  AI response snippet:")
    print(f"  {ai_content[:400].replace(chr(10), chr(10)+'  ')}")
    print()

    # Kiểm tra extract_recommended_listings tại chỗ
    sys.path.insert(0, ".")
    from app.orchestrator.memory_summary import extract_recommended_listings
    search_ctx = {"items": context_listings}
    extracted = extract_recommended_listings(ai_content, search_ctx)
    print(f"  extract_recommended_listings → IDs: {extracted}")

    return extracted


def run_test():
    print("\n" + "=" * 60)
    print("TEST: Auto-link listing khi AI gợi ý BĐS")
    print("=" * 60)

    # Step 1: Snapshot trước
    before_ids = get_client_listings("BEFORE")

    # Step 2: Gửi tin nhắn tìm nhà ở khu vực có dữ liệu (Phú Nhuận, Thủ Đức)
    extracted = send_chat_message(
        "Tìm nhà cho khách khoảng 8-9 tỷ ở Phú Nhuận hoặc Thủ Đức"
    )

    import time
    print("\n[Waiting 2s for DB commit...]")
    time.sleep(2)

    # Step 3: Snapshot sau
    after_ids = get_client_listings("AFTER")

    # Step 4: Diff
    new_ids = after_ids - before_ids
    print(f"\n{'='*60}")
    print(f"RESULT: Listing mới được tự động link: {new_ids}")
    if new_ids:
        print("✅ AUTO-LINK WORKS! Listings đã được lưu vào client_listings.")
    elif extracted:
        print(f"❌ FAILED: extract_recommended_listings tìm được {extracted} nhưng không có gì được link!")
        print("   → Kiểm tra link_listing có throw exception không (xem server log)")
    else:
        print("ℹ️  Không có listing mới → AI không gợi ý cụ thể BĐS nào hoặc extract trả về []")


if __name__ == "__main__":
    run_test()
