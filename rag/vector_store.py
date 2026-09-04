import os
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
        embedding_function=embeddings
    )

def add_documents(user_id: int, documents: list):
    """Adds documents to the user's Chroma collection."""
    if not documents:
        return
        
    try:
        vector_store = get_vector_store(user_id)
        vector_store.add_documents(documents)
        logger.info(f"Added {len(documents)} chunks to vector store for user {user_id}.")
    except Exception as e:
        logger.error(f"Error adding documents to vector store: {e}")
        raise

def delete_document(user_id: int, filename: str):
    """Deletes a specific document's chunks from the vector store using metadata filtering."""
    try:
        collection_name = get_user_collection_name(user_id)
        collection = chroma_client.get_collection(collection_name)
        
        # ChromaDB allows deleting by metadata
        collection.delete(
            where={"source": filename}
        )
        logger.info(f"Deleted chunks for {filename} from vector store (user {user_id}).")
    except chromadb.errors.InvalidCollectionException:
        pass # Collection doesn't exist yet, nothing to delete
    except Exception as e:
        logger.error(f"Error deleting document from vector store: {e}")
        raise
