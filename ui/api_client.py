"""HTTP client for Realtor AI Copilot FastAPI backend."""
from __future__ import annotations

import io
from typing import Any, Mapping
import requests
import streamlit as st


class APIException(Exception):
    """Exception raised for backend API errors."""
    def __init__(self, status_code: int, message: str, details: Any | None = None):
        self.status_code = status_code
        self.message = message
        self.details = details
        super().__init__(f"API Error {status_code}: {message}")


class APIClient:
    """Helper class to communicate with the FastAPI backend."""

    def __init__(self, base_url: str = "http://localhost:8000/api/v1"):
        self.base_url = base_url

    def _get_headers(self, headers: dict[str, str] | None = None) -> dict[str, str]:
        """Inject Authorization headers automatically from session state."""
        h = {"Accept": "application/json"}
        if headers:
            h.update(headers)
        
        # Inject token from Streamlit session state if logged in
        if "access_token" in st.session_state and st.session_state.access_token:
            h["Authorization"] = f"Bearer {st.session_state.access_token}"
            
        return h

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        """Consistent response parsing and validation."""
        # Log response in st.session_state for developer trace window
        st.session_state.last_api_response = {
            "url": response.url,
            "method": response.request.method,
            "status_code": response.status_code,
            "headers": dict(response.headers),
        }
        try:
            payload = response.json()
            st.session_state.last_api_response["body"] = payload
        except Exception:
            payload = {"message": response.text}
            st.session_state.last_api_response["body"] = response.text

        if response.status_code >= 400:
            msg = payload.get("message") or payload.get("detail") or "API Request Failed"
            details = payload.get("details")
            raise APIException(response.status_code, msg, details)

        return payload

    def request(
        self,
        method: str,
        path: str,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Perform a generic HTTP request."""
        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
        
        # Track last API request
        st.session_state.last_api_request = {
            "url": url,
            "method": method,
            "params": params,
            "json": json,
            "headers": self._get_headers(headers),
        }

        try:
            resp = requests.request(
                method=method,
                url=url,
                params=params,
                json=json,
                data=data,
                files=files,
                headers=self._get_headers(headers),
                timeout=15,
            )
            return self._handle_response(resp)
        except requests.exceptions.RequestException as e:
            st.session_state.last_api_response = {
                "url": url,
                "method": method,
                "status_code": 0,
                "body": str(e),
            }
            raise APIException(500, f"Cannot connect to backend: {str(e)}")

    # --- AUTHENTICATION ---
    def register(self, email: str, password: str, full_name: str) -> dict[str, Any]:
        """Register a new user."""
        res = self.request("POST", "/auth/register", json={
            "email": email,
            "password": password,
            "full_name": full_name
        })
        return res["data"]

    def login(self, email: str, password: str) -> dict[str, Any]:
        """Authenticate user and store token."""
        res = self.request("POST", "/auth/login", json={
            "email": email,
            "password": password
        })
        data = res["data"]
        # Save tokens to Streamlit session state
        st.session_state.access_token = data["tokens"]["access_token"]
        st.session_state.current_user = data["user"]
        return data

    def logout(self) -> None:
        """Clear tokens and session state."""
        # Optional: call backend logout (relies on refresh cookies)
        try:
            self.request("POST", "/auth/logout")
        except Exception:
            pass # Best effort logout
        
        st.session_state.access_token = None
        st.session_state.current_user = None

    def get_me(self) -> dict[str, Any]:
        """Fetch logged in user profile."""
        res = self.request("GET", "/auth/me")
        return res["data"]

    def get_my_role(self) -> dict[str, Any]:
        """Get role context and list of permission codes."""
        res = self.request("GET", "/roles/me")
        return res["data"]

    def check_permission(self) -> dict[str, Any]:
        """Demo endpoint to verify RBAC permission guard."""
        res = self.request("GET", "/auth/me/permission-check")
        return res["data"]

    def check_owner(self, owner_user_id: int) -> dict[str, Any]:
        """Demo endpoint to verify resource ownership guard."""
        res = self.request("GET", "/auth/me/owner-check", params={"owner_user_id": owner_user_id})
        return res["data"]

    # --- LISTING CRUD ---
    def list_listings(self, filters: dict[str, Any]) -> dict[str, Any]:
        """List listings with filters."""
        # Filter out None values to keep the request clean
        cleaned = {k: v for k, v in filters.items() if v is not None}
        res = self.request("GET", "/listings", params=cleaned)
        return res["data"]

    def get_listing(self, listing_id: int) -> dict[str, Any]:
        """Get listing detail."""
        res = self.request("GET", f"/listings/{listing_id}")
        return res["data"]

    def create_listing(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a new listing."""
        res = self.request("POST", "/listings", json=payload)
        return res["data"]

    def update_listing(self, listing_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Update listing attributes."""
        res = self.request("PATCH", f"/listings/{listing_id}", json=payload)
        return res["data"]

    def update_listing_status(self, listing_id: int, status: str) -> dict[str, Any]:
        """Update listing status only."""
        res = self.request("PATCH", f"/listings/{listing_id}/status", json={"status": status})
        return res["data"]

    def delete_listing(self, listing_id: int) -> dict[str, Any]:
        """Delete listing (soft delete)."""
        res = self.request("DELETE", f"/listings/{listing_id}")
        return res["data"]

    # --- INGESTION & IMPORT ---
    def import_listings_json(self, raw_items: list[dict[str, Any]], source_type: str = "crawl", replace_existing: bool = False) -> dict[str, Any]:
        """Upload raw items for JSON bulk import."""
        res = self.request("POST", "/listings/import-json", json={
            "source_type": source_type,
            "replace_existing": replace_existing,
            "raw_items": raw_items
        })
        return res["data"]

    def import_listings_excel(
        self,
        file_bytes: bytes,
        filename: str,
        source_type: str = "crawl",
        replace_existing: bool = False,
        sheet_name: str | None = None
    ) -> dict[str, Any]:
        """Upload an Excel file for ingestion."""
        files = {
            "file": (filename, io.BytesIO(file_bytes), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        }
        params = {
            "source_type": source_type,
            "replace_existing": str(replace_existing).lower(),
        }
        if sheet_name:
            params["sheet_name"] = sheet_name

        res = self.request("POST", "/listings/import-excel", params=params, files=files)
        return res["data"]

    def list_import_jobs(self, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
        """List past import jobs for tenant."""
        res = self.request("GET", "/listings/import-jobs", params={"limit": limit, "offset": offset})
        return res["data"]

    def get_import_job(self, job_id: int) -> dict[str, Any]:
        """Fetch import job logs."""
        res = self.request("GET", f"/listings/import-jobs/{job_id}")
        return res["data"]

    # --- ROLES ---
    def list_roles(self) -> list[dict[str, Any]]:
        """List roles for tenant."""
        res = self.request("GET", "/roles")
        return res["data"]

    def get_user_role(self, user_id: int) -> dict[str, Any]:
        """Get role context of another user."""
        res = self.request("GET", f"/roles/users/{user_id}")
        return res["data"]

    # --- PLACEHOLDERS ---
    def list_clients(self) -> dict[str, Any]:
        """Demo endpoint: GET clients."""
        res = self.request("GET", "/clients")
        return res["data"]

    def create_client(self) -> dict[str, Any]:
        """Demo endpoint: POST clients."""
        res = self.request("POST", "/clients")
        return res["data"]

    def search_listings(self) -> dict[str, Any]:
        """Demo endpoint: GET search."""
        res = self.request("GET", "/search")
        return res["data"]

    def list_chat_sessions(self) -> dict[str, Any]:
        """Demo endpoint: GET chat sessions."""
        res = self.request("GET", "/chat")
        return res["data"]

    def create_chat_message(self) -> dict[str, Any]:
        """Demo endpoint: POST chat message."""
        res = self.request("POST", "/chat")
        return res["data"]
