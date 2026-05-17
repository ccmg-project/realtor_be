"""Real-time Audit Trail dashboard connecting directly to the DB."""
from __future__ import annotations

import streamlit as st
from sqlalchemy import select
from app.database.session import SessionLocal
from app.models.audit import AuditLog
from app.models.user import User


def render_audit_view():
    """Render the live Audit Log viewer by querying PostgreSQL database directly."""
    st.markdown('<div class="header-container"><h2>📜 Real-time Database Audit Trail</h2></div>', unsafe_allow_html=True)
    st.markdown("This panel connects directly to the system database using SQLAlchemy to pull structural audit records (`AuditLog`).")

    user = st.session_state.get("current_user", {})
    tenant_id = user.get("tenant_id")

    # Toggle to view system-wide logs (Super Admins only)
    is_super = user.get("role_code") == "SUPER_ADMIN"
    
    view_all = False
    if is_super:
        view_all = st.checkbox("🌐 View System-Wide Logs (Super Admin Bypass Tenant Scope)", value=True)

    # 1. Fetch Audit Logs
    try:
        with st.spinner("Quering postgresql audit logs..."):
            session = SessionLocal()
            try:
                stmt = select(AuditLog)
                if not view_all and tenant_id:
                    stmt = stmt.where(AuditLog.tenant_id == tenant_id)
                
                # Fetch recent logs
                stmt = stmt.order_by(AuditLog.created_at.desc()).limit(30)
                logs = session.scalars(stmt).all()
            finally:
                session.close()
    except Exception as e:
        st.error(f"🔴 **Database Connection Error:** Cannot query audit logs table. Please check if your PostgreSQL database is running. Detail: {str(e)}")
        return

    if not logs:
        st.info("No structural audit logs found in the DB. Try creating, editing, or status-toggling listings to generate audit traces instantly!")
        return

    st.success(f"Successfully loaded the last **{len(logs)}** audit events from `audit_logs` table.")

    # 2. Render Chronological Feed
    for idx, log in enumerate(logs):
        log_id = log.id
        action = log.action
        res_type = log.resource_type
        res_id = log.resource_id
        actor_id = log.actor_user_id or "System"
        created = log.created_at.strftime("%Y-%m-%d %H:%M:%S")
        
        # Resolve actor name if possible from session cache
        actor_email = f"User #{actor_id}"
        if actor_id != "System":
            try:
                session = SessionLocal()
                try:
                    actor_obj = session.get(User, actor_id)
                    if actor_obj:
                        actor_email = actor_obj.email
                finally:
                    session.close()
            except Exception:
                pass

        # Color-coded action name
        action_color = "#ef4444" if "deleted" in action else "#f59e0b" if "updated" in action or "changed" in action else "#10b981"

        # Show log summary inside an expander
        with st.expander(f"🕒 [{created}]  {action.upper()} on {res_type} #{res_id} by {actor_email}", expanded=(idx == 0)):
            col_meta, col_diff = st.columns([1, 3])
            
            with col_meta:
                st.markdown(
                    f"""<div style="background-color:rgba(255,255,255,0.02); padding:10px; border-radius:6px; border:1px solid rgba(255,255,255,0.05); font-size:12px;">
                    <strong>Event Details:</strong><br>
                    • Log ID: <code>#{log_id}</code><br>
                    • Action: <span style="color:{action_color}; font-weight:bold;">{action}</span><br>
                    • Resource: <code>{res_type}</code><br>
                    • Target ID: <code>{res_id}</code><br>
                    • Tenant Scope: <code>{log.tenant_id or 'None'}</code><br>
                    • Actor: <code>{actor_email}</code>
                    </div>""",
                    unsafe_allow_html=True
                )

            with col_diff:
                st.markdown("<strong>Before vs After JSON Diff:</strong>", unsafe_allow_html=True)
                
                # Check if we have state snapshots
                before = log.before_json
                after = log.after_json
                
                if not before and not after:
                    st.info("No before/after details available for this log type.")
                else:
                    diff_col1, diff_col2 = st.columns(2)
                    with diff_col1:
                        st.caption("🔴 State BEFORE Change")
                        st.json(before if before else {})
                    with diff_col2:
                        st.caption("🟢 State AFTER Change")
                        st.json(after if after else {})
