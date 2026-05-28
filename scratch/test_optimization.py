import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.orchestrator.memory_summary import clean_assistant_message, extract_recommended_listings

def test_clean_assistant_message():
    print("Testing clean_assistant_message...")
    raw_message = (
        "Chào bạn,\n"
        "Dựa trên yêu cầu của khách hàng Trịnh Anh Thư, tôi tìm được:\n"
        "BĐS 1: Nhà tại Đường 35, Phường Hiệp Bình Chánh, TP Thủ Đức\n"
        "Giá: 11 tỷ VNĐ\n"
        "Diện tích: 240 m² (2 tầng)\n"
        "Đặc điểm: Căn nhà có diện tích rất lớn.\n"
        "BĐS 2: Nhà tại Tự Do, Hiệp Phú, TP Thủ Đức\n"
        "Giá: 9.2 tỷ VNĐ\n"
        "Diện tích: 90 m²\n"
        "\n"
        "Tiêu chí\tBĐS 1\tBĐS 2\n"
        "Price\t11 tỷ\t9.2 tỷ\n"
        "-----------------------\n"
        "| Tiêu chí | BĐS 1 | BĐS 2 |\n"
        "| Giá | 11 tỷ | 9.2 tỷ |\n"
        "Đề xuất: Nên chọn BĐS 1."
    )
    
    cleaned = clean_assistant_message(raw_message)
    print("\n--- Raw Message ---")
    print(raw_message)
    print("\n--- Cleaned Message ---")
    print(cleaned)
    
    # Assertions
    assert "BĐS 1: Nhà tại Đường 35" in cleaned
    assert "BĐS 2: Nhà tại Tự Do" in cleaned
    assert "Giá: 11 tỷ" not in cleaned
    assert "Diện tích: 240" not in cleaned
    assert "Đặc điểm:" not in cleaned
    assert "[Bảng so sánh BĐS đã được rút gọn]" in cleaned
    assert "Đề xuất: Nên chọn BĐS 1." in cleaned
    print("clean_assistant_message: PASS")


def test_extract_recommended_listings():
    print("\nTesting extract_recommended_listings...")
    response_text = (
        "Dưới đây là 2 bất động sản phù hợp:\n"
        "BĐS 1: Nhà tại Đường 35, Thủ Đức\n"
        "BĐS 2: Nhà tại Tự Do, Thủ Đức\n"
        "Tôi đề xuất bạn nên ưu tiên giới thiệu BĐS 1."
    )
    
    search_context = {
        "items": [
            {"id": 2, "title": "Nhà tại Đường 35, Thủ Đức"},
            {"id": 19, "title": "Nhà tại Tự Do, Thủ Đức"},
            {"id": 88, "title": "Không có trong text"}
        ]
    }
    
    extracted = extract_recommended_listings(response_text, search_context)
    print(f"Extracted IDs: {extracted}")
    assert 2 in extracted
    assert 19 in extracted
    assert 88 not in extracted
    print("extract_recommended_listings: PASS")


if __name__ == "__main__":
    try:
        test_clean_assistant_message()
        test_extract_recommended_listings()
        print("\nAll unit tests passed successfully!")
    except AssertionError as e:
        print(f"\nAssertion failed: {e}")
        sys.exit(1)
