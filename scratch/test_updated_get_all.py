import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.orchestrator.memory.mem0_service import Mem0Service

service = Mem0Service()

try:
    print("Calling service.get_all(23, None):")
    memories = service.get_all(23, None)
    print("Memories count:", len(memories))
    print("First memory item type:", type(memories[0]) if memories else "N/A")
    print("First memory item:", memories[0] if memories else "N/A")
except Exception as e:
    print("Error calling get_all:", e)
