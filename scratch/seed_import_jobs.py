from app.database.session import get_session
from app.models.listing import ImportJob
from app.models.user import User
import random
from datetime import datetime, timedelta

with get_session() as session:
    broker = session.query(User).filter(User.email == 'broker@realtor.ai').first()
    if not broker:
        broker = session.query(User).first()

    tenant_id = broker.tenant_id

    statuses = ['success', 'success', 'success', 'partial_success', 'failed', 'running']
    sources = ['crawl-data.xlsx', 'import-users-data.xlsx', 'facebook_leads.csv', 'batdongsan_com_vn.xlsx']

    for i in range(25):
        status = random.choice(statuses)
        total_rows = random.randint(10, 500)
        
        if status == 'success':
            success_rows = total_rows
            failed_rows = 0
            error_message = None
        elif status == 'partial_success':
            success_rows = random.randint(1, total_rows - 1)
            failed_rows = total_rows - success_rows
            error_message = None
        elif status == 'failed':
            success_rows = 0
            failed_rows = total_rows
            error_message = random.choice(['File format error', 'Missing required columns', 'Invalid Excel format'])
        else: # running
            success_rows = random.randint(0, total_rows // 2)
            failed_rows = 0
            error_message = None

        job = ImportJob(
            tenant_id=tenant_id,
            created_by=broker.id,
            source_type=random.choice(sources),
            status=status,
            total_rows=total_rows,
            success_rows=success_rows,
            failed_rows=failed_rows,
            error_message=error_message,
            result_json={
                "replace_existing": random.choice([True, False]),
                "results": [{"index": j, "status": "created"} for j in range(min(success_rows, 5))]
            }
        )
        
        # Randomize creation time over the last 30 days
        days_ago = random.randint(0, 30)
        minutes_ago = random.randint(0, 1440)
        random_date = datetime.utcnow() - timedelta(days=days_ago, minutes=minutes_ago)
        
        session.add(job)
        # Flush to get ID, then update timestamp
        session.flush()
        job.created_at = random_date
        job.updated_at = random_date + timedelta(minutes=random.randint(1, 10))

    session.commit()
    print("Successfully added 25 dummy import jobs for testing.")
