import streamlit as st
import pandas as pd
from io import StringIO

# ----------------------------
# App Title
# ----------------------------
st.set_page_config(page_title="Mini Spreadsheet Web App", layout="wide")
st.title("Mini Spreadsheet Web App with CSV Import/Export")

# ----------------------------
# Initialize or load data
# ----------------------------
if "data" not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=[
        "Name", "Age", "Gender", "Marriage Status", "Phone", 
        "Email", "Local Address", "Subscription Paid"
    ])

df = st.session_state.data

# ----------------------------
# Tabs
# ----------------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "Data Table", 
    "Add / Delete Rows", 
    "Search / Filter",
    "Import CSV"
])

# ----------------------------
# Tab 1: Data Table
# ----------------------------
with tab1:
    st.subheader("Data Table")
    st.dataframe(df.style.set_properties(**{'text-align': 'center'}))

    # Export CSV
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(label="Download CSV", data=csv, file_name="data.csv", mime="text/csv")

# ----------------------------
# Tab 2: Add / Delete Rows
# ----------------------------
with tab2:
    st.subheader("Add a New Row")
    with st.form("add_form"):
        name = st.text_input("Name")
        age = st.text_input("Age")
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        marriage = st.selectbox("Marriage Status", ["Single", "Married"])
        phone = st.text_input("Phone")
        email = st.text_input("Email")
        address = st.text_input("Local Address")
        subscription = st.selectbox("Subscription Paid", ["Yes", "No"])
        
        submitted = st.form_submit_button("Add Row")
        if submitted:
            if not name or not age or not phone or not email or not address:
                st.warning("All fields except Gender and Marriage Status are required!")
            else:
                try:
                    age_int = int(age)
                    st.session_state.data = pd.concat([st.session_state.data, 
                        pd.DataFrame([{
                            "Name": name, "Age": age_int, "Gender": gender, 
                            "Marriage Status": marriage, "Phone": phone, 
                            "Email": email, "Local Address": address, 
                            "Subscription Paid": subscription
                        }])], ignore_index=True)
                    st.success("Row added successfully!")
                except ValueError:
                    st.warning("Age must be a number!")

    st.subheader("Delete Row")
    if not df.empty:
        selected_index = st.multiselect("Select row indices to delete", df.index.tolist())
        if st.button("Delete Selected"):
            if selected_index:
                st.session_state.data.drop(index=selected_index, inplace=True)
                st.session_state.data.reset_index(drop=True, inplace=True)
                st.success("Selected rows deleted!")
    else:
        st.info("No data available.")

# ----------------------------
# Tab 3: Search / Filter
# ----------------------------
with tab3:
    st.subheader("Search / Filter Data")
    search_term = st.text_input("Enter Name, Email, or Address to search")
    if st.button("Search"):
        if search_term:
            filtered_df = df[df.apply(lambda row: 
                search_term.lower() in str(row["Name"]).lower() or
                search_term.lower() in str(row["Email"]).lower() or
                search_term.lower() in str(row["Local Address"]).lower(), axis=1)]
            st.dataframe(filtered_df.style.set_properties(**{'text-align': 'center'}))
        else:
            st.warning("Enter a search term!")

    if st.button("Reset"):
        st.dataframe(df.style.set_properties(**{'text-align': 'center'}))

# ----------------------------
# Tab 4: Import CSV
# ----------------------------
with tab4:
    st.subheader("Import CSV File")
    uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
    
    if uploaded_file:
        try:
            new_data = pd.read_csv(uploaded_file)
            required_columns = [
                "Name", "Age", "Gender", "Marriage Status", 
                "Phone", "Email", "Local Address", "Subscription Paid"
            ]
            # Validate columns
            if all(col in new_data.columns for col in required_columns):
                st.session_state.data = pd.concat([st.session_state.data, new_data], ignore_index=True)
                st.success("CSV data imported successfully!")
            else:
                st.error(f"CSV must have columns: {', '.join(required_columns)}")
        except Exception as e:
            st.error(f"Error reading CSV: {e}")

    st.info("After importing, check the Data Table tab to see your data.")
