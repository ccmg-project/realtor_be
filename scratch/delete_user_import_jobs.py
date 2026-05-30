from app.database.session import get_session
from sqlalchemy import text

with get_session() as db:
    db.execute(text("DELETE FROM import_jobs WHERE source_type = 'import-users-data.xlsx'"))
    db.commit()
    print('Deleted import_users_data.xlsx history records.')
