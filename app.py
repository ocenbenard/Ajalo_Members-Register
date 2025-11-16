import streamlit as st
import pandas as pd
from datetime import datetime
from fpdf import FPDF

# -------------------------------
# LOGIN SYSTEM (SIMPLE VERSION)
# -------------------------------
USERNAME = "admin"
PASSWORD = "12345"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

# Login Page
if not st.session_state.authenticated:
    st.title("🔐 Membership Register Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username == USERNAME and password == PASSWORD:
            st.session_state.authenticated = True
            st.success("Login successful!")
            st.rerun()
        else:
            st.error("Invalid username or password.")
    st.stop()

# -------------------------------
# INITIALIZE DATAFRAME
# -------------------------------
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(columns=[
        "Member ID",
        "Full Name",
        "Phone",
        "Email",
        "Gender",
        "Marital Status",
        "Address",
        "Subscription Paid",
        "Date Joined"
    ])

df = st.session_state.df

# -------------------------------
# UI
# -------------------------------
st.title("🧾 Membership Registration System")

menu = st.sidebar.radio(
    "📌 Menu",
    ["Add Member", "View Members", "Update Member", "Delete Member", "Export PDF"]
)

# -------------------------------
# ADD MEMBER
# -------------------------------
if menu == "Add Member":
    st.header("➕ Add New Member")

    with st.form("add_form"):
        member_id = st.text_input("Member ID")
        full_name = st.text_input("Full Name")
        phone = st.text_input("Phone")
        email = st.text_input("Email")
        gender = st.selectbox("Gender", ["Male", "Female"])
        marital = st.selectbox("Marital Status", ["Single", "Married"])
        address = st.text_area("Address")
        subscription = st.selectbox("Subscription Paid", ["Yes", "No"])
        date_joined = st.date_input("Date Joined")

        submit = st.form_submit_button("Add Member")

    if submit:
        new_row = {
            "Member ID": member_id,
            "Full Name": full_name,
            "Phone": phone,
            "Email": email,
            "Gender": gender,
            "Marital Status": marital,
            "Address": address,
            "Subscription Paid": subscription,
            "Date Joined": date_joined
        }

        st.session_state.df = pd.concat([
            st.session_state.df,
            pd.DataFrame([new_row])
        ], ignore_index=True)

        st.success("Member added successfully!")


# -------------------------------
# VIEW MEMBERS
# -------------------------------
elif menu == "View Members":
    st.header("📋 All Members")

    if df.empty:
        st.info("No members available.")
    else:
        # Filter
        search = st.text_input("Search by Name or Phone")

        filtered_df = df[
            df["Full Name"].str.contains(search, case=False, na=False) |
            df["Phone"].str.contains(search, na=False)
        ] if search else df

        st.dataframe(filtered_df, use_container_width=True)


# -------------------------------
# UPDATE MEMBER
# -------------------------------
elif menu == "Update Member":
    st.header("✏️ Update Member Record")

    if df.empty:
        st.warning("No members to update.")
    else:
        selected = st.selectbox(
            "Select Member",
            df["Full Name"] + " (" + df["Member ID"] + ")"
        )
        idx = df[df["Full Name"] + " (" + df["Member ID"] + ")" == selected].index[0]

        with st.form("update_form"):
            full_name = st.text_input("Full Name", df.at[idx, "Full Name"])
            phone = st.text_input("Phone", df.at[idx, "Phone"])
            email = st.text_input("Email", df.at[idx, "Email"])
            gender = st.selectbox("Gender", ["Male", "Female"], index=["Male", "Female"].index(df.at[idx, "Gender"]))
            marital = st.selectbox("Marital Status", ["Single", "Married"], index=["Single", "Married"].index(df.at[idx, "Marital Status"]))
            address = st.text_area("Address", df.at[idx, "Address"])
            subscription = st.selectbox("Subscription Paid", ["Yes", "No"], index=["Yes", "No"].index(df.at[idx, "Subscription Paid"]))
            submit = st.form_submit_button("Save Changes")

        if submit:
            st.session_state.df.at[idx, "Full Name"] = full_name
            st.session_state.df.at[idx, "Phone"] = phone
            st.session_state.df.at[idx, "Email"] = email
            st.session_state.df.at[idx, "Gender"] = gender
            st.session_state.df.at[idx, "Marital Status"] = marital
            st.session_state.df.at[idx, "Address"] = address
            st.session_state.df.at[idx, "Subscription Paid"] = subscription

            st.success("Member updated successfully!")


# -------------------------------
# DELETE MEMBER
# -------------------------------
elif menu == "Delete Member":
    st.header("🗑️ Delete Member")

    if df.empty:
        st.info("No members to delete.")
    else:
        selected = st.selectbox(
            "Select Member To Delete",
            df["Full Name"] + " (" + df["Member ID"] + ")"
        )

        idx = df[df["Full Name"] + " (" + df["Member ID"] + ")" == selected].index[0]

        if st.button("Delete"):
            st.session_state.df = df.drop(idx).reset_index(drop=True)
            st.success("Member deleted successfully!")


# -------------------------------
# EXPORT PDF
# -------------------------------
elif menu == "Export PDF":
    st.header("📄 Export Members List to PDF")

    if df.empty:
        st.warning("No members to export.")
    else:
        if st.button("Generate PDF"):

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)

            pdf.cell(200, 10, "Members List", ln=True, align="C")
            pdf.ln(5)

            for i, row in df.iterrows():
                pdf.multi_cell(0, 8, f"""
ID: {row['Member ID']}
Name: {row['Full Name']}
Phone: {row['Phone']}
Email: {row['Email']}
Gender: {row['Gender']}
Marital Status: {row['Marital Status']}
Address: {row['Address']}
Subscription Paid: {row['Subscription Paid']}
Date Joined: {row['Date Joined']}
-----------------------------------------
""")

            pdf.output("members.pdf")

            with open("members.pdf", "rb") as f:
                st.download_button("Download PDF", f, file_name="members.pdf")

            st.success("PDF generated successfully!")
