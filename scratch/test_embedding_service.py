import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.orchestrator.embedding import EmbeddingService

try:
    service = EmbeddingService.get_instance()
    res = service.encode_single("Tìm nhà 3 tỷ ở Thủ Đức")
    print("Embedding length:", len(res))
    print("First 5 values:", res[:5])
    print("Dimension property:", service.dimension)
except Exception as e:
    print("Error:", e)
