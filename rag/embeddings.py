import streamlit as st
from langchain_community.embeddings import HuggingFaceEmbeddings
from config.settings import EMBEDDING_MODEL_NAME
from utils.logger import get_logger

logger = get_logger(__name__)

@st.cache_resource(show_spinner="Loading Embedding Model...")
def get_embeddings():
    """Returns a singleton instance of the embedding model."""
    try:
        embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={'device': 'cpu'}, # Use CPU explicitly to avoid missing CUDA driver issues on random machines
            encode_kwargs={'normalize_embeddings': True}
        )
        logger.info(f"Loaded embedding model: {EMBEDDING_MODEL_NAME}")
        return embeddings
    except Exception as e:
        logger.error(f"Failed to load embedding model: {e}")
        raise
