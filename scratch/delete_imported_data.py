from app.database.session import get_session
from sqlalchemy import text

with get_session() as db:
    # Delete test users
    result = db.execute(text("DELETE FROM users WHERE email LIKE 'broker_import_%'"))
    user_count = result.rowcount
    
    # Delete test listings imported from crawl-data.xlsx or template.xlsx
    # The crawl-data.xlsx file generated source_refs that are 40 chars long (SHA1 hashes) 
    # and the template generated CRAWL_001.
    result_list = db.execute(text("DELETE FROM listings WHERE source_ref = 'CRAWL_001' OR LENGTH(source_ref) = 40"))
    list_count = result_list.rowcount
    
    db.commit()
    print(f'Deleted {user_count} test users and {list_count} test listings.')
