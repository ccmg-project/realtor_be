from app.database.engine import engine
from sqlalchemy import text

def run():
    print("Updating listings status...")
    with engine.connect() as conn:
        result = conn.execute(text("UPDATE listings SET status = 'active' WHERE status = 'published'"))
        conn.commit()
        print(f"Updated {result.rowcount} rows.")

if __name__ == '__main__':
    run()
