import streamlit as st
import re
from auth.database import SessionLocal, authenticate_user, create_user, get_user_by_username, get_user_by_email
from utils.logger import get_logger

logger = get_logger(__name__)

def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None

def login_user(username, password):
    db = SessionLocal()
    try:
        user = authenticate_user(db, username, password)
        if user:
            st.session_state['user_id'] = user.id
            st.session_state['username'] = user.username
            st.session_state['authenticated'] = True
            logger.info(f"User {username} logged in successfully.")
            return True
        return False
    finally:
        db.close()

def register_user(username, email, password):
    db = SessionLocal()
    try:
        if get_user_by_username(db, username):
            return False, "Username already exists."
        if get_user_by_email(db, email):
            return False, "Email already exists."
            
        create_user(db, username, email, password)
        logger.info(f"User {username} registered successfully.")
        return True, "Registration successful! Please log in."
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return False, "An error occurred during registration."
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
