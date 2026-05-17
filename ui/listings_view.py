"""Listings manager and bulk ingestion panel."""
from __future__ import annotations

import json
import streamlit as st
from ui.api_client import APIClient, APIException


def render_listings_view(api: APIClient):
    """Render the Listings CRUD dashboard and bulk Ingestion panels."""
    st.markdown('<div class="header-container"><h2>🏠 Listing Management & Data Ingestion</h2></div>', unsafe_allow_html=True)

    tab_explore, tab_create, tab_import = st.tabs([
        "🔍 Explore Listings", 
        "➕ Create New Listing", 
        "📥 Bulk Ingestion (JSON/Excel)"
    ])

    with tab_explore:
        render_explore_tab(api)

    with tab_create:
        render_create_tab(api)

    with tab_import:
        render_import_tab(api)


# --- EXPLORE TAB ---
def render_explore_tab(api: APIClient):
    """Display filtering, listings table, editing drawer, and actions."""
    st.markdown("### 🔍 Search and Filter Listings")
    
    # 1. Advanced Filters
    with st.expander("🛠️ Advanced Search Filters", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            keyword = st.text_input("Title / Description Keyword", placeholder="e.g. Căn hộ")
            listing_type = st.selectbox("Listing Type", ["All", "sale", "rent"])
            status = st.selectbox("Listing Status", ["All", "active", "draft", "inactive"])
        with col2:
            property_type = st.text_input("Property Type", placeholder="e.g. apartment, house")
            min_price = st.number_input("Min Price (VND)", min_value=0.0, value=0.0, step=100000000.0)
            max_price = st.number_input("Max Price (VND, 0 for no limit)", min_value=0.0, value=0.0, step=500000000.0)
        with col3:
            min_area = st.number_input("Min Area (m²)", min_value=0.0, value=0.0, step=5.0)
            max_area = st.number_input("Max Area (m², 0 for no limit)", min_value=0.0, value=0.0, step=10.0)
            limit = st.slider("Results Limit", 5, 50, 20)

    # Convert selectbox filters
    filters = {
        "limit": limit,
        "offset": 0,
        "keyword": keyword if keyword else None,
        "listing_type": None if listing_type == "All" else listing_type,
        "status": None if status == "All" else status,
        "property_type": property_type if property_type else None,
        "min_price": min_price if min_price > 0 else None,
        "max_price": max_price if max_price > 0 else None,
        "min_area": min_area if min_area > 0 else None,
        "max_area": max_area if max_area > 0 else None,
    }

    # Fetch listings
    try:
        with st.spinner("Loading listings..."):
            listings_data = api.list_listings(filters)
        items = listings_data.get("items", [])
        total = listings_data.get("total", 0)
        
        st.markdown(f"Found **{total}** listings matching filters. Showing up to {limit} items.")
    except APIException as e:
        st.error(f"Failed to fetch listings: {e.message}")
        return

    # 2. Display Listing Edit Form if active
    if st.session_state.get("editing_listing_id"):
        render_edit_form(api)
        st.markdown("---")

    # 3. Listing Table & Cards
    if not items:
        st.warning("No listings found inside your tenant scope.")
    else:
        # Loop through items and render beautiful cards
        for item in items:
            lid = item["id"]
            title = item["title"]
            price_formatted = format_price(item["price"])
            area = item["area"]
            ltype = item["listing_type"].upper()
            ptype = item["property_type"].title()
            istatus = item["status"]
            address = item.get("address_text") or "N/A"
            owner_id = item.get("owner_user_id") or "System"

            # Color status
            status_color = "#10b981" if istatus == "active" else "#f59e0b" if istatus == "draft" else "#ef4444"

            # Render HTML card
            st.markdown(
                f"""<div class="glass-card" style="margin-bottom: 15px; border-left: 5px solid {status_color};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <h4 style="margin:0; color:#a5b4fc;">{title} (ID: #{lid})</h4>
                    <span style="background-color:{status_color}; font-size:11px; padding:2px 8px; border-radius:4px; font-weight:bold; color:black;">{istatus.upper()}</span>
                </div>
                <div style="margin-top:10px; font-size:13px; display:grid; grid-template-columns: repeat(4, 1fr); gap:10px;">
                    <div>💰 Price: <span style="font-weight:bold; color:#10b981;">{price_formatted}</span></div>
                    <div>📐 Area: <strong>{area} m²</strong></div>
                    <div>🏷️ Type: <strong>{ltype} ({ptype})</strong></div>
                    <div>👤 Owner ID: <strong>{owner_id}</strong></div>
                </div>
                <div style="margin-top:8px; font-size:12px; opacity:0.8;">📍 Address: {address}</div>
                </div>""",
                unsafe_allow_html=True
            )

            # Interactive action buttons
            col_act1, col_act2, col_act3, col_act4 = st.columns([1, 1, 1, 3])
            with col_act1:
                if st.button("✏️ Edit", key=f"edit_btn_{lid}", use_container_width=True):
                    st.session_state.editing_listing_id = lid
                    st.rerun()
            with col_act2:
                # Cycle status between active, draft, inactive
                next_status = "active" if istatus != "active" else "draft"
                if st.button(f"🔄 Toggle Status", key=f"status_btn_{lid}", use_container_width=True):
                    try:
                        api.update_listing_status(lid, next_status)
                        st.success(f"Updated listing #{lid} to {next_status}!")
                        st.rerun()
                    except APIException as e:
                        st.error(f"Cannot update status: {e.message}")
            with col_act3:
                if st.button("🗑️ Delete", key=f"del_btn_{lid}", use_container_width=True):
                    try:
                        api.delete_listing(lid)
                        st.success(f"Soft-deleted listing #{lid}!")
                        st.rerun()
                    except APIException as e:
                        st.error(f"Cannot delete: {e.message}")
            with col_act4:
                st.write("") # placeholder to align grid


# --- EDIT DRAWER ---
def render_edit_form(api: APIClient):
    """Draws an inline editing panel when edit button is clicked."""
    lid = st.session_state.editing_listing_id
    st.markdown(f"#### ✏️ Modify Listing (ID: #{lid})")
    
    # Load current data
    try:
        listing = api.get_listing(lid)
    except APIException as e:
        st.error(f"Cannot load listing details: {e.message}")
        st.session_state.editing_listing_id = None
        return

    with st.form("edit_form"):
        title = st.text_input("Title", value=listing["title"])
        description = st.text_area("Description", value=listing.get("description") or "")
        col1, col2 = st.columns(2)
        with col1:
            price = st.number_input("Price (VND)", value=float(listing["price"]), min_value=0.0, step=10000000.0)
            listing_type = st.text_input("Listing Type", value=listing["listing_type"])
            status = st.selectbox("Status", ["draft", "active", "inactive"], index=["draft", "active", "inactive"].index(listing["status"]))
        with col2:
            area = st.number_input("Area (m²)", value=float(listing["area"]), min_value=0.0, step=1.0)
            property_type = st.text_input("Property Type", value=listing["property_type"])
            address_text = st.text_input("Address text", value=listing.get("address_text") or "")
        
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            save = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
        with btn_col2:
            cancel = st.form_submit_button("Cancel / Close", use_container_width=True)

        if save:
            try:
                payload = {
                    "title": title,
                    "description": description if description else None,
                    "price": price,
                    "area": area,
                    "listing_type": listing_type,
                    "property_type": property_type,
                    "status": status,
                    "address_text": address_text if address_text else None,
                }
                api.update_listing(lid, payload)
                st.success("Listing saved successfully!")
                st.session_state.editing_listing_id = None
                st.rerun()
            except APIException as e:
                st.error(f"Failed to save: {e.message}")

        if cancel:
            st.session_state.editing_listing_id = None
            st.rerun()


# --- CREATE TAB ---
def render_create_tab(api: APIClient):
    """Render listing creation form."""
    st.markdown("### ➕ Create a Brand New Property Listing")
    
    current_user = st.session_state.get("current_user", {})
    user_id = current_user.get("id")

    with st.form("create_listing_form"):
        title = st.text_input("Listing Title *", placeholder="e.g. Căn hộ cao cấp Goldview Quận 4")
        description = st.text_area("Detailed Description", placeholder="Describe the rooms, view, facilities...")
        
        col1, col2 = st.columns(2)
        with col1:
            price = st.number_input("Price (VND) *", min_value=0.0, value=1500000000.0, step=50000000.0)
            listing_type = st.selectbox("Listing Type *", ["sale", "rent"])
            status = st.selectbox("Initial Status", ["draft", "active", "inactive"])
        with col2:
            area = st.number_input("Area (m²) *", min_value=0.0, value=75.0, step=5.0)
            property_type = st.selectbox("Property Type *", ["apartment", "house", "villa", "land", "office"])
            address_text = st.text_input("Full Address text", placeholder="e.g. 346 Bến Vân Đồn, Quận 4, TP.HCM")

        tags_raw = st.text_input("Tags (comma separated)", placeholder="premium, riverview, district4")
        owner_id = st.number_input("Owner User ID (System Assign)", min_value=1, value=int(user_id) if user_id else 1, step=1)

        submit = st.form_submit_button("Publish Listing", type="primary", use_container_width=True)

        if submit:
            if not title:
                st.error("Title is a required field.")
            else:
                try:
                    payload = {
                        "title": title,
                        "description": description if description else None,
                        "price": price,
                        "area": area,
                        "listing_type": listing_type,
                        "property_type": property_type,
                        "status": status,
                        "address_text": address_text if address_text else None,
                        "owner_user_id": owner_id,
                        "tags": [t.strip() for t in tags_raw.split(",") if t.strip()] if tags_raw else [],
                    }
                    api.create_listing(payload)
                    st.success("🎉 Property Listing created successfully!")
                except APIException as e:
                    st.error(f"Failed to create listing: {e.message}")


# --- IMPORT TAB ---
def render_import_tab(api: APIClient):
    """Excel and JSON bulk ingestion controls."""
    st.markdown("### 📥 Bulk Listing Ingestion System")
    st.markdown("Easily ingest listings from external crawl crawlers or spreadsheets in bulk.")

    col_j, col_e = st.columns(2)

    # 1. JSON Import Form
    with col_j:
        st.markdown("#### 📄 Ingest via JSON Payload")
        default_json = [
            {
                "title": "Căn hộ Masteri Thảo Điền 2PN",
                "description": "View hồ bơi thoáng mát, nội thất cao cấp",
                "price": 3800000000,
                "area": 72,
                "listing_type": "sale",
                "property_type": "apartment",
                "status": "active",
                "address_text": "Thảo Điền, Quận 2, TP.HCM",
                "tags": ["masteri", "district2"]
            }
        ]
        json_input = st.text_area("JSON Array of Listings", value=json.dumps(default_json, indent=2, ensure_ascii=False), height=250)
        source_type_j = st.text_input("Source Identifier (JSON)", value="crawl")
        replace_j = st.checkbox("Replace existing matching source_ref (JSON)", value=False)
        
        if st.button("Trigger JSON Import", type="primary", use_container_width=True):
            try:
                raw_items = json.loads(json_input)
                if not isinstance(raw_items, list):
                    st.error("JSON payload must be a list (array) of listings.")
                else:
                    with st.spinner("Ingesting JSON data..."):
                        res = api.import_listings_json(raw_items, source_type_j, replace_j)
                    st.success(f"🟢 **Success!** Imported {res['success_rows']} rows. Skipped: {res['skipped_rows']}. Failed: {res['failed_rows']}.")
                    st.session_state.last_job_id = res["job"]["id"]
            except json.JSONDecodeError:
                st.error("Invalid JSON format. Please check syntax.")
            except APIException as e:
                st.error(f"Import failed: {e.message}")

    # 2. Excel Import Form
    with col_e:
        st.markdown("#### 📊 Ingest via Excel Spreadsheet")
        excel_file = st.file_uploader("Upload Excel File (.xlsx)", type=["xlsx"])
        source_type_e = st.text_input("Source Identifier (Excel)", value="excel-upload")
        sheet_name = st.text_input("Sheet Name (optional, defaults to first sheet)")
        replace_e = st.checkbox("Replace existing matching source_ref (Excel)", value=False)

        if st.button("Trigger Excel Import", type="primary", use_container_width=True):
            if not excel_file:
                st.error("Please upload an Excel spreadsheet first.")
            else:
                try:
                    with st.spinner("Uploading and analyzing spreadsheet..."):
                        file_bytes = excel_file.read()
                        res = api.import_listings_excel(
                            file_bytes=file_bytes,
                            filename=excel_file.name,
                            source_type=source_type_e,
                            replace_existing=replace_e,
                            sheet_name=sheet_name if sheet_name else None
                        )
                    st.success(f"🟢 **Success!** Spreadsheet processed. Success rows: {res['success_rows']}. Failed: {res['failed_rows']}.")
                    st.session_state.last_job_id = res["job"]["id"]
                except APIException as e:
                    st.error(f"Spreadsheet Ingestion failed: {e.message}")

    st.markdown("---")

    # 3. Import Jobs Log Visualizer
    st.markdown("### 📋 Tenant Import Jobs Log")
    st.markdown("Showing trace of recently scheduled bulk ingestion jobs for this tenant:")

    try:
        jobs = api.list_import_jobs()
        if not jobs:
            st.warning("No import jobs recorded yet.")
        else:
            # Build clean table
            job_html = """
            <table style="width:100%; border-collapse: collapse; text-align: left; font-size: 13px;">
                <thead>
                    <tr style="border-bottom: 2px solid rgba(255,255,255,0.1); height: 35px;">
                        <th style="padding-left:8px;">Job ID</th>
                        <th>Source</th>
                        <th>Status</th>
                        <th>Total Rows</th>
                        <th>Success</th>
                        <th>Failed</th>
                        <th>Created At</th>
                        <th>Detail Log</th>
                    </tr>
                </thead>
                <tbody>
            """
            for j in jobs:
                jid = j["id"]
                jsource = j["source_type"]
                jstatus = j["status"]
                jtotal = j["total_rows"]
                jsuccess = j["success_rows"]
                jfailed = j["failed_rows"]
                jdate = j["created_at"][:19].replace("T", " ")

                status_badge = (
                    f'<span style="background-color:#10b981; color:black; font-weight:bold; padding:2px 6px; border-radius:4px; font-size:10px;">{jstatus.upper()}</span>'
                    if jstatus == "completed"
                    else f'<span style="background-color:#ef4444; font-weight:bold; padding:2px 6px; border-radius:4px; font-size:10px;">{jstatus.upper()}</span>'
                    if jstatus == "failed"
                    else f'<span style="background-color:#f59e0b; color:black; font-weight:bold; padding:2px 6px; border-radius:4px; font-size:10px;">{jstatus.upper()}</span>'
                )

                job_html += f"""
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.05); height: 32px;">
                        <td style="padding-left:8px; font-weight:bold; color:#a5b4fc;">#{jid}</td>
                        <td>{jsource}</td>
                        <td>{status_badge}</td>
                        <td>{jtotal}</td>
                        <td style="color:#10b981; font-weight:bold;">{jsuccess}</td>
                        <td style="color:#ef4444; font-weight:bold;">{jfailed}</td>
                        <td>{jdate}</td>
                        <td><a href="?job_id={jid}" target="_self" style="color:#818cf8; text-decoration:none; font-weight:bold;">View Log</a></td>
                    </tr>
                """
            job_html += "</tbody></table>"
            st.markdown(job_html, unsafe_allow_html=True)
            
            # Interactive Job Detail Drawer
            st.markdown("#### 🔍 Load Job Row-by-Row Log Details")
            job_id_input = st.number_input("Enter Job ID to load details:", min_value=1, value=st.session_state.get("last_job_id", 1), step=1)
            
            if st.button("Query Job Details"):
                try:
                    job_details = api.get_import_job(job_id_input)
                    st.markdown(f"**Job #{job_id_input} Status Details:**")
                    st.json(job_details)
                except APIException as e:
                    st.error(f"Cannot load job logs: {e.message}")

    except APIException as e:
        st.error(f"Cannot load import jobs: {e.message}")


# --- HELPERS ---
def format_price(price: float) -> str:
    """Format Price into Billion / Million VND."""
    if price >= 1000000000:
        return f"{price / 1000000000:.2f} Billion VND"
    elif price >= 1000000:
        return f"{price / 1000000:.1f} Million VND"
    else:
        return f"{price:,.0f} VND"
