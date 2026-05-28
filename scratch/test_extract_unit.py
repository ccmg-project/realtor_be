"""
Unit test cho extract_recommended_listings với data thực tế từ debug.
Dùng AI response và context_listings từ lần chạy debug_extract.py trước đó.
"""
import sys
sys.path.insert(0, ".")

from app.orchestrator.memory_summary import extract_recommended_listings, _extract_street_name, _extract_address_street

# ── Data thực từ debug_extract.py (AI đã gợi ý Đặng Văn Ngữ id=7) ──
REAL_AI_RESPONSE = """Chào bạn,

Cảm ơn bạn đã tiếp tục thu hẹp tiêu chí tìm kiếm cho khách hàng Trịnh Anh Thư. Tôi đã điều chỉnh lại các yêu cầu: **ngân sách khoảng 8-9 tỷ VNĐ, tìm nhà (không yêu cầu chỗ đậu xe ô tô), và đặc biệt là tại khu vực Phú Nhuận.**

Dựa trên danh sách bất động sản hiện có, tôi đã rà soát và tìm thấy một lựa chọn tiềm năng nhất đáp ứng chính xác yêu cầu này:

---

**1. Tóm tắt các BĐS phù hợp nhất:**

Hiện tại, có một bất động sản duy nhất phù hợp với tiêu chí mới của chị Trịnh Anh Thư:

*   **BĐS: Nhà tại Đặng Văn Ngữ, Phường 14, Phú Nhuận**
    *   **Giá:** 8.7 tỷ VNĐ
    *   **Diện tích:** 48 m²
    *   **Đặc điểm:** Đây là một căn nhà nằm ngay tại Phường 14, Phú Nhuận, với mức giá 8.7 tỷ VNĐ

**2. So sánh ngắn gọn giữa các lựa chọn:**

*   **BĐS tại Đặng Văn Ngữ, Phường 14, Phú Nhuận (8.7 tỷ VNĐ):** Đây là lựa chọn duy nhất trong dữ liệu hiện có.

**3. Đề xuất BĐS nổi bật nhất:**

Với các tiêu chí hiện tại, **căn nhà tại Đặng Văn Ngữ, Phường 14, Phú Nhuận với giá 8.7 tỷ VNĐ** là lựa chọn nổi bật và phù hợp nhất.
"""

REAL_CONTEXT_LISTINGS = [
    {"id": 3,  "title": "MT QL13 591 C4 10 58 9 tỷ TT Chơn Thành - Chơn Thành - Bình Phước...", "address_text": "Mặt phố QL13, Ward 67900, District 67900, Province 79"},
    {"id": 7,  "title": "Đặng Văn Ngữ 48/41 2 3.2 13 8.7 tỷ Phường 14 Phú Nhuận 6 đến 10 HĐ...", "address_text": "Mặt phố Văn Ngữ, Ward 27085, District 768, Province 79"},
    {"id": 25, "title": "Hiệp Bình () 45/38 2 3.6 14 8.5 tỷ Hiệp Bình Chánh TP Thủ Đức...", "address_text": "45, Hiệp Bình Chánh, Ward 26789, District 762, Province 79"},
    {"id": 26, "title": "Võ Văn Hát 138 Đất 5.1/5.7 25 8.5 tỷ Phường Long Trường B Thủ Đức...", "address_text": "138, Võ Văn Hát, Ward 26888, District 762, Province 79"},
    {"id": 29, "title": "Đường 68 ( ) 84/90 Đất 5.8/6.5 16 9 tỷ Hiệp Phú Thủ Đức...", "address_text": "84, Đường 68, Ward 26803, District 762, Province 79"},
    {"id": 36, "title": "Tô Ngọc Vân ( Thửa 25 Tờ 10) 40/30 C4 3.3 11 3.75 tỷ Linh Đông Thủ Đức...", "address_text": "Mặt phố 23 Đường số 7, Ward 26821, District 762, Province 79"},
    {"id": 103, "title": "Admin Owned Listing", "address_text": "District 1, HCMC"},
]

def run_unit_tests():
    print("=" * 60)
    print("UNIT TESTS: extract_recommended_listings")
    print("=" * 60)

    # Test 1: _extract_street_name
    print("\n[Test 1] _extract_street_name()")
    cases = [
        ("Đặng Văn Ngữ 48/41 2 3.2 13...", "Đặng Văn Ngữ"),
        ("MT QL13 591 C4 10 58...", "MT QL"),
        ("Hiệp Bình () 45/38 2 3.6...", "Hiệp Bình"),
        ("Tô Ngọc Vân ( Thửa 25 Tờ 10) 40/30...", "Tô Ngọc Vân"),
        ("Võ Văn Hát 138 Đất 5.1/5.7...", "Võ Văn Hát"),
    ]
    for title, expected in cases:
        result = _extract_street_name(title)
        status = "✅" if result == expected else "❌"
        print(f"  {status} '{title[:40]}' → '{result}' (expected: '{expected}')")

    # Test 2: _extract_address_street
    print("\n[Test 2] _extract_address_street()")
    addr_cases = [
        ("Mặt phố Văn Ngữ, Ward 27085, District 768, Province 79", "Văn Ngữ"),
        ("Mặt phố QL13, Ward 67900, District 67900, Province 79", "QL13"),
        ("138, Võ Văn Hát, Ward 26888, District 762, Province 79", "Võ Văn Hát"),
        ("45, Hiệp Bình Chánh, Ward 26789, District 762, Province 79", "Hiệp Bình Chánh"),
    ]
    for addr, expected in addr_cases:
        result = _extract_address_street(addr)
        status = "✅" if result == expected else "❌"
        print(f"  {status} '{addr[:50]}' → '{result}' (expected: '{expected}')")

    # Test 3: Full extract với real data
    print("\n[Test 3] extract_recommended_listings() với real AI response")
    search_ctx = {"items": REAL_CONTEXT_LISTINGS}
    result_ids = extract_recommended_listings(REAL_AI_RESPONSE, search_ctx)
    print(f"  Extracted IDs: {result_ids}")
    expected_ids = [7]  # Chỉ Đặng Văn Ngữ được gợi ý
    status = "✅" if result_ids == expected_ids else "❌"
    print(f"  {status} Expected: {expected_ids}")

    # Test 4: AI không đề xuất gì
    print("\n[Test 4] AI không tìm thấy BĐS phù hợp")
    no_match_response = "Tôi chưa tìm thấy bất kỳ căn nhà nào ở Quận 7 phù hợp với ngân sách của chị."
    result_no = extract_recommended_listings(no_match_response, search_ctx)
    status = "✅" if result_no == [] else "❌"
    print(f"  {status} Result: {result_no} (expected: [])")

    # Test 5: Pattern BĐS 1/2/3 (cũ vẫn hoạt động)
    print("\n[Test 5] Pattern BĐS 1, BĐS 2 (backward compat)")
    numbered_response = "Tôi đề xuất BĐS 1 và BĐS 3 cho chị."
    result_num = extract_recommended_listings(numbered_response, search_ctx)
    expected_num = [3, 25]  # item 1 = id=3, item 3 = id=25
    status = "✅" if result_num == expected_num else "❌"
    print(f"  {status} Result: {result_num} (expected: {expected_num})")

    print("\n" + "=" * 60)
    print("UNIT TESTS DONE")


if __name__ == "__main__":
    run_unit_tests()
