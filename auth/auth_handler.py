import re
import time
from collections import defaultdict, deque
from threading import Lock
from sqlalchemy.exc import IntegrityError
from auth.database import (
    SessionLocal,
    authenticate_user,
    authenticate_user_by_email,
    create_user,
    get_user_by_username,
    get_user_by_email,
)
from utils.logger import get_logger

logger = get_logger(__name__)
_login_failures = defaultdict(deque)
_login_lock = Lock()


def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None


def validate_registration_input(username: str, email: str, password: str) -> tuple[bool, str, str, str]:
    """Validate and normalize registration fields without Streamlit dependencies."""
    normalized_username = (username or "").strip()
    normalized_email = (email or "").strip().lower()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", normalized_username):
        return (
            False,
            normalized_username,
            normalized_email,
            "Username must be 3–50 characters using letters, numbers, dots, dashes, or underscores.",
        )
    if len(normalized_email) > 100 or not is_valid_email(normalized_email):
        return False, normalized_username, normalized_email, "Please enter a valid email address."
    if not password or len(password) < 12:
        return False, normalized_username, normalized_email, "Use a password with at least 12 characters."
    if len(password.encode("utf-8")) > 72:
        return False, normalized_username, normalized_email, "Password must be 72 UTF-8 bytes or fewer."
    return True, normalized_username, normalized_email, ""


def _is_throttled(throttle_key: str) -> bool:
    now = time.monotonic()
    with _login_lock:
        failures = _login_failures[throttle_key]
        while failures and now - failures[0] > 60:
            failures.popleft()
        return len(failures) >= 5


def _record_login_failure(throttle_key: str) -> None:
    now = time.monotonic()
    with _login_lock:
        failures = _login_failures[throttle_key]
        while failures and now - failures[0] > 60:
            failures.popleft()
        failures.append(now)


def _clear_login_failures(throttle_key: str) -> None:
    with _login_lock:
        _login_failures.pop(throttle_key, None)


def verify_user_credentials(username: str, password: str, db=None):
    """Verify username credentials with in-process throttling; returns User or None."""
    normalized_username = (username or "").strip()
    if not normalized_username or not password or len(password.encode("utf-8")) > 72:
        return None

    throttle_key = f"user:{normalized_username.casefold()}"
    if _is_throttled(throttle_key):
        return None

    owns_session = db is None
    session = SessionLocal() if owns_session else db
    try:
        user = authenticate_user(session, normalized_username, password)
        if user:
            _clear_login_failures(throttle_key)
            return user

        _record_login_failure(throttle_key)
        return None
    finally:
        if owns_session:
            session.close()


def verify_user_credentials_by_email(email: str, password: str, db=None):
    """Verify email credentials with in-process throttling; returns User or None."""
    normalized_email = (email or "").strip().lower()
    if not normalized_email or not password or len(password.encode("utf-8")) > 72:
        return None

    throttle_key = f"email:{normalized_email.casefold()}"
    if _is_throttled(throttle_key):
        return None

    owns_session = db is None
    session = SessionLocal() if owns_session else db
    try:
        user = authenticate_user_by_email(session, normalized_email, password)
        if user:
            _clear_login_failures(throttle_key)
            return user

        _record_login_failure(throttle_key)
        return None
    finally:
        if owns_session:
            session.close()


def register_and_get_user(username, email, password, db=None):
    """Register a user and return (success, message, user_or_none)."""
    is_valid, normalized_username, normalized_email, error_msg = validate_registration_input(
        username, email, password
    )
    if not is_valid:
        return False, error_msg, None

    owns_session = db is None
    session = SessionLocal() if owns_session else db
    try:
        if get_user_by_username(session, normalized_username):
            return False, "Username already exists.", None
        if get_user_by_email(session, normalized_email):
            return False, "Email already exists.", None

        user = create_user(session, normalized_username, normalized_email, password)
        logger.info("User %s registered successfully.", normalized_username)
        return True, "Registration successful! Please log in.", user
    except IntegrityError:
        session.rollback()
        return False, "Username or email already exists.", None
    except Exception:
        session.rollback()
        logger.exception("Registration failed")
        return False, "Registration could not be completed. Check your details or try again later.", None
    finally:
        if owns_session:
            session.close()


def register_user(username, email, password, db=None):
    """Register a user and return (success, message) for Streamlit compatibility."""
    success, message, _user = register_and_get_user(username, email, password, db=db)
    return success, message


def login_user(username, password):
    """Streamlit login wrapper preserving session-state integration."""
    import streamlit as st

    user = verify_user_credentials(username, password)
    if user:
        st.session_state['user_id'] = user.id
        st.session_state['username'] = user.username
        st.session_state['authenticated'] = True
        return True
    return False


def logout_user():
    """Streamlit logout wrapper preserving session-state cleanup."""
    import streamlit as st

    for key in ['user_id', 'username', 'authenticated', 'current_chat_doc', 'chat_history', 'chat_histories']:
        if key in st.session_state:
            del st.session_state[key]
    st.session_state['authenticated'] = False


def require_auth():
    """Decorator-like logic for Streamlit pages to ensure authentication."""
    import streamlit as st

    if not st.session_state.get('authenticated', False):
        st.warning("Please log in to access this page.")
        st.stop()
