mkdir -p ~/.streamlit/

echo "\
[server]\n\
headless = true\n\
enableCORS = false\n\
port = $PORT\n\
".streamlit/config.toml
from auth import create_user, get_user

if not get_user("admin"):
    create_user("admin", "admin123")  # default admin
