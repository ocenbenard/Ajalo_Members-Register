# auth.py
from sqlalchemy.orm import sessionmaker
from passlib.hash import pbkdf2_sha256
from app import User, engine

SessionLocal = sessionmaker(bind=engine)

def get_user(username: str):
    """
    Return a User object by username.
    """
    with SessionLocal() as session:
        return session.query(User).filter_by(username=username).first()

def create_user(username: str, password: str, role="admin"):
    """
    Create a new user if not exists.
    """
    with SessionLocal() as session:
        if session.query(User).filter_by(username=username).first():
            return False, "User already exists"
        hashed = pbkdf2_sha256.hash(password)
        user = User(username=username, password_hash=hashed, role=role)
        session.add(user)
        session.commit()
        return True, "User created"

def verify_user(username: str, password: str):
    """
    Verify username and password. Returns True/False.
    """
    user = get_user(username)
    if not user:
        return False
    return pbkdf2_sha256.verify(password, user.password_hash)
