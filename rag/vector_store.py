import chromadb
from langchain_chroma import Chroma
from rag.embeddings import get_embeddings
from config.settings import CHROMA_DB_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

# Initialize persistent ChromaDB client once
try:
    chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
except Exception as e:
    logger.error(f"Failed to initialize ChromaDB client: {e}")
    raise

_MISSING_COLLECTION_ERRORS = tuple(
    exc
    for exc in (
        getattr(chromadb.errors, "NotFoundError", None),
        getattr(chromadb.errors, "InvalidCollectionException", None),
    )
    if exc is not None
)


def get_user_collection_name(user_id: int) -> str:
    """Returns a unique collection name for a given user."""
    return f"user_{user_id}_collection"


def get_vector_store(user_id: int) -> Chroma:
    """Returns a LangChain Chroma vector store instance for the user."""
    collection_name = get_user_collection_name(user_id)
    embeddings = get_embeddings()

    return Chroma(
        client=chroma_client,
        collection_name=collection_name,
        embedding_function=embeddings,
    )


def has_document_id_vectors(user_id: int, document_id: int) -> bool:
    """Return True if the user's collection contains chunks indexed with document_id."""
    try:
        collection = chroma_client.get_collection(get_user_collection_name(user_id))
        result = collection.get(where={"document_id": document_id}, limit=1)
        return bool(result and result.get("ids"))
    except _MISSING_COLLECTION_ERRORS:
        return False
    except Exception:
        logger.warning(
            "Could not check document_id vectors for user=%s document_id=%s",
            user_id,
            document_id,
            exc_info=True,
        )
        return False


def add_documents(user_id: int, documents: list, ids: list[str] | None = None):
    """Adds (or upserts when ids provided) documents into the user's Chroma collection."""
    if not documents:
        return

    try:
        vector_store = get_vector_store(user_id)
        if ids is not None:
            vector_store.add_documents(documents, ids=ids)
        else:
            vector_store.add_documents(documents)
        logger.info("Added %s chunks to vector store for user %s.", len(documents), user_id)
    except Exception as e:
        logger.error("Error adding documents to vector store: %s", e)
        raise


def delete_document(user_id: int, filename: str, document_id: int | None = None):
    """
    Deletes a specific document's chunks from the user's Chroma collection.
    Prefers exact document_id filtering when vectors carry document_id metadata,
    and falls back to legacy source=filename filtering only when needed.
    """
    try:
        collection_name = get_user_collection_name(user_id)
        collection = chroma_client.get_collection(collection_name)

        if document_id is not None and has_document_id_vectors(user_id, document_id):
            collection.delete(where={"document_id": document_id})
            logger.info(
                "Deleted chunks for document_id=%s from vector store (user %s).",
                document_id,
                user_id,
            )
            return

        if filename:
            collection.delete(where={"source": filename})
            logger.info(
                "Deleted legacy chunks for source=%s from vector store (user %s).",
                filename,
                user_id,
            )
    except _MISSING_COLLECTION_ERRORS:
        pass  # Collection doesn't exist yet, nothing to delete
    except Exception as e:
        logger.error("Error deleting document from vector store: %s", e)
        raise


def chroma_healthcheck() -> bool:
    """Check whether the local ChromaDB client responds to heartbeat."""
    try:
        chroma_client.heartbeat()
        return True
    except Exception:
        logger.warning("ChromaDB heartbeat check failed.", exc_info=True)
        return False
