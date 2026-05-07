# Realtor AI Copilot

Dự án backend FastAPI cho Realtor AI Copilot.

## Chạy dự án

Cài thư viện trước:

```bash
pip install -r requirements.txt
```

Khởi động server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Swagger

Sau khi chạy xong, mở:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Health check

- `GET /api/v1/health`

## Biến môi trường

Tạo file `.env` nếu cần và cấu hình theo `app/core/config.py`.
