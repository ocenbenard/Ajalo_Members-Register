
from passlib.hash import bcrypt
from utils.db import get_db
from utils.auth import create_user, authenticate
from utils.s3 import upload_to_s3, generate_presigned_url

def create_user(username, password):
    """Create a new user with hashed password"""
    conn = get_db()
    cur = conn.cursor()
    hashed = bcrypt.hash(password)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hashed)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def authenticate(username, password):
    """Authenticate a user and return user_id if valid"""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row and bcrypt.verify(password, row[1]):
            return row[0]
        return None
    finally:
        conn.close()
