import streamlit as st
import os

# Page Configuration must be the first Streamlit command
st.set_page_config(
    page_title="DocMind AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

from ui.styles import apply_custom_styles
from ui.components import render_sidebar
from ui.auth_page import show_auth_page
from ui.dashboard import show_dashboard
from ui.upload_page import show_upload_page
from ui.chat_page import show_chat_page
from auth.database import init_db
from utils.logger import get_logger

logger = get_logger(__name__)

def main():
    # Apply global styles
    apply_custom_styles()
    
    # Initialize DB on startup
    if 'db_initialized' not in st.session_state:
        try:
            init_db()
        except Exception:
            logger.exception("Database initialization failed")
            st.error("DocMind could not connect to its database. Check the deployment configuration and try again.")
            st.stop()
        st.session_state['db_initialized'] = True
        logger.info("Application started and DB initialized.")

    # Check authentication
    try:
        if not st.session_state.get('authenticated', False):
            show_auth_page()
        else:
            render_sidebar()

            page = st.session_state.get('page', 'dashboard')

            if page == 'dashboard':
                show_dashboard()
            elif page == 'upload':
                show_upload_page()
            elif page == 'chat':
                show_chat_page()
            else:
                show_dashboard()
    except Exception:
        logger.exception("Unhandled page error")
        st.error("Something went wrong while loading this page. Refresh and try again.")

if __name__ == "__main__":
    main()
