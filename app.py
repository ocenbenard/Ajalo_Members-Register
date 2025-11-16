# app.py
import streamlit as st
import pandas as pd
import os
from fpdf import FPDF
from passlib.hash import pbkdf2_sha256

# ---------------------------
# CONFIG
# ---------------------------
st.set_page_config(
    page_title="AJALO Membership Register",
    page_icon="🗂️",
    layout="wide",
)

DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.csv")      # stores username,password_hash,role
DATA_FILE = os.path.join(DATA_DIR, "members.csv")    # member records

COLUMNS = [
    "Name", "Age", "Phone", "Email", "Address",
    "Gender", "Marital Status", "Subscription Paid"
]

os.makedirs(DATA_DIR, exist_ok=True)

# ---------------------------
# UTILITIES: Users (file-based)
# ---------------------------
def load_users():
    if not os.path.exists(USERS_FILE):
        return pd.DataFrame(columns=["username", "password_hash", "role"])
    return pd.read_csv(USERS_FILE)

def save_users(df):
    df.to_csv(USERS_FILE, index=False)

def create_user(username, password, role="admin"):
    users = load_users()
    if username in users["username"].values:
        return False, "Username already exists"
    hash_pw = pbkdf2_sha256.hash(password)
    users = pd.concat([users, pd.DataFrame([{"username": username, "password_hash": hash_pw, "role": role}])], ignore_index=True)
    save_users(users)
    return True, "User created"

def verify_user(username, password):
    users = load_users()
    row = users[users["username"] == username]
    if row.empty:
        return False
    hash_pw = row.iloc[0]["password_hash"]
    return pbkdf2_sha256.verify(password, hash_pw)

# ---------------------------
# INITIALIZE USERS (first run - create admin)
# ---------------------------
if not os.path.exists(USERS_FILE) or load_users().empty:
    st.warning("No users found. Please create an admin account.")
    with st.form("create_admin", clear_on_submit=True):
        admin_user = st.text_input("Admin username", value="admin")
        admin_pass = st.text_input("Admin password", type="password")
        create = st.form_submit_button("Create admin account")
    if create:
        if not admin_user or not admin_pass:
            st.error("Username and password required")
        else:
            ok, msg = create_user(admin_user, admin_pass, role="admin")
            if ok:
                st.success("Admin created — please sign in using the sidebar.")
                st.experimental_rerun()
            else:
                st.error(msg)
    st.stop()

# ---------------------------
# AUTH: sidebar login/logout
# ---------------------------
if "auth" not in st.session_state:
    st.session_state.auth = False
if "username" not in st.session_state:
    st.session_state.username = None

with st.sidebar:
    st.markdown("<h2 style='margin-bottom:6px'>🔐 Login</h2>", unsafe_allow_html=True)
    if not st.session_state.auth:
        uname = st.text_input("Username", key="login_un")
        pword = st.text_input("Password", type="password", key="login_pw")
        if st.button("Sign in"):
            if verify_user(uname, pword):
                st.session_state.auth = True
                st.session_state.username = uname
                st.success(f"Signed in as {uname}")
                st.experimental_rerun()
            else:
                st.error("Invalid username or password")
    else:
        st.markdown(f"**Logged in:** {st.session_state.username}")
        if st.button("Sign out"):
            st.session_state.auth = False
            st.session_state.username = None
            st.experimental_rerun()

# If not authenticated, stop here (UI shows the login)
if not st.session_state.auth:
    st.markdown("---")
    st.info("Please sign in on the left to access the membership register.")
    st.stop()

# ---------------------------
# MEMBER DATA LOADING
# ---------------------------
if not os.path.exists(DATA_FILE):
    pd.DataFrame(columns=COLUMNS).to_csv(DATA_FILE, index=False)
df = pd.read_csv(DATA_FILE)

# ---------------------------
# NICE STYLES (header + colors)
# ---------------------------
st.markdown(
    """
    <style>
    .app-header {background: linear-gradient(90deg,#1f7a8c,#2fb8ff); padding: 16px; border-radius: 8px; color: white}
    .card {background: white; padding: 12px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); }
    .small {font-size:12px; color: #666}
    </style>
    """,
    unsafe_allow_html=True,
)

col1, col2 = st.columns([3,1])
with col1:
    st.markdown("<div class='app-header'><h1 style='margin:4px'>🗂️ AJALO Membership Register</h1><div class='small'>Manage members — add, update, delete, filter, sort and export</div></div>", unsafe_allow_html=True)
with col2:
    st.markdown("<div class='card'><b>User</b><br>" + st.session_state.username + "</div>", unsafe_allow_html=True)

st.write("")  # spacer

# ---------------------------
# Layout: tabs
# ---------------------------
tab_add, tab_list, tab_manage, tab_users = st.tabs(["➕ Add Member", "📋 Member List", "✏️ Update/Delete", "👥 Users"])

# ---------------------------
# TAB: Add Member
# ---------------------------
with tab_add:
    st.header("Add new member")
    with st.form("add_form_ui"):
        r1, r2 = st.columns(2)
        with r1:
            name = st.text_input("Full name")
            phone = st.text_input("Phone")
            email = st.text_input("Email")
            gender = st.selectbox("Gender", ["Male","Female","Other"])
        with r2:
            age = st.number_input("Age", min_value=0, max_value=120, value=25)
            address = st.text_area("Local address")
            marital = st.selectbox("Marital Status", ["Single","Married","Divorced"])
            subscription = st.selectbox("Subscription Paid", ["Yes","No"])
        submitted = st.form_submit_button("Add member")
    if submitted:
        new_row = {
            "Name": name, "Age": age, "Phone": phone, "Email": email,
            "Address": address, "Gender": gender,
            "Marital Status": marital, "Subscription Paid": subscription
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(DATA_FILE, index=False)
        st.success("Member added ✅")
        st.experimental_rerun()

# ---------------------------
# TAB: Member List (search/filter/sort + export)
# ---------------------------
with tab_list:
    st.header("Member list — search, filter & export")
    c1, c2, c3 = st.columns([2,1,1])
    with c1:
        q = st.text_input("Search (name, phone, email, address)")
    with c2:
        gender_filter = st.selectbox("Filter by Gender", ["All"] + sorted(df["Gender"].dropna().unique().tolist()))
    with c3:
        sub_filter = st.selectbox("Subscription Paid", ["All","Yes","No"])

    display_df = df.copy()
    if q:
        display_df = display_df[display_df.apply(lambda row: q.lower() in str(row.values).lower(), axis=1)]
    if gender_filter != "All":
        display_df = display_df[display_df["Gender"] == gender_filter]
    if sub_filter != "All":
        display_df = display_df[display_df["Subscription Paid"] == sub_filter]

    st.dataframe(display_df.reset_index(drop=True), use_container_width=True)

    # Export buttons
    st.download_button("Download CSV", data=display_df.to_csv(index=False), file_name="members_export.csv", mime="text/csv")

    # Generate PDF (simple tabular)
    def generate_pdf(df_to_print, filename="members.pdf"):
        pdf = FPDF(orientation="L", unit="mm", format="A4")
        pdf.add_page()
        pdf.set_font("Arial", size=10)

        # simple column widths (auto-fit)
        col_width = pdf.epw / max(1, len(df_to_print.columns))
        # header
        for col in df_to_print.columns:
            pdf.cell(col_width, 8, str(col), border=1)
        pdf.ln()
        # rows (truncate long text)
        for _, row in df_to_print.iterrows():
            for item in row:
                txt = str(item)[:30]
                pdf.cell(col_width, 6, txt, border=1)
            pdf.ln()
        pdf.output(filename)

    if st.button("Generate PDF of current view"):
        generate_pdf(display_df)
        with open("members.pdf", "rb") as f:
            st.download_button("Download PDF", f, file_name="members.pdf")

# ---------------------------
# TAB: Update/Delete
# ---------------------------
with tab_manage:
    st.header("Update or delete a member")
    if df.empty:
        st.info("No members yet.")
    else:
        sel_index = st.selectbox("Select member to edit", df.index, format_func=lambda i: f"{df.loc[i,'Name']} — {df.loc[i,'Email']}")
        row = df.loc[sel_index]
        with st.form("edit_form"):
            e_name = st.text_input("Full name", value=row["Name"])
            e_age = st.number_input("Age", min_value=0, max_value=120, value=int(row["Age"]))
            e_phone = st.text_input("Phone", value=row["Phone"])
            e_email = st.text_input("Email", value=row["Email"])
            e_address = st.text_area("Address", value=row["Address"])
            e_gender = st.selectbox("Gender", ["Male","Female","Other"], index=["Male","Female","Other"].index(row["Gender"]))
            e_marital = st.selectbox("Marital Status", ["Single","Married","Divorced"], index=["Single","Married","Divorced"].index(row["Marital Status"]))
            e_sub = st.selectbox("Subscription Paid", ["Yes","No"], index=["Yes","No"].index(row["Subscription Paid"]))
            update_btn = st.form_submit_button("Update record")
            delete_btn = st.form_submit_button("Delete record")
        if update_btn:
            df.loc[sel_index] = [e_name, e_age, e_phone, e_email, e_address, e_gender, e_marital, e_sub]
            df.to_csv(DATA_FILE, index=False)
            st.success("Record updated")
            st.experimental_rerun()
        if delete_btn:
            df = df.drop(sel_index).reset_index(drop=True)
            df.to_csv(DATA_FILE, index=False)
            st.warning("Record deleted")
            st.experimental_rerun()

# ---------------------------
# TAB: Users (admin only)
# ---------------------------
with tab_users:
    st.header("User management (admin)")
    users = load_users()
    st.table(users[["username","role"]])

    st.markdown("**Create new user**")
    with st.form("create_user_form"):
        new_un = st.text_input("Username")
        new_pw = st.text_input("Password", type="password")
        new_role = st.selectbox("Role", ["user","admin"])
        createu = st.form_submit_button("Create user")
    if createu:
        ok, msg = create_user(new_un, new_pw, role=new_role)
        if ok:
            st.success("User created")
            st.experimental_rerun()
        else:
            st.error(msg)

# ---------------------------
# Footer
# ---------------------------
st.markdown("---")
st.caption("AJALO Membership Register • Built with ❤️")
