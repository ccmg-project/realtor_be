import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import get_session
from app.models import Listing

with get_session() as session:
    count = session.query(Listing).count()
    print("Total listings in PostgreSQL:", count)
