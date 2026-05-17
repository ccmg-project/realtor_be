"""Auth and RBAC panel for the Streamlit UI."""
from __future__ import annotations

import streamlit as st
from ui.api_client import APIClient, APIException


def render_auth_view(api: APIClient):
    """Render Login, Registration, and User Profile / Permissions context."""
    st.markdown('<div class="header-container"><h2>🔑 User Session & Access Control (RBAC)</h2></div>', unsafe_allow_html=True)

    # 1. Check if user is logged in
    if not st.session_state.get("access_token"):
        render_logged_out_view(api)
    else:
        render_logged_in_view(api)


def render_logged_out_view(api: APIClient):
    """Displays login options and account setup."""
    st.info("💡 **Welcome to Realtor AI Copilot!** Please select a quick-login preset below or enter credentials to start testing.")

    # A. Quick-Login Preset Buttons (Wow effect for fast QA testing)
    st.markdown("### ⚡ Quick-Login Presets")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """<div style="background-color:rgba(129, 140, 248, 0.1); padding: 15px; border-radius:10px; border:1px solid rgba(129, 140, 248, 0.2); text-align:center;">
            <p style="font-weight:bold; margin-bottom:5px; color:#818cf8;">🔴 SUPER_ADMIN</p>
            <p style="font-size:12px; margin-bottom:10px; opacity:0.8;">Full platform management</p>
            </div>""",
            unsafe_allow_html=True
        )
        if st.button("Log In as Super Admin", type="primary", use_container_width=True):
            quick_login(api, "admin@realtor.ai", "sample-password")

    with col2:
        st.markdown(
            """<div style="background-color:rgba(16, 185, 129, 0.1); padding: 15px; border-radius:10px; border:1px solid rgba(16, 185, 129, 0.2); text-align:center;">
            <p style="font-weight:bold; margin-bottom:5px; color:#10b981;">🟢 TENANT_ADMIN</p>
            <p style="font-size:12px; margin-bottom:10px; opacity:0.8;">Manage tenant properties & users</p>
            </div>""",
            unsafe_allow_html=True
        )
        if st.button("Log In as Tenant Admin", use_container_width=True):
            quick_login(api, "tenantadmin@realtor.ai", "sample-password")

    with col3:
        st.markdown(
            """<div style="background-color:rgba(245, 158, 11, 0.1); padding: 15px; border-radius:10px; border:1px solid rgba(245, 158, 11, 0.2); text-align:center;">
            <p style="font-weight:bold; margin-bottom:5px; color:#f59e0b;">🟡 BROKER</p>
            <p style="font-size:12px; margin-bottom:10px; opacity:0.8;">Create and manage listings</p>
            </div>""",
            unsafe_allow_html=True
        )
        if st.button("Log In as Broker A", use_container_width=True):
            quick_login(api, "broker@realtor.ai", "sample-password")

    st.markdown("---")

    # B. Manual Auth Forms
    tab1, tab2 = st.tabs(["🔑 Manual Login", "📝 Create User Account"])

    with tab1:
        with st.form("login_form"):
            email = st.text_input("Email address", placeholder="e.g. broker@realtor.ai")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submit = st.form_submit_button("Authenticate Session", use_container_width=True)

            if submit:
                if not email or not password:
                    st.error("Please enter both email and password.")
                else:
                    try:
                        with st.spinner("Verifying credentials..."):
                            api.login(email, password)
                        st.success("Successfully logged in!")
                        st.rerun()
                    except APIException as e:
                        st.error(f"Authentication Failed: {e.message}")

    with tab2:
        with st.form("register_form"):
            reg_name = st.text_input("Full Name", placeholder="John Doe")
            reg_email = st.text_input("Email", placeholder="john@company.com")
            reg_pwd = st.text_input("Password (min 8 chars)", type="password", placeholder="••••••••")
            reg_submit = st.form_submit_button("Register New User", use_container_width=True)

            if reg_submit:
                if not reg_name or not reg_email or not reg_pwd:
                    st.error("All fields are required.")
                elif len(reg_pwd) < 8:
                    st.error("Password must be at least 8 characters long.")
                else:
                    try:
                        with st.spinner("Creating account..."):
                            user_data = api.register(reg_email, reg_pwd, reg_name)
                        st.success(f"Success! Account created for {user_data['user']['email']}. You can now log in.")
                    except APIException as e:
                        st.error(f"Registration Failed: {e.message}")


def quick_login(api: APIClient, email: str, secret: str):
    """Convenience wrapper for fast role switching."""
    try:
        api.login(email, secret)
        st.success(f"Successfully authenticated as {email}!")
        st.rerun()
    except APIException as e:
        st.error(f"Login failed: {e.message}")


def render_logged_in_view(api: APIClient):
    """Displays active user details and permission verification tools."""
    user = st.session_state.current_user
    
    # Grid for profile details
    col_prof, col_act = st.columns([2, 1])

    with col_prof:
        st.markdown(
            f"""<div class="glass-card">
            <h4>👤 Logged In User Profile</h4>
            <table style="width:100%; border-collapse: collapse; font-size:14px; margin-top:10px;">
                <tr>
                    <td style="padding: 6px 0; font-weight: bold; width: 35%;">Display Name:</td>
                    <td style="padding: 6px 0; color:#818cf8; font-weight: bold;">{user.get('full_name')}</td>
                </tr>
                <tr>
                    <td style="padding: 6px 0; font-weight: bold;">Email Address:</td>
                    <td style="padding: 6px 0;">{user.get('email')}</td>
                </tr>
                <tr>
                    <td style="padding: 6px 0; font-weight: bold;">Role Code:</td>
                    <td style="padding: 6px 0;"><span style="background-color:#4f46e5; padding: 2px 8px; border-radius: 4px; font-size:11px; font-weight: bold;">{user.get('role_code') or 'None'}</span></td>
                </tr>
                <tr>
                    <td style="padding: 6px 0; font-weight: bold;">Tenant ID Scope:</td>
                    <td style="padding: 6px 0;">{user.get('tenant_id') or 'SYSTEM_SCOPE (None)'}</td>
                </tr>
                <tr>
                    <td style="padding: 6px 0; font-weight: bold;">User Status:</td>
                    <td style="padding: 6px 0;"><span style="color:#10b981; font-weight:bold;">{user.get('status')}</span></td>
                </tr>
            </table>
            </div>""",
            unsafe_allow_html=True
        )

    with col_act:
        st.markdown("<h4>Session Control</h4>", unsafe_allow_html=True)
        # Verify button
        if st.button("🔄 Sync Profile Details", use_container_width=True):
            try:
                user_updated = api.get_me()
                st.session_state.current_user = user_updated
                st.success("Profile synced!")
                st.rerun()
            except APIException as e:
                st.error(e.message)

        if st.button("🚪 Terminate Session (Logout)", type="primary", use_container_width=True):
            api.logout()
            st.success("Session closed!")
            st.rerun()

    st.markdown("---")

    # Granular Permissions Table
    st.markdown("### 🔑 Granular Permissions Context")
    
    # Load full permission list via roles/me API
    with st.spinner("Fetching permissions matrix..."):
        try:
            role_ctx = api.get_my_role()
            permissions_list = role_ctx.get("permissions", [])
        except Exception:
            permissions_list = user.get("permissions", [])

    if not permissions_list:
        st.warning("⚠️ No active permissions assigned to this role context.")
    else:
        st.info(f"This session contains **{len(permissions_list)}** active permission scopes granted by the RBAC matrix.")
        
        # Format as table
        perm_html = """
        <table style="width:100%; border-collapse: collapse; text-align: left; font-size: 13px;">
            <thead>
                <tr style="border-bottom: 2px solid rgba(255,255,255,0.1); height: 35px;">
                    <th style="padding-left: 8px;">Resource Scope</th>
                    <th>Action</th>
                    <th>Permission Token</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
        """
        for i, p in enumerate(permissions_list):
            bg = "rgba(255, 255, 255, 0.02)" if i % 2 == 0 else "transparent"
            perm_html += f"""
                <tr style="background-color: {bg}; border-bottom: 1px solid rgba(255,255,255,0.05); height: 32px;">
                    <td style="padding-left: 8px; font-weight: 500; color: #a5b4fc;">{p.get('resource')}</td>
                    <td><span style="color:#f59e0b; font-weight:600;">{p.get('action').upper()}</span></td>
                    <td><code>{p.get('code')}</code></td>
                    <td><span style="color:#10b981; font-weight:bold;">✔ ALLOWED</span></td>
                </tr>
            """
        perm_html += "</tbody></table>"
        st.markdown(perm_html, unsafe_allow_html=True)

    st.markdown("---")

    # Interactive RBAC Debugger
    st.markdown("### 🛠 Live RBAC & Ownership Guard Debugger")
    st.markdown("Test the backend authorization guards immediately with your current session token:")

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.markdown("#### 🚫 Granular Permission Guard")
        st.markdown("Calls the demo endpoint `/auth/me/permission-check` which requires the `user.manage` or `user.read` permission.")
        if st.button("Trigger Permission Check"):
            try:
                res = api.check_permission()
                st.success(f"🟢 **Access Granted:** {res.get('message')}")
            except APIException as e:
                st.error(f"🔴 **Access Denied (403):** {e.message}")

    with col_g2:
        st.markdown("#### 🏷 Resource Ownership Guard")
        st.markdown("Calls the demo endpoint `/auth/me/owner-check` comparing your user ID against the target owner ID. Only owners or Admins are allowed.")
        owner_id = st.number_input("Target Owner User ID", min_value=1, value=int(user.get("id", 1)), step=1)
        if st.button("Trigger Ownership Check"):
            try:
                res = api.check_owner(owner_id)
                st.success(f"🟢 **Access Granted:** {res.get('message')}")
            except APIException as e:
                st.error(f"🔴 **Access Denied (403):** {e.message}")
