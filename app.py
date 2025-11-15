import streamlit as st
import pandas as pd
import os

DATA_FILE = "data/members.csv"

os.makedirs("data", exist_ok=True)

if not os.path.exists(DATA_FILE):
    df = pd.DataFrame(columns=[
        "Name", "Age", "Phone", "Email", "Address",
        "Gender", "Marital Status", "Subscription Paid"
    ])
    df.to_csv(DATA_FILE, index=False)

df = pd.read_csv(DATA_FILE)

st.title("AJALO Membership Register")
st.subheader("Add New Member")

with st.form("member_form"):
    name = st.text_input("Full Name")
    age = st.number_input("Age", min_value=0)
    phone = st.text_input("Phone Number")
    email = st.text_input("Email")
    address = st.text_area("Home Address")
    gender = st.selectbox("Gender", ["Male", "Female", "Other"])
    marital = st.selectbox("Marital Status", ["Single", "Married", "Divorced"])
    subscription = st.selectbox("Subscription Paid", ["Yes", "No"])

    submitted = st.form_submit_button("Save Member")

if submitted:
    new_row = {
        "Name": name,
        "Age": age,
        "Phone": phone,
        "Email": email,
        "Address": address,
        "Gender": gender,
        "Marital Status": marital,
        "Subscription Paid": subscription,
    }

    # UPDATED FOR PANDAS 2.x
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(DATA_FILE, index=False)
    st.success("Member added successfully!")

st.subheader("All Members")
st.dataframe(df)
