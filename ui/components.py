import streamlit as st
from auth.auth_handler import logout_user

def render_header(title: str, subtitle: str = None):
    """Renders a clean, structured header."""
    st.markdown(f'<h1 class="clean-title">{title}</h1>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<p class="clean-subtitle">{subtitle}</p>', unsafe_allow_html=True)
    st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin-top: 1rem; margin-bottom: 2rem;'>", unsafe_allow_html=True)

def render_sidebar():
    """Renders the clean navigation sidebar."""
    with st.sidebar:
        st.markdown("""
        <div style="display: flex; align-items: center; margin-bottom: 2rem;">
            <div style="width: 36px; height: 36px; border-radius: 6px; background-color: #3b82f6; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.1rem; color: white; margin-right: 12px; letter-spacing: -1px;">DM</div>
            <h2 style="margin: 0; padding: 0; font-size: 1.25rem; font-weight: 700; color: #f8fafc; letter-spacing: -0.025em;">DocMind</h2>
        </div>
        """, unsafe_allow_html=True)
        
        username = st.session_state.get('username', 'User')
        st.markdown(f"<p style='color: #94a3b8; font-size: 0.875rem; font-weight: 500;'>Welcome back, <span style='color: #f8fafc;'>{username}</span></p>", unsafe_allow_html=True)
        
        st.markdown("<hr style='margin: 1.5rem 0;'>", unsafe_allow_html=True)
        
        # Navigation
        if st.button("📊 Dashboard", use_container_width=True, type="primary" if st.session_state.get('page') == 'dashboard' else "secondary"):
            st.session_state['page'] = 'dashboard'
            st.rerun()
            
        if st.button("📤 Upload Documents", use_container_width=True, type="primary" if st.session_state.get('page') == 'upload' else "secondary"):
            st.session_state['page'] = 'upload'
            st.rerun()
            
        if st.button("💬 Chat Assistant", use_container_width=True, type="primary" if st.session_state.get('page') == 'chat' else "secondary"):
            st.session_state['page'] = 'chat'
            st.rerun()
            
        st.markdown("<hr style='margin: 1.5rem 0;'>", unsafe_allow_html=True)
        
        if st.button("🚪 Logout", use_container_width=True):
            logout_user()
            st.rerun()

def render_stats_card(label: str, value: str):
    """Renders a clean, structured statistics card."""
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-value">{value}</div>
            <div class="stat-label">{label}</div>
        </div>
        """,
        unsafe_allow_html=True
    )
