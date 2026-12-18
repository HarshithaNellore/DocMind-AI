from threading import Lock
from langchain_huggingface import HuggingFaceEmbeddings
from config.settings import EMBEDDING_MODEL_NAME
from utils.logger import get_logger

logger = get_logger(__name__)

_embeddings_instance = None
_embeddings_lock = Lock()


def get_embeddings():
    """Returns a thread-safe process-wide singleton of the embedding model."""
    global _embeddings_instance
    if _embeddings_instance is not None:
        return _embeddings_instance

    with _embeddings_lock:
        if _embeddings_instance is not None:
            return _embeddings_instance
        try:
            _embeddings_instance = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL_NAME,
                model_kwargs={'device': 'cpu'}, # Use CPU explicitly to avoid missing CUDA driver issues on random machines
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info(f"Loaded embedding model: {EMBEDDING_MODEL_NAME}")
            return _embeddings_instance
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise


def clear_embeddings_cache():
    """Resets the cached embedding singleton (intended for testing/lifecycle cleanup)."""
    global _embeddings_instance
    with _embeddings_lock:
        _embeddings_instance = None
