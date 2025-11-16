# app.py
import os
import io
import uuid
from datetime import datetime

import streamlit as st
import pandas as pd
from PIL import Image
from passlib.hash import pbkdf2_sha256
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker

# ----------------------------
# CONFIG
# ----------------------------
st.set_page_config(page_title="AJALO Membership Register",
                   page_icon="🗂️", layout="wide")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

# DB: Heroku Postgres if DATABASE_URL set, else local SQLite
DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL:
    engine = create_engine(DATABASE_URL, connect_args={}, echo=False)
else:
    sqlite_path = os.path.join(DATA_DIR, "members.db")
    engine = create_engine(f"sqlite:///{sqlite_path}", echo=False, connect_args={"check_same_thread": False})

Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# ----------------------------
# ORM Models
# ----------------------------
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(32), default="user")

class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True)
    member_id = Column(String(64), unique=True, nullable=False)
    name = Column(String(255))
    age = Column(Integer)
    phone = Column(String(64))
    email = Column(String(255))
    address = Column(Text)
    gender = Column(String(32))
    marital_status = Column(String(32))
    subscription_paid = Column(String(8))
    date_joined = Column(String(32))
    photo_path = Column(String(512), nullable=True)

Base.metadata.create_all(bind=engine)

# ----------------------------
# DB helpers
# ----------------------------
def get_user(session, username):
    return session.query(User).filter_by(username=username).first()

def create_user_db(session, username, password, role="admin"):
    if get_user(session, username):
        return False, "User exists"
    hash_pw = pbkdf2_sha256.hash(password)
    user = User(username=username, password_hash=hash_pw, role=role)
    session.add(user)
    session.commit()
    return True, "User created"

def verify_user_db(session, username, password):
    user = get_user(session, username)
    if not user:
        return False
    return pbkdf2_sha256.verify(password, user.password_hash)

def add_member_db(session, data: dict):
    if "member_id" not in data or not data["member_id"]:
        data["member_id"] = str(uuid.uuid4())[:8]
    member = Member(**data)
    session.add(member)
    session.commit()
    return member

def update_member_db(session, member_pk, updates: dict):
    m = session.query(Member).get(member_pk)
    if not m:
        return False
    for k, v in updates.items():
        setattr(m, k, v)
    session.commit()
    return True

def delete_member_db(session, member_pk):
    m = session.query(Member).get(member_pk)
    if not m:
        return False
    session.delete(m)
    session.commit()
    return True

def list_members_db(session):
    return session.query(Member).order_by(Member.id).all()

# ----------------------------
# Photo upload
# ----------------------------
def save_photo(file, filename):
    path = os.path.join(UPLOADS_DIR, filename)
    with open(path, "wb") as f:
        f.write(file.getbuffer())
    return path

# ----------------------------
# Authentication session
# ----------------------------
if "auth" not in st.session_state:
    st.session_state.auth = False
if "username" not in st.session_state:
    st.session_state.username = None

# Ensure default admin exists
with SessionLocal() as session:
    if session.query(User).count() == 0:
        create_user_db(session, "admin", "admin123", role="admin")

# ----------------------------
# Sidebar login/logout
# ----------------------------
with st.sidebar:
    st.markdown("### 🔐 Login")
    if not st.session_state.auth:
        uname = st.text_input("Username", key="login_un")
        pword = st.text_input("Password", type="password", key="login_pw")
        if st.button("Sign in"):
            with SessionLocal() as session:
                if verify_user_db(session, uname, pword):
                    st.session_state.auth = True
                    st.session_state.username = uname
                    st.success(f"Signed in as {uname}")
                    st.rerun()
                else:
                    st.error("Invalid credentials")
    else:
        st.markdown(f"**User:** {st.session_state.username}")
        if st.button("Sign out"):
            st.session_state.auth = False
            st.session_state.username = None
            st.rerun()

if not st.session_state.auth:
    st.info("Please sign in via the sidebar to access the app.")
    st.stop()

# ----------------------------
# Main UI
# ----------------------------
st.markdown(
    """
    <style>
    .header {background: linear-gradient(90deg,#2b8aef,#06b6d4); padding:14px; border-radius:8px; color:white}
    .card {background: white; padding:12px; border-radius:8px; box-shadow:0 2px 6px rgba(0,0,0,0.08)}
    </style>
    """, unsafe_allow_html=True)

col1, col2 = st.columns([3,1])
with col1:
    st.markdown("<div class='header'><h1 style='margin:6px'>🗂️ AJALO Membership Register</h1></div>", unsafe_allow_html=True)
with col2:
    st.markdown(f"<div class='card'><b>Signed in</b><br>{st.session_state.username}</div>", unsafe_allow_html=True)

tab_add, tab_list, tab_manage, tab_users = st.tabs(["➕ Add", "📋 List / Filter", "✏️ Edit / Delete", "👥 Users"])

# ----------------------------
# Add Member
# ----------------------------
with tab_add:
    st.header("Add Member")
    with st.form("add_member"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full name")
            age = st.number_input("Age", min_value=0, max_value=120, value=25)
            phone = st.text_input("Phone")
            email = st.text_input("Email")
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        with c2:
            marital = st.selectbox("Marital Status", ["Single", "Married", "Divorced"])
            address = st.text_area("Local address")
            subscription = st.selectbox("Subscription Paid", ["Yes", "No"])
            photo = st.file_uploader("Upload Photo (optional)", type=["png","jpg","jpeg"])
        submitted = st.form_submit_button("Add Member")

    if submitted:
        with SessionLocal() as session:
            member_id = str(uuid.uuid4())[:8]
            date_joined = datetime.now().strftime("%Y-%m-%d")
            photo_path = None
            if photo:
                filename = f"{member_id}_{photo.name}"
                photo_path = save_photo(photo, filename)
            new = {
                "member_id": member_id,
                "name": name,
                "age": int(age),
                "phone": phone,
                "email": email,
                "address": address,
                "gender": gender,
                "marital_status": marital,
                "subscription_paid": subscription,
                "date_joined": date_joined,
                "photo_path": photo_path
            }
            add_member_db(session, new)
            st.success("Member added successfully")
            st.rerun()

# ----------------------------
# List / Filter Members
# ----------------------------
with tab_list:
    st.header("Member List — Filter & Export")
    qcol1, qcol2, qcol3 = st.columns([2,1,1])
    with qcol1:
        q = st.text_input("Search (name, email, phone, address)")
    with qcol2:
        gender_filter = st.selectbox("Gender", ["All", "Male", "Female", "Other"])
    with qcol3:
        sub_filter = st.selectbox("Subscription", ["All", "Yes", "No"])

    with SessionLocal() as session:
        members = list_members_db(session)
        df = pd.DataFrame([{
            "pk": m.id,
            "MemberID": m.member_id,
            "Name": m.name,
            "Age": m.age,
            "Phone": m.phone,
            "Email": m.email,
            "Address": m.address,
            "Gender": m.gender,
            "Marital Status": m.marital_status,
            "Subscription Paid": m.subscription_paid,
            "Date Joined": m.date_joined,
            "Photo": m.photo_path
        } for m in members])

    display_df = df.copy()
    if q:
        display_df = display_df[display_df.apply(lambda r: q.lower() in str(r.values).lower(), axis=1)]
    if gender_filter != "All":
        display_df = display_df[display_df["Gender"] == gender_filter]
    if sub_filter != "All":
        display_df = display_df[display_df["Subscription Paid"] == sub_filter]

    st.dataframe(display_df.drop(columns=["pk"]), use_container_width=True)

    csv = display_df.drop(columns=["pk"]).to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", data=csv, file_name="members.csv", mime="text/csv")

    def to_excel(df_in):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df_in.drop(columns=["pk"]).to_excel(writer, index=False, sheet_name="Members")
            writer.save()
        return output.getvalue()

    st.download_button("Export Excel (.xlsx)", data=to_excel(display_df), file_name="members.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ----------------------------
# Edit / Delete Members
# ----------------------------
with tab_manage:
    st.header("Edit / Delete Member")
    with SessionLocal() as session:
        members = list_members_db(session)
        if not members:
            st.info("No members.")
        else:
            options = [f"{m.name} — {m.member_id}" for m in members]
            choice = st.selectbox("Select member", options)
            selected_pk = members[options.index(choice)].id
            selected = session.query(Member).get(selected_pk)

            with st.form("edit_form"):
                e_name = st.text_input("Full name", selected.name)
                e_age = st.number_input("Age", min_value=0, max_value=120, value=selected.age or 25)
                e_phone = st.text_input("Phone", selected.phone)
                e_email = st.text_input("Email", selected.email)
                e_address = st.text_area("Address", selected.address)
                e_gender = st.selectbox("Gender", ["Male","Female","Other"],
                                        index=["Male","Female","Other"].index(selected.gender if selected.gender in ["Male","Female","Other"] else "Other"))
                e_marital = st.selectbox("Marital Status", ["Single","Married","Divorced"],
                                         index=["Single","Married","Divorced"].index(selected.marital_status if selected.marital_status in ["Single","Married","Divorced"] else "Single"))
                e_sub = st.selectbox("Subscription Paid", ["Yes","No"],
                                     index=["Yes","No"].index(selected.subscription_paid if selected.subscription_paid in ["Yes","No"] else "No"))
                new_photo = st.file_uploader("Replace Photo (optional)", type=["png","jpg","jpeg"])
                btn_update = st.form_submit_button("Update")
                btn_delete = st.form_submit_button("Delete", type="secondary")

            if btn_update:
                photo_path = selected.photo_path
                if new_photo:
                    filename = f"{selected.member_id}_{new_photo.name}"
                    photo_path = save_photo(new_photo, filename)
                updates = {
                    "name": e_name,
                    "age": int(e_age),
                    "phone": e_phone,
                    "email": e_email,
                    "address": e_address,
                    "gender": e_gender,
                    "marital_status": e_marital,
                    "subscription_paid": e_sub,
                    "photo_path": photo_path
                }
                update_member_db(session, selected_pk, updates)
                st.success("Member updated successfully")
                st.rerun()

            if btn_delete:
                if selected.photo_path:
                    try:
                        os.remove(selected.photo_path)
                    except Exception:
                        pass
                delete_member_db(session, selected_pk)
                st.warning("Member deleted")
                st.rerun()

# ----------------------------
# Users tab
# ----------------------------
with tab_users:
    st.header("User Management")
    with SessionLocal() as session:
        users = session.query(User).all()
        if not users:
            st.info("No users found.")
        else:
            users_df = pd.DataFrame([{"pk": u.id, "Username": u.username, "Role": u.role} for u in users])
            st.dataframe(users_df.drop(columns=["pk"]), use_container_width=True)

            options = [f"{u.username} ({u.role})" for u in users]
            choice = st.selectbox("Select user", options)
            selected_pk = users[options.index(choice)].id
            selected_user = session.query(User).get(selected_pk)

            st.markdown("### Edit / Delete Selected User")
            with st.form("edit_user_form"):
                new_username = st.text_input("Username", value=selected_user.username)
                new_password = st.text_input("Password (leave blank to keep current)", type="password")
                new_role = st.selectbox("Role", ["user", "admin"], index=["user","admin"].index(selected_user.role))
                btn_update_user = st.form_submit_button("Update User")
                btn_delete_user = st.form_submit_button("Delete User", type="secondary")

            if btn_update_user:
                if new_username != selected_user.username and get_user(session, new_username):
                    st.error("Username already exists")
                else:
                    selected_user.username = new_username
                    if new_password:
                        selected_user.password_hash = pbkdf2_sha256.hash(new_password)
                    selected_user.role = new_role
                    session.commit()
                    st.success("User updated successfully")
                    st.rerun()

            if btn_delete_user:
                if selected_user.username == "admin":
                    st.error("Default admin cannot be deleted")
                else:
                    session.delete(selected_user)
                    session.commit()
                    st.warning("User deleted")
                    st.rerun()

        st.markdown("---")
        st.markdown("### Create New User")
        with st.form("create_user_form"):
            cu_username = st.text_input("Username", key="new_user_un")
            cu_password = st.text_input("Password", type="password", key="new_user_pw")
            cu_role = st.selectbox("Role", ["user","admin"], key="new_user_role")
            btn_create_user = st.form_submit_button("Create User")

        if btn_create_user:
            if not cu_username or not cu_password:
                st.error("Enter username & password")
            elif get_user(session, cu_username):
                st.error("Username already exists")
            else:
                create_user_db(session, cu_username, cu_password, role=cu_role)
                st.success("User created successfully")
                st.rerun()

# Footer
st.markdown("---")
st.caption("AJALO Membership Register — improved UI • photo upload • Excel & Postgres support")
