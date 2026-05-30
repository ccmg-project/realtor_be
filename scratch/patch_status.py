from app.database.session import get_session
from sqlalchemy import text

with get_session() as db:
    db.execute(text("UPDATE listings SET status = 'active' WHERE status IN ('published', 'rented', 'sold')"))
    db.commit()
    print('Successfully patched listing statuses.')
