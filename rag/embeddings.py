from threading import Lock
import time
from langchain_huggingface import HuggingFaceEmbeddings
from config.settings import EMBEDDING_MODEL_NAME
from utils.logger import get_logger

logger = get_logger(__name__)

_embeddings_instance = None
_embeddings_lock = Lock()
_embeddings_load_error: str | None = None
_embeddings_load_ms: float | None = None


def get_embeddings():
    """Returns a thread-safe process-wide singleton of the embedding model."""
    global _embeddings_instance, _embeddings_load_error, _embeddings_load_ms
    if _embeddings_instance is not None:
        return _embeddings_instance

    with _embeddings_lock:
        if _embeddings_instance is not None:
            return _embeddings_instance
        t0 = time.perf_counter()
        try:
            _embeddings_instance = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL_NAME,
                model_kwargs={'device': 'cpu'},  # Use CPU explicitly to avoid missing CUDA driver issues on random machines
                encode_kwargs={'normalize_embeddings': True}
            )
            _embeddings_load_error = None
            _embeddings_load_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            logger.info(
                "Loaded embedding model %s in %.2f ms",
                EMBEDDING_MODEL_NAME,
                _embeddings_load_ms,
            )
            return _embeddings_instance
        except Exception as e:
            _embeddings_load_error = type(e).__name__
            logger.error("Failed to load embedding model %s: %s", EMBEDDING_MODEL_NAME, e)
            raise


def preload_embeddings():
    """Eagerly load the shared embedding singleton during service startup."""
    return get_embeddings()


def get_embeddings_status() -> dict[str, object]:
    """Return safe status metadata about the shared embedding singleton."""
    return {
        "model": EMBEDDING_MODEL_NAME,
        "loaded": _embeddings_instance is not None,
        "error": _embeddings_load_error is not None,
        "load_ms": _embeddings_load_ms,
    }


def clear_embeddings_cache():
    """Resets the cached embedding singleton (intended for testing/lifecycle cleanup)."""
    global _embeddings_instance, _embeddings_load_error, _embeddings_load_ms
    with _embeddings_lock:
        _embeddings_instance = None
        _embeddings_load_error = None
        _embeddings_load_ms = None