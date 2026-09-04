from rag.vector_store import get_vector_store
from utils.logger import get_logger

logger = get_logger(__name__)

def get_retriever(user_id: int, target_document: str = None):
    """
    Returns a configured retriever.
    If target_document is provided, it filters the retrieval to only that document.
    """
    try:
        vector_store = get_vector_store(user_id)
        
        search_kwargs = {"k": 5} # Retrieve top 5 chunks
        
        if target_document and target_document != "All Documents":
            search_kwargs["filter"] = {"source": target_document}
            
        retriever = vector_store.as_retriever(
            search_type="similarity",
            search_kwargs=search_kwargs
        )
        return retriever
    except Exception as e:
        logger.error(f"Error creating retriever: {e}")
        raise
