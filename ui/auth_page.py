import streamlit as st
import time
from auth.auth_handler import login_user, register_user, is_valid_email
from ui.styles import apply_custom_styles

def show_auth_page():
    """Renders the Login / Register page."""
    apply_custom_styles()
    
    # Center the auth card
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 2rem;">
            <div style="width: 60px; height: 60px; border-radius: 12px; background: linear-gradient(135deg, #8b5cf6, #06b6d4); display: inline-flex; align-items: center; justify-content: center; font-weight: bold; font-size: 2rem; color: white; margin-bottom: 1rem; box-shadow: 0 10px 15px -3px rgba(139, 92, 246, 0.3);">D</div>
            <h1 class="gradient-text" style="font-size: 3rem;">DocMind AI</h1>
            <p style="color: #94a3b8; font-size: 1.1rem;">Your intelligent document assistant.</p>
        </div>
        """, unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["Login", "Create Account"])
        
        with tab1:
            with st.container(border=True):
                st.markdown("### Welcome Back")
                login_username = st.text_input("Username", key="login_username")
                login_password = st.text_input("Password", type="password", key="login_password")
                
                if st.button("Sign In", type="primary", use_container_width=True):
                    if not login_username or not login_password:
                        st.error("Please enter both username and password.")
                    else:
                        with st.spinner("Authenticating..."):
                            time.sleep(0.5) # Slight delay for UX
                            success = login_user(login_username, login_password)
                            if success:
                                st.success("Login successful!")
                                st.session_state['page'] = 'dashboard'
                                time.sleep(0.5)
                                st.rerun()
                            else:
                                st.error("Invalid username or password.")
                                
        with tab2:
            with st.container(border=True):
                st.markdown("### Join DocMind")
                reg_username = st.text_input("Username", key="reg_username")
                reg_email = st.text_input("Email", key="reg_email")
                reg_password = st.text_input("Password", type="password", key="reg_password")
                reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
                
                if st.button("Create Account", type="primary", use_container_width=True):
                    if not reg_username or not reg_email or not reg_password:
                        st.error("Please fill in all fields.")
                    elif not is_valid_email(reg_email):
                        st.error("Please enter a valid email address.")
                    elif reg_password != reg_confirm:
                        st.error("Passwords do not match.")
                    elif len(reg_password) < 6:
                        st.error("Password must be at least 6 characters long.")
                    else:
                        with st.spinner("Creating account..."):
                            success, msg = register_user(reg_username, reg_email, reg_password)
                            if success:
                                st.success(msg)
                            else:
                                st.error(msg)
