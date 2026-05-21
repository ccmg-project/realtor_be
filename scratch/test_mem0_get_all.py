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

# Test calling get_all with filters instead of user_id keyword argument
try:
    print("Trying get_all(filters={'user_id': 'session:23:client:none'}) directly on self.memory:")
    res1 = service.memory.get_all(filters={"user_id": "session:23:client:none"})
    print("Result 1 type:", type(res1))
    print("Result 1 content:", res1)
except Exception as e:
    print("Error with filters:", e)

try:
    print("\nTrying get_all(user_id='session:23:client:none') directly on self.memory:")
    res2 = service.memory.get_all(user_id="session:23:client:none")
    print("Result 2 content:", res2)
except Exception as e:
    print("Error with user_id:", e)
