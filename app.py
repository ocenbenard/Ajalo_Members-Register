import streamlit as st
from utils.s3 import upload_to_s3, get_media_url, list_s3_files, delete_from_s3

# -----------------------------
# Streamlit Page Configuration
# -----------------------------
st.set_page_config(page_title="Music & Video Streaming App", layout="wide")

# -----------------------------
# Authentication (Simple Example)
# -----------------------------
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    password = st.text_input("Enter password", type="password")
    if st.button("Login"):
        if password == "admin":  # replace with secure auth
            st.session_state.authenticated = True
            st.success("Logged in!")
        else:
            st.error("Incorrect password")

if st.session_state.authenticated:
    st.title("🎵 Music & Video Streaming App")

    # -----------------------------
    # Upload Section
    # -----------------------------
    uploaded_file = st.file_uploader("Upload media", type=["mp3", "mp4", "wav"])
    if uploaded_file and st.button("Upload"):
        if upload_to_s3(uploaded_file):
            st.success("Uploaded successfully!")

    # -----------------------------
    # List and Stream Section
    # -----------------------------
    files = list_s3_files()
    if files:
        selected_file = st.selectbox("Choose a file to play", files)

        if selected_file:
            url = get_media_url(selected_file)
            if selected_file.endswith(".mp4"):
                st.video(url)
            elif selected_file.endswith(".mp3") or selected_file.endswith(".wav"):
                st.audio(url)

            if st.button("Delete file"):
                if delete_from_s3(selected_file):
                    st.success("File deleted!")
    else:
        st.info("No files available.")
