"""Main entry point for Realtor AI Copilot Streamlit Demo UI."""
from __future__ import annotations

import streamlit as st

# Set Streamlit Page Configuration BEFORE any other imports!
st.set_page_config(
    page_title="Realtor AI Copilot | Demo Control Center",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ui.api_client import APIClient
from ui.auth_view import render_auth_view
from ui.listings_view import render_listings_view
from ui.placeholders_view import render_placeholders_view
from ui.audit_view import render_audit_view


# --- CUSTOM PREMIUM CSS THEME ---
def inject_custom_styles():
    """Inject glassmorphism and modern dark design tokens into Streamlit."""
    st.markdown(
        """
        <style>
        /* Import premium font */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
        
        html, body, [class*="css"] {
            font-family: 'Outfit', sans-serif;
        }

        /* Gradient background for headers */
        .header-container {
            background: linear-gradient(135deg, #1e1b4b 0%, #311042 100%);
            padding: 20px 25px;
            border-radius: 12px;
            margin-bottom: 25px;
            border-left: 6px solid #818cf8;
            box-shadow: 0 4px 20px rgba(0,0,0,0.25);
        }
        
        .header-container h2 {
            margin: 0;
            color: #ffffff;
            font-weight: 700;
            font-size: 24px;
            letter-spacing: -0.5px;
        }

        /* Glassmorphic card design */
        .glass-card {
            background: rgba(30, 41, 59, 0.45);
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
            transition: all 0.2s ease-in-out;
        }
        
        .glass-card:hover {
            border-color: rgba(129, 140, 248, 0.3);
            box-shadow: 0 8px 32px 0 rgba(129, 140, 248, 0.1);
        }

        /* Typography sizing & styling */
        h3 {
            font-weight: 600 !important;
            color: #c7d2fe !important;
            margin-top: 15px !important;
            margin-bottom: 15px !important;
        }
        
        h4 {
            font-weight: 550 !important;
            color: #e2e8f0 !important;
            margin-top: 10px !important;
            margin-bottom: 10px !important;
        }

        /* Sidebar styling override */
        section[data-testid="stSidebar"] {
            background-color: #0f172a !important;
            border-right: 1px solid rgba(255,255,255,0.05);
        }

        /* Dynamic buttons custom cursor */
        button, a, select {
            cursor: pointer !important;
        }

        /* Code block style */
        code {
            background-color: rgba(30, 41, 59, 0.8) !important;
            color: #f43f5e !important;
            padding: 2px 6px !important;
            border-radius: 4px !important;
            font-family: 'Courier New', Courier, monospace !important;
            font-size: 13px !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


def initialize_session_state():
    """Seed initial streamlit state flags."""
    if "access_token" not in st.session_state:
        st.session_state.access_token = None
    if "current_user" not in st.session_state:
        st.session_state.current_user = None
    if "last_api_request" not in st.session_state:
        st.session_state.last_api_request = None
    if "last_api_response" not in st.session_state:
        st.session_state.last_api_response = None
    if "editing_listing_id" not in st.session_state:
        st.session_state.editing_listing_id = None


def main():
    # 1. Setup Theme & State
    inject_custom_styles()
    initialize_session_state()

    # Initialize Backend API Client
    api = APIClient()

    # 2. Sidebar Application Identity & User Status
    st.sidebar.markdown(
        """<div style="text-align: center; padding: 15px 0;">
        <h2 style="color: #818cf8; font-weight: 700; margin: 0; letter-spacing: -1px;">🏢 REALTOR AI</h2>
        <p style="font-size: 12px; opacity: 0.6; margin-top: 5px;">FastAPI Backend Demo Center</p>
        </div>""",
        unsafe_allow_html=True
    )

    st.sidebar.markdown("---")

    # Display profile widget in sidebar if logged in
    user = st.session_state.current_user
    if user:
        role_label = user.get("role_code") or "BROKER"
        role_color = "#818cf8" if role_label == "SUPER_ADMIN" else "#10b981" if role_label == "TENANT_ADMIN" else "#f59e0b"
        
        st.sidebar.markdown(
            f"""<div style="background-color:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.05); padding:12px; border-radius:8px; margin-bottom:15px;">
            <p style="font-size:11px; text-transform:uppercase; opacity:0.5; margin:0 0 4px 0;">ACTIVE ACCOUNT</p>
            <p style="font-weight:bold; font-size:14px; margin:0 0 6px 0; color:white;">{user.get('full_name')}</p>
            <span style="background-color:{role_color}; font-size:10px; padding:2px 6px; border-radius:4px; font-weight:bold; color:black;">{role_label}</span>
            <p style="font-size:11px; opacity:0.5; margin:8px 0 0 0;">Tenant ID: {user.get('tenant_id') or 'SYSTEM'}</p>
            </div>""",
            unsafe_allow_html=True
        )

    # 3. Secure Page Navigation Guards
    pages = ["🔑 Auth & Session Manager"]
    if st.session_state.access_token:
        # Unlock dashboard tabs once authenticated
        pages.extend(["🏠 Listings Ingestion", "🔬 RBAC Sandbox", "📜 Live Audit logs"])
    else:
        st.sidebar.warning("🔒 Authenticate to unlock listings and DB audit logs.")

    page = st.sidebar.radio("📁 DEMO MODULES", pages)

    st.sidebar.markdown("---")
    
    # Simple help section in sidebar
    st.sidebar.markdown("### ❓ Getting Started")
    st.sidebar.markdown(
        """
        1. Go to **Auth & Session Manager**
        2. Click a **Quick-Login Preset** (e.g. Broker) to authenticate automatically
        3. Explore the newly unlocked **Listings Ingestion**, **RBAC Sandbox**, and **Live Audit logs** tabs!
        """
    )

    # 4. Render Target Component
    if page == "🔑 Auth & Session Manager":
        render_auth_view(api)
    elif page == "🏠 Listings Ingestion":
        render_listings_view(api)
    elif page == "🔬 RBAC Sandbox":
        render_placeholders_view(api)
    elif page == "📜 Live Audit logs":
        render_audit_view()

    # 5. collapsable Live API Inspector (Extreme Wow Factor for backend developers)
    st.markdown("---")
    with st.expander("📡 DEVELOPER CONSOLE: Under The Hood (Live REST API Trace)", expanded=False):
        col_req, col_resp = st.columns(2)
        
        with col_req:
            st.markdown("#### 📤 Last HTTP Outgoing Request")
            req = st.session_state.get("last_api_request")
            if req:
                st.code(f"{req['method']} {req['url']}")
                st.markdown("**Headers Context:**")
                st.json(req["headers"])
                if req.get("params"):
                    st.markdown("**Query Params:**")
                    st.json(req["params"])
                if req.get("json"):
                    st.markdown("**JSON Payload:**")
                    st.json(req["json"])
            else:
                st.info("No API requests logged yet in this session.")

        with col_resp:
            st.markdown("#### 📥 Last HTTP Incoming Response")
            resp = st.session_state.get("last_api_response")
            if resp:
                status = resp["status_code"]
                status_color = "green" if status < 400 else "red"
                st.markdown(f"**HTTP Status:** :{status_color}[{status} {resp.get('headers', {}).get('server', '')}]")
                st.markdown("**Headers:**")
                st.json(resp.get("headers", {}))
                st.markdown("**JSON Body Payload:**")
                st.json(resp.get("body", {}))
            else:
                st.info("No API responses captured yet.")


if __name__ == "__main__":
    main()
