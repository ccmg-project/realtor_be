"""User management business logic service."""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends
from openpyxl import load_workbook

from app.models.user import User
from app.repositories.user_repository import UserDatabaseService, build_user_db
from app.schemas.user import UserCreate, UserUpdate, UserImportResponse, UserImportRowResult
from app.security.exceptions import PermissionDeniedError, ValidationError
from app.security.passwords import hash_password, normalize_email

class UserService:
    def __init__(self, db: UserDatabaseService):
        self.db = db

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise PermissionDeniedError("Tenant scope required")

    def list_users(self, current_user: User, limit: int = 50, offset: int = 0) -> tuple[list[User], int]:
        self._ensure_tenant_scope(current_user)
        items = self.db.list_users_by_tenant(current_user.tenant_id, limit=limit, offset=offset)
        total = self.db.count_users_by_tenant(current_user.tenant_id)
        return items, total

    def get_user(self, current_user: User, user_id: int) -> User:
        self._ensure_tenant_scope(current_user)
        user = self.db.find_by_id(user_id)
        if not user or user.tenant_id != current_user.tenant_id or user.deleted_at is not None:
            from app.security.exceptions import ResourceNotFoundError
            raise ResourceNotFoundError("User not found")
        return user

    def create_user(self, current_user: User, data: UserCreate) -> User:
        self._ensure_tenant_scope(current_user)
        email = normalize_email(data.email)
        
        # Check if email exists in the tenant
        if self.db.find_by_email_tenant(current_user.tenant_id, email):
            raise ValidationError("Email already exists in this tenant")

        # Create user
        user = self.db.create_user(
            email=email,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            tenant_id=current_user.tenant_id,
            role_id=data.role_id,
            status=data.status
        )
        if data.phone:
            user.phone = data.phone
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_user(self, current_user: User, user_id: int, data: UserUpdate) -> User:
        user = self.get_user(current_user, user_id)
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return user

        updated_user = self.db.update_user(user, update_data)
        self.db.commit()
        self.db.refresh(updated_user)
        return updated_user

    def delete_user(self, current_user: User, user_id: int) -> User:
        user = self.get_user(current_user, user_id)
        if user.id == current_user.id:
            raise ValidationError("Cannot delete yourself")
        
        deleted_user = self.db.soft_delete_user(user)
        self.db.commit()
        self.db.refresh(deleted_user)
        return deleted_user

    def import_users_from_excel(self, current_user: User, file_path: str | Path) -> UserImportResponse:
        self._ensure_tenant_scope(current_user)
        file_path = Path(file_path)
        if not file_path.exists():
            raise ValidationError(f"Excel file not found: {file_path}")

        workbook = load_workbook(file_path, read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        if not rows:
            return UserImportResponse(total_rows=0, success_rows=0, failed_rows=0, skipped_rows=0, results=[])

        headers = [str(cell).strip().lower() if cell is not None else "" for cell in rows[0]]
        required_headers = {"email", "password", "full_name"}
        if not required_headers.issubset({header for header in headers if header}):
            raise ValidationError(f"Excel file is missing required headers: {required_headers}")

        results: list[UserImportRowResult] = []
        success_rows = 0
        failed_rows = 0
        skipped_rows = 0

        for index, row in enumerate(rows[1:]):
            record = {headers[i]: row[i] for i in range(min(len(headers), len(row))) if headers[i]}
            email = record.get("email")
            
            if not email or not record.get("full_name") or not record.get("password"):
                failed_rows += 1
                results.append(UserImportRowResult(index=index, email=str(email) if email else None, status="failed", message="Missing required fields"))
                continue

            try:
                normalized_email = normalize_email(str(email))
                existing = self.db.find_by_email_tenant(current_user.tenant_id, normalized_email)
                
                if existing:
                    skipped_rows += 1
                    results.append(UserImportRowResult(index=index, email=normalized_email, status="skipped", user_id=existing.id, message="Email already exists"))
                    continue

                role_code = record.get("role_code")
                role_id = None
                if role_code:
                    role = self.db.find_role_by_code(current_user.tenant_id, str(role_code).strip().upper())
                    if role:
                        role_id = role.id

                user = self.db.create_user(
                    email=normalized_email,
                    password_hash=hash_password(str(record.get("password"))),
                    full_name=str(record.get("full_name")),
                    tenant_id=current_user.tenant_id,
                    role_id=role_id,
                    status=str(record.get("status")) if record.get("status") else "active",
                )
                if record.get("phone"):
                    user.phone = str(record.get("phone"))
                    
                self.db.commit()
                self.db.refresh(user)
                
                success_rows += 1
                results.append(UserImportRowResult(index=index, email=normalized_email, status="created", user_id=user.id))
            except Exception as e:
                self.db.session.rollback()
                failed_rows += 1
                results.append(UserImportRowResult(index=index, email=str(email), status="failed", message=str(e)))

        return UserImportResponse(
            total_rows=len(rows) - 1,
            success_rows=success_rows,
            failed_rows=failed_rows,
            skipped_rows=skipped_rows,
            results=results
        )

def get_user_service(db: UserDatabaseService = Depends(build_user_db)) -> UserService:
    return UserService(db)
