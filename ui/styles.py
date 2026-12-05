import streamlit as st

def apply_custom_styles():
    """Injects custom CSS for a clean, structured Enterprise Dark Mode look."""
    st.markdown(
        """
        <style>
        /* Global Styles */
        .stApp {
            background-color: #0f172a;
            color: #e2e8f0;
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        
        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #1e293b !important;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        /* Typography */
        h1, h2, h3, h4, h5, h6 {
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
            font-weight: 600 !important;
            color: #f8fafc !important;
            letter-spacing: -0.025em;
        }
        
        .clean-title {
            color: #f8fafc;
            font-weight: 700;
            font-size: 2.25rem;
            margin-bottom: 0.25rem;
            letter-spacing: -0.025em;
        }

        .clean-subtitle {
            color: #94a3b8;
            font-size: 1rem;
            font-weight: 400;
            margin-top: 0;
            margin-bottom: 2rem;
        }

        /* Buttons */
        .stButton > button {
            background-color: #3b82f6 !important;
            color: white !important;
            border: 1px solid transparent !important;
            border-radius: 6px !important;
            padding: 0.5rem 1rem !important;
            font-weight: 500 !important;
            transition: all 0.2s ease !important;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05) !important;
        }
        
        .stButton > button:hover {
            background-color: #2563eb !important;
            border-color: rgba(255, 255, 255, 0.1) !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06) !important;
        }

        .stButton > button[kind="secondary"] {
            background-color: #334155 !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
        }

        .stButton > button[kind="secondary"]:hover {
            background-color: #475569 !important;
        }

        /* Inputs & Textareas */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea,
        .stSelectbox > div > div > div {
            background-color: #1e293b !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 6px !important;
            color: #f8fafc !important;
            font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
            transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out !important;
        }
        
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: #3b82f6 !important;
            box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.2) !important;
        }

        :focus-visible {
            outline: 3px solid #93c5fd !important;
            outline-offset: 2px !important;
        }

        @media (max-width: 768px) {
            .block-container { padding: 1rem 1rem 3rem !important; }
            h1 { font-size: 1.8rem !important; }
            .stat-value { font-size: 1.5rem; }
            .stChatMessage { padding: 0.85rem !important; }
        }

        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { scroll-behavior: auto !important; transition-duration: 0.01ms !important; }
        }

        /* Cards/Containers */
        .glass-card {
            background-color: #1e293b;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06);
        }
        
        .stat-card {
            background-color: #1e293b;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-top: 3px solid #3b82f6;
            border-radius: 8px;
            padding: 1.25rem;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        }
        
        .stat-value {
            font-size: 2rem;
            font-weight: 700;
            color: #f8fafc;
            line-height: 1.2;
            margin-bottom: 0.25rem;
        }
        
        .stat-label {
            font-size: 0.875rem;
            color: #94a3b8;
            font-weight: 500;
        }

        /* Chat Message Bubbles */
        .stChatMessage {
            background-color: #1e293b !important;
            border-radius: 8px !important;
            border: 1px solid rgba(255, 255, 255, 0.05) !important;
            padding: 1.25rem !important;
            margin-bottom: 1.25rem !important;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05) !important;
        }
        
        /* Differentiate user vs assistant */
        [data-testid="chatAvatarIcon-user"] {
            background-color: #3b82f6 !important;
        }
        [data-testid="chatAvatarIcon-assistant"] {
            background-color: #10b981 !important;
        }
        
        /* Make assistant messages slightly different background */
        div[data-testid="stChatMessage"]:nth-child(even) {
            background-color: #0f172a !important;
            border-color: rgba(255, 255, 255, 0.08) !important;
        }

        /* File Uploader */
        [data-testid="stFileUploadDropzone"] {
            background-color: #1e293b !important;
            border: 1px dashed rgba(255, 255, 255, 0.2) !important;
            border-radius: 8px !important;
            transition: all 0.2s ease;
        }
        [data-testid="stFileUploadDropzone"]:hover {
            border-color: #3b82f6 !important;
            background-color: rgba(59, 130, 246, 0.05) !important;
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: #0f172a;
        }
        ::-webkit-scrollbar-thumb {
            background: #334155;
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #475569;
        }
        
        /* Horizontal Rule */
        hr {
            border-color: rgba(255, 255, 255, 0.08) !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )
