# app.py
import os
import io
import uuid
from datetime import datetime

import streamlit as st
import pandas as pd
from PIL import Image
from fpdf import FPDF
from passlib.hash import pbkdf2_sha256
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import OperationalError

# ---------- CONFIG ----------
st.set_page_config(page_title="AJALO Membership Register",
                   page_icon="🗂️", layout="wide")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

# ---------- DATABASE ----------
DATABASE_URL = os.environ.get("DATABASE_URL")  # Heroku Postgres
if DATABASE_URL:
    engine = create_engine(DATABASE_URL, echo=False, connect_args={})
else:
    sqlite_path = os.path.join(DATA_DIR, "members.db")
    engine = create_engine(f"sqlite:///{sqlite_path}", echo=False, connect_args={"check_same_thread": False})

Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# ---------- ORM MODELS ----------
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

# ---------- HELPERS ----------
def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def create_user(session, username, password, role="admin"):
    if session.query(User).filter_by(username=username).first():
        return False, "User exists"
    user = User(username=username, password_hash=pbkdf2_sha256.hash(password), role=role)
    session.add(user)
    session.commit()
    return True, "User created"

def verify_user(session, username, password):
    user = session.query(User).filter_by(username=username).first()
    if not user:
        return False
    return pbkdf2_sha256.verify(password, user.password_hash)

def add_member(session, data):
    if "member_id" not in data or not data["member_id"]:
        data["member_id"] = str(uuid.uuid4())[:8]
    member = Member(**data)
    session.add(member)
    session.commit()
    return member

def update_member(session, member_id, updates):
    member = session.query(Member).get(member_id)
    if not member:
        return False
    for k,v in updates.items():
        setattr(member, k, v)
    session.commit()
    return True

def delete_member(session, member_id):
    member = session.query(Member).get(member_id)
    if not member:
        return False
    session.delete(member)
    session.commit()
    return True

def list_members(session):
    return session.query(Member).order_by(Member.id).all()

# ---------- S3 FILE UPLOAD ----------
USE_S3 = False
AWS_BUCKET = os.environ.get("AWS_S3_BUCKET")
AWS_KEY = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET = os.environ.get("AWS_SECRET_ACCESS_KEY")

if AWS_BUCKET and AWS_KEY and AWS_SECRET:
    import boto3
    USE_S3 = True
    s3_client = boto3.client("s3", aws_access_key_id=AWS_KEY, aws_secret_access_key=AWS_SECRET)

def save_photo(file, filename):
    if USE_S3:
        s3_client.upload_fileobj(file, AWS_BUCKET, filename, ExtraArgs={"ACL":"public-read"})
        return f"https://{AWS_BUCKET}.s3.amazonaws.com/{filename}"
    else:
        path = os.path.join(UPLOADS_DIR, filename)
        with open(path, "wb") as f:
            f.write(file.getbuffer())
        return path

# ---------- SESSION ----------
if "auth" not in st.session_state:
    st.session_state.auth = False
if "username" not in st.session_state:
    st.session_state.username = None

# Default admin
with SessionLocal() as session:
    if session.query(User).count() == 0:
        create_user(session, "admin", "admin123", "admin")

# ---------- SIDEBAR LOGIN ----------
with st.sidebar:
    st.markdown("### 🔐 Login")
    if not st.session_state.auth:
        uname = st.text_input("Username", key="login_un")
        pword = st.text_input("Password", type="password", key="login_pw")
        if st.button("Sign in"):
            with SessionLocal() as session:
                if verify_user(session, uname, pword):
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

# ---------- UI ----------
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

tab_add, tab_list, tab_manage, tab_users = st.tabs(["➕ Add", "📋 List / Filter", "✏️ Edit / Delete", "👥 Users"])

# ---------- ADD MEMBER ----------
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
            address = st.text_area("Address")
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
            new_member = {
                "member_id": member_id,
                "name": name,
                "age": age,
                "phone": phone,
                "email": email,
                "address": address,
                "gender": gender,
                "marital_status": marital,
                "subscription_paid": subscription,
                "date_joined": date_joined,
                "photo_path": photo_path
            }
            add_member(session, new_member)
            st.success("Member added successfully")
            st.rerun()

# ---------- LIST / FILTER ----------
with tab_list:
    st.header("Member List")
    q = st.text_input("Search (name/email/phone/address)")
    gender_filter = st.selectbox("Gender", ["All", "Male", "Female", "Other"])
    sub_filter = st.selectbox("Subscription", ["All", "Yes", "No"])

    with SessionLocal() as session:
        members = list_members(session)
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
        return output.getvalue()

    st.download_button("Export Excel (.xlsx)", data=to_excel(display_df), file_name="members.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    if not display_df.empty:
        st.markdown("### Photos")
        thumbs = display_df[["Photo","Name"]].dropna().head(12)
        cols = st.columns(4)
        for i, (_, row) in enumerate(thumbs.iterrows()):
            try:
                with cols[i % 4]:
                    st.image(row["Photo"], width=150, caption=row["Name"])
            except Exception:
                pass

# ---------- EDIT / DELETE ----------
with tab_manage:
    st.header("Edit / Delete Member")
    with SessionLocal() as session:
        members = list_members(session)
        if members:
            options = [f"{m.name} — {m.member_id}" for m in members]
            selected_choice = st.selectbox("Select a member", options)
            idx = options.index(selected_choice)
            member = members[idx]

            with st.form("edit_delete_form"):
                e_name = st.text_input("Full name", member.name)
                e_age = st.number_input("Age", min_value=0, max_value=120, value=member.age or 25)
                e_phone = st.text_input("Phone", member.phone)
                e_email = st.text_input("Email", member.email)
                e_address = st.text_area("Address", member.address)
                e_gender = st.selectbox("Gender", ["Male","Female","Other"], index=["Male","Female","Other"].index(member.gender if member.gender in ["Male","Female","Other"] else 2))
                e_marital = st.selectbox("Marital Status", ["Single","Married","Divorced"], index=["Single","Married","Divorced"].index(member.marital_status if member.marital_status in ["Single","Married","Divorced"] else 0))
                e_sub = st.selectbox("Subscription Paid", ["Yes","No"], index=["Yes","No"].index(member.subscription_paid if member.subscription_paid in ["Yes","No"] else 1))
                new_photo = st.file_uploader("Replace Photo (optional)", type=["png","jpg","jpeg"])
                update_btn = st.form_submit_button("Update Member")
                delete_btn = st.form_submit_button("Delete Member")

            if update_btn:
                photo_path = member.photo_path
                if new_photo:
                    filename = f"{member.member_id}_{new_photo.name}"
                    photo_path = save_photo(new_photo, filename)
                updates = {
                    "name": e_name,
                    "age": e_age,
                    "phone": e_phone,
                    "email": e_email,
                    "address": e_address,
                    "gender": e_gender,
                    "marital_status": e_marital,
                    "subscription_paid": e_sub,
                    "photo_path": photo_path
                }
                update_member(session, member.id, updates)
                st.success("Member updated successfully")
                st.rerun()

            if delete_btn:
                if member.photo_path and os.path.exists(member.photo_path):
                    os.remove(member.photo_path)
                delete_member(session, member.id)
                st.warning("Member deleted successfully")
                st.rerun()
        else:
            st.info("No members available.")

# ---------- USER MANAGEMENT ----------
if st.session_state.username == "admin":
    st.markdown("---")
    st.header("User Management")
    with SessionLocal() as session:
        users = session.query(User).all()
        st.table(pd.DataFrame([{"Username": u.username, "Role": u.role} for u in users]))

        st.markdown("### Create New User")
        with st.form("create_user_form"):
            new_username = st.text_input("Username")
            new_password = st.text_input("Password", type="password")
            new_role = st.selectbox("Role", ["user", "admin"])
            create_user_btn = st.form_submit_button("Create User")

        if create_user_btn:
            if not new_username or not new_password:
                st.error("Enter username and password")
            else:
                success, msg = create_user(session, new_username, new_password, new_role)
                if success:
                    st.success("User created successfully")
                    st.rerun()
                else:
                    st.error(msg)

st.markdown("---")
st.caption("AJALO Membership Register — UI • Photo Upload • Excel & Postgres/S3 support")
