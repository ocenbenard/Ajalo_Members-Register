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

# Disable PyArrow to avoid ModuleNotFoundError
os.environ["STREAMLIT_ARROW"] = "0"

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

# Database (SQLite local)
sqlite_path = os.path.join(DATA_DIR, "members.db")
engine = create_engine(f"sqlite:///{sqlite_path}", connect_args={"check_same_thread": False})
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
def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def get_user_db(session, username):
    return session.query(User).filter_by(username=username).first()

def create_user_db(session, username, password, role="admin"):
    if get_user_db(session, username):
        return False, "User exists"
    hash_pw = pbkdf2_sha256.hash(password)
    user = User(username=username, password_hash=hash_pw, role=role)
    session.add(user)
    session.commit()
    return True, "User created"

def verify_user_db(session, username, password):
    user = get_user_db(session, username)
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
    if m.photo_path and os.path.exists(m.photo_path):
        os.remove(m.photo_path)
    session.delete(m)
    session.commit()
    return True

def list_members_db(session):
    return session.query(Member).order_by(Member.id).all()

# ----------------------------
# File upload helper
# ----------------------------
def save_photo(file, filename):
    path = os.path.join(UPLOADS_DIR, filename)
    with open(path, "wb") as f:
        f.write(file.getbuffer())
    return path

# ----------------------------
# Authentication
# ----------------------------
if "auth" not in st.session_state:
    st.session_state.auth = False
if "username" not in st.session_state:
    st.session_state.username = None

with SessionLocal() as session:
    if session.query(User).count() == 0:
        create_user_db(session, "admin", "12345", role="admin")

# Sidebar login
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
# UI Styling
# ----------------------------
st.markdown("""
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

# Tabs
tab_add, tab_list, tab_manage, tab_users = st.tabs(["➕ Add", "📋 List / Filter", "✏️ Edit / Delete", "👥 Users"])

# ----------------------------
# ADD MEMBER TAB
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
# LIST / FILTER / EXPORT
# ----------------------------
with tab_list:
    st.header("Member List — Filter & Export")
    search_col, gender_col, sub_col = st.columns([2,1,1])
    with search_col:
        q = st.text_input("Search (name, email, phone, address)")
    with gender_col:
        gender_filter = st.selectbox("Gender", ["All","Male","Female","Other"])
    with sub_col:
        sub_filter = st.selectbox("Subscription", ["All","Yes","No"])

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

    # Export Excel
    def to_excel(df_in):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df_in.drop(columns=["pk"]).to_excel(writer, index=False, sheet_name="Members")
            writer.save()
        return output.getvalue()

    st.download_button("Export Excel (.xlsx)", data=to_excel(display_df), file_name="members.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # Show thumbnails (first 12)
    if not display_df.empty:
        st.markdown("### Thumbnails")
        thumbs = display_df[["Photo","Name"]].dropna().head(12)
        cols = st.columns(4)
        for i, (_, row) in enumerate(thumbs.iterrows()):
            with cols[i % 4]:
                try:
                    st.image(row["Photo"], width=150, caption=row["Name"])
                except Exception:
                    pass

# ----------------------------
# EDIT / DELETE TAB
# ----------------------------
with tab_manage:
    st.header("Edit / Delete Member")
    with SessionLocal() as session:
        members = list_members_db(session)
        if not members:
            st.info("No members yet.")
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
                e_gender = st.selectbox("Gender", ["Male","Female","Other"], index=["Male","Female","Other"].index(selected.gender))
                e_marital = st.selectbox("Marital Status", ["Single","Married","Divorced"], index=["Single","Married","Divorced"].index(selected.marital_status))
                e_sub = st.selectbox("Subscription Paid", ["Yes","No"], index=["Yes","No"].index(selected.subscription_paid))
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
                delete_member_db(session, selected_pk)
                st.warning("Member deleted")
                st.rerun()
