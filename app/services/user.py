"""User management business logic service."""
from __future__ import annotations

import time
from pathlib import Path

from fastapi import Depends
from openpyxl import load_workbook

from app.core.logger import logger
from app.models.user import User
from app.repositories.user_repository import UserDatabaseService, build_user_db
from app.schemas.user import UserCreate, UserUpdate, UserImportResponse, UserImportRowResult
from app.security.exceptions import PermissionDeniedError, UserNotFoundError, UserValidationError
from app.security.passwords import hash_password, normalize_email

class UserService:
    def __init__(self, db: UserDatabaseService):
        self.db = db

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise PermissionDeniedError("Tenant scope required")

    def list_users(self, current_user: User, limit: int = 50, offset: int = 0) -> tuple[list[User], int]:
        self._ensure_tenant_scope(current_user)
        t0 = time.perf_counter()
        logger.info("[UserService] Listing users for tenant %s (limit=%s, offset=%s)", current_user.tenant_id, limit, offset)
        items = self.db.list_users_by_tenant(current_user.tenant_id, limit=limit, offset=offset)
        total = self.db.count_users_by_tenant(current_user.tenant_id)
        logger.info("[UserService] Listed %s/%s users in %.3fs", len(items), total, time.perf_counter() - t0)
        return items, total

    def get_user(self, current_user: User, user_id: int) -> User:
        self._ensure_tenant_scope(current_user)
        logger.info("[UserService] Retrieving user id %s in tenant %s", user_id, current_user.tenant_id)
        user = self.db.find_by_id(user_id)
        if not user or user.tenant_id != current_user.tenant_id or user.deleted_at is not None:
            logger.warning("[UserService] User id %s not found in tenant %s", user_id, current_user.tenant_id)
            raise UserNotFoundError()
        return user

    def create_user(self, current_user: User, data: UserCreate) -> User:
        self._ensure_tenant_scope(current_user)
        email = normalize_email(data.email)
        logger.info("[UserService] Creating user %s with role %s in tenant %s", email, data.role_id, current_user.tenant_id)
        
        # Check if email exists in the tenant
        if self.db.find_by_email_tenant(current_user.tenant_id, email):
            logger.warning("[UserService] Email %s already exists in tenant %s", email, current_user.tenant_id)
            raise UserValidationError("Email already exists in this tenant")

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
        logger.info("[UserService] Successfully created user id %s (%s) in tenant %s", user.id, email, current_user.tenant_id)
        return user

    def update_user(self, current_user: User, user_id: int, data: UserUpdate) -> User:
        logger.info("[UserService] Updating user id %s in tenant %s", user_id, current_user.tenant_id)
        user = self.get_user(current_user, user_id)
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            logger.info("[UserService] No fields to update for user id %s", user_id)
            return user

        updated_user = self.db.update_user(user, update_data)
        self.db.commit()
        self.db.refresh(updated_user)
        logger.info("[UserService] Successfully updated user id %s in tenant %s", user_id, current_user.tenant_id)
        return updated_user

    def delete_user(self, current_user: User, user_id: int) -> User:
        logger.info("[UserService] Deleting user id %s in tenant %s", user_id, current_user.tenant_id)
        user = self.get_user(current_user, user_id)
        if user.id == current_user.id:
            logger.warning("[UserService] User %s attempted to delete themselves", current_user.id)
            raise UserValidationError("Cannot delete yourself")
        
        deleted_user = self.db.soft_delete_user(user)
        self.db.commit()
        self.db.refresh(deleted_user)
        logger.info("[UserService] Successfully soft deleted user id %s in tenant %s", user_id, current_user.tenant_id)
        return deleted_user

    def import_users_from_excel(self, current_user: User, file_path: str | Path) -> UserImportResponse:
        self._ensure_tenant_scope(current_user)
        t0 = time.perf_counter()
        file_path = Path(file_path)
        logger.info("[UserService] Starting user import from excel: %s for tenant %s", file_path, current_user.tenant_id)
        if not file_path.exists():
            logger.error("[UserService] Excel file not found: %s", file_path)
            raise UserValidationError(f"Excel file not found: {file_path}")

        workbook = load_workbook(file_path, read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        if not rows:
            logger.warning("[UserService] Excel file is empty: %s", file_path)
            return UserImportResponse(total_rows=0, success_rows=0, failed_rows=0, skipped_rows=0, results=[])

        headers = [str(cell).strip().lower() if cell is not None else "" for cell in rows[0]]
        required_headers = {"email", "mật khẩu", "họ và tên"}
        if not required_headers.issubset({header for header in headers if header}):
            logger.error("[UserService] Excel file is missing required headers %s. Headers found: %s", required_headers, headers)
            raise UserValidationError(f"Excel file is missing required headers. Please use the provided template.")

        results: list[UserImportRowResult] = []
        success_rows = 0
        failed_rows = 0
        skipped_rows = 0

        for index, row in enumerate(rows[1:]):
            # Bỏ qua dòng hướng dẫn (dòng có chứa ký tự '(' ở đầu)
            if any(str(cell).strip().startswith("(") for cell in row if cell):
                continue
                
            record = {headers[i]: row[i] for i in range(min(len(headers), len(row))) if headers[i]}
            
            email = record.get("email")
            full_name = record.get("họ và tên")
            password = record.get("mật khẩu")
            phone = record.get("số điện thoại")
            
            if not email or not full_name or not password:
                failed_rows += 1
                logger.warning("[UserService] Row %s: Missing required fields", index + 1)
                results.append(UserImportRowResult(index=index, email=str(email) if email else None, status="failed", message="Thiếu thông tin bắt buộc"))
                continue

            try:
                normalized_email = normalize_email(str(email))
                existing = self.db.find_by_email_tenant(current_user.tenant_id, normalized_email)
                
                if existing:
                    skipped_rows += 1
                    logger.info("[UserService] Row %s: Email %s already exists, skipping", index + 1, normalized_email)
                    results.append(UserImportRowResult(index=index, email=normalized_email, status="skipped", user_id=existing.id, message="Email đã tồn tại"))
                    continue

                # Map role
                role_vi = str(record.get("vai trò")).strip() if record.get("vai trò") else ""
                role_code = None
                if role_vi == "Quản trị viên":
                    role_code = "TENANT_ADMIN"
                elif role_vi == "Môi giới viên":
                    role_code = "BROKER"

                role_id = None
                if role_code:
                    role = self.db.find_role_by_code(current_user.tenant_id, role_code)
                    if role:
                        role_id = role.id

                # Map status
                status_vi = str(record.get("trạng thái")).strip() if record.get("trạng thái") else ""
                status = "active"
                if status_vi == "Khóa":
                    status = "inactive"

                user = self.db.create_user(
                    email=normalized_email,
                    password_hash=hash_password(str(password)),
                    full_name=str(full_name),
                    tenant_id=current_user.tenant_id,
                    role_id=role_id,
                    status=status
                )
                if phone:
                    user.phone = str(phone)
                self.db.commit()
                self.db.refresh(user)
                
                success_rows += 1
                logger.info("[UserService] Row %s: Successfully imported email %s as user id %s", index + 1, normalized_email, user.id)
                results.append(UserImportRowResult(index=index, email=normalized_email, status="created", user_id=user.id))
            except Exception as e:
                self.db.session.rollback()
                failed_rows += 1
                logger.error("[UserService] Row %s: Exception importing user %s: %s", index + 1, email, e, exc_info=True)
                results.append(UserImportRowResult(index=index, email=str(email), status="failed", message=str(e)))

        logger.info(
            "[UserService] Completed excel import for tenant %s. Total: %s, Success: %s, Skipped: %s, Failed: %s. Duration: %.3fs",
            current_user.tenant_id,
            len(rows) - 1,
            success_rows,
            skipped_rows,
            failed_rows,
            time.perf_counter() - t0
        )
        return UserImportResponse(
            total_rows=len(rows) - 1,
            success_rows=success_rows,
            failed_rows=failed_rows,
            skipped_rows=skipped_rows,
            results=results
        )

def get_user_service(db: UserDatabaseService = Depends(build_user_db)) -> UserService:
    return UserService(db)
