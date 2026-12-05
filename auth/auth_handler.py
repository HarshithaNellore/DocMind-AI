import streamlit as st
import re
import time
from collections import defaultdict, deque
from threading import Lock
from auth.database import SessionLocal, authenticate_user, create_user, get_user_by_username, get_user_by_email
from utils.logger import get_logger

logger = get_logger(__name__)
_login_failures = defaultdict(deque)
_login_lock = Lock()

def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None

def login_user(username, password):
    username = (username or "").strip()
    if not username or not password or len(password.encode("utf-8")) > 72:
        return False
    now = time.monotonic()
    with _login_lock:
        failures = _login_failures[username.casefold()]
        while failures and now - failures[0] > 60:
            failures.popleft()
        if len(failures) >= 5:
            return False
    db = SessionLocal()
    try:
        user = authenticate_user(db, username, password)
        if user:
            st.session_state['user_id'] = user.id
            st.session_state['username'] = user.username
            st.session_state['authenticated'] = True
            with _login_lock:
                _login_failures.pop(username.casefold(), None)
            return True
        now = time.monotonic()
        with _login_lock:
            failures = _login_failures[username.casefold()]
            while failures and now - failures[0] > 60:
                failures.popleft()
            failures.append(now)
        return False
    finally:
        db.close()

def register_user(username, email, password):
    username = (username or "").strip()
    email = (email or "").strip().lower()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        return False, "Username must be 3–50 characters using letters, numbers, dots, dashes, or underscores."
    if len(email) > 100 or not is_valid_email(email):
        return False, "Please enter a valid email address."
    if not password or len(password) < 12:
        return False, "Use a password with at least 12 characters."
    if len(password.encode("utf-8")) > 72:
        return False, "Password must be 72 UTF-8 bytes or fewer."
    db = SessionLocal()
    try:
        if get_user_by_username(db, username):
            return False, "Username already exists."
        if get_user_by_email(db, email):
            return False, "Email already exists."
            
        create_user(db, username, email, password)
        logger.info(f"User {username} registered successfully.")
        return True, "Registration successful! Please log in."
    except Exception:
        db.rollback()
        logger.exception("Registration failed")
        return False, "Registration could not be completed. Check your details or try again later."
    finally:
        db.close()

def logout_user():
    for key in ['user_id', 'username', 'authenticated', 'current_chat_doc', 'chat_history', 'chat_histories']:
        if key in st.session_state:
            del st.session_state[key]
    st.session_state['authenticated'] = False

def require_auth():
    """Decorator-like logic for Streamlit pages to ensure authentication."""
    if not st.session_state.get('authenticated', False):
        st.warning("Please log in to access this page.")
        st.stop()
