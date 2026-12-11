"""Rewind - Database Time Machine & Recovery System (Streamlit GUI).
Users log in with their ORACLE credentials, so every change is attributed to the real DB user.
Run:  streamlit run app.py
"""
import oracledb
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Rewind • Database Time Machine",
    page_icon=":material/history:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

S = "rewind"  # schema name

PAGES_BY_ROLE = {
    "ADMIN": [
        "Admin Dashboard",
        "Database Activity Timeline",
        "Change History",
        "Before vs After",
        "Record Recovery",
        "Suspicious Activity",
        "User Activity & Audit Logs",
        "Activity Report",
        "Department History",
        "Simulate Changes",
    ],
    "AUDITOR": [
        "Admin Dashboard",
        "Database Activity Timeline",
        "Change History",
        "Before vs After",
        "Suspicious Activity",
        "User Activity & Audit Logs",
        "Activity Report",
        "Department History",
    ],
    "HR": ["Simulate Changes"],
    "NONE": ["Simulate Changes"],
}

PAGE_ICONS = {
    "Admin Dashboard": ":material/dashboard:",
    "Database Activity Timeline": ":material/timeline:",
    "Change History": ":material/manage_history:",
    "Before vs After": ":material/compare:",
    "Record Recovery": ":material/restore:",
    "Suspicious Activity": ":material/security:",
    "User Activity & Audit Logs": ":material/receipt_long:",
    "Activity Report": ":material/summarize:",
    "Department History": ":material/apartment:",
    "Simulate Changes": ":material/tune:",
}


def inject_custom_css():
    st.markdown(
        """
        <style>
            /* Monochrome Black & White Theme */
            .stApp {
                background-color: #ffffff;
                color: #09090b;
            }
            /* Hide sidebar by default for clean top-nav layout */
            section[data-testid="stSidebar"],
            button[data-testid="collapsedControl"] {
                display: none !important;
            }
            /* Clear Streamlit's top toolbar so session bar never clips */
            .block-container {
                padding-top: 3.35rem;
                padding-bottom: 2.5rem;
                max-width: 1440px;
            }
            /* Allow segmented control tabs to wrap cleanly instead of clipping */
            div[data-testid="stSegmentedControl"] > div {
                flex-wrap: wrap !important;
                gap: 0.35rem !important;
            }
            div[data-testid="stSegmentedControl"] button {
                border-radius: 7px !important;
                padding: 0.3rem 0.65rem !important;
                font-size: 0.82rem !important;
            }
            .rewind-header {
                background: #09090b;
                color: #ffffff;
                padding: 1.2rem 1.5rem;
                border-radius: 10px;
                margin-top: 0.35rem;
                margin-bottom: 1rem;
                border: 1px solid #27272a;
            }
            .rewind-header h1 {
                margin: 0;
                font-size: 1.5rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                color: #ffffff;
            }
            .rewind-header p {
                margin: 0.3rem 0 0 0;
                color: #a1a1aa;
                font-size: 0.88rem;
            }
            .session-strip {
                background: #fafafa;
                border: 1px solid #e4e4e7;
                border-radius: 10px;
                padding: 0.7rem 1rem;
                margin-bottom: 0.75rem;
                display: flex;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 0.75rem;
            }
            .brand-tag {
                font-weight: 800;
                letter-spacing: 0.08em;
                font-size: 0.95rem;
                color: #09090b;
            }
            .meta-chip {
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                background: #ffffff;
                border: 1px solid #e4e4e7;
                color: #18181b;
                padding: 0.22rem 0.65rem;
                border-radius: 6px;
                font-size: 0.78rem;
                font-weight: 600;
            }
            .role-chip {
                background: #09090b;
                color: #ffffff;
                border-color: #09090b;
                letter-spacing: 0.05em;
            }
            div[data-testid="stMetric"] {
                background: #fafafa;
                border: 1px solid #e4e4e7;
                border-radius: 10px;
                padding: 0.85rem 1rem;
            }
            div[data-testid="stMetricValue"] {
                color: #09090b;
                font-weight: 700;
            }
            button[kind="primary"], div[data-testid="stFormSubmitButton"] button[kind="primary"] {
                background-color: #09090b !important;
                color: #ffffff !important;
                border: 1px solid #09090b !important;
            }
            button[kind="primary"]:hover, div[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
                background-color: #27272a !important;
                border-color: #27272a !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_banner(title: str, subtitle: str):
    st.markdown(
        f"""
        <div class="rewind-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def top_navigation(allowed_pages: list[str], user: str, role: str, dsn: str, conn):
    st.markdown(
        f"""
        <div class="session-strip">
            <div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;">
                <span class="brand-tag">REWIND</span>
                <span class="meta-chip">USER: {user}</span>
                <span class="meta-chip role-chip">ROLE: {role}</span>
                {f'<span class="meta-chip">DSN: {dsn}</span>' if dsn else ''}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_col, logout_col = st.columns([9.8, 1.2], vertical_alignment="center")
    with nav_col:
        formatted = [f"{PAGE_ICONS.get(p, '')} {p}".strip() for p in allowed_pages]
        label_to_page = dict(zip(formatted, allowed_pages))

        current_page = st.session_state.get("active_page", allowed_pages[0])
        if current_page not in allowed_pages:
            current_page = allowed_pages[0]

        if hasattr(st, "segmented_control"):
            selected_label = st.segmented_control(
                "Screens",
                options=formatted,
                default=f"{PAGE_ICONS.get(current_page, '')} {current_page}".strip(),
                label_visibility="collapsed",
                key="top_nav_segmented",
            )
            selected_page = label_to_page.get(selected_label, current_page)
        else:
            selected_page = st.selectbox(
                "Select Screen",
                options=allowed_pages,
                index=allowed_pages.index(current_page),
                format_func=lambda p: f"{PAGE_ICONS.get(p, '')} {p}".strip(),
                label_visibility="collapsed",
                key="top_nav_select",
            )
        st.session_state["active_page"] = selected_page

    with logout_col:
        if st.button("Logout", icon=":material/logout:", use_container_width=True):
            try:
                conn.close()
            finally:
                st.session_state.clear()
                st.rerun()

    st.markdown("<div style='margin-bottom:0.35rem;'></div>", unsafe_allow_html=True)
    return selected_page


# ---------------------------------------------------------------- helpers
def query(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params or {})
        cols = [c[0].lower() for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)


def db_error(e):
    err = e.args[0] if getattr(e, "args", None) else e
    st.error(f"Oracle Error: {getattr(err, 'message', str(err))}", icon=":material/error:")


def validate_date_range(date_range, empty_msg="Please select both start date and end date."):
    if not isinstance(date_range, (list, tuple)) or len(date_range) != 2:
        st.info(empty_msg, icon=":material/info:")
        return None
    start_date, end_date = date_range
    if start_date > end_date:
        st.error("Invalid date range: Start date cannot be after end date.", icon=":material/warning:")
        return None
    return start_date, end_date


def login():
    inject_custom_css()
    _, center, _ = st.columns([1, 1.35, 1])
    with center:
        page_banner(
            "Rewind • Database Time Machine",
            "Authenticate with your Oracle database credentials so every audit entry and recovery is attributed to your real DB account.",
        )
        with st.container(border=True):
            st.subheader("Database Sign In")
            with st.form("login"):
                dsn = st.text_input("DSN / Connection String", "localhost:1521/XEPDB1")
                user = st.text_input("Oracle Username", "rw_admin")
                pwd = st.text_input("Oracle Password", type="password")
                submitted = st.form_submit_button(
                    "Connect to Database",
                    icon=":material/login:",
                    use_container_width=True,
                    type="primary",
                )
                if submitted:
                    if not user.strip() or not pwd or not dsn.strip():
                        st.warning("Please enter DSN, username, and password.", icon=":material/warning:")
                    else:
                        try:
                            with st.spinner("Connecting to Oracle..."):
                                conn = oracledb.connect(user=user.strip(), password=pwd, dsn=dsn.strip())
                                with conn.cursor() as cur:
                                    role = cur.callfunc(f"{S}.rewind_pkg.my_role", str)
                            resolved_role = (role or "NONE").upper()
                            allowed = PAGES_BY_ROLE.get(resolved_role, PAGES_BY_ROLE["NONE"])
                            st.session_state.update(
                                conn=conn,
                                dsn=dsn.strip(),
                                user=user.strip().upper(),
                                role=resolved_role,
                                active_page=allowed[0],
                            )
                            st.rerun()
                        except oracledb.DatabaseError as e:
                            db_error(e)


# ---------------------------------------------------------------- pages
def dashboard(conn):
    page_banner(
        "Admin Dashboard",
        "Real-time overview of recorded database changes, alerts, recoveries, and user activity.",
    )
    total = query(conn, f"SELECT COUNT(DISTINCT change_group) c FROM {S}.audit_log").c[0]
    today = query(
        conn,
        f"SELECT COUNT(DISTINCT change_group) c FROM {S}.audit_log WHERE changed_on >= TRUNC(SYSDATE)",
    ).c[0]
    sus = query(conn, f"SELECT COUNT(*) c FROM {S}.suspicious_activity WHERE reviewed='N'").c[0]
    rec = query(conn, f"SELECT COUNT(*) c FROM {S}.recovery_log WHERE status='SUCCESS'").c[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Change Groups", f"{int(total):,}")
    c2.metric("Changes Today", f"{int(today):,}")
    c3.metric(
        "Unreviewed Suspicious",
        f"{int(sus):,}",
        delta="Needs review" if int(sus) > 0 else "All clear",
        delta_color="inverse" if int(sus) > 0 else "off",
    )
    c4.metric("Successful Recoveries", f"{int(rec):,}")

    st.markdown("")
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Changes per User")
            df_user = query(conn, f"SELECT changed_by, total_changes FROM {S}.v_activity_by_user")
            if not df_user.empty:
                st.bar_chart(df_user.set_index("changed_by"), color="#18181b", height=300)
            else:
                st.info("No user activity data available.", icon=":material/info:")
    with right:
        with st.container(border=True):
            st.subheader("Changes per Day")
            df_day = query(conn, f"SELECT activity_day, changes FROM {S}.v_daily_activity ORDER BY 1")
            if not df_day.empty:
                st.line_chart(df_day.set_index("activity_day"), color="#09090b", height=300)
            else:
                st.info("No daily activity data available.", icon=":material/info:")


def timeline(conn):
    page_banner(
        "Database Activity Timeline",
        "Filter and inspect chronological column-level changes across tracked tables.",
    )
    with st.container(border=True):
        f1, f2 = st.columns([2, 2])
        with f1:
            date_range = st.date_input(
                "Select Date Range",
                value=(pd.Timestamp("2000-01-01").date(), pd.Timestamp.today().date()),
                key="timeline_date_range",
            )
        with f2:
            n = st.slider("Show latest N entries", min_value=10, max_value=500, value=50, step=10)

    bounds = validate_date_range(date_range)
    if not bounds:
        return
    start_date, end_date = bounds

    df = query(
        conn,
        f"SELECT changed_on, changed_by, operation, table_name, record_id, column_name, "
        f"old_value, new_value, is_suspicious, is_restored "
        f"FROM {S}.v_change_history "
        "WHERE changed_on >= TO_DATE(:start_date, 'YYYY-MM-DD') "
        "AND changed_on < TO_DATE(:end_date, 'YYYY-MM-DD') + 1 "
        "ORDER BY audit_id DESC FETCH FIRST :n ROWS ONLY",
        {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "n": int(n),
        },
    )

    with st.container(border=True):
        st.caption(f"Showing **{len(df)}** timeline entries")
        if df.empty:
            st.info("No timeline activity found for the selected range.", icon=":material/info:")
        else:
            st.dataframe(df, width="stretch", hide_index=True)


def history(conn):
    page_banner(
        "Change History",
        "Track every modification made to a specific employee record over time.",
    )
    with st.container(border=True):
        c1, c2 = st.columns([1, 2])
        with c1:
            emp = st.number_input("Employee ID", min_value=0, value=101, step=1)
        with c2:
            date_range = st.date_input(
                "Select Date Range",
                value=(pd.Timestamp("2000-01-01").date(), pd.Timestamp.today().date()),
                key="history_date_range",
            )

    bounds = validate_date_range(date_range)
    if not bounds:
        return
    start_date, end_date = bounds

    df = query(
        conn,
        f"SELECT audit_id, changed_on, operation, column_name, old_value, new_value, "
        f"changed_by, is_suspicious, is_restored "
        f"FROM {S}.v_change_history "
        "WHERE table_name = 'EMPLOYEES' AND record_id = :id "
        "AND changed_on >= TO_DATE(:start_date, 'YYYY-MM-DD') "
        "AND changed_on < TO_DATE(:end_date, 'YYYY-MM-DD') + 1 "
        "ORDER BY audit_id DESC",
        {
            "id": int(emp),
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
        },
    )

    with st.container(border=True):
        if df.empty:
            st.info("No changes recorded for this employee in the selected date range.", icon=":material/info:")
        else:
            st.caption(f"**{len(df)}** audit records found for Employee #{int(emp)}")
            st.dataframe(df, width="stretch", hide_index=True)


def compare(conn):
    page_banner(
        "Before vs After Comparison",
        "Inspect exact before and after states for individual updates and full change groups.",
    )
    df = query(
        conn,
        f"SELECT audit_id, change_group, record_id, column_name, changed_by FROM {S}.audit_log "
        "WHERE operation='UPDATE' AND table_name='EMPLOYEES' ORDER BY audit_id DESC FETCH FIRST 100 ROWS ONLY",
    )
    if df.empty:
        st.info("No updates recorded yet.", icon=":material/info:")
        return

    with st.container(border=True):
        labels = {
            int(r.audit_id): f"#{r.audit_id}  •  Employee {r.record_id}  •  {r.column_name}  •  by {r.changed_by}"
            for r in df.itertuples()
        }
        pick = st.selectbox("Select an update record", list(labels), format_func=labels.get)
        row = df[df.audit_id == pick].iloc[0]

        one = query(
            conn,
            f"SELECT old_value, new_value FROM {S}.audit_log WHERE audit_id=:i AND table_name='EMPLOYEES'",
            {"i": int(pick)},
        )
        if not one.empty:
            a, b = st.columns(2)
            a.metric("Before Value", str(one.old_value.iloc[0]))
            b.metric("After Value", str(one.new_value.iloc[0]))

    with st.container(border=True):
        st.subheader(f"All Columns in Change Group `{row.change_group}`")
        detail = query(
            conn,
            f"SELECT column_name, old_value, new_value FROM {S}.audit_log "
            "WHERE change_group = :g AND table_name='EMPLOYEES' ORDER BY audit_id",
            {"g": row.change_group},
        )
        detail.columns = ["Column", "Before", "After"]
        st.dataframe(detail, width="stretch", hide_index=True)


def suspicious(conn):
    page_banner(
        "Suspicious Activity",
        "Review anomalous database changes and mark investigated alerts as reviewed.",
    )
    with st.container(border=True):
        severity = st.selectbox(
            "Filter by Severity",
            ["ALL", "HIGH", "MEDIUM", "LOW"],
            key="suspicious_severity",
        )

    df = query(
        conn,
        f"""SELECT sus_id, severity, reason, changed_by, record_id,
                   column_name, old_value, new_value, detected_on,
                   reviewed, reviewed_by
            FROM {S}.v_suspicious_details
            WHERE (:severity = 'ALL' OR severity = :severity)
            ORDER BY sus_id DESC""",
        {"severity": severity},
    )

    with st.container(border=True):
        if df.empty:
            st.info("No suspicious activity records match this filter.", icon=":material/info:")
        else:
            st.dataframe(df, width="stretch", hide_index=True)

    open_ids = df[df.reviewed == "N"].sus_id.tolist() if not df.empty else []
    if open_ids:
        with st.container(border=True):
            st.subheader("Review Open Alert")
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            with c1:
                pick = st.selectbox("Select Suspicious ID", open_ids, key="suspicious_review_pick")
            with c2:
                if st.button(
                    "Mark as Reviewed",
                    icon=":material/check_circle:",
                    type="primary",
                    use_container_width=True,
                ):
                    try:
                        with conn.cursor() as cur:
                            cur.callproc(f"{S}.rewind_pkg.review_suspicious", [int(pick)])
                        st.success(f"Alert #{pick} marked as reviewed.", icon=":material/check_circle:")
                        st.rerun()
                    except oracledb.DatabaseError as e:
                        db_error(e)


def recovery(conn):
    page_banner(
        "Record Recovery",
        "Restore previous column values, re-insert deleted employees, or undo accidental inserts.",
    )
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"), icon=":material/check_circle:")

    t_upd, t_del, t_ins = st.tabs(
        [
            ":material/restore: Restore Updated Value",
            ":material/person_add: Restore Deleted Employee",
            ":material/undo: Undo Inserted Employee",
        ]
    )

    with t_upd:
        with st.container(border=True):
            df = query(
                conn,
                f"SELECT audit_id, record_id, column_name, old_value, new_value, changed_by, changed_on "
                f"FROM {S}.audit_log WHERE operation='UPDATE' AND table_name='EMPLOYEES' AND is_restored='N' "
                "ORDER BY audit_id DESC FETCH FIRST 50 ROWS ONLY",
            )
            st.dataframe(df, width="stretch", hide_index=True)
            if not df.empty:
                c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
                with c1:
                    pick = st.selectbox("Audit ID to restore", df.audit_id.tolist(), key="upd_audit_pick")
                with c2:
                    if st.button(
                        "Restore Previous Value",
                        icon=":material/restore:",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            with conn.cursor() as cur:
                                cur.callproc(f"{S}.rewind_pkg.restore_value", [int(pick)])
                            conn.commit()
                            st.session_state["flash"] = f"Change #{pick} restored."
                            st.rerun()
                        except oracledb.DatabaseError as e:
                            conn.rollback()
                            db_error(e)
            else:
                st.info("No un-restored employee updates available.", icon=":material/info:")

    with t_del:
        with st.container(border=True):
            dele = query(
                conn,
                f"SELECT change_group, record_id, MIN(changed_by) deleted_by, MIN(changed_on) deleted_on "
                f"FROM {S}.audit_log WHERE operation='DELETE' AND table_name='EMPLOYEES' AND is_restored='N' "
                "GROUP BY change_group, record_id ORDER BY 4 DESC",
            )
            st.dataframe(dele, width="stretch", hide_index=True)
            if not dele.empty:
                c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
                with c1:
                    grp = st.selectbox("Change group", dele.change_group.tolist(), key="del_grp_pick")
                with c2:
                    if st.button(
                        "Restore Deleted Employee",
                        icon=":material/person_add:",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            with conn.cursor() as cur:
                                cur.callproc(f"{S}.rewind_pkg.restore_deleted", [grp])
                            conn.commit()
                            st.session_state["flash"] = "Employee restored."
                            st.rerun()
                        except oracledb.DatabaseError as e:
                            conn.rollback()
                            db_error(e)
            else:
                st.info("No deleted employees eligible for recovery.", icon=":material/info:")

    with t_ins:
        with st.container(border=True):
            ins = query(
                conn,
                f"SELECT change_group, record_id, MIN(changed_by) inserted_by, MIN(changed_on) inserted_on "
                f"FROM {S}.audit_log WHERE operation='INSERT' AND table_name='EMPLOYEES' AND is_restored='N' "
                "GROUP BY change_group, record_id ORDER BY 4 DESC",
            )
            st.dataframe(ins, width="stretch", hide_index=True)
            if not ins.empty:
                c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
                with c1:
                    grp_insert = st.selectbox("Insert change group", ins.change_group.tolist(), key="insert_change_group")
                with c2:
                    if st.button(
                        "Undo Inserted Employee",
                        icon=":material/undo:",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            with conn.cursor() as cur:
                                cur.callproc(f"{S}.rewind_pkg.restore_inserted", [grp_insert])
                            conn.commit()
                            st.session_state["flash"] = "Inserted employee undone."
                            st.rerun()
                        except oracledb.DatabaseError as e:
                            conn.rollback()
                            db_error(e)
            else:
                st.info("No inserted employees eligible to undo.", icon=":material/info:")


def activity_report(conn):
    page_banner(
        "Activity Report",
        "Generate an Oracle cursor report for a custom date range and export it as CSV.",
    )
    with st.container(border=True):
        date_range = st.date_input(
            "Select Date Range",
            value=(pd.Timestamp("2000-01-01").date(), pd.Timestamp.today().date()),
            key="activity_report_date_range",
        )

    bounds = validate_date_range(date_range, "Please select both start and end dates.")
    if not bounds:
        return
    from_date, to_date = bounds

    with conn.cursor() as cur:
        report_cursor = cur.callfunc(
            f"{S}.rewind_pkg.activity_report",
            oracledb.CURSOR,
            [from_date, to_date],
        )
        try:
            columns = [col[0].lower() for col in report_cursor.description]
            rows = report_cursor.fetchall()
            df = pd.DataFrame(rows, columns=columns)
        finally:
            report_cursor.close()

    with st.container(border=True):
        top_l, top_r = st.columns([3, 1], vertical_alignment="center")
        with top_l:
            st.caption(f"**{len(df)}** report rows generated")
        with top_r:
            st.download_button(
                "Download CSV",
                df.to_csv(index=False),
                "activity_report.csv",
                "text/csv",
                icon=":material/download:",
                use_container_width=True,
            )
        if df.empty:
            st.info("No activity report data for this date range.", icon=":material/info:")
        else:
            st.dataframe(df, width="stretch", hide_index=True)


def department_history(conn):
    page_banner(
        "Department History",
        "Audit department-level operations and value transitions across dates.",
    )
    with st.container(border=True):
        date_range = st.date_input(
            "Select Date Range",
            value=(pd.Timestamp("2000-01-01").date(), pd.Timestamp.today().date()),
            key="department_history_date_range",
        )

    bounds = validate_date_range(date_range)
    if not bounds:
        return
    start_date, end_date = bounds

    df = query(
        conn,
        f"""SELECT audit_id, dept_id, current_name, operation,
                   old_value, new_value, changed_by, changed_on, is_restored
            FROM {S}.v_department_history
            WHERE changed_on >= :start_date
              AND changed_on < :end_date + 1
            ORDER BY changed_on DESC""",
        {"start_date": start_date, "end_date": end_date},
    )

    with st.container(border=True):
        if df.empty:
            st.info("No department history records in this date range.", icon=":material/info:")
        else:
            st.caption(f"**{len(df)}** department history entries")
            st.dataframe(df, width="stretch", hide_index=True)


def logs(conn):
    page_banner(
        "User Activity & Audit Logs",
        "Explore user summaries, recovery execution history, and the raw audit log.",
    )
    t1, t2, t3 = st.tabs(
        [
            ":material/group: Activity by User",
            ":material/build: Recovery Log",
            ":material/receipt_long: Full Audit Log",
        ]
    )
    with t1:
        with st.container(border=True):
            st.dataframe(query(conn, f"SELECT * FROM {S}.v_activity_by_user"), width="stretch", hide_index=True)
    with t2:
        with st.container(border=True):
            st.dataframe(
                query(conn, f"SELECT * FROM {S}.recovery_log ORDER BY recovery_id DESC"),
                width="stretch",
                hide_index=True,
            )
    with t3:
        with st.container(border=True):
            df = query(conn, f"SELECT * FROM {S}.audit_log ORDER BY audit_id DESC")
            st.download_button(
                "Download CSV",
                df.to_csv(index=False),
                "audit_log.csv",
                "text/csv",
                icon=":material/download:",
            )
            st.dataframe(df, width="stretch", hide_index=True)


def simulate(conn):
    page_banner(
        "Simulate Changes",
        "Perform demo updates, deletions, or insertions on EMPLOYEES to test Rewind auditing and recovery.",
    )
    with st.container(border=True):
        st.subheader("Current Employees")
        emps = query(conn, f"SELECT emp_id, emp_name, job_title, salary FROM {S}.employees ORDER BY emp_id")
        st.dataframe(emps, width="stretch", hide_index=True)

    if not emps.empty:
        with st.container(border=True):
            st.subheader("Modify or Remove Existing Employee")
            c_sel, c_sal = st.columns(2)
            with c_sel:
                emp = st.selectbox("Select Employee ID", emps.emp_id.tolist())
            current_sal = float(emps[emps.emp_id == emp].salary.iloc[0])
            with c_sal:
                sal = st.number_input("New Salary", min_value=0.0, value=current_sal, step=1000.0)

            b1, b2 = st.columns(2)
            if b1.button(
                "Update Salary",
                icon=":material/save:",
                type="primary",
                use_container_width=True,
            ):
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            f"UPDATE {S}.employees SET salary=:s WHERE emp_id=:e",
                            {"s": sal, "e": int(emp)},
                        )
                    conn.commit()
                    st.success(f"Salary updated for Employee #{emp}.", icon=":material/check_circle:")
                    st.rerun()
                except oracledb.DatabaseError as e:
                    conn.rollback()
                    db_error(e)
            if b2.button(
                "Delete Employee",
                icon=":material/delete:",
                use_container_width=True,
            ):
                try:
                    with conn.cursor() as cur:
                        cur.execute(f"DELETE FROM {S}.employees WHERE emp_id=:e", {"e": int(emp)})
                    conn.commit()
                    st.success(f"Employee #{emp} deleted.", icon=":material/check_circle:")
                    st.rerun()
                except oracledb.DatabaseError as e:
                    conn.rollback()
                    db_error(e)

    with st.container(border=True):
        st.subheader("Add New Employee")
        with st.form("add_emp_form", clear_on_submit=True):
            f1, f2, f3 = st.columns(3)
            with f1:
                n_id = st.number_input("Employee ID", min_value=1, step=1)
                n_dept = st.selectbox("Department", [10, 20, 30, 40, 50])
            with f2:
                n_name = st.text_input("Full Name")
                n_sal = st.number_input("Salary", min_value=0.0, step=100.0)
            with f3:
                n_job = st.text_input("Job Title")
            add_clicked = st.form_submit_button(
                "Add Employee",
                icon=":material/add:",
                type="primary",
            )

        if add_clicked:
            if not n_name.strip() or not n_job.strip():
                st.error("Name and job title are required.", icon=":material/warning:")
            else:
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            f"INSERT INTO {S}.employees (emp_id, emp_name, job_title, salary, dept_id) "
                            "VALUES (:i, :n, :j, :s, :d)",
                            {
                                "i": int(n_id),
                                "n": n_name.strip(),
                                "j": n_job.strip(),
                                "s": float(n_sal),
                                "d": int(n_dept),
                            },
                        )
                    conn.commit()
                    st.success("Employee added. Open **Record Recovery** to undo it.", icon=":material/check_circle:")
                    st.rerun()
                except oracledb.DatabaseError as e:
                    conn.rollback()
                    db_error(e)


PAGE_FUNCS = {
    "Admin Dashboard": dashboard,
    "Database Activity Timeline": timeline,
    "Change History": history,
    "Before vs After": compare,
    "Record Recovery": recovery,
    "Suspicious Activity": suspicious,
    "User Activity & Audit Logs": logs,
    "Activity Report": activity_report,
    "Department History": department_history,
    "Simulate Changes": simulate,
}


# ---------------------------------------------------------------- main
if "conn" not in st.session_state:
    login()
else:
    inject_custom_css()
    conn = st.session_state["conn"]
    role = st.session_state["role"]
    user = st.session_state["user"]
    dsn = st.session_state.get("dsn", "")

    allowed_pages = PAGES_BY_ROLE.get(role, PAGES_BY_ROLE["NONE"])
    page = top_navigation(allowed_pages, user=user, role=role, dsn=dsn, conn=conn)

    try:
        PAGE_FUNCS[page](conn)
    except oracledb.DatabaseError as e:
        db_error(e)
