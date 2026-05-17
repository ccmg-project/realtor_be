"""Interactive RBAC test panel for placeholder routes."""
from __future__ import annotations

import streamlit as st
from ui.api_client import APIClient, APIException


def render_placeholders_view(api: APIClient):
    """Renders visual verification cards for the Client, Search, and Chat placeholder endpoints."""
    st.markdown('<div class="header-container"><h2>🔬 Interactive RBAC Access Panel</h2></div>', unsafe_allow_html=True)
    st.markdown(
        """This dashboard lets you test role permissions instantly. 
        Backend endpoints are protected by role-based guards. Click a button below to trigger live API requests 
        and see if your active session token is authorized."""
    )

    col1, col2, col3 = st.columns(3)

    # 1. Client Service RBAC
    with col1:
        st.markdown(
            """<div class="glass-card" style="border-top: 4px solid #3b82f6;">
            <h4>👥 Client Directory</h4>
            <p style="font-size:12px; opacity:0.8; height:50px;">Requires client.read, client.create, or client.delete scopes.</p>
            </div>""",
            unsafe_allow_html=True
        )
        
        # Test Buttons
        st.markdown("**Test operations:**")
        if st.button("List Clients (READ)", key="client_read_btn", use_container_width=True):
            trigger_rbac_test(api.list_clients)
        if st.button("Create Client (CREATE)", key="client_create_btn", use_container_width=True):
            trigger_rbac_test(api.create_client)
        if st.button("Delete Client (DELETE)", key="client_delete_btn", use_container_width=True):
            # Let's call update/delete on listing/client
            # In client.py delete_client takes listing/client_id, let's call it with 1
            trigger_rbac_test(lambda: api.request("DELETE", "/clients/1"))

    # 2. Listing Search Service
    with col2:
        st.markdown(
            """<div class="glass-card" style="border-top: 4px solid #10b981;">
            <h4>🔍 AI Smart Search</h4>
            <p style="font-size:12px; opacity:0.8; height:50px;">Requires search.read or search.create scopes.</p>
            </div>""",
            unsafe_allow_html=True
        )
        
        st.markdown("**Test operations:**")
        if st.button("Search Listings (READ)", key="search_read_btn", use_container_width=True):
            trigger_rbac_test(api.search_listings)
        if st.button("Log Search feedback (CREATE)", key="search_create_btn", use_container_width=True):
            trigger_rbac_test(api.create_search_query)

    # 3. Chat Session Service
    with col3:
        st.markdown(
            """<div class="glass-card" style="border-top: 4px solid #f59e0b;">
            <h4>💬 AI Chat Copilot</h4>
            <p style="font-size:12px; opacity:0.8; height:50px;">Requires chat.read or chat.create scopes.</p>
            </div>""",
            unsafe_allow_html=True
        )
        
        st.markdown("**Test operations:**")
        if st.button("Read Chat Sessions (READ)", key="chat_read_btn", use_container_width=True):
            trigger_rbac_test(api.list_chat_sessions)
        if st.button("Send Chat Message (CREATE)", key="chat_create_btn", use_container_width=True):
            trigger_rbac_test(api.create_chat_message)


def trigger_rbac_test(api_call_callable):
    """Executes the API call and shows beautiful color coded feedback."""
    try:
        res = api_call_callable()
        message = res.get("data", {}).get("message") or res.get("message") or str(res)
        st.markdown(
            f"""<div style="background-color:rgba(16, 185, 129, 0.1); padding: 12px; border-radius:6px; border:1px solid rgba(16, 185, 129, 0.2); font-size:13px; margin-top:10px;">
            <strong style="color:#10b981;">✔ 200 Access Granted:</strong><br>{message}
            </div>""",
            unsafe_allow_html=True
        )
    except APIException as e:
        status = e.status_code
        msg = e.message
        st.markdown(
            f"""<div style="background-color:rgba(239, 68, 68, 0.1); padding: 12px; border-radius:6px; border:1px solid rgba(239, 68, 68, 0.2); font-size:13px; margin-top:10px;">
            <strong style="color:#ef4444;">✖ {status} Access Denied:</strong><br>{msg}
            </div>""",
            unsafe_allow_html=True
        )
